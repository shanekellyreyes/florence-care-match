# Considerations and future work

What I would do next, and what I'd want to settle before real families use this.

## Data and persistence
- **Today:** one SQLite file (`DB_PATH`, default `var/florence.sqlite3`) with four tables. Confirmed facts are append-only. The current value for each criterion is the latest revision, and every fact links to the turn and exact quote it came from. One seeded fictional profile.
- **Next:** Postgres (Florence's stack), one profile per household, migrations, and an explicit way to export and delete a household's data.
- **Open question:** how long to keep raw notes. Today they are stored verbatim with each turn.

## Privacy
- **No login, and the database file is not encrypted.** That is acceptable for fictional demo data and not for real children's information.
- **Local mode sends nothing off the machine.** In Claude mode, the text of a note is sent to Anthropic. The key stays in the server environment, never in the browser.
- **Next:** minimize and redact identifying details before any model call, encrypt at rest, record what was sent and when so a parent can see what is done in her name, and ask before any external call.
- **Dictation:** Dictation is not part of this submission. On iPhone, the keyboard's mic key works in any text box. If in-app dictation is added later, browser speech APIs can send audio to the browser vendor (Chrome does), so it would need a clear notice.

## Where caregiver data would come from
- Agencies don't publish caregiver names, so the roster here is fictional. A real source is an agency-managed roster upload or integration, with a "last checked" date on every record.
- Public vendor directories could help find agencies, not individual caregivers.
- Reviews and distance are optional context. For in-home care, "does this agency serve her address" matters more than distance to an office.

## Matching
- Four criteria today: area, child's age, care window, caregiver language (English or Spanish). One window per search.
- **Next:** several windows, weekly hours, more languages, and credentials or experience only when a verified record exists. Clinical suitability stays with the agency and care team.

## AI use
- The rule-based parser is the default. In Claude mode, a response is accepted only if it matches what the parser found, so Claude cannot yet handle phrasing the rules miss.
- **Next:** let the model propose first, keep the exact-quote and cue checks as the gate, and measure both modes on a labeled set of messy notes, including typos and non-English notes.

## Agency handoff and voice
- "Would you like me to ask the agency about availability?" is a natural next step. The draft message would be shown to Dana first and sent only after she approves.
- A real voice interface would need read-back of days and times before anything is saved.

## Testing and accessibility
- The tests and replay cover the main paths. A broader edge-case set is still to do: typos, "Saturday night" and other times of day, two days in one note, other languages, and clinical wording. By reading the code, I expect unsupported times to trigger a clarifying question instead of a guess. I have not tested that yet.
- Not done: a screen reader pass with VoiceOver and a timed test with a real parent.

## Known issue found late
- Request IDs use `crypto.randomUUID()`, which browsers only provide on secure pages. The app works on `localhost` and `127.0.0.1`, as the README instructs. Opening it over plain HTTP from another device (for example `http://192.168.x.x`) fails at "Review details". The fix is a small fallback ID generator.

## Known gaps found in a read-only audit (traced by reading the code, not run)
- "Book Lucia for Saturday" is not declined; it asks a care-time question, and nothing is booked or saved. **Next:** widen the patterns, add tests, and let the model propose first with the same quote checks.
- "My child has a feeding tube" is not in the blocked-request list; it never filters on a diagnosis, but it is not declined as clinical. **Next:** widen the patterns, add tests, and let the model propose first with the same quote checks.
- "My son is 9 now" is ignored, because age is only recognized in forms like "9yo" or "9 years old". **Next:** widen the patterns, add tests, and let the model propose first with the same quote checks.
- Languages other than Spanish and English get a question the roster cannot answer. **Next:** widen the patterns, add tests, and let the model propose first with the same quote checks.
