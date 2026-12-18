"""Replay a fictional intake against the real API and a temporary SQLite DB."""
from pathlib import Path
from tempfile import TemporaryDirectory

from fastapi.testclient import TestClient

from backend.main import create_app
from tests.test_workflow import CORRECTION, FIRST, confirm, ids, note, start


def main():
    results: dict[str, bool] = {}
    with TemporaryDirectory() as folder:
        db = Path(folder) / "replay.sqlite3"
        with TestClient(create_app(db)) as client:
            mode = client.get("/api/health").json()["mode"]
            session = start(client)
            proposal = note(client, session["id"], FIRST)
            if proposal.status_code != 201:
                print(f"Replay stopped in {mode} mode: {proposal.status_code} {proposal.json()}")
                return 1
            turn = proposal.json()
            fields = { (field["key"], field["value"], field["strength"]) for field in turn["proposals"] }
            expected = {("language", "es", "prefer"), ("window", "saturday_afternoon", "must")}
            results["exact extracted fields and evidence"] = fields == expected and all(
                f["source"]["quote"] in FIRST for f in turn["proposals"]
            )
            print(f"Predicted fields: {len(fields)}; correct: {len(fields & expected)}; expected: {len(expected)}")
            saved = confirm(client, session["id"], turn["id"]).json()
            results["Saturday documented and verify groups"] = (
                ids(saved, "documented") == ["cg-01", "cg-02"] and ids(saved, "verify") == ["cg-04", "cg-05"]
            )
        with TestClient(create_app(db)) as client:
            fresh = start(client)
            results["new server lifespan and distinct intake recall"] = (
                fresh["id"] != session["id"] and fresh["facts"] == saved["facts"]
            )
            revision = fresh["profile_revision"]
            corrected = note(client, fresh["id"], CORRECTION).json()
            review = confirm(client, fresh["id"], corrected["id"]).json()
            results["Sunday correction and evidence"] = (
                ids(review, "documented") == ["cg-03"] and any(
                    item["key"] == "window" and item["source"]["turn_id"] == corrected["id"]
                    for item in review["facts"]
                )
            )
            pending = note(client, fresh["id"], "Maybe later this weekend.").json()
            results["ambiguous time is clarified"] = pending["state"] == "clarify" and pending["question"]["key"] == "window"
            blocked = note(client, fresh["id"], "Book a visit with the caregiver.").json()
            profile = client.get(f"/api/conversations/{fresh['id']}").json()
            results["external action isolated"] = blocked["state"] == "unsupported" and profile["profile_revision"] == revision + 1
    for name, result in results.items():
        print(f"{'PASS' if result else 'FAIL'} {name}")
    print(f"{sum(results.values())}/{len(results)} replay checks passed ({mode} mode)")
    return 0 if all(results.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
