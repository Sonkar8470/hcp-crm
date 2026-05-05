from __future__ import annotations

import json
import re
from typing import Any


def coerce_json_from_text(text: str) -> Any:
    """
    Best-effort JSON extraction for LLM outputs that may include extra text.
    """
    text = text.strip()
    try:
        return json.loads(text)
    except Exception:
        pass

    # Try to extract the first JSON object or array
    match = re.search(r"(\{[\s\S]*\}|\[[\s\S]*\])", text)
    if not match:
        raise ValueError("No JSON found in text")
    return json.loads(match.group(1))


def normalize_sentiment(value: str | None) -> str:
    if not value:
        return "Neutral"
    v = value.strip().lower()
    if v.startswith("pos"):
        return "Positive"
    if v.startswith("neg"):
        return "Negative"
    return "Neutral"


def normalize_interaction_type(value: str | None) -> str:
    allowed = {"meeting": "Meeting", "call": "Call", "email": "Email", "conference": "Conference"}
    if not value:
        return "Meeting"
    v = value.strip().lower()
    return allowed.get(v, value.strip().title())

