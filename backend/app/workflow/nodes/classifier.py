import json
import logging

from langchain_core.messages import (
    SystemMessage,
    HumanMessage
)

from app.core.llm import classifier_model
from app.config import settings
from app.schemas.classification import StudentClassification
from app.prompts.classifier import CLASSIFIER_SYSTEM_PROMPT
from app.workflow.state import SimulationState


logger = logging.getLogger(__name__)


# Structured output configuration
if settings.LLM_PROVIDER in ("ollama", "groq"):
    classifier_llm = classifier_model.with_structured_output(
        StudentClassification,
        method="json_schema"
    )
else:
    classifier_llm = classifier_model.with_structured_output(
        StudentClassification
    )


def classifier_node(state: SimulationState):

    recent_messages = state["messages"][-7:]

    conversation = []

    for message in recent_messages:

        conversation.append({
            "role": (
                "student"
                if isinstance(message, HumanMessage)
                else "margaret"
            ),
            "content": message.text
        })

    messages = [
        SystemMessage(
            content=CLASSIFIER_SYSTEM_PROMPT
        ),
        HumanMessage(
            content=json.dumps({
                "conversation": conversation,
                "task": "Classify the latest student message"
            }, ensure_ascii=False)
        )
    ]

    # Exception handling starts here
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