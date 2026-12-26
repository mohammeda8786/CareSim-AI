
from uuid import uuid4
from threading import RLock

from fastapi import HTTPException
from langchain_core.messages import (
    HumanMessage,
    AIMessage
)

from app.workflow.graph import graph
from app.workflow.nodes.failure import failure_node
from app.services.feedback_service import generate_feedback


sessions = {}
session_locks = {}
feedback_cache = {}

registry_lock = RLock()


INITIAL_GREETING = (
    "Oh, hello dear. How are you today?"
)



def get_config(session_id):

    return {
        "configurable": {
            "thread_id": session_id
        }
    }


def get_session_lock(session_id):

    with registry_lock:

        if session_id not in sessions:

            raise HTTPException(
                status_code=404,
                detail="Session not found"
            )

        return session_locks[session_id]


def start_session():

    session_id = str(uuid4())

    initial_state = {
        "session_id": session_id,
        "status": "active",

        "messages": [
            AIMessage(content=INITIAL_GREETING)
        ],

        "trust": 40,
        "anxiety": 30,

        "behaviour": "neutral",
        "behaviour_reason": "",

        "distressed": False,
        "distress_reason": "",
        "classification_failed": False,

        "reply": INITIAL_GREETING,
        "turn_count": 0
    }

    graph.update_state(
        get_config(session_id),
        initial_state,
        as_node="margaret"
    )

    with registry_lock:

        sessions[session_id] = initial_state
        session_locks[session_id] = RLock()

    return {
        "session_id": session_id,
        "status": "active",
        "reply": INITIAL_GREETING,
        "speaker": "margaret"
    }


def chat_session(session_id, message):

    lock = get_session_lock(session_id)

    with lock:

        current_state = sessions[session_id]

        if current_state["status"] != "active":

            raise HTTPException(
                status_code=409,
                detail="Session is no longer active"
            )

        message = message.strip()

        if not message:

            raise HTTPException(
                status_code=422,
                detail="Message cannot be empty"
            )

        try:

            updated_state = graph.invoke(
                {
                    "messages": [
                        HumanMessage(content=message)
                    ]
                },
                config=get_config(session_id)
            )

        except Exception:

            updated_state = {
                **current_state,
                **failure_node(current_state)
            }

        sessions[session_id] = updated_state

        return {
            "session_id": session_id,
            "status": updated_state["status"],
            "reply": updated_state["reply"],

            "speaker": (
                "system"
                if updated_state["status"] == "paused"
                else "margaret"
            ),

            "turn_count": updated_state["turn_count"],
            "distressed": updated_state["distressed"]
        }


def pause_session(session_id):

    lock = get_session_lock(session_id)

    with lock:

        state = sessions[session_id]

        if state["status"] == "completed":

            raise HTTPException(
                status_code=409,
                detail="Session is already completed"
            )

        if state["status"] == "active":

            updates = {
                "status": "paused",
                "reply": (
                    "The simulation has been paused. "
                    "You can end this session when ready. "
                    "Please speak with your trainer "
                    "if you need support."
                )
            }

            sessions[session_id] = {
                **state,
                **updates
            }

        state = sessions[session_id]

        return {
            "session_id": session_id,
            "status": state["status"],
            "reply": state["reply"],
            "speaker": "system"
        }


def end_session(session_id):

    lock = get_session_lock(session_id)

    with lock:

        if session_id in feedback_cache:

            return feedback_cache[session_id]

        state = sessions[session_id]

        completed_state = {
            **state,
            "status": "completed"
        }

        sessions[session_id] = completed_state

        feedback, available = generate_feedback(
            completed_state
        )

        result = {
            "session_id": session_id,
            "status": "completed",
            "feedback": feedback,
            "feedback_available": available
        }

        feedback_cache[session_id] = result

        return result
