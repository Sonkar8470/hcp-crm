from __future__ import annotations

from langchain_core.messages import SystemMessage, HumanMessage
from langchain_core.tools import tool

from .llm import get_primary_then_fallback
from .utils import coerce_json_from_text


@tool
async def suggest_followups(interaction_summary: str) -> list[str]:
    """
    Generate 3 actionable follow-up suggestions.
    """
    primary, fallback = get_primary_then_fallback()

    system = SystemMessage(
        content=(
            "You are an expert life-sciences field CRM assistant.\n"
            "Given an interaction summary, output ONLY a JSON array of exactly 3 strings.\n"
            "Each string must be specific, compliant, and actionable.\n"
            "No extra text."
        )
    )
    human = HumanMessage(content=interaction_summary.strip())

    async def _invoke(llm):
        return await llm.ainvoke([system, human])

    try:
        res = await _invoke(primary)
    except Exception:
        res = await _invoke(fallback)

    data = coerce_json_from_text(res.content)
    if not isinstance(data, list):
        return []
    out = [str(x).strip() for x in data if str(x).strip()]
    return out[:3]

