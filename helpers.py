"""Plain Python helpers: URL checks, quiz validation, grading and usage."""

import re
from urllib.parse import parse_qs, urlparse


def youtube_id(url):
    """Accept supported YouTube hosts and complete, valid 11-character IDs."""
    if not isinstance(url, str):
        return None
    try:
        parsed = urlparse(url.strip())
        if parsed.scheme not in ("http", "https"):
            return None
        host = (parsed.hostname or "").lower()
        parts = parsed.path.strip("/").split("/")
        if host == "youtu.be" and len(parts) == 1:
            candidate = parts[0]
        elif host in ("youtube.com", "www.youtube.com", "m.youtube.com"):
            if parsed.path == "/watch":
                candidate = parse_qs(parsed.query).get("v", [""])[0]
            elif len(parts) == 2 and parts[0] in ("shorts", "embed", "live"):
                candidate = parts[1]
            else:
                return None
        else:
            return None
    except ValueError:
        return None
    return candidate if re.fullmatch(r"[A-Za-z0-9_-]{11}", candidate) else None


def grade_quiz(questions, answers):
    """Grade every validated question, treating missing answers as skipped."""
    score = 0
    results = []
    for i, question in enumerate(questions):
        chosen = answers[i] if i < len(answers) else None
        correct = question["options"][question["correct_index"]]
        is_correct = chosen == correct
        score += int(is_correct)
        results.append({"chosen": chosen, "correct": correct, "is_correct": is_correct})
    return score, results


def validate_quiz(questions):
    """Drop malformed AI questions instead of letting them crash the UI."""
    if not isinstance(questions, list):
        return [], ["Quiz response is not a list of questions."]
    good_questions, problems = [], []
    for number, question in enumerate(questions, start=1):
        if not isinstance(question, dict):
            problems.append(f"Q{number}: is not a question object")
            continue
        options = question.get("options")
        correct_index = question.get("correct_index")
        if not isinstance(options, list):
            problems.append(f"Q{number}: options must be a list")
            continue
        if len(options) != 4:
            problems.append(f"Q{number}: has {len(options)} options (expected 4)")
            continue
        if type(correct_index) is not int or correct_index not in range(4):
            problems.append(f"Q{number}: correct_index {correct_index} is out of range")
            continue
        if any(not isinstance(option, str) or not option.strip() for option in options):
            problems.append(f"Q{number}: options must be nonempty text")
            continue
        if len({option.strip().casefold() for option in options}) < 4:
            problems.append(f"Q{number}: duplicate options")
            continue
        if any(
            not isinstance(question.get(field), str) or not question[field].strip()
            for field in ("question", "explanation")
        ):
            problems.append(f"Q{number}: missing question or explanation")
            continue
        good_questions.append(question)
    return good_questions, problems


def friendly_error(error):
    """Give actionable messages without exposing credentials or raw SDK output."""
    text = str(error).lower()
    if any(word in text for word in ("503", "service_unavailable", "high demand")):
        return "The AI service is busy. Please wait a moment, then try this action again."
    if any(word in text for word in ("429", "quota", "resource_exhausted")):
        return "Too many requests. Wait a minute and try again."
    if any(word in text for word in ("401", "403", "api_key_invalid", "api key not valid")):
        return "The API key or account permissions were rejected. Check your Gemini API settings."
    if "model" in text and any(word in text for word in ("404", "not found", "not supported")):
        return "The configured Gemini model is unavailable. Check MODEL in config.py."
    if "timeout" in type(error).__name__.lower() or "timed out" in text:
        return "The AI request timed out. Your existing results are unchanged; please try again later."
    if any(word in text for word in ("private", "unlisted", "permission", "not found", "400")):
        return "Couldn't read this video. Make sure it's a public YouTube video."
    if isinstance(error, ValueError) or "json" in type(error).__name__.lower():
        return "The AI returned incomplete or invalid content. Please try this action again."
    return "Something went wrong. Please try again or check the server logs."


def summarize_log(log):
    """Count recorded attempts; tokens are reported usage, not a billing total."""
    return (
        len(log),
        sum(entry["input_tokens"] + entry["output_tokens"] for entry in log),
        round(sum(entry["seconds"] for entry in log), 1),
    )
