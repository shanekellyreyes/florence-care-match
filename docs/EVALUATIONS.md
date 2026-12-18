# Evaluation record

| Check | Plan | Observed |
| --- | --- | --- |
| API and matching | Exercise review/confirm, ambiguity, no fit, language requirement, negation, retries, stale confirmation, invalid input and unsupported actions. | 10 unittest cases passed. |
| Fictional scenario replay | Compare proposed fields, group/order, distinct intake recall, Sunday correction, ambiguity and blocked action. | 6/6 replay checks passed in local mode. The first note returned 2 correct/2 predicted fields and 2 correct/2 expected fields. |
| Structured model response handling | Fake a valid response, hallucinated quote and timeout. | Verified by the adapter integration test. |
| Live Claude | Run one fictional schema smoke and replay with a key and model. | Key and model unset in the build workspace, so no live model request was made. |
| Frontend | Type-check, production build, run a narrow-screen task. | Build passed. Headless Chromium at 320 CSS px verified keyboard entry and review/result focus, API POST and confirmation, two match groups, a new intake and the Sunday correction. No horizontal overflow was observed. |
| Server restart | Save against one on-disk DB, stop Uvicorn, start a second server process and create another intake. | Separate processes and intake IDs returned identical confirmed facts, sources and ranks after restart. |

Use the README demo to assess clarity. A participant should be able to explain why an entry is under **Needs a check**, correct a detail and find its source. A timed parent usability study and a real screen-reader check remain unexecuted. The fixtures exercise known cases, and the extraction numbers describe one note.
