import copy
import json
import os
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

import streamlit as st
import gemini_client as gc
from config import NOTES_SCHEMA, FLASHCARD_SCHEMA

NOTES = {
    "title": "Python Lists", "summary": "A lecture on lists.",
    "chapters": [{"start": "00:00", "heading": "Lists", "key_points": ["Lists hold items."]}],
    "key_terms": [{"term": "List", "definition": "An ordered collection."}],
}


def response(value, usage=True):
    return SimpleNamespace(
        output_text=json.dumps(value),
        usage=SimpleNamespace(total_input_tokens=100, total_output_tokens=20) if usage else None,
    )


def client_for(*responses):
    return SimpleNamespace(interactions=SimpleNamespace(create=Mock(side_effect=responses)))


class BusyError(Exception):
    status_code = 503


class GeminiClientTest(unittest.TestCase):
    def test_environment_and_cloud_secret_keys(self):
        with patch.object(gc, "load_dotenv"), patch.dict(os.environ, {"GEMINI_API_KEY": "dummy"}), patch.object(gc.genai, "Client") as factory:
            gc.get_client()
            self.assertEqual(factory.call_args.kwargs["api_key"], "dummy")
        with patch.object(gc, "load_dotenv"), patch.dict(os.environ, {}, clear=True), patch.object(st, "secrets", {"GEMINI_API_KEY": "cloud-dummy"}), patch.object(gc.genai, "Client") as factory:
            gc.get_client()
            self.assertEqual(factory.call_args.kwargs["api_key"], "cloud-dummy")
        with patch.object(gc, "load_dotenv"), patch.dict(os.environ, {}, clear=True), patch.object(st, "secrets", {}):
            self.assertIsNone(gc.get_client())

    def test_notes_send_video_once_before_prompt(self):
        client = client_for(response(NOTES))
        log = []
        result = gc.extract_notes(client, "https://youtu.be/abcdefghijk", "Beginner", "Hindi", log)
        self.assertEqual(result, NOTES)
        request = client.interactions.create.call_args.kwargs
        self.assertEqual(request["input"][0]["type"], "video")
        self.assertIn("Hindi", request["input"][1]["text"])
        self.assertEqual(request["timeout"], 180)
        self.assertEqual(log[0]["status"], "success")
        self.assertEqual(log[0]["input_tokens"], 100)

    def test_cards_and_quiz_reuse_notes_not_video(self):
        original = copy.deepcopy(FLASHCARD_SCHEMA)
        cards = [{"front": "Question?", "back": "Answer."}] * 5
        client = client_for(response({"cards": cards}), response({"questions": []}))
        self.assertEqual(len(gc.make_flashcards(client, NOTES, 5, "English", [])), 5)
        gc.make_quiz(client, NOTES, 3, "English", [])
        for call in client.interactions.create.call_args_list:
            self.assertIsInstance(call.kwargs["input"], str)
            self.assertNotIn('"type": "video"', call.kwargs["input"])
        self.assertEqual(FLASHCARD_SCHEMA, original)

    def test_busy_text_request_retries_once_and_logs_both_attempts(self):
        client = client_for(BusyError("busy"), SimpleNamespace(output_text="READY", usage=None))
        log = []
        with patch.object(gc.time, "sleep") as sleep:
            self.assertEqual(gc.call_gemini(client, "Hello", log, "explanation"), "READY")
        self.assertEqual(client.interactions.create.call_count, 2)
        sleep.assert_called_once_with(3)
        self.assertEqual([row["status"] for row in log], ["request_error", "success"])
        self.assertFalse(log[-1]["tokens_known"])

    def test_video_failure_is_not_retried(self):
        client = client_for(BusyError("busy"))
        log = []
        with self.assertRaises(BusyError):
            gc.call_gemini(client, [], log, "notes", NOTES_SCHEMA)
        self.assertEqual(client.interactions.create.call_count, 1)
        self.assertEqual(len(log), 1)

    def test_retry_exhaustion_is_bounded(self):
        client = client_for(BusyError("busy"), BusyError("busy"))
        log = []
        with patch.object(gc.time, "sleep"), self.assertRaises(BusyError):
            gc.call_gemini(client, "Hello", log, "quiz")
        self.assertEqual(len(log), 2)

    def test_invalid_responses_are_logged_and_rejected(self):
        for value in [None, {}, dict(NOTES, chapters=[]), dict(NOTES, summary=42)]:
            with self.subTest(value=value):
                log = []
                with self.assertRaises(ValueError):
                    gc.call_gemini(client_for(response(value)), [], log, "notes", NOTES_SCHEMA)
                self.assertEqual(log[0]["status"], "invalid_response")
        log = []
        with self.assertRaises(ValueError):
            gc.call_gemini(client_for(SimpleNamespace(output_text="not json", usage=None)), [], log, "notes", NOTES_SCHEMA)
        self.assertEqual(log[0]["status"], "invalid_response")

    def test_incorrect_card_count_is_rejected(self):
        with self.assertRaises(ValueError):
            gc.make_flashcards(client_for(response({"cards": []})), NOTES, 5, "English", [])
