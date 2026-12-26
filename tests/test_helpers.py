import unittest
from helpers import youtube_id, validate_quiz, grade_quiz, friendly_error, summarize_log


def question(**changes):
    item = {"question": "2 + 2?", "options": ["3", "4", "5", "22"],
            "correct_index": 1, "explanation": "Two plus two is four."}
    item.update(changes)
    return item


class HelpersTest(unittest.TestCase):
    def test_supported_urls(self):
        for url in [
            " https://www.youtube.com/watch?v=abcdefghijk&t=30s ",
            "https://youtube.com/watch?feature=share&v=abcdefghijk",
            "https://youtu.be/abcdefghijk?si=abc",
            "https://m.youtube.com/shorts/abcdefghijk",
            "https://www.youtube.com/embed/abcdefghijk",
            "https://youtube.com/live/abcdefghijk",
        ]:
            with self.subTest(url=url):
                self.assertEqual(youtube_id(url), "abcdefghijk")

    def test_rejects_invalid_and_spoofed_urls(self):
        for url in [None, "", "https://example.com/watch?v=abcdefghijk",
                    "https://youtube.com.evil.test/watch?v=abcdefghijk",
                    "https://youtu.be/abcdefghijkl", "https://youtu.be/short",
                    "https://youtube.com/watch?v=abcdefghij!", "file:///watch?v=abcdefghijk",
                    "https://[bad-host/watch?v=abcdefghijk"]:
            with self.subTest(url=url):
                self.assertIsNone(youtube_id(url))

    def test_quiz_validation_drops_bad_questions(self):
        good, problems = validate_quiz([
            question(), question(options=["a", "b", "c"]), question(correct_index=5),
            question(options=["Apple", " apple ", "Banana", "Mango"]),
            None, {}, question(options=["a", "b", None, "d"]),
            question(correct_index=True), question(explanation=""),
        ])
        self.assertEqual(len(good), 1)
        self.assertEqual(len(problems), 8)
        self.assertEqual(problems[0], "Q2: has 3 options (expected 4)")
        self.assertIn("duplicate options", problems[2])
        self.assertEqual(validate_quiz(None)[0], [])

    def test_grading_including_skipped_and_missing_answers(self):
        self.assertEqual(grade_quiz([question()], ["4"])[0], 1)
        self.assertEqual(grade_quiz([question()], ["22"])[0], 0)
        score, results = grade_quiz([question()] * 3, ["4", None])
        self.assertEqual(score, 1)
        self.assertEqual(len(results), 3)
        self.assertIsNone(results[2]["chosen"])

    def test_friendly_errors_do_not_leak_credentials(self):
        for error, expected in [
            (Exception("503 service_unavailable"), "busy"),
            (Exception("429 resource_exhausted"), "Too many requests"),
            (Exception("401 api_key_invalid SECRET"), "API key"),
            (Exception("404 model not found"), "model is unavailable"),
            (TimeoutError("timed out"), "timed out"),
            (Exception("private video 400"), "public YouTube"),
            (ValueError("invalid JSON"), "invalid content"),
            (Exception("SECRET"), "Something went wrong"),
        ]:
            with self.subTest(error=error):
                result = friendly_error(error)
                self.assertIn(expected, result)
                self.assertNotIn("SECRET", result)

    def test_usage_totals(self):
        self.assertEqual(summarize_log([]), (0, 0, 0))
        log = [{"seconds": 18.4, "input_tokens": 61200, "output_tokens": 1830},
               {"seconds": 4.1, "input_tokens": 2100, "output_tokens": 900}]
        self.assertEqual(summarize_log(log), (2, 66030, 22.5))
