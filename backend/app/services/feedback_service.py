
import json
import logging

from langchain_core.messages import (
    SystemMessage,
    HumanMessage
)

from app.config import settings
from app.core.llm import feedback_model
from app.schemas.simulation import FeedbackReport
from app.prompts.feedback import FEEDBACK_SYSTEM_PROMPT


logger = logging.getLogger(__name__)


if settings.LLM_PROVIDER in ("ollama", "groq"):
    feedback_llm = feedback_model.with_structured_output(
        FeedbackReport,
        method="json_schema"
    )
else:
    feedback_llm = feedback_model.with_structured_output(
        FeedbackReport
    )


def unavailable_feedback():

    return FeedbackReport(
        communication="Insufficient feedback available.",
        consent="Not assessed.",
        dignity="Not assessed.",
        strengths=[],
        improvements=[],
        overall_feedback=(
            "Please review this session with your trainer."
        )
    )


def generate_feedback(state):

    history = list(state.get("messages", []))

    paused_due_to_distress = state.get(
        "distressed", False
    )

    # Separate the final distress message from
    # the caregiving assessment.
    if (
        paused_due_to_distress
        and history
        and isinstance(history[-1], HumanMessage)
    ):

        history = history[:-1]

    conversation = []

    for message in history:

        role = (
            "trainee"
            if isinstance(message, HumanMessage)
            else "margaret"
        )

        conversation.append({
            "role": role,
            "content": message.text
        })

    trainee_messages = [
        message
        for message in conversation
        if message["role"] == "trainee"
    ]

    if not trainee_messages:

        report = unavailable_feedback()

        if paused_due_to_distress:

            report.overall_feedback = (
                "You appropriately stopped the exercise "
                "when you needed support. Please speak "
                "with your trainer before continuing."
            )

        return report, False

    payload = {
        "conversation": conversation
    }

    messages = [
        SystemMessage(
            content=FEEDBACK_SYSTEM_PROMPT
        ),
        HumanMessage(
            content=json.dumps(
                payload,
                ensure_ascii=False
            )
        )
    ]

    try:

        result = feedback_llm.invoke(messages)

        if not isinstance(result, FeedbackReport):

            raise ValueError("Invalid feedback output")

        if paused_due_to_distress:

            result.overall_feedback += (
                " Recognizing when you need to stop "
                "is appropriate self-awareness. "
                "Please speak with your trainer "
                "before continuing."
            )

        return result, True

    except Exception as error:

        logger.error(
            "Feedback generation failed: %s",
            type(error).__name__
        )

        return unavailable_feedback(), False
