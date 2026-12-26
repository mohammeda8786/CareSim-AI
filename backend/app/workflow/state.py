
from typing import TypedDict, Annotated, Literal

from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages


class SimulationState(TypedDict):

    # Session information
    session_id: str

    status: Literal[
        "active",
        "paused",
        "completed"
    ]

    # Conversation memory
    messages: Annotated[
        list[BaseMessage],
        add_messages
    ]

    # Emotional state
    trust: int
    anxiety: int

    # Behaviour classification
    behaviour: str
    behaviour_reason: str

    # Safety classification
    distressed: bool
    distress_reason: str
    classification_failed: bool

    # Response information
    reply: str
    turn_count: int
