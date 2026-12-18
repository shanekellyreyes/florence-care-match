# Florence Care Match

Care Match is a mobile-web prototype for comparing in-home respite caregivers at a fictional agency. Dana’s family has already completed the agency intake. They know the service they are receiving and now want to find a caregiver whose service area, schedule and language fit their routine. The app compares the fictional roster and surfaces details Dana would need to confirm with the agency.

All people, care records, roster entries and messages in the demo are made up. The East Bay and the Regional Center of the East Bay inspired the scenario. The app uses fictional service areas and has no connection to RCEB or a real vendor. This prototype covers full-service agency caregiver matching. Eligibility, authorizations, employer-of-record hiring, clinical suitability, scheduling, messaging, timekeeping and billing stay outside the workflow.

## Run locally

Use Python 3.12+ and Node 22.12+ or a newer supported LTS. The local workflow passed on Apple silicon with Python 3.14.4 and Node 22.23.1, as well as the earlier Python 3.12 and Node 24 setup. Run these commands from this folder.

```bash
bash run_demo.sh
```

Then open [http://127.0.0.1:8000](http://127.0.0.1:8000). The script installs dependencies, builds the frontend, and starts the API in the default key-free local parser mode.

For development, keep the two-terminal path:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
npm --prefix frontend ci
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

In a second terminal in the same folder:

```bash
npm --prefix frontend run dev -- --host 127.0.0.1
```

Open [http://127.0.0.1:5173](http://127.0.0.1:5173). Local parser mode is the default and requires no API key. Each run uses the same local database file. To demonstrate a fresh onboarding profile without touching an existing file, set `DB_PATH=var/fresh-demo.sqlite3` before launching the API or choose a different unused name.

## 60-second demo

1. Pick **Try an example**, then **Review details**. The rough note asks for Saturday afternoons and a Spanish-speaking caregiver if possible.
2. Inspect the quotes and choose **Save and see matches**. Lucia and Jordan appear under **Documented fits**. Morgan’s schedule is missing and Sofia’s roster entry is old, so they appear under **Needs a check**.
3. Choose **Start a new search**. Expand **Saved search details** to see Saturday and the Spanish preference. Enter “Actually Sunday afternoons only, not Saturdays.” Review the change. Saturday stays saved until you confirm.
4. Confirm the change. Rosa becomes the documented fit. To check persistence, restart the backend with the same database file and reload the page. Choose **Open saved search details**, then expand **Saved search details**. Sunday and Spanish should each link to their own source quote.

To switch back with the same database, enter “Actually Saturday afternoons only” and confirm the change. For an example that needs clarification, try “Maybe later this weekend”.

To try language clarification, enter “Saturday afternoons only. Spanish.” On **Is Spanish required?**, choose **Required** or **Preferred**, or type your answer and choose **Continue**. The local roster supports Spanish and English. You can reopen the earlier note during clarification. Confirm the review to apply the choice.

## Verify

```bash
python -m unittest discover -v
python -m evals.replay
npm --prefix frontend run build
```

See [observed evaluations](docs/EVALUATIONS.md), the [one-page assessment write-up](docs/WRITEUP.md), and [considerations and future work](docs/CONSIDERATIONS.md).

## Optional Claude mode

Set `ANTHROPIC_API_KEY` and `ANTHROPIC_MODEL` privately in the server environment. `.env.example` lists the settings; values are read from the process environment. Run `python -m evals.model_smoke` and use `EXTRACTION_MODE=claude` on the backend launch command only after smoke verification. `EXTRACTION_MODE=claude python -m evals.replay` uses the same fictional replay with the live adapter. Direct API contract and error handling were tested with mocked responses. Live access requires a working personal API key and permitted model.

## Three-minute architecture walkthrough

- **React asks and renders.** A note is sent as JSON. The app displays the proposed values and their quotes before the user confirms.
- **FastAPI interprets and validates.** The local extractor recognizes documented wording. The optional Claude adapter proposes structured fields, which still have to pass server checks.
- **SQLite remembers.** Confirmation writes reviewed changes together in a single transaction. A new intake reads the latest approved fact for each criterion. Older revisions and their source turns remain available to the backend.
- **Python compares records.** A known hard conflict excludes a record. Missing or old evidence for a required criterion means **Needs a check**. A verified preference raises a listing within its group. The roster snapshot has an explicitly fixed fictional date.

Scope context: [California DDS in-home respite guide](https://www.dds.ca.gov/wp-content/uploads/2024/08/In-Home_Respite_Services_022023.pdf) and [RCEB in-home respite policy](https://www.rceb.org/wp-content/uploads/2023/09/2022-RCEB-Respite-Policy.-In-home-final.pdf). These explain why individualized care planning precedes the scenario. The roster and rules in this repository are fictional prototype choices.
