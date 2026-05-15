from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class HCPRead(BaseModel):
    id: int
    name: str
    specialty: str
    institution: str
    tier: str
    territory: str
    preference: str

    model_config = {"from_attributes": True}


class InteractionCreate(BaseModel):
    hcp_id: int
    channel: str
    objective: str
    products_discussed: str = ""
    notes: str
    sentiment: str = "neutral"
    summary: str = ""
    next_action: str = ""
    follow_up_date: str = ""


class InteractionUpdate(BaseModel):
    channel: str | None = None
    objective: str | None = None
    products_discussed: str | None = None
    notes: str | None = None
    sentiment: str | None = None
    summary: str | None = None
    next_action: str | None = None
    follow_up_date: str | None = None


class InteractionRead(InteractionCreate):
    id: int
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ChatRequest(BaseModel):
    hcp_id: int
    message: str = Field(min_length=2)
    history: list[dict[str, str]] = []
    current_form: dict[str, Any] = {}


class AgentResponse(BaseModel):
    reply: str
    tool_results: list[dict[str, Any]]
    form_update: dict[str, Any] = {}
    interaction: InteractionRead | None = None


class ToolDemoResponse(BaseModel):
    results: list[dict[str, Any]]
