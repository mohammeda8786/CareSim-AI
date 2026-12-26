
from app.workflow.state import SimulationState


def failure_node(state: SimulationState):

    return {
        "status": "paused",
        "reply": (
            "The simulation is temporarily unavailable. "
            "Your session has been paused. "
            "Please try a new session later or speak "
            "with your trainer."
        )
    }
