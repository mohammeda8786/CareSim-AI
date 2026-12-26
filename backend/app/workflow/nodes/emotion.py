
from app.workflow.state import SimulationState


EMOTIONAL_RULES = {
    "respectful": (10, -5),
    "patient": (10, -10),
    "rushed": (-10, 15),
    "forceful": (-20, 25),
    "apologetic": (5, -5),
    "neutral": (0, 0)
}


def clamp(value: int) -> int:

    return max(0, min(100, value))


def emotion_node(state: SimulationState):

    behaviour = state["behaviour"]

    trust_change, anxiety_change = EMOTIONAL_RULES[behaviour]

    updated_trust = clamp(
        state["trust"] + trust_change
    )

    updated_anxiety = clamp(
        state["anxiety"] + anxiety_change
    )

    return {
        "trust": updated_trust,
        "anxiety": updated_anxiety
    }
