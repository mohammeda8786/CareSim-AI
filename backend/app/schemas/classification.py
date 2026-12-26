from typing import Literal
from pydantic import BaseModel, Field


class StudentClassification(BaseModel):

    distressed: bool = Field(
        description="Whether the student appears genuinely distressed"
    )

    distress_reason: str = Field(
        description="Reason for distress detection, empty if not distressed"
    )

    behaviour: Literal[
        "respectful",
        "patient",
        "rushed",
        "forceful",
        "apologetic",
        "neutral"
    ] = Field(
        description="Student's dominant communication behaviour"
    )

    behaviour_reason: str = Field(
        description="Brief explanation of the behaviour classification"
    )