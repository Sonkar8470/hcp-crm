from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1)
    session_id: str
    current_form_state: dict[str, Any] = Field(default_factory=dict)


class ChatResponse(BaseModel):
    message: str
    form_updates: dict[str, Any] = Field(default_factory=dict)
    tool_called: str
    suggestions: list[str] = Field(default_factory=list)


class HCPOut(BaseModel):
    id: int
    name: str
    specialty: Optional[str] = None
    territory: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None


