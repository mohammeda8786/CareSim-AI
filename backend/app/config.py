from pathlib import Path
from typing import Literal

from pydantic import Field, PositiveInt
from pydantic_settings import (
    BaseSettings,
    SettingsConfigDict
)

BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):

    APP_NAME: str = "CareSim AI"
    APP_VERSION: str = "1.0.0"
    APP_ENV: str = "development"

    HOST: str = "127.0.0.1"
    PORT: int = 8000
    CORS_ORIGINS: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]

    LLM_PROVIDER: Literal[
        "ollama",
        "gemini",
        "groq"
    ] = "groq"

    # Groq
    GROQ_API_KEY: str = ""
    GROQ_MODEL: str = "openai/gpt-oss-20b"

    GROQ_RPM: PositiveInt = 30
    GROQ_TPM: PositiveInt = 8000
    GROQ_FALLBACK_TO_GEMINI: bool = False

    CLASSIFIER_MAX_TOKENS: PositiveInt = 384
    MARGARET_MAX_TOKENS: PositiveInt = 256
    FEEDBACK_MAX_TOKENS: PositiveInt = 768
    LLM_MAX_RETRIES: int = Field(default=2, ge=0, le=3)
    LLM_MAX_WAIT_SECONDS: float = Field(default=8, gt=0, le=30)

    # Ollama
    OLLAMA_MODEL: str = "qwen2.5:7b-instruct-q4_K_M"
    OLLAMA_BASE_URL: str = "http://127.0.0.1:11434"
    OLLAMA_NUM_CTX: int = 4096
    OLLAMA_TEMPERATURE: float = 0.3
    OLLAMA_TIMEOUT: int = 120

    # Gemini
    GEMINI_RPM: PositiveInt = 5
    GEMINI_TPM: PositiveInt = 8000
    GOOGLE_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-3.8-flash"

    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        extra="ignore"
    )


settings = Settings()
