# Final code and feature review — 26 December 2026

## Automated checks

23 tests passed using `python -m unittest discover -s tests -v` on Python 3.15.0, Streamlit 1.69.0, Google GenAI 3.12.0, and python-dotenv 1.2.4.

The suite covers URL host/ID checks, malformed question rejection, skipped answers, deterministic grading, friendly error messages, response JSON/shape validation, bounded 503 retries, one-attempt video requests, environment/Cloud Secrets configuration, escaped flashcard HTML, supported thumbnail IDs, card wraparound, the 3/5 quiz flow, retaking without a new AI call, ELI5/Detailed explanation caching, failed-build recovery, usage totals, and New video clearing the state.

Streamlit AppTest simulates the UI with mocked AI responses; it does not execute browser animations or check AI factual accuracy. The card's reveal and return behaviour were separately checked in Chrome during the visual upgrade. The final review also verifies the packaged logo can be opened. A later browser inspection was interrupted by a change of frontmost application, so no additional final browser-flow pass is claimed.

## Live Gemini checks

One live run used `gemini-3.5-flash-lite` and the public Daniel Levitin lecture at https://www.youtube.com/watch?v=8jPQjjsBbIc.

| Step | Result | Time |
|---|---|---:|
| Structured notes | Passed; 6 chapters | 33.91 s |
| Flashcards | Passed; 5 cards | 5.03 s |
| Quiz | Passed; 3 valid questions; answer-key test scored 3/3 | 5.71 s |
| ELI5 text explanation | Passed; nonempty response | 5.24 s |

Total elapsed time was 49.89 seconds. All four requests succeeded on their first attempt. This verifies the integration at the time of testing, not future service availability, accuracy, or guaranteed latency. Live Hindi/Hinglish generation and every possible lecture were not exhaustively tested.

## Fixes made during review

- Reject spoofed YouTube hosts, invalid IDs, malformed quiz records, and incomplete AI responses before they can break the interface.
- Count every request attempt, including failures, and distinguish unknown usage from reported token totals.
- Read the local .env from a deterministic path and support Streamlit Cloud Secrets.
- Preserve submitted answers separately from radio-widget state; clear answers before a retake renders.
- Keep failed-build messages visible and reset all study-kit state for a new video.
- Prevent changing a generated set's count slider while that set is displayed.
- Replace deprecated dataframe-width and iframe APIs.
- Package the original logo and gracefully fall back to the app title if it is missing.
- Pin the tested dependencies and add automated local checks.

## Repository hygiene

The release includes an empty `.env.example`, not `.env` or Streamlit secrets. Staged files were checked for the actual local API key and common API/GitHub token patterns. Virtual environments, caches, local assistant symlinks, clipboard artefacts, and unrelated images were excluded. Commits use the GitHub noreply address.

## Remaining deployment work

The GitHub repository is not itself a deployed website. Deploy on Streamlit Community Cloud, configure `GEMINI_API_KEY` in Secrets, and test the deployment separately. README contains the deployment instructions and an explicit undeployed status.

An optional GitHub Actions workflow template was prepared separately. The current GitHub login lacks the workflow scope, so that optional file was excluded from the published repository rather than requesting broader account access.

## Long-course upgrade
Added transcript ingestion, metadata-only playlist import, bounded 14k-character sections, detailed/ELI5/coding/practice generation, failed-section resume, course ordering, portable JSON checkpoints and Markdown notes. Source-only captions cannot recover unseen screen code. Streamlit session storage is temporary; checkpoint download is required for durable user-controlled saves. Processing is incremental, not an unattended background job.

Validation: 32 unittest checks pass, including synthetic 12-hour transcript preservation and request bounds, checkpoint roundtrip, failed-section preservation, duplicate import and workspace rendering. A synthetic transcript test does not establish real 12-hour YouTube availability, cost or latency. External caption/playlist availability varies; upload fallback is supplied.

## Course desk and model fallback revision
The reader now renders one selected section, with lecture navigation, renaming, progress metrics, request activity and separate source/upload/restore controls. Imports are bounded to five lectures per action. Previous-section context is capped at 2,000 characters; section output target is 500–900 words. Failures remain visible and the reader focuses on the failed or most recently completed section. Fonts are consistent system sans-serif; code keeps monospace.

Subtitle parsing now handles adjacent VTT cues, preserves fractional timestamps and programming comparisons, rejects empty restored sources and nonfinite times. Gemini requests use one backup model on transient server errors or text timeouts; video timeouts do not automatically resend. Auth, quota and invalid content do not switch. Attempts include model names and a session-local busy cooldown.

Validation: 39 tests pass, covering model switching/exhaustion, cooldown, timeout policy, no auth/quota switching, subtitle parsing, bounded context, selected-section rendering and preserved results after failure. A simulated primary 503 followed by a **real** `gemini-3.6-flash` structured-output request succeeded (17.05 seconds). This verifies the backup path, not a guarantee of live overload recovery or full 12-hour performance. External caption access and ephemeral cloud-session limitations remain.
