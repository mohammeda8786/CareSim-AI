
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field


SessionStatus = Literal[
    "active",
    "paused",
    "completed"
]


class SessionRequest(BaseModel):

    session_id: UUID


class ChatRequest(SessionRequest):

    message: str = Field(
        min_length=1,
        max_length=1500
    )


class SessionResponse(BaseModel):

    session_id: str
    status: SessionStatus
    reply: str
    speaker: Literal["margaret", "system"]


class ChatResponse(SessionResponse):

    turn_count: int
    distressed: bool


class FeedbackReport(BaseModel):

    communication: str
    consent: str
    dignity: str

    strengths: list[str]
    improvements: list[str]

    overall_feedback: str


class EndSessionResponse(BaseModel):

    session_id: str
    status: SessionStatus
    feedback: FeedbackReport
    feedback_available: bool
