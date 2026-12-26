import copy
from contextlib import ExitStack
from pathlib import Path
import unittest
from unittest.mock import patch

from streamlit.testing.v1 import AppTest
import gemini_client as gc
from tests.test_gemini_client import NOTES

ROOT = Path(__file__).resolve().parents[1]


def button(app, label):
    return next(item for item in app.button if item.label == label)


def record(log, step):
    log.append({"step": step, "seconds": 0.01, "input_tokens": 10, "output_tokens": 5,
                "status": "success", "tokens_known": True})


class AppFlowTest(unittest.TestCase):
    def setUp(self):
        self.patches = ExitStack()
        self.addCleanup(self.patches.close)
        self.client = self.patches.enter_context(patch.object(gc, "get_client", return_value=object()))

        def notes(client, link, level, language, log):
            record(log, "notes")
            return copy.deepcopy(NOTES)

        def cards(client, notes, count, language, log):
            record(log, "flashcards")
            return [{"front": f"Question {i + 1}?", "back": f"Answer {i + 1}."} for i in range(count)]

        def quiz(client, notes, count, language, log):
            record(log, "quiz")
            return [{"question": f"Question {i + 1}?", "options": ["A", "B", "C", "D"],
                     "correct_index": 1, "explanation": "B is correct."} for i in range(count)]

        def explain(client, contents, log, step, schema=None):
            record(log, step)
            return "Imagine a list as a row of labelled boxes."

        self.notes = self.patches.enter_context(patch.object(gc, "extract_notes", side_effect=notes))
        self.cards = self.patches.enter_context(patch.object(gc, "make_flashcards", side_effect=cards))
        self.quiz = self.patches.enter_context(patch.object(gc, "make_quiz", side_effect=quiz))
        self.explain = self.patches.enter_context(patch.object(gc, "call_gemini", side_effect=explain))
        self.app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=10).run()
        self.assert_no_crash()

    def assert_no_crash(self):
        self.assertEqual(len(self.app.exception), 0, str(self.app.exception))

    def build(self):
        self.app.text_input(key="video_url").input("https://youtu.be/abcdefghijk")
        button(self.app, "Build Study Kit").click().run()
        self.assert_no_crash()
        self.assertEqual(self.app.session_state["notes"]["title"], "Python Lists")

    def test_css_is_in_a_standalone_style_block(self):
        style_blocks = [item.value for item in self.app.markdown if "--ink:" in item.value]
        self.assertEqual(len(style_blocks), 1)
        self.assertTrue(style_blocks[0].startswith("<style>"))
        self.assertTrue(style_blocks[0].endswith("</style>"))
        self.assertTrue(any('class="ll-theme-' in item.value for item in self.app.markdown))

    def test_invalid_url_never_calls_ai(self):
        self.app.text_input(key="video_url").input("https://example.com/watch?v=abcdefghijk")
        button(self.app, "Build Study Kit").click().run()
        self.assert_no_crash()
        self.assertIn("YouTube video link", self.app.error[0].value)
        self.notes.assert_not_called()

    def test_missing_key_is_actionable(self):
        self.client.return_value = None
        self.app.run()
        self.app.text_input(key="video_url").input("https://youtu.be/abcdefghijk")
        button(self.app, "Build Study Kit").click().run()
        self.assert_no_crash()
        self.assertIn("API key missing", self.app.error[0].value)
        self.notes.assert_not_called()

    def test_failed_build_keeps_error_and_allows_recovery(self):
        self.notes.side_effect = ValueError("null output")
        self.app.text_input(key="video_url").input("https://youtu.be/abcdefghijk")
        button(self.app, "Build Study Kit").click().run()
        self.assert_no_crash()
        self.assertIsNone(self.app.session_state["notes"])
        self.assertIn("invalid content", self.app.error[0].value)
        self.app.run()
        self.assertIn("invalid content", self.app.error[0].value)
        self.notes.side_effect = lambda client, link, level, language, log: copy.deepcopy(NOTES)
        button(self.app, "Build Study Kit").click().run()
        self.assert_no_crash()
        self.assertEqual(self.app.session_state["notes"]["title"], NOTES["title"])

    def test_card_navigation_wraps_without_new_ai_calls(self):
        self.build()
        button(self.app, "Generate flashcards").click().run()
        self.assert_no_crash()
        self.assertEqual(len(self.app.session_state["cards"]), 10)
        self.app.button(key="previous_flashcard").click().run()
        self.assertEqual(self.app.session_state["card_pos"], 9)
        self.app.button(key="next_flashcard").click().run()
        self.assertEqual(self.app.session_state["card_pos"], 0)
        self.assertEqual(self.cards.call_count, 1)
        self.assertEqual(self.notes.call_count, 1)
        self.assert_no_crash()

    def test_quiz_grades_three_of_five_and_retakes_without_ai(self):
        self.build()
        button(self.app, "Generate quiz").click().run()
        self.assert_no_crash()
        for i in range(5):
            self.assertIsNone(self.app.radio(key=f"q_{i}").value)
            self.app.radio(key=f"q_{i}").set_value("A" if i < 2 else "B")
        button(self.app, "Submit answers").click().run()
        self.assert_no_crash()
        self.assertEqual(self.app.session_state["quiz_answers"], ["A", "A", "B", "B", "B"])
        score = next(item for item in self.app.metric if item.label == "Score")
        self.assertEqual(score.value, "3 / 5 · 60%")
        self.assertTrue(all(self.app.radio(key=f"q_{i}").disabled for i in range(5)))
        self.app.radio(key="explanation_style").set_value("Detailed").run()
        self.assertEqual(next(item for item in self.app.metric if item.label == "Score").value, "3 / 5 · 60%")
        button(self.app, "Retake quiz").click().run()
        self.assert_no_crash()
        for i in range(5):
            self.assertIsNone(self.app.radio(key=f"q_{i}").value)
            self.assertFalse(self.app.radio(key=f"q_{i}").disabled)
        self.assertEqual(self.quiz.call_count, 1)
        self.assertEqual(self.notes.call_count, 1)

    def test_explanations_are_cached_by_style_and_reset_clears_everything(self):
        self.build()
        button(self.app, "Explain this chapter").click().run()
        self.assert_no_crash()
        self.assertEqual(self.explain.call_count, 1)
        self.app.radio(key="explanation_style").set_value("Detailed").run()
        button(self.app, "Explain this chapter").click().run()
        self.assertEqual(self.explain.call_count, 2)
        self.app.radio(key="explanation_style").set_value("ELI5").run()
        self.assertEqual(self.explain.call_count, 2)
        self.assertFalse(any(item.label == "Explain this chapter" for item in self.app.button))
        button(self.app, "Generate flashcards").click().run()
        button(self.app, "Generate quiz").click().run()
        self.assertEqual(len(self.app.session_state["log"]), 5)
        self.assertEqual(next(item for item in self.app.metric if item.label == "API attempts").value, "5")
        button(self.app, "New video").click().run()
        self.assert_no_crash()
        for key in ["notes", "cards", "quiz", "link"]:
            self.assertIsNone(self.app.session_state[key])
        self.assertEqual(self.app.session_state["explanations"], {})
        self.assertEqual(self.app.session_state["log"], [])
        self.assertEqual(self.app.text_input(key="video_url").value, "")
        self.assertEqual(self.notes.call_count, 1)

    def test_overload_keeps_notes_and_the_generate_button(self):
        self.build()
        self.cards.side_effect = Exception("503 service_unavailable")
        button(self.app, "Generate flashcards").click().run()
        self.assert_no_crash()
        self.assertEqual(self.app.session_state["notes"]["title"], NOTES["title"])
        self.assertIsNone(self.app.session_state["cards"])
        self.assertTrue(any("busy" in error.value for error in self.app.error))
        self.assertTrue(any(item.label == "Generate flashcards" for item in self.app.button))
