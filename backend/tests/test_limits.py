import json
import unittest
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace
from unittest.mock import Mock, patch

from langchain_core.messages import AIMessage, HumanMessage

from app.core import llm
from app.core.history import resident_history
from app.core.limits import MinuteLimit, QuotaExceeded
from app.schemas.classification import StudentClassification
from app.schemas.simulation import FeedbackReport
from app.services import session_service as sessions


def failure(status, delay="0"):
    error = Exception("private content")
    error.response = SimpleNamespace(status_code=status, headers={"Retry-After": delay})
    return error


def structured(value):
    return {"raw": AIMessage(content="{}", usage_metadata={
        "input_tokens": 12, "output_tokens": 8, "total_tokens": 20
    }), "parsed": value, "parsing_error": None}


def classification(distressed=False, behaviour="patient"):
    return structured(StudentClassification(
        distressed=distressed, distress_reason="stop" if distressed else "",
        behaviour=behaviour, behaviour_reason="time"
    ))


class LimitsTest(unittest.TestCase):
    def test_atomic_admission(self):
        for rpm, tpm in [(4, 1000), (100, 40)]:
            limiter = MinuteLimit(rpm, tpm)

            def admit(_):
                try:
                    limiter.reserve(10)
                    return True
                except QuotaExceeded:
                    return False

            with ThreadPoolExecutor(max_workers=12) as pool:
                self.assertEqual(sum(pool.map(admit, range(50))), 4)

    @patch("app.core.limits.monotonic")
    def test_reconciliation_and_expiry(self, clock):
        clock.return_value = 1
        limiter = MinuteLimit(2, 100)
        entry = limiter.reserve(90)
        with self.assertRaises(QuotaExceeded):
            limiter.reserve(11)
        limiter.reconcile(entry, 10)
        limiter.reserve(90)
        clock.return_value = 61
        limiter.reserve(100)

    def test_history_keeps_early_and_recent_text(self):
        history = [cls(content=str(i)) for i, cls in enumerate([AIMessage, HumanMessage] * 20)]
        packed = resident_history(history)
        self.assertEqual(packed[-8:], history[-8:])
        pairs = json.loads(packed[0].text.split(": ", 1)[1])
        self.assertEqual([text for _, text in pairs], [m.text for m in history[:-8]])
        self.assertEqual(len(history), 40)

    @patch("app.core.llm.time.time", return_value=10)
    def test_retry_dates(self, _):
        self.assertEqual(llm.retry_after({"retry-after": "Thu, 01 Jan 1970 00:00:20 GMT"}), 10)
        self.assertEqual(llm.retry_after({"Retry-After": "bad"}), 0)


class ProviderTest(unittest.TestCase):
    def setUp(self):
        self.providers = {"groq": Mock(), "gemini": Mock()}
        self.enterContext(patch.object(llm, "client", side_effect=lambda name, *_: self.providers[name]))
        self.enterContext(patch.multiple(
            llm.settings, LLM_PROVIDER="groq", GROQ_FALLBACK_TO_GEMINI=True,
            GOOGLE_API_KEY="dummy", LLM_MAX_RETRIES=2, LLM_MAX_WAIT_SECONDS=8
        ))
        self.enterContext(patch.object(llm, "limits", {
            name: MinuteLimit(30, 20000) for name in self.providers
        }))
        self.groq = self.providers["groq"].invoke
        self.gemini = self.providers["gemini"].invoke
        self.clock = self.enterContext(patch("app.core.limits.monotonic", return_value=0))
        self.sleep = self.enterContext(patch("app.core.llm.time.sleep", side_effect=self.advance))
        self.enterContext(patch("app.core.llm.random.uniform", return_value=0.1))
        self.messages = [HumanMessage(content="private content")]

    def advance(self, seconds):
        self.clock.return_value += seconds

    def test_retry_after_backoff_and_private_usage(self):
        self.groq.side_effect = [failure(429, "2"), failure(503), classification()]
        with self.assertLogs(llm.logger, "INFO") as logs:
            llm.classifier_llm.invoke(self.messages)
        self.assertEqual([c.args[0] for c in self.sleep.call_args_list], [2.1, 1.1])
        output = " ".join(logs.output)
        for field in ["status=429", "request_count=3", "input_tokens=12", "output_tokens=8"]:
            self.assertIn(field, output)
        self.assertNotIn("private content", output)
        self.assertNotIn("dummy", output)
        self.gemini.assert_not_called()

    def test_fallback_distress_and_shared_cooldown(self):
        self.groq.side_effect = failure(429, "120")
        self.gemini.return_value = classification(True)
        for _ in range(2):
            sid = sessions.start_session()["session_id"]
            result = sessions.chat_session(sid, "I need to stop")
            self.assertTrue(result["distressed"])
            self.assertEqual(result["status"], "paused")
        self.groq.assert_called_once()
        self.assertEqual(self.gemini.call_count, 2)
        self.sleep.assert_not_called()

    def test_exhaustion_safely_pauses(self):
        self.groq.side_effect = TimeoutError
        self.gemini.side_effect = failure(503)
        sid = sessions.start_session()["session_id"]
        result = sessions.chat_session(sid, "hello")
        self.assertEqual(result["status"], "paused")
        self.assertEqual(result["turn_count"], 0)
        self.assertEqual(self.groq.call_count, 3)
        self.assertEqual(self.gemini.call_count, 3)
        self.assertFalse(sessions.end_session(sid)["feedback_available"])

    def test_local_quota_on_both_providers(self):
        for limiter in llm.limits.values():
            limiter.reserve(limiter.tpm)
        sid = sessions.start_session()["session_id"]
        self.assertEqual(sessions.chat_session(sid, "hello")["status"], "paused")
        self.groq.assert_not_called()
        self.gemini.assert_not_called()

    def test_permanent_and_invalid_outputs_do_not_retry(self):
        self.groq.side_effect = [failure(401), structured(None),
                                  {**classification(), "parsing_error": ValueError()}]
        for _ in range(3):
            sid = sessions.start_session()["session_id"]
            self.assertEqual(sessions.chat_session(sid, "hello")["status"], "paused")
        self.assertEqual(self.groq.call_count, 3)
        self.gemini.assert_not_called()

    def test_truncated_classifier_never_reaches_resident(self):
        response = classification()
        response["raw"].response_metadata["finish_reason"] = "length"
        self.groq.return_value = response
        sid = sessions.start_session()["session_id"]
        self.assertEqual(sessions.chat_session(sid, "hello")["status"], "paused")
        self.groq.assert_called_once()
        self.gemini.assert_not_called()

    def test_api_lifecycle(self):
        from tests.test_api import main

        report = FeedbackReport(communication="Clear", consent="Unknown", dignity="Unknown",
                                strengths=[], improvements=[], overall_feedback="Good")
        self.groq.side_effect = [classification(), AIMessage(content="Thanks"),
                                 classification(True), structured(report)]
        with patch("builtins.print"):
            main()
        self.assertEqual(self.groq.call_count, 4)

    def test_disabled_fallback(self):
        llm.settings.GROQ_FALLBACK_TO_GEMINI = False
        self.groq.side_effect = failure(429, "60")
        with self.assertRaises(llm.TemporaryFailure):
            llm.classifier_llm.invoke(self.messages)
        self.gemini.assert_not_called()

    def test_adaptation_and_cached_feedback_after_fallback(self):
        report = FeedbackReport(communication="Patient", consent="Unknown", dignity="Unknown",
                                strengths=["Gave time"], improvements=[], overall_feedback="Good")
        self.groq.side_effect = [classification(), failure(429, "60")]
        self.gemini.side_effect = [AIMessage(content="Thanks"), classification(True), structured(report)]
        sid = sessions.start_session()["session_id"]
        self.assertEqual(sessions.chat_session(sid, "Take your time")["reply"], "Thanks")
        self.assertEqual(sessions.sessions[sid]["trust"], 50)
        self.assertEqual(sessions.sessions[sid]["anxiety"], 20)
        sessions.chat_session(sid, "I need to stop")
        result = sessions.end_session(sid)
        self.assertTrue(result["feedback_available"])
        self.assertEqual(result["feedback"].strengths, ["Gave time"])
        self.assertEqual(sessions.end_session(sid), result)
        self.assertEqual(self.gemini.call_count, 3)
        transcript = self.gemini.call_args.args[0][-1].text
        self.assertIn("Take your time", transcript)
        self.assertNotIn("I need to stop", transcript)


class AdapterTest(unittest.TestCase):
    def setUp(self):
        import httpx
        import httpx2

        llm.client.cache_clear()
        self.addCleanup(llm.client.cache_clear)
        self.enterContext(patch.multiple(llm.settings, GROQ_API_KEY="dummy",
                                         GOOGLE_API_KEY="dummy"))
        self.messages = [HumanMessage(content="Hello")]
        self.send = Mock()
        for module in (httpx, httpx2):
            self.enterContext(patch.object(module.Client, "send", self.send))

    def test_single_sdk_attempt_and_headers(self):
        import httpx

        for provider in ("groq", "gemini"):
            with self.subTest(provider=provider):
                self.send.reset_mock()
                self.send.side_effect = lambda request, **kwargs: httpx.Response(
                    429, headers={"retry-after": "4"}, request=request,
                    json={"error": {"code": 429, "message": "busy", "status": "RESOURCE_EXHAUSTED"}}
                )
                model = llm.client(provider, 0.0, 384, StudentClassification)
                with self.assertRaises(Exception) as caught:
                    model.invoke(self.messages)
                self.assertEqual(self.send.call_count, 1)
                self.assertEqual(llm.failure_info(caught.exception), (429, 4))

    def test_groq_schema_and_usage(self):
        import httpx

        expected = classification()["parsed"]
        self.send.side_effect = lambda request, **kwargs: httpx.Response(
            200, request=request, json={
                "id": "fake", "model": "test", "created": 1, "object": "chat.completion",
                "choices": [{"index": 0, "finish_reason": "stop", "message": {
                    "role": "assistant", "content": expected.model_dump_json()
                }}],
                "usage": {"prompt_tokens": 12, "completion_tokens": 8, "total_tokens": 20}
            }
        )
        model = llm.client("groq", 0.0, 384, StudentClassification)
        result = model.invoke(self.messages)
        self.assertEqual(result["parsed"], expected)
        self.assertEqual(result["raw"].usage_metadata["total_tokens"], 20)
        payload = json.loads(self.send.call_args.args[0].content)
        self.assertEqual(payload["max_tokens"], 384)

    def test_gemini_schema_and_usage(self):
        import httpx

        expected = classification(True)["parsed"]
        self.send.side_effect = lambda request, **kwargs: httpx.Response(
            200, request=request, json={
                "candidates": [{"content": {"role": "model", "parts": [
                    {"text": expected.model_dump_json()}
                ]}, "finishReason": "STOP", "index": 0}],
                "usageMetadata": {"promptTokenCount": 12, "candidatesTokenCount": 8,
                                  "totalTokenCount": 20}
            }
        )
        result = llm.client("gemini", 0.0, 384, StudentClassification).invoke(self.messages)
        self.assertEqual(result["parsed"], expected)
        self.assertEqual(result["raw"].usage_metadata["total_tokens"], 20)
