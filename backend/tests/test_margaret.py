import unittest
from unittest.mock import patch

from langchain_core.messages import AIMessage, HumanMessage

from app.workflow.nodes import margaret


class MargaretTest(unittest.TestCase):
    @patch.object(margaret, "margaret_model")
    def test_emotional_context_and_response(self, model):
        for trust, anxiety in [(80, 15), (20, 85)]:
            with self.subTest(trust=trust):
                question = HumanMessage(content="Would you like to shower now?")
                model.invoke.return_value = AIMessage(content="I'd like to wait.")
                result = margaret.margaret_node({
                    "messages": [question], "trust": trust, "anxiety": anxiety
                })
                prompt, latest = model.invoke.call_args.args[0]
                self.assertIn(f"Trust: {trust}/100", prompt.text)
                self.assertIn(f"Anxiety: {anxiety}/100", prompt.text)
                self.assertEqual(latest, question)
                self.assertEqual(result["reply"], "I'd like to wait.")
                self.assertEqual(result["turn_count"], 1)

    @patch.object(margaret, "margaret_model")
    def test_blank_reply_pauses(self, model):
        model.invoke.return_value = AIMessage(content="")
        result = margaret.margaret_node({"messages": [], "trust": 40, "anxiety": 30})
        self.assertEqual(result["status"], "paused")
