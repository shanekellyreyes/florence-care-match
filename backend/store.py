import json
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from .contracts import Candidate, Conversation, Fact, Source, Turn
from .matching import rank


PROFILE = "dana-demo"
ONBOARDING = "00000000-0000-4000-8000-000000000001"
SOURCE_TURN = "00000000-0000-4000-8000-000000000002"
ONBOARDING_DATE = "2026-12-17T20:00:00+00:00"


class AppError(Exception):
    def __init__(self, status: int, code: str, message: str):
        self.status = status
        self.code = code
        self.message = message


def now() -> str:
    return datetime.now(UTC).isoformat()


@contextmanager
def open_db(path: Path, *, write: bool = False) -> Iterator[sqlite3.Connection]:
    db = sqlite3.connect(path, timeout=3)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    try:
        db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
        yield db
        db.commit()
    except BaseException:
        db.rollback()
        raise
    finally:
        db.close()


def initialize(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open_db(path, write=True) as db:
        db.executescript("""
            CREATE TABLE IF NOT EXISTS profiles (
              id TEXT PRIMARY KEY, revision INTEGER NOT NULL
            );
            CREATE TABLE IF NOT EXISTS conversations (
              id TEXT PRIMARY KEY, profile_id TEXT NOT NULL REFERENCES profiles,
              created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS turns (
              id TEXT PRIMARY KEY, conversation_id TEXT NOT NULL REFERENCES conversations,
              request_id TEXT NOT NULL, request_hash TEXT NOT NULL, reply_to TEXT REFERENCES turns,
              result_json TEXT NOT NULL, applied_revision INTEGER,
              UNIQUE(conversation_id, request_id)
            );
            CREATE TABLE IF NOT EXISTS facts (
              id TEXT PRIMARY KEY, profile_id TEXT NOT NULL REFERENCES profiles,
              key TEXT NOT NULL, value_json TEXT NOT NULL, strength TEXT,
              turn_id TEXT NOT NULL REFERENCES turns, quote TEXT NOT NULL, revision INTEGER NOT NULL,
              UNIQUE(profile_id, key, revision)
            );
        """)
        db.execute("BEGIN IMMEDIATE")
        result = db.execute("INSERT OR IGNORE INTO profiles VALUES (?, 1)", (PROFILE,))
        if result.rowcount:
            seed_profile(db)


def seed_profile(db: sqlite3.Connection) -> None:
    db.execute("INSERT INTO conversations VALUES (?, ?, ?)", (ONBOARDING, PROFILE, ONBOARDING_DATE))
    timestamp = ONBOARDING_DATE
    turn = Turn(
        id=SOURCE_TURN,
        request_id="00000000-0000-4000-8000-000000000003",
        created_at=timestamp,
        base_revision=0,
        state="review",
        message="Fictional agency intake: Dana lives in Northbank and her child is 7 years old.",
        proposals=[],
        question=None,
        notice=None,
    )
    insert_turn(db, ONBOARDING, turn, "seeded-fictional-intake", None)
    for key, value, quote in (("area", "northbank", "Northbank"), ("age_years", 7, "7 years old")):
        store_fact(db, Candidate(
            key=key, value=value, strength="must",
            source=Source(turn_id=SOURCE_TURN, quote=quote, created_at=timestamp),
        ), 1)
    db.execute("UPDATE turns SET applied_revision=1 WHERE id=?", (SOURCE_TURN,))


def create_conversation(db: sqlite3.Connection) -> str:
    conversation_id = str(uuid4())
    db.execute("INSERT INTO conversations VALUES (?, ?, ?)", (conversation_id, PROFILE, now()))
    return conversation_id


def require_conversation(db: sqlite3.Connection, conversation_id: str) -> None:
    row = db.execute("SELECT 1 FROM conversations WHERE id=? AND profile_id=?", (conversation_id, PROFILE)).fetchone()
    if not row or conversation_id == ONBOARDING:
        raise AppError(404, "not_found", "This search could not be found.")


def current_revision(db: sqlite3.Connection) -> int:
    return db.execute("SELECT revision FROM profiles WHERE id=?", (PROFILE,)).fetchone()["revision"]


def current_facts(db: sqlite3.Connection) -> list[Fact]:
    rows = db.execute("""
        WITH latest AS (
          SELECT key, MAX(revision) AS revision FROM facts WHERE profile_id=? GROUP BY key
        )
        SELECT f.*, t.result_json FROM facts AS f JOIN latest USING (key, revision)
        JOIN turns AS t ON f.turn_id=t.id
        WHERE f.profile_id=? AND f.strength IS NOT NULL
        ORDER BY f.revision, f.key
    """, (PROFILE, PROFILE)).fetchall()
    return [
        Fact(
            id=row["id"],
            key=row["key"],
            value=json.loads(row["value_json"]),
            strength=row["strength"],
            source=Source(
                turn_id=row["turn_id"],
                quote=row["quote"],
                created_at=json.loads(row["result_json"])["created_at"],
            ),
        ) for row in rows
    ]


def store_fact(db: sqlite3.Connection, item: Candidate, revision: int) -> None:
    db.execute("INSERT INTO facts VALUES (?, ?, ?, ?, ?, ?, ?, ?)", (
        str(uuid4()), PROFILE, item.key, json.dumps(item.value), item.strength,
        item.source.turn_id, item.source.quote, revision,
    ))


def decode_turn(row: sqlite3.Row) -> Turn:
    outcome = Turn.model_validate_json(row["result_json"])
    return outcome.model_copy(update={"applied_revision": row["applied_revision"]})


def latest_turn(db: sqlite3.Connection, conversation_id: str) -> Turn | None:
    row = db.execute("SELECT * FROM turns WHERE conversation_id=? ORDER BY rowid DESC LIMIT 1", (conversation_id,)).fetchone()
    return None if row is None else decode_turn(row)


def get_turn(db: sqlite3.Connection, conversation_id: str, turn_id: str) -> Turn:
    row = db.execute("SELECT * FROM turns WHERE conversation_id=? AND id=?", (conversation_id, turn_id)).fetchone()
    if row is None:
        raise AppError(404, "not_found", "This review could not be found.")
    return decode_turn(row)


def existing_request(db: sqlite3.Connection, conversation_id: str, request_id: str, digest: str) -> Turn | None:
    row = db.execute("SELECT * FROM turns WHERE conversation_id=? AND request_id=?", (conversation_id, request_id)).fetchone()
    if row is None:
        return None
    if row["request_hash"] != digest:
        raise AppError(409, "request_conflict", "Start a new review for these edited details.")
    return decode_turn(row)


def insert_turn(db: sqlite3.Connection, conversation_id: str, turn: Turn, digest: str, reply_to: str | None) -> None:
    db.execute("INSERT INTO turns VALUES (?, ?, ?, ?, ?, ?, NULL)", (
        turn.id, conversation_id, turn.request_id, digest, reply_to, turn.model_dump_json(),
    ))


def read_conversation(db: sqlite3.Connection, conversation_id: str) -> Conversation:
    require_conversation(db, conversation_id)
    facts = current_facts(db)
    turns = db.execute("SELECT * FROM turns WHERE conversation_id=? ORDER BY rowid", (conversation_id,)).fetchall()
    return Conversation(
        id=conversation_id,
        profile_revision=current_revision(db),
        facts=facts,
        turns=[decode_turn(row) for row in turns],
        matches=rank(facts),
    )


def apply_review(db: sqlite3.Connection, conversation_id: str, turn_id: str) -> None:
    require_conversation(db, conversation_id)
    turn = get_turn(db, conversation_id, turn_id)
    if turn.applied_revision is not None:
        return
    revision = current_revision(db)
    latest = latest_turn(db, conversation_id)
    if turn.state != "review" or turn.base_revision != revision or latest is None or latest.id != turn.id:
        raise AppError(409, "review_changed", "These details changed. Start a new review before saving.")
    for item in turn.proposals:
        store_fact(db, item, revision + 1)
    db.execute("UPDATE profiles SET revision=? WHERE id=?", (revision + 1, PROFILE))
    db.execute("UPDATE turns SET applied_revision=? WHERE id=?", (revision + 1, turn.id))
