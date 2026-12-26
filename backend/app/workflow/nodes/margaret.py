
import logging

from langchain_core.messages import SystemMessage

from app.core.llm import margaret_model
from app.prompts.margaret import MARGARET_SYSTEM_PROMPT
from app.workflow.state import SimulationState
from app.workflow.nodes.failure import failure_node


logger = logging.getLogger(__name__)


def margaret_node(state: SimulationState):

    trust = state["trust"]
    anxiety = state["anxiety"]

    emotional_context = f"""

CURRENT EMOTIONAL STATE:

Trust: {trust}/100
Anxiety: {anxiety}/100

Use these values to subtly influence your
tone, comfort and willingness to communicate.

Higher trust may make you more comfortable.

Higher anxiety may make you more cautious
or hesitant.

Emotional state influences HOW you respond,
not necessarily WHAT topic you discuss.

Respond directly to the latest trainee message.

Do not introduce unrelated concerns.

Do not repeatedly mention showering or feeling
cold unless relevant to the conversation.

Remember relevant previous interactions.

Never reveal internal emotional scores.

Respond naturally in one to three short sentences.
"""

    messages = [
        SystemMessage(
            content=(
                MARGARET_SYSTEM_PROMPT
                + emotional_context
            )
        ),
        *state["messages"]
    ]

    try:

        response = margaret_model.invoke(messages)

        reply = response.text.strip()

        if not reply:
            raise ValueError("Empty Margaret response")

        return {
            "messages": [response],
            "reply": reply,
            "turn_count": state.get("turn_count", 0) + 1
        }

    except Exception as error:

        logger.error(
            "Margaret generation failed: %s",
            type(error).__name__
        )

        return failure_node(state)
