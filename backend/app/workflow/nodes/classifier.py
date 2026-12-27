import logging

from langchain_core.messages import (
    SystemMessage,
    HumanMessage
)

from app.core.llm import classifier_llm
from app.core.history import transcript
from app.schemas.classification import StudentClassification
from app.prompts.classifier import CLASSIFIER_SYSTEM_PROMPT
from app.workflow.state import SimulationState


logger = logging.getLogger(__name__)


def classifier_node(state: SimulationState):

    recent_messages = state["messages"][-7:]

    messages = [
        SystemMessage(content=CLASSIFIER_SYSTEM_PROMPT),
        HumanMessage(content=transcript(recent_messages))
    ]

    try:

        result = classifier_llm.invoke(messages)

        if not isinstance(result, StudentClassification):
            raise ValueError("Invalid classification output")

        return {
            "distressed": result.distressed,
            "distress_reason": result.distress_reason,
            "behaviour": result.behaviour,
            "behaviour_reason": result.behaviour_reason,
            "classification_failed": False
        }

    except Exception as error:

        logger.error(
            "Classification failed: %s",
            type(error).__name__
        )

        return {
            "classification_failed": True,
            "distressed": False,
            "distress_reason": "",
            "behaviour": "neutral",
            "behaviour_reason": "Classification unavailable"
        }