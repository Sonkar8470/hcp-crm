from __future__ import annotations

from langchain_core.messages import SystemMessage, HumanMessage
from langchain_core.tools import tool

from .llm import get_primary_then_fallback


@tool
async def summarize_notes(raw_notes: str) -> str:
    """
    Summarize verbose notes into a clean 3-5 sentence summary.
    """
    primary, fallback = get_primary_then_fallback()

    system = SystemMessage(
        content=(
            "Rewrite the notes into a clean, structured 3-5 sentence summary.\n"
            "Keep medical/clinical tone, include key topics, objections, and next steps if present.\n"
            "No bullets, no headings, just concise sentences."
        )
    )
    human = HumanMessage(content=raw_notes.strip())

    async def _invoke(llm):
        return await llm.ainvoke([system, human])

    try:
        res = await _invoke(primary)
    except Exception:
        res = await _invoke(fallback)

    return (res.content or "").strip()

