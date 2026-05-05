from __future__ import annotations

from datetime import datetime
from typing import Any

from langchain_core.messages import SystemMessage, HumanMessage
from langchain_core.tools import tool

from .llm import get_primary_then_fallback
from .utils import coerce_json_from_text, normalize_interaction_type, normalize_sentiment


@tool
async def log_interaction(user_message: str, current_date: str) -> dict:
    """
    Extract structured interaction fields from free text.
    Returns a dict with keys matching the form schema.
    """
    primary, fallback = get_primary_then_fallback()

    system = SystemMessage(
        content=(
            "You extract CRM interaction fields from the user's message.\n"
            "Return ONLY valid JSON.\n"
            "Keys (always present, use empty string/list when unknown):\n"
            "hcp_name (string), interaction_type (Meeting|Call|Email|Conference),\n"
            "date (YYYY-MM-DD), time (HH:MM), attendees (array of strings),\n"
            "topics_discussed (string), materials_shared (array of strings),\n"
            "samples_distributed (array of objects with optional keys like name, quantity),\n"
            "sentiment (Positive|Neutral|Negative), outcomes (string), followup_actions (string).\n"
            "Rules:\n"
            f"- If date not specified, use current_date={current_date}.\n"
            "- If time not specified, use the current local time in HH:MM.\n"
            "- Attendees should exclude the HCP name when possible.\n"
        )
    )

    now_hhmm = datetime.now().strftime("%H:%M")
    human = HumanMessage(
        content=(
            f"current_date={current_date}\n"
            f"default_time={now_hhmm}\n"
            f"message:\n{user_message}"
        )
    )

    async def _invoke(llm):
        return await llm.ainvoke([system, human])

    try:
        res = await _invoke(primary)
    except Exception:
        res = await _invoke(fallback)

    data: dict[str, Any] = coerce_json_from_text(res.content)

    # Normalize + ensure keys exist
    output = {
        "hcp_name": str(data.get("hcp_name", "")).strip(),
        "interaction_type": normalize_interaction_type(data.get("interaction_type")),
        "date": str(data.get("date") or current_date),
        "time": str(data.get("time") or now_hhmm)[:5],
        "attendees": data.get("attendees") or [],
        "topics_discussed": str(data.get("topics_discussed", "")).strip(),
        "materials_shared": data.get("materials_shared") or [],
        "samples_distributed": data.get("samples_distributed") or [],
        "sentiment": normalize_sentiment(data.get("sentiment")),
        "outcomes": str(data.get("outcomes", "")).strip(),
        "followup_actions": str(data.get("followup_actions", "")).strip(),
    }

    # Type safety
    if not isinstance(output["attendees"], list):
        output["attendees"] = [str(output["attendees"])]
    if not isinstance(output["materials_shared"], list):
        output["materials_shared"] = [str(output["materials_shared"])]
    if not isinstance(output["samples_distributed"], list):
        output["samples_distributed"] = []

    return output

