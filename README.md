<p align="center"><img src="assets/lecturelab-logo.png" width="420" alt="LectureLab"></p>

# Watch once. Make it stick.

LectureLab turns a public YouTube lecture into a study kit: timestamped chapter notes, revision flashcards, and a quiz graded by Python. It is built with Python, Streamlit, and the Google GenAI SDK.

**Live app:** [lecturelab-sumedh.streamlit.app](https://lecturelab-sumedh.streamlit.app/)

## What you can do

- Choose English, Hindi, or Hinglish and a beginner, intermediate, or advanced audience.
- Generate a title, summary, chapter notes, and key-term definitions from a public lecture.
- Request an ELI5 or detailed explanation of an individual chapter. Repeat viewing reuses that explanation within the session.
- Generate 5–20 flashcards with a 3D reveal animation, lecture thumbnail, and previous/next navigation.
- Generate a 3–15 question multiple-choice quiz. Answers start unselected; submission locks them and shows the score, correct answers, and explanations. Retake clears answers without another AI call.
- Inspect each API attempt, its outcome, reported token usage, and request duration.
- Start a new video to clear the current study kit.

The interface uses a notebook grid, tactile buttons, and a custom logo. Choose Light, Dark, or System from **⋮ → Theme**. Light mode uses warm paper; dark mode uses charcoal and muted green. Flashcards follow the selected appearance, and switching appearance reuses the existing study kit without another AI call. The animated card supports keyboard activation and reduced-motion preferences. Thumbnail images come from YouTube and show the lecture, rather than a unique image for every question.

## Run locally

Use Python 3.12 or later. The final local review was performed with Python 3.15.0.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
```

On Windows, activate with `.venv\Scripts\activate` instead.

Edit `.env` locally:

```text
GEMINI_API_KEY=your_key_here
```

Never commit the actual key. `.env`, virtual environments, and Streamlit secrets are ignored by Git.

```bash
python -m streamlit run app.py
```

Open the Local URL printed by Streamlit. Keep its terminal running. The VS Code “Run Python File” button does not launch the Streamlit server.

## How it works

```text
YouTube URL → validate host and video ID → Gemini video call → structured notes
                                                                  ├→ flashcards
                                                                  ├→ quiz → Python grades answers
                                                                  └→ ELI5 / detailed explanations
```

Only note generation sends the video. Follow-up features use the saved notes. Results live in Streamlit Session State; refreshing the browser, disconnecting the session, restarting the server, or selecting New video can clear them. There is no database or permanent library.

`config.py` selects `gemini-3.5-flash-lite`, a model used successfully during development. Model availability and account limits can change; update `MODEL` to a model supporting video input and structured output if necessary. The original course brief specified a different model; the implementation switched after overload errors.

Requests try `MODEL` followed by `FALLBACK_MODEL` (`gemini-3.6-flash`), at most two attempts. HTTP 500/502/503/504 overload/server errors switch models after one second; text timeouts may also switch. A timed-out video request is not repeated automatically. Authentication, quota (429), invalid-input and invalid-output errors do not trigger fallback. A per-session 60-second cooldown avoids a recently busy model. Every attempt records its model, status, duration and reported tokens. Video timeouts are 180 seconds, course-section timeouts 60 seconds, and other text timeouts 45 seconds per attempt. A backup request can use a different pricing tier; switching does not guarantee capacity.

The Usage table counts attempts, including failures. Missing usage is marked as unknown and excluded from token totals. The practice cost estimate uses the brief's assumed rates of 0.001/input token and 0.002/output token in **fictional units**; it is not Gemini pricing or a billing statement. Unknown usage and thinking/caching charges may not be represented.

## Project files

| File | Responsibility |
|---|---|
| `app.py` | Streamlit screens, state, and controls |
| `gemini_client.py` | API access, structured-output validation, retry limits, and usage |
| `helpers.py` | URL validation, question checks, grading, error messages, totals |
| `config.py` | Model, language/level choices, prompts, JSON schemas |
| `flashcard_view.py` | Browser-side animated card; no API call when flipping |
| `styles.css` | Study-desk visual theme |
| `.streamlit/config.toml` | Native Streamlit theme |
| `assets/lecturelab-logo.png` | Original generated app logo |
| `tests/` | Offline unit tests and Streamlit interaction tests |
| `test_connection.py` | Optional live text connection diagnostic |
| `list_models.py` | Optional model catalogue diagnostic |

## Test

The automated suite uses simulated AI responses and needs no API key or network access:

```bash
python -m unittest discover -s tests -v
```

It covers supported/invalid URLs, malformed quiz questions, skipped answers, error handling, JSON validation, bounded retries, cloud-secret loading, HTML escaping, card wraparound, quiz submission/retake, explanation caching, and full state reset. The flashcard's actual reveal/return interaction was also checked in Chrome. Mocked tests cannot verify Gemini's current availability or factual accuracy.

For an optional live text test, configure your key and run:

```bash
python test_connection.py
```

## Deploy on Streamlit Community Cloud

1. Push this repository to your GitHub account.
2. Create a Streamlit Community Cloud app using this repository, branch `main`, and entrypoint `app.py`.
3. In the app's Secrets settings, add `GEMINI_API_KEY = "your_key_here"`.
4. Deploy and test a public lecture. This repository is currently linked to the live app above.

No `.env` file needs to be uploaded to GitHub. The client reads Streamlit Secrets when no environment key is configured. A public deployment uses the owner's API quota; keep an eye on usage and access settings.

## Before a certificate submission

Record a 60–90 second demo showing URL → notes → flashcards → quiz → usage, and include the actual repository, deployed app, and demo links. This repository was developed with AI-assisted coding, explanations, and review; check the course's AI-assistance rules before submitting it for certification.

## Limits

Only public videos accessible to Gemini are supported. AI-generated study material and timestamps can be wrong, and elaborating short notes cannot recover lecture details omitted from those notes. Check important claims against the original lecture; study notes are not professional medical, legal, or financial advice. A missing YouTube thumbnail falls back to a text placeholder.

## Long lectures and playlists
Choose **Workspace → Long course**. Paste a lecture URL or read a playlist's order, then import captions. If YouTube blocks captions, upload an authorized `.srt`, `.vtt` or `.txt` transcript. Videos stay in import order; upload missing lectures in the intended order. Each transcript is split into bounded sections. Continue building processes 1, 3 or 5 sections at a time and skips finished work. Notes include detailed explanation, ELI5, illustrative coding walkthroughs and practice. Transcript mode cannot capture code shown only on screen.

**Save resumable checkpoint** downloads the whole course and sources as JSON; restore it to continue later. **Download detailed notes** exports Markdown. Keep these files private if your source material is private. Cloud/session storage is temporary; this is not a background service. A 12-hour course requires many requests, not one instant summary. Playlist import reads at most 200 entries. See [LEARNING_GUIDE.md](LEARNING_GUIDE.md) for the saved teaching plan and limitations.

The course desk imports at most five caption sources per click and renders only the selected section. Previous-section context is capped at 2,000 characters. A consistent system sans-serif font is used in both workspaces.
