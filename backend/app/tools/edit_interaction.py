from __future__ import annotations

from typing import Any

from langchain_core.messages import SystemMessage, HumanMessage
from langchain_core.tools import tool

from .llm import get_primary_then_fallback
from .utils import coerce_json_from_text, normalize_interaction_type, normalize_sentiment


@tool
async def edit_interaction(correction_message: str, current_form_data: dict) -> dict:
    """
    Apply a correction WITHOUT overwriting fields not mentioned.
    Returns only the changed fields.
    """
    primary, fallback = get_primary_then_fallback()

    system = SystemMessage(
        content=(
            "You update ONLY fields explicitly mentioned in the correction.\n"
            "Return ONLY valid JSON with a SUBSET of keys to change.\n"
            "Allowed keys:\n"
            "hcp_name, interaction_type, date, time, attendees, topics_discussed,\n"
            "materials_shared, samples_distributed, sentiment, outcomes, followup_actions.\n"
            "Rules:\n"
            "- Do NOT include keys that are not being changed.\n"
            "- Keep list types as arrays.\n"
            "- interaction_type must be one of Meeting|Call|Email|Conference.\n"
            "- sentiment must be Positive|Neutral|Negative.\n"
        )
    )

    human = HumanMessage(
        content=(
            "Current form data (for context only; do not repeat unchanged fields):\n"
            f"{current_form_data}\n\n"
            "Correction message:\n"
            f"{correction_message}"
        )
    )

    async def _invoke(llm):
        return await llm.ainvoke([system, human])

    try:
        res = await _invoke(primary)
    except Exception:
        res = await _invoke(fallback)

    data: dict[str, Any] = coerce_json_from_text(res.content)

    # Normalize only if present
    if "sentiment" in data:
        data["sentiment"] = normalize_sentiment(data.get("sentiment"))
    if "interaction_type" in data:
        data["interaction_type"] = normalize_interaction_type(data.get("interaction_type"))

    # Ensure list types
    for k in ["attendees", "materials_shared", "samples_distributed"]:
        if k in data and not isinstance(data[k], list):
            data[k] = [data[k]]

    # Strip strings
    for k, v in list(data.items()):
        if isinstance(v, str):
            data[k] = v.strip()

    return data

