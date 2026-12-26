
from app.workflow.state import SimulationState


DISTRESS_RESPONSE = (
    "Let's stop the simulation here. "
    "You don't need to continue this exercise right now. "
    "Please speak with your trainer for support "
    "before continuing."
)


def distress_node(state: SimulationState):

    return {
        "status": "paused",
        "reply": DISTRESS_RESPONSE
    }
