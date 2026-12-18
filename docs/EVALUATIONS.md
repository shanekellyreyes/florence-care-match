# Evaluation record

## Current state (December 18, 2026)

Latest main: 14 unit tests, 6 local replay checks, and the frontend build pass (read-only audit). Entries below record counts at the time they were written, so older entries show 10 or 13 tests.

## Clarification button parity · December 18, 2026

In the Codex in-app browser at 390 × 844 CSS pixels against the running Claude-mode backend, “Saturday afternoons only. Spanish.” opened the language clarification. Both buttons measured about 150 × 48 CSS pixels and had the same text and background colors. Neither was selected on entry. Tabbing through the two choices showed the same 3 px focus outline and offset.

Preferred saved Spanish as preferred and kept Jordan among the documented fits. Selecting Required next proposed Spanish as required while the saved preference still read Preferred. After confirmation, saved details showed Required, Lucia was the only documented fit, and Jordan was excluded. All 13 local backend tests, all 6 local replay checks, and the frontend build passed.

## Live Claude verification · December 18, 2026

| Check | Result | Where it ran |
| --- | --- | --- |
| Live schema smoke | Passed. | Shane’s terminal, reported by Shane. |
| Live Claude replay | 6/6 checks passed. | Shane’s terminal, reported by Shane. |
| Live browser flow | Passed. The health endpoint through Vite reported `mode: claude`, and the app displayed **Input mode · Claude**. | Codex in-app browser at 390 × 844 CSS pixels against the running Claude backend. |

The browser profile already had Sunday afternoons required and Spanish preferred. Submitting “Saturday afternoons only. Spanish if possible.” proposed Saturday as required with its source quote and kept the existing Spanish preference. After confirmation, Lucia and Jordan appeared under **Documented fits**, and Morgan and Sofia appeared under **Needs a check**. A day-only correction proposed Sunday with its source quote. After confirmation, Rosa was the only documented fit. A new search showed Sunday required and Spanish preferred, each with its source quote.

Before live configuration was available, an isolated FastAPI check returned HTTP 503 with `claude_unconfigured` and preserved the confirmed criteria, sources, results, and revision. The local parser remains the key-free default.

## Search and results UX · December 18, 2026

In the Codex in-app browser at 390 × 844 CSS pixels with a fresh key-free database, the opening and update fields showed their own examples. Saturday with Spanish preferred showed Lucia and Jordan under **Documented fits** and Morgan and Sofia under **Needs a check**, with separate labels for roster evidence and open checks. The day-only update “Actually, Sunday afternoons only.” returned Rosa as the documented fit and retained Spanish as preferred in the saved details. An unrecognized note remained editable, and replacing it with “Show my saved matches” returned to the results. All 13 unit tests, all 6 replay checks, and the frontend build passed.

## Language clarification and retry · December 18, 2026

On the same Mac setup below, 13 unit tests, all 6 local replay checks, and the production build passed. New API assertions cover both language choices, an unrecognized clarification reply, idempotent retry, source retention, asking which language first, and a negated reply.

The Codex in-app browser ran at 390 × 844 CSS pixels against a fresh fictional SQLite database for each Spanish choice. Both paths began with “Saturday afternoons only. Spanish.” Preferred put Lucia above Jordan. Required excluded Jordan while leaving uncertain roster records under **Needs a check**. Review showed the earlier schedule and language quotes before confirmation.

An unrecognized clarification reply stayed in the editor with the earlier note still accessible. I stopped FastAPI before submitting a typed reply, verified both texts remained visible after the error, and retried successfully after restart. After confirming Sunday, a second backend restart and a new browser search recalled Sunday and required Spanish. An unrecognized standalone note also remained editable through recovery. Verification used the key-free local parser.

## Local Mac verification · December 18, 2026

On macOS 26.6.2 (arm64), Python 3.14.4, Node 22.23.1 and npm 10.9.8, the README setup passed all 10 unit tests, all 6 local replay checks and the TypeScript/Vite production build. Starlette warned that its test client is deprecating `httpx` support. The Claude adapter used mocked responses only. No live model calls were made.

In the Codex in-app browser at 390 × 844 CSS pixels, the example note proposed Saturday afternoons as required and Spanish as preferred. The saved details still contained only the intake facts until confirmation. Lucia and Jordan were documented fits. Morgan had no schedule and Sofia’s record was stale. In a new search, Sunday stayed pending until confirmation, then Rosa became the only documented fit.

After stopping Uvicorn and starting a new process against `var/florence.sqlite3`, I reloaded the page, opened the saved search and started another search. The displayed results, criteria and expanded language and schedule quotes matched the pre-restart text exactly. A read-only SQLite check showed distinct searches with no new notes, the original Saturday and Spanish entries at revision 2, and only the Sunday correction at revision 3.

## Earlier starter checks

| Check | Plan | Observed |
| --- | --- | --- |
| API and matching | Exercise review/confirm, ambiguity, no fit, language requirement, negation, retries, stale confirmation, invalid input and unsupported actions. | 10 unittest cases passed. |
| Fictional scenario replay | Compare proposed fields, group/order, distinct intake recall, Sunday correction, ambiguity and blocked action. | 6/6 replay checks passed in local mode. The first note returned 2 correct/2 predicted fields and 2 correct/2 expected fields. |
| Structured model response handling | Fake a valid response, hallucinated quote and timeout. | Verified by the adapter integration test. |
| Live Claude | Run one fictional schema smoke and replay with a key and model. | Live smoke and 6/6 replay checks later passed in Shane’s terminal. See the live verification above for the separate browser check. |
| Frontend | Type-check, production build, run a narrow-screen task. | Build passed. Headless Chromium at 320 CSS px verified keyboard entry and review/result focus, API POST and confirmation, two match groups, a new intake and the Sunday correction. No horizontal overflow was observed. |
| Server restart | Save against one on-disk DB, stop Uvicorn, start a second server process and create another intake. | Separate processes and intake IDs returned identical confirmed facts, sources and ranks after restart. |

Use the README demo to assess clarity. A participant should be able to explain why an entry is under **Needs a check**, correct a detail and find its source. A timed parent usability study and a real screen-reader check remain unexecuted. The fixtures exercise known cases, and the extraction numbers describe one note.
