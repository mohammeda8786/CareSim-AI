import logging

from langchain_core.messages import (
    SystemMessage,
    HumanMessage
)

from app.core.llm import feedback_llm
from app.core.history import transcript
from app.schemas.simulation import FeedbackReport
from app.prompts.feedback import FEEDBACK_SYSTEM_PROMPT


logger = logging.getLogger(__name__)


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

    # Exclude distress and unclassified turns from the assessment.
    if (
        (paused_due_to_distress or state.get("classification_failed"))
        and history
        and isinstance(history[-1], HumanMessage)
    ):

        history = history[:-1]

    if not any(isinstance(message, HumanMessage) for message in history):

        report = unavailable_feedback()

        if paused_due_to_distress:

            report.overall_feedback = (
                "You appropriately stopped the exercise "
                "when you needed support. Please speak "
                "with your trainer before continuing."
            )

        return report, False

    messages = [
        SystemMessage(content=FEEDBACK_SYSTEM_PROMPT),
        HumanMessage(content=transcript(history))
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
