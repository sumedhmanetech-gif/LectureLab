"""All Gemini traffic, bounded retries, response validation and usage records."""

import copy
import json
import os
from pathlib import Path
import time

from dotenv import load_dotenv
from google import genai

from config import (
    MODEL, NOTES_PROMPT, NOTES_SCHEMA, FLASHCARD_PROMPT, FLASHCARD_SCHEMA,
    QUIZ_PROMPT, QUIZ_SCHEMA,
)


def get_client():
    """Use the local .env/environment or Streamlit Community Cloud Secrets."""
    load_dotenv(Path(__file__).with_name(".env"))
    key = os.getenv("GEMINI_API_KEY", "").strip()
    if not key:
        import streamlit as st
        try:
            key = str(st.secrets.get("GEMINI_API_KEY", "")).strip()
        except (FileNotFoundError, KeyError):
            key = ""
    if not key:
        return None
    return genai.Client(
        api_key=key,
        http_options={"retry_options": {"attempts": 1}},
    )


def video_part(youtube_link):
    return {"type": "video", "uri": youtube_link}


def _validate_shape(value, schema, path="response"):
    """Validate the JSON types and fields consumed by the UI."""
    expected = schema.get("type")
    if expected == "object":
        if not isinstance(value, dict):
            raise ValueError(f"{path} must be an object")
        for field in schema.get("required", []):
            if field not in value:
                raise ValueError(f"{path} is missing {field}")
        for field, field_schema in schema.get("properties", {}).items():
            if field in value:
                _validate_shape(value[field], field_schema, f"{path}.{field}")
    elif expected == "array":
        if not isinstance(value, list):
            raise ValueError(f"{path} must be a list")
        if len(value) < schema.get("minItems", 0):
            raise ValueError(f"{path} has too few items")
        if len(value) > schema.get("maxItems", float("inf")):
            raise ValueError(f"{path} has too many items")
        for i, item in enumerate(value):
            _validate_shape(item, schema.get("items", {}), f"{path}[{i}]")
    elif expected == "string":
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{path} must be nonempty text")
    elif expected == "integer":
        if type(value) is not int:
            raise ValueError(f"{path} must be an integer")
        if value < schema.get("minimum", -float("inf")) or value > schema.get("maximum", float("inf")):
            raise ValueError(f"{path} is out of range")


def call_gemini(client, contents, log, step, schema=None):
    """Log every attempt; never automatically resend a video on failure."""
    if client is None:
        raise ValueError("API key missing")
    request = {"model": MODEL, "input": contents}
    if schema is not None:
        request["response_format"] = {
            "type": "text", "mime_type": "application/json", "schema": schema,
        }
    attempts = 1 if step == "notes" else 2
    for attempt in range(attempts):
        start = time.perf_counter()
        record = {
            "step": step, "seconds": 0.0, "input_tokens": 0, "output_tokens": 0,
            "status": "request_error", "tokens_known": False,
        }
        try:
            interaction = client.interactions.create(
                **request, timeout=180 if step == "notes" else 45,
            )
            usage = getattr(interaction, "usage", None)
            if usage is not None:
                input_tokens = getattr(usage, "total_input_tokens", None)
                output_tokens = getattr(usage, "total_output_tokens", None)
                record["input_tokens"] = input_tokens or 0
                record["output_tokens"] = output_tokens or 0
                record["tokens_known"] = input_tokens is not None and output_tokens is not None
            record["status"] = "invalid_response"
            text = interaction.output_text
            if not isinstance(text, str) or not text.strip():
                raise ValueError("Empty AI response")
            result = json.loads(text) if schema is not None else text
            if schema is not None:
                if step == "quiz":
                    # Preserve usable questions; helpers.validate_quiz drops bad ones.
                    if not isinstance(result, dict) or not isinstance(result.get("questions"), list):
                        raise ValueError("Quiz response must contain a questions list")
                else:
                    _validate_shape(result, schema)
            record["status"] = "success"
            return result
        except Exception as error:
            status = getattr(error, "status_code", None)
            if status is None:
                status = getattr(error, "code", None)
            retry = str(status) == "503" and attempt < attempts - 1
            if not retry:
                raise
        finally:
            record["seconds"] = round(time.perf_counter() - start, 2)
            log.append(record)
        time.sleep(3)


def extract_notes(client, youtube_link, level, language, log):
    prompt = NOTES_PROMPT.format(level=level, language=language)
    return call_gemini(
        client,
        [video_part(youtube_link), {"type": "text", "text": prompt}],
        log, "notes", NOTES_SCHEMA,
    )


def make_flashcards(client, notes, count, language, log):
    prompt = FLASHCARD_PROMPT.format(
        count=count, language=language, notes=json.dumps(notes, ensure_ascii=False),
    )
    schema = copy.deepcopy(FLASHCARD_SCHEMA)
    schema["properties"]["cards"].update(minItems=count, maxItems=count)
    return call_gemini(client, prompt, log, "flashcards", schema)["cards"]


def make_quiz(client, notes, count, language, log):
    prompt = QUIZ_PROMPT.format(
        count=count, language=language, notes=json.dumps(notes, ensure_ascii=False),
    )
    return call_gemini(client, prompt, log, "quiz", QUIZ_SCHEMA)["questions"]
