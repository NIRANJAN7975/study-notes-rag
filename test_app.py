import unittest
from unittest.mock import patch
from streamlit.testing.v1 import AppTest
from rag import answer

class WebTests(unittest.TestCase):
    def test_sample_question_and_sources(self):
        def stub(question, evidence):
            return answer(question, evidence, generate=lambda *_: {
                "answer": "Spaced repetition spreads reviews over time.",
                "citations": [1],
            })
        with patch("rag.answer", side_effect=stub):
            ui = AppTest.from_file("app.py").run()
            self.assertFalse(ui.exception)
            ui.text_input[0].set_value("What is spaced repetition?")
            ui.button[0].click().run()
            self.assertFalse(ui.exception)
            self.assertIn("Spaced repetition spreads reviews over time.", [item.value for item in ui.text])
            self.assertIn("Sources", [item.value for item in ui.subheader])

    def test_unknown_and_no_upload(self):
        ui = AppTest.from_file("app.py").run()
        ui.text_input[0].set_value("Quasars?")
        ui.button[0].click().run()
        self.assertFalse(ui.exception)
        self.assertTrue(any("enough evidence" in item.value for item in ui.text))
        ui.checkbox[0].uncheck().run()
        self.assertIn("Upload readable notes or turn on the sample notes.", [item.value for item in ui.info])
