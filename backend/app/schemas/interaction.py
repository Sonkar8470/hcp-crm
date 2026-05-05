from __future__ import annotations

from datetime import date, time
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


class InteractionCreateRequest(BaseModel):
    hcp_name: str = Field(..., min_length=1)
    interaction_type: str = "Meeting"
    date: date
    time: time
    attendees: list[str] = Field(default_factory=list)
    topics_discussed: str = ""
    materials_shared: list[str] = Field(default_factory=list)
    samples_distributed: list[dict[str, Any]] = Field(default_factory=list)
    sentiment: str = "Neutral"
    outcomes: str = ""
    followup_actions: str = ""
    ai_suggestions: list[str] = Field(default_factory=list)
    raw_chat_log: list[dict[str, Any]] = Field(default_factory=list)
    created_by: Optional[str] = None


class InteractionCreateResponse(BaseModel):
    id: int
    message: str = "Interaction saved"


