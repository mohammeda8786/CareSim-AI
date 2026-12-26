
from app.workflow.state import SimulationState


def route_after_classification(
    state: SimulationState
):

    # Priority 1: Technical failure
    if state.get("classification_failed", True):
        return "failure"

    # Priority 2: Trainee distress
    if state.get("distressed", False):
        return "distress"

    # Priority 3: Normal interaction
    return "emotion"
