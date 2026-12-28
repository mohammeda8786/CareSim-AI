import unittest
from unittest.mock import patch

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

from app.prompts.margaret import MARGARET_SYSTEM_PROMPT
from app.services import session_service as service
from app.workflow.nodes import classifier, margaret
from app.schemas.classification import StudentClassification


class MemoryTest(unittest.TestCase):
    def test_greeting_leaves_shower_to_carer(self):
        self.assertEqual(service.start_session()["reply"], "Hello.")

    @patch.object(classifier, "classifier_llm")
    @patch.object(margaret, "margaret_model")
    def test_history_is_scoped_to_session(self, model, classifier_model):
        classifier_model.invoke.return_value = StudentClassification(
            distressed=False, distress_reason="", behaviour="patient", behaviour_reason="Waits"
        )
        model.invoke.return_value = AIMessage(content="Thank you.")
        first = service.start_session()["session_id"]
        second = service.start_session()["session_id"]
        statement = "I'm Sam. Take your time."
        service.chat_session(first, statement)
        result = service.chat_session(first, "Do you remember my name?")
        self.assertEqual(result["turn_count"], 2)
        prompt, *history = model.invoke.call_args.args[0]
        self.assertIsInstance(prompt, SystemMessage)
        self.assertTrue(prompt.text.startswith(MARGARET_SYSTEM_PROMPT))
        self.assertIn("Trust: 60/100", prompt.text)
        self.assertIn("Anxiety: 10/100", prompt.text)
        self.assertIn("patient", prompt.text[len(MARGARET_SYSTEM_PROMPT):])
        self.assertEqual(
            [(type(message), message.text) for message in history],
            [
                (AIMessage, service.INITIAL_GREETING),
                (HumanMessage, statement),
                (AIMessage, "Thank you."),
                (HumanMessage, "Do you remember my name?"),
            ],
        )
        self.assertEqual(service.sessions[first]["trust"], 60)
        service.chat_session(second, "Hello.")
        self.assertNotIn(statement, [m.text for m in model.invoke.call_args.args[0]])
        self.assertEqual(service.sessions[second]["trust"], 50)
