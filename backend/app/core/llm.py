from langchain_ollama import ChatOllama
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_groq import ChatGroq

from app.config import settings


def get_llm(
    temperature: float = 0.3,
    max_tokens: int = 256
):

    # Groq provider
    if settings.LLM_PROVIDER == "groq":

        if not settings.GROQ_API_KEY:
            raise ValueError("Groq API key is missing")

        return ChatGroq(
            model=settings.GROQ_MODEL,
            api_key=settings.GROQ_API_KEY,
            temperature=temperature,
            max_tokens=max(1024, max_tokens),
            reasoning_effort="low",
            timeout=30,
            max_retries=2
        )

    # Ollama provider
    elif settings.LLM_PROVIDER == "ollama":

        return ChatOllama(
            model=settings.OLLAMA_MODEL,
            base_url=settings.OLLAMA_BASE_URL,
            temperature=temperature,
            num_ctx=settings.OLLAMA_NUM_CTX,
            num_predict=max_tokens,
            client_kwargs={
                "timeout": settings.OLLAMA_TIMEOUT
            },
            keep_alive="10m"
        )

    # Gemini provider
    elif settings.LLM_PROVIDER == "gemini":

        if not settings.GOOGLE_API_KEY:
            raise ValueError("Google API key is missing")

        return ChatGoogleGenerativeAI(
            model=settings.GEMINI_MODEL,
            google_api_key=settings.GOOGLE_API_KEY,
            max_output_tokens=max_tokens,
            max_retries=2,
            timeout=30
        )

    raise ValueError("Unsupported LLM provider")


classifier_model = get_llm(
    temperature=0.0,
    max_tokens=256
)

margaret_model = get_llm(
    temperature=settings.OLLAMA_TEMPERATURE if settings.LLM_PROVIDER == "ollama" else 0.3,
    max_tokens=128
)

feedback_model = get_llm(
    temperature=0.2,
    max_tokens=768
)
