import unittest
from unittest.mock import patch

from fastapi import HTTPException

from app.schemas.classification import StudentClassification
from app.services import session_service as service, feedback_service
from app.workflow.nodes import classifier, margaret


class RoutingTest(unittest.TestCase):
    @patch.object(feedback_service, "feedback_llm")
    @patch.object(margaret, "margaret_model")
    @patch.object(classifier, "classifier_llm")
    def test_distress_and_classifier_failure(self, model, resident, feedback):
        for failure in (False, True):
            with self.subTest(failure=failure):
                session = service.start_session()["session_id"]
                model.invoke.side_effect = TimeoutError if failure else None
                model.invoke.return_value = StudentClassification(
                    distressed=True, distress_reason="Cannot continue",
                    behaviour="neutral", behaviour_reason=""
                )
                result = service.chat_session(session, "I'm overwhelmed and need to stop.")
                self.assertEqual(result["status"], "paused")
                self.assertEqual(result["speaker"], "system")
                self.assertEqual(result["distressed"], not failure)
                self.assertIn("trainer", result["reply"])
                resident.invoke.assert_not_called()
                with self.assertRaises(HTTPException) as error:
                    service.chat_session(session, "Hello")
                self.assertEqual(error.exception.status_code, 409)
                if not failure:
                    self.assertFalse(service.end_session(session)["feedback_available"])
                    feedback.invoke.assert_not_called()

    def test_pause_and_end(self):
        session = service.start_session()["session_id"]
        self.assertEqual(service.pause_session(session)["status"], "paused")
        result = service.end_session(session)
        self.assertFalse(result["feedback_available"])
        self.assertEqual(service.end_session(session), result)
        with self.assertRaises(HTTPException) as error:
            service.pause_session(session)
        self.assertEqual(error.exception.status_code, 409)
