# Florence Care Match

**Problem.** Dana's family has been approved for in-home respite, set in the context of the Regional Center of the East Bay (RCEB) process; the agency, people, and roster are fictional and the app has no connection to RCEB. She now has to find the caregiver who fits her child's routine and language. Care Match compares that agency's roster against her confirmed needs and shows what she still has to confirm with the agency.

```mermaid
flowchart TD
    A["Write or update care needs"] --> B{"Enough detail?"}
    B -->|No| C["Answer one question"]
    C --> B
    B -->|Yes| D["Review quotes, confirm"]
    D --> E["Documented fits and Needs a check"]
    E -->|Change of plans| A
```

```mermaid
flowchart TD
    U["React mobile web"] <-->|"JSON /api"| F["FastAPI + Pydantic"]
    F --> X["Local parser (default) or Claude cross-check"]
    X --> V["Quote and cue validation"]
    F <-->|"Reviewed facts + source quotes"| S["SQLite"]
    S --> M["Python ranker"]
    R["Fictional roster"] --> M
    M --> F
```

**How I built it.** I started by reading the brief and asking where Florence could take real work off a parent like Dana. As a regional coordinator at WAYS Home Care, I watched families struggle most with one step: finding a caregiver who fit. Availability was only part of it. They needed someone who spoke their language, had the right experience, and could connect with their child. So I chose caregiver matching for in-home respite, set after a family has been approved for hours through RCEB and has picked an agency. I used Gemini to research how that intake and vendor-list process works and to create the brand assets, and ChatGPT to turn the brief into a scoped plan and architecture. Every person, agency, and roster in the app is fictional. I then used Codex to build one working slice and commit it in small, tested steps. When my Codex credits ran out, I moved to Cursor to finish. There I worked with Claude as a guide: it wrote scoped prompts, Cursor's agent made the edits (the one-command launch and the final write-up), and I reviewed every diff and made the commits myself. I tested by hand at phone width after each change. That caught problems the automated tests didn't: unclear prompts, Required and Preferred buttons that nudged Dana toward one answer, and a typed note that disappeared after a failed request.

**Stack.** React, TypeScript, and Vite with plain CSS. FastAPI with strict Pydantic v2 models. SQLite for memory. A rule-based local parser by default. Optional Claude (Anthropic Messages API, JSON-schema output, 8-second timeout, no retries). Ranking is plain Python, so every result can be explained. Reviewers launch the built app with `bash run_demo.sh`.

**Testing.**
- **14 backend tests** (`python -m unittest discover -v`) call the real FastAPI routes against a temporary SQLite file. I wrote them to protect the decisions a parent would feel: confirmed details change results and keep their source quote, a required language excludes a known mismatch, negated details such as "no Spanish" are not saved as requirements, and a day correction is reviewed before it is saved; retries don't duplicate saves, an old review can't overwrite newer details, and an unsupported request leaves saved details alone. The Claude adapter is tested with mocked responses.
- **6 replay checks** (`python -m evals.replay`) run one scripted scenario end to end: extraction, ranking, restart and recall, the Sunday correction, a vague time, and a booking request. They also score extraction (2 of 2 expected fields on the first note).
- **Live Claude.** `python -m evals.model_smoke` makes one real call, and the replay passed 6/6 in Claude mode.
- **By hand** at 390 px in a browser. Not done: a screen reader pass and a timed parent usability test.

| Failure mode | What I'd do next |
| --- | --- |
| Notes outside the parser's vocabulary need clarification. | Grow a labeled set of real phrasings and measure field recall. |
| Phrases outside the parser's patterns (an age update like 'my son is 9 now', clinical wording like 'feeding tube', 'book Lucia') are ignored or answered with a care-time question instead of being declined. | Widen the patterns, add them to an edge-case eval, and let the model propose first with the quote checks as the gate. |
| In Claude mode, a response is accepted only if it matches what the local parser found, so Claude can't yet handle phrasing the rules miss. | Let Claude propose first and keep the quote and cue checks as the gate. Measure both modes on the same set. |
| Roster entries can be old or missing. | Keep the verify questions visible and add agency-side confirmation and expiry dates. |
| Real agencies don't publish caregiver rosters. | Start from an agency-managed roster upload and show when each record was last checked. |
| Claude outage or credit failure. | Today the user sees a clear error and saved details are unchanged. Next: bounded retry and a consented fallback to the local parser. |
| One demo profile, no login, assessment-scale store. | Add authenticated household isolation, retention controls, and monitoring. |