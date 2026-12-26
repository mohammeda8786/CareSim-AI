
from fastapi import APIRouter

from app.schemas.simulation import (
    SessionRequest,
    ChatRequest,
    SessionResponse,
    ChatResponse,
    EndSessionResponse
)

from app.services.session_service import (
    start_session,
    chat_session,
    pause_session,
    end_session
)


router = APIRouter(
    prefix="/api/v1/session",
    tags=["Simulation"]
)


@router.post(
    "/start",
    response_model=SessionResponse,
    status_code=201
)
def start():

    return start_session()


@router.post(
    "/chat",
    response_model=ChatResponse
)
def chat(request: ChatRequest):

    return chat_session(
        str(request.session_id),
        request.message
    )


@router.post(
    "/pause",
    response_model=SessionResponse
)
def pause(request: SessionRequest):

    return pause_session(
        str(request.session_id)
    )


@router.post(
    "/end",
    response_model=EndSessionResponse
)
def end(request: SessionRequest):

    return end_session(
        str(request.session_id)
    )
