import logging
import re

from langchain_core.messages import AIMessage, SystemMessage

from app.core.history import resident_history
from app.core.llm import margaret_model
from app.prompts.margaret import MARGARET_SYSTEM_PROMPT
from app.workflow.state import SimulationState
from app.workflow.nodes.failure import failure_node


logger = logging.getLogger(__name__)


def margaret_node(state: SimulationState):

    trust = state["trust"]
    anxiety = state["anxiety"]

    emotional_context = (
        f"Trust: {trust}/100\nAnxiety: {anxiety}/100\n"
        f"Carer's tone (use only if it fits their words): {state.get('behaviour', 'neutral')}"
    )

    messages = [
        SystemMessage(content=MARGARET_SYSTEM_PROMPT + emotional_context),
        *resident_history(state["messages"])
    ]

    try:

        response = margaret_model.invoke(messages)

        reply = response.text.strip()

        if not reply:
            raise ValueError("Empty Margaret response")

        # Keep the resident's statements even if the model adds a question.
        if "?" in reply:
            sentences = re.split(r"(?<=[.!?])\s+", reply)
            reply = " ".join(s for s in sentences if "?" not in s)
            if not reply:
                reply = "Give me a moment, dear."

        return {
            "messages": [AIMessage(content=reply)],
            "reply": reply,
            "turn_count": state.get("turn_count", 0) + 1
        }

    except Exception as error:

        logger.error(
            "Margaret generation failed: %s",
            type(error).__name__
        )

        return failure_node(state)
