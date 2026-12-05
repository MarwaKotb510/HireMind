"""Request / response models for the RAG /chat endpoint (the JSON contract with the frontend)."""
from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field, field_validator

Lang = Literal["ar", "en", "mixed"]


class Profile(BaseModel):
    field: str = Field("", max_length=300)          # current field / job
    skills: str = Field("", max_length=600)
    interests: str = Field("", max_length=400)
    weekly_hours: Optional[float] = Field(None, ge=0, le=100)
    budget_egp: Optional[float] = Field(None, ge=0)
    track: Optional[str] = Field(None, max_length=60)   # code (DA) or name; None = undecided


class HistoryTurn(BaseModel):
    role: Literal["user", "bot"]
    text: str = Field(..., max_length=2000)


class StepIn(BaseModel):
    id: str
    title: str = ""
    next_action: str = ""
    status: Literal["suggested", "accepted", "rejected", "edited"] = "suggested"


class Action(BaseModel):
    type: Literal["accept", "edit", "reject"]
    step_id: str
    note: str = Field("", max_length=500)           # edit instruction or rejection reason


class ChatRequest(BaseModel):
    message: str = Field(..., max_length=2000)
    language: Lang = "en"
    profile: Profile = Profile()
    history: list[HistoryTurn] = Field(default_factory=list, max_length=12)
    steps: list[StepIn] = Field(default_factory=list, max_length=8)
    action: Optional[Action] = None

    @field_validator("message")
    @classmethod
    def not_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("message must not be blank")
        return v


# ---- what the model must return (also used as Gemini response_schema) ----
class ModelStep(BaseModel):
    id: str
    title: str
    next_action: str
    user_words: str          # exact quote copied from the user's own text
    requirement: str         # the track requirement it relies on (plain words)
    reasoning: str
    chunk_ids: list[str]


class ModelOutput(BaseModel):
    reply: str
    quick_replies: list[str] = Field(default_factory=list)
    steps: list[ModelStep] = Field(default_factory=list)


# ---- what the frontend receives ----
class WhyItem(BaseModel):
    user_words: str
    track_requirement: str
    reasoning: str
    chunk_ids: list[str]
    source_ids: list[str]
    sources: list[dict]
    label: Literal["verified", "unverified"]


class StepOut(BaseModel):
    id: str
    title: str
    next_action: str
    status: str = "suggested"


class ChatResponse(BaseModel):
    reply: str
    mode: Literal["recommendation", "clarifying", "fallback", "safety", "action_ack", "scope", "info"]
    quick_replies: list[str]
    steps: list[StepOut] = []
    why: dict[str, WhyItem] = {}
    grounded_in_knowledge_base: bool
    retrieved_chunk_ids: list[str] = []
    model: Optional[str] = None
    reset_session: bool = False                     # page must clear its conversation (delete-my-data request)
    switch_language: Optional[Literal["ar", "en"]] = None   # page should switch its language box
