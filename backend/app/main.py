from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.api.session import router as session_router


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "AI-powered voice-based caregiver "
        "training simulation"
    )
)


app.add_middleware(
    CORSMiddleware,

    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["*"]
)


app.include_router(session_router)


@app.get("/")
def root():

    return {
        "message": "Welcome to CareSim AI",
        "documentation": "/docs"
    }


@app.get("/api/v1/health")
def health():

    model = {
        "ollama": settings.OLLAMA_MODEL,
        "gemini": settings.GEMINI_MODEL,
        "groq": settings.GROQ_MODEL
    }

    return {
        "status": "healthy",
        "application": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "llm_provider": settings.LLM_PROVIDER,
        "model": model[settings.LLM_PROVIDER]
    }
