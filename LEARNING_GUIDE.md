# Build first, learn next: LectureLab courses

This guide is saved for our next teaching session. We will go one step at a time, with ELI5 explanations before code.

## The big idea
A 12-hour lecture is a book. Sending the whole book every time is slow and expensive. We cut its transcript into small envelopes, teach one envelope at a time, and keep the finished pages.

## Follow the actual code
1. `app.py`: the Workspace radio chooses Quick study or Long course. Quick study still uses video-aware Gemini notes.
2. `course_ui.py:show_course`: handles user input, import, progress, section generation, reading and downloads. Streamlit reruns the script after an interaction; session state is our temporary notebook.
3. `course.py:parse_transcript`: converts SRT/VTT captions to text with start seconds. Plain TXT has no known timestamps, so we explicitly say that.
4. `chunks`: packs transcript cues into at most 14,000 characters per section. This is a character budget, not a token count or guaranteed topic boundary. Huge individual cues are split too. Nothing is discarded.
5. `add_transcript`: gives each source a SHA-256 fingerprint for duplicate detection. This is ordinary content identification, not password security.
6. `fetch_captions`: reads available captions. YouTube can block server requests; uploads are the fallback. `playlist_links` reads metadata only and preserves playlist order, up to 200 entries.
7. `process_section`: sends only a section plus at most 2,000 characters of the preceding section's notes to Gemini. The prompt asks for detailed notes, lecture flow, ELI5, illustrative code, pitfalls and practice. Spoken captions cannot reveal exact code visible only on screen.
8. Completed notes remain in each section. Continue building skips them. A failed section stays pending and can be retried without rebuilding the entire course.
9. `restore` validates a JSON checkpoint. `export_markdown` assembles readable notes. Neither file contains the API key.

## What to learn with me
Session 1: dictionaries and lists — draw one course containing two videos.
Session 2: loops and chunking — manually pack five captions into a tiny character budget.
Session 3: functions and exceptions — explain why one failed request must not erase saved work.
Session 4: Streamlit state — why variables disappear on reruns but session state survives.
Session 5: JSON and validation — save, close, restore; explain why imported files need checking.
Session 6: APIs and source grounding — distinguish lecture facts from illustrative examples.

## Exercises before changing code
- Explain what `None` means for section notes and timestamps.
- Predict which sections Continue building will select after section 2 fails.
- Explain why translating or changing the level halfway through a course would be inconsistent.
- Run `python -m unittest discover -s tests -v` and read the 12-hour synthetic transcript test.

## Honest limits
This is a transcript-first, incremental course builder. It does not claim to watch twelve hours of video, recover unseen screen code, or execute generated examples. Section boundaries are budget based. Detailed notes and ELI5 are generated together; exact content varies with the model. There is no autonomous background worker or durable cloud database. Download the checkpoint before leaving: browser refreshes, disconnects or cloud restarts may lose session progress. A batch finishes before its notes are rendered. Captions and playlist metadata require external availability; use authorized subtitle/text uploads when unavailable. Large courses take many requests and consume API quota. Start with one section and inspect quality before processing more.

## Efficiency and fallback update
The course reader mounts only one section at a time. Caption imports run in batches of five instead of blocking on an entire playlist. `call_gemini` tries one backup model on transient server errors and text timeouts, with at most two calls total. It logs the model and gives busy models a 60-second cooldown in that session. Quota/authentication errors do not cause switching. Video timeouts stop without automatic resending because the first request may still have consumed resources.

Learning exercise: trace a primary-model 503 followed by a successful backup. Then explain why a 403 must stop immediately, and why the already completed sections remain available.
