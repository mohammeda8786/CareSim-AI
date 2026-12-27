"""One quota and retry boundary for all LangGraph and feedback calls."""
import json
import logging
import math
import random
import time
from email.utils import parsedate_to_datetime
from functools import lru_cache

import httpx
import httpx2
from groq import APIConnectionError
from langchain_core.messages import AIMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_groq import ChatGroq
from langchain_ollama import ChatOllama

from app.config import settings
from app.core.limits import MinuteLimit, QuotaExceeded
from app.schemas.classification import StudentClassification
from app.schemas.simulation import FeedbackReport

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)
if not logger.hasHandlers():
    logger.addHandler(logging.StreamHandler())

limits = {
    "groq": MinuteLimit(settings.GROQ_RPM, settings.GROQ_TPM),
    "gemini": MinuteLimit(settings.GEMINI_RPM, settings.GEMINI_TPM),
}


@lru_cache(maxsize=9)
def client(provider, temperature, budget, schema):
    if provider == "groq":
        if not settings.GROQ_API_KEY:
            raise ValueError("Groq API key is missing")
        model = ChatGroq(
            model=settings.GROQ_MODEL, api_key=settings.GROQ_API_KEY,
            temperature=temperature, max_tokens=budget, reasoning_effort="low",
            timeout=20, max_retries=0
        )
    elif provider == "gemini":
        if not settings.GOOGLE_API_KEY:
            raise ValueError("Google API key is missing")
        # This adapter maps max_retries to total HttpRetryOptions attempts.
        model = ChatGoogleGenerativeAI(
            model=settings.GEMINI_MODEL, google_api_key=settings.GOOGLE_API_KEY,
            max_output_tokens=budget,
            max_retries=1, timeout=20
        )
    else:
        model = ChatOllama(
            model=settings.OLLAMA_MODEL, base_url=settings.OLLAMA_BASE_URL,
            temperature=temperature, num_ctx=settings.OLLAMA_NUM_CTX,
            num_predict=budget, client_kwargs={"timeout": settings.OLLAMA_TIMEOUT},
            keep_alive="10m"
        )
    if schema:
        return model.with_structured_output(schema, method="json_schema", include_raw=True)
    return model


def retry_after(headers):
    value = headers.get("retry-after") or headers.get("Retry-After")
    if value is None:
        return 0
    try:
        seconds = float(value)
        return seconds if math.isfinite(seconds) and seconds > 0 else 0
    except (TypeError, ValueError):
        try:
            return max(0, parsedate_to_datetime(value).timestamp() - time.time())
        except (TypeError, ValueError, OverflowError, OSError):
            return 0


def failure_info(error):
    # LangChain can wrap the original provider HTTP error.
    seen = set()
    network = False
    while error is not None and id(error) not in seen:
        seen.add(id(error))
        response = getattr(error, "response", None)
        status = (getattr(response, "status_code", None)
                  or getattr(error, "status_code", None) or getattr(error, "code", None))
        if isinstance(status, int):
            return status, retry_after(getattr(response, "headers", {}) or {})
        network |= isinstance(error, (TimeoutError, ConnectionError,
                                      httpx.TransportError, httpx2.TransportError,
                                      APIConnectionError))
        error = error.__cause__
    return (408 if network else None), 0


class TemporaryFailure(Exception):
    """Retryable upstream failure exhausted the retry or wait budget."""


class NodeModel:
    def __init__(self, name, temperature, budget, schema=None):
        self.name = name
        self.temperature = temperature
        self.budget = budget
        self.schema = schema
        self.schema_bytes = len(json.dumps(schema.model_json_schema())) if schema else 0

    def invoke(self, messages):
        provider = settings.LLM_PROVIDER
        try:
            return self._invoke(provider, messages)
        except (QuotaExceeded, TemporaryFailure):
            if (provider != "groq" or not settings.GROQ_FALLBACK_TO_GEMINI
                    or not settings.GOOGLE_API_KEY):
                raise
            logger.info("node=%s fallback=gemini", self.name)
            return self._invoke("gemini", messages)

    def _invoke(self, provider, messages):
        model = client(provider, self.temperature, self.budget, self.schema)
        limiter = limits.get(provider)
        # Approximate framing and UTF-8 payload including structured schema.
        size = self.schema_bytes + sum(len(m.text.encode()) for m in messages)
        estimate = 16 + 6 * len(messages) + math.ceil(size / 3)
        waited = 0
        for attempt in range(settings.LLM_MAX_RETRIES + 1):
            try:
                entry = limiter.reserve(estimate + self.budget) if limiter else None
            except QuotaExceeded:
                logger.warning("provider=%s node=%s local_rate_limit", provider, self.name)
                raise
            count = entry.count if entry else attempt + 1
            try:
                result = model.invoke(messages)
            except Exception as error:
                status, hint = failure_info(error)
                logger.warning(
                    "provider=%s node=%s request_count=%d status=%s input_tokens_est=%d output_tokens=unknown",
                    provider, self.name, count, status, estimate
                )
                if not limiter or status not in (408, 429, 500, 502, 503, 504):
                    raise
                delay = max(hint, 0.5 * 2**attempt) + random.uniform(0, 0.25)
                if status == 429 or hint:
                    limiter.cooldown(delay)
                if attempt == settings.LLM_MAX_RETRIES or waited + delay > settings.LLM_MAX_WAIT_SECONDS:
                    raise TemporaryFailure() from None
                waited += delay
                time.sleep(delay)
                continue

            raw = result["raw"] if self.schema else result
            usage = raw.usage_metadata
            if usage and limiter:
                limiter.reconcile(entry, usage["total_tokens"])
            logger.info(
                "provider=%s node=%s request_count=%d input_tokens=%s output_tokens=%s input_tokens_est=%d",
                provider, self.name, count, usage["input_tokens"] if usage else "unknown",
                usage["output_tokens"] if usage else "unknown", estimate
            )
            if str(raw.response_metadata.get("finish_reason", "")).lower() in ("length", "max_tokens"):
                raise ValueError("Incomplete model response")
            if self.schema:
                if result.get("parsing_error") or not isinstance(result["parsed"], self.schema):
                    raise ValueError("Invalid structured response")
                return result["parsed"]
            if not isinstance(raw, AIMessage) or not raw.text.strip():
                raise ValueError("Empty model response")
            return raw


classifier_llm = NodeModel("classifier", 0.0, settings.CLASSIFIER_MAX_TOKENS, StudentClassification)
margaret_model = NodeModel(
    "margaret", settings.OLLAMA_TEMPERATURE if settings.LLM_PROVIDER == "ollama" else 0.3,
    settings.MARGARET_MAX_TOKENS
)
feedback_llm = NodeModel("feedback", 0.2, settings.FEEDBACK_MAX_TOKENS, FeedbackReport)
