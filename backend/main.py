import hashlib
import json
import os
import sqlite3
from contextlib import asynccontextmanager
from pathlib import Path
from uuid import UUID, uuid4

from fastapi import FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from .contracts import Conversation, CreateTurn, Empty, Fact, Turn
from .extraction import CHANGE, Extraction, answer_language_strength, extract, question_for
from .matching import REQUIRED
from .store import (
    AppError, apply_review, create_conversation, current_facts, current_revision,
    existing_request, initialize, insert_turn, latest_turn, now, open_db,
    read_conversation, require_conversation,
)


def create_app(path: Path | None = None) -> FastAPI:
    db_path = path or Path(os.environ.get("DB_PATH", "var/florence.sqlite3"))
    mode = os.environ.get("EXTRACTION_MODE", "local")

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        initialize(db_path)
        yield

    app = FastAPI(title="Florence Care Match", lifespan=lifespan)

    @app.exception_handler(AppError)
    async def app_error(_: Request, failure: AppError):
        return error_response(failure.status, failure.code, failure.message)

    @app.exception_handler(RequestValidationError)
    async def validation_error(_: Request, __: RequestValidationError):
        return error_response(422, "invalid_request", "Check your note and try again. Notes need 1–600 characters.")

    @app.exception_handler(sqlite3.OperationalError)
    async def store_error(_: Request, __: sqlite3.OperationalError):
        return error_response(503, "store_unavailable", "Saved details are temporarily unavailable. Please retry.")

    @app.get("/api/health")
    def health():
        return {"status": "ok", "mode": mode}

    @app.post("/api/conversations", status_code=201)
    def new_conversation(_: Empty) -> Conversation:
        with open_db(db_path, write=True) as db:
            return read_conversation(db, create_conversation(db))

    @app.get("/api/conversations/{conversation_id}")
    def get_conversation(conversation_id: UUID) -> Conversation:
        with open_db(db_path) as db:
            return read_conversation(db, str(conversation_id))

    @app.post("/api/conversations/{conversation_id}/turns", status_code=201)
    def create_turn(conversation_id: UUID, body: CreateTurn, response: Response) -> Turn:
        conversation_id = str(conversation_id)
        request_id = str(body.request_id)
        reply_to = str(body.reply_to) if body.reply_to else None
        digest = hashlib.sha256(json.dumps([body.message, reply_to]).encode()).hexdigest()
        with open_db(db_path) as db:
            require_conversation(db, conversation_id)
            retry = existing_request(db, conversation_id, request_id, digest)
            if retry:
                response.status_code = 200
                return retry
            revision = current_revision(db)
            newest = latest_turn(db, conversation_id)
            prior = pending_question(newest, reply_to, revision)
            facts = current_facts(db)

        turn_id, timestamp = str(uuid4()), now()
        pending_key = prior.question.key if prior and prior.question else None
        local = extract(body.message, turn_id, timestamp, pending_key)
        strength_answer = answer_language_strength(body.message, prior.question if prior else None)
        if strength_answer:
            local.proposals.append(strength_answer)
        if mode == "claude" and not local.unsupported and not strength_answer:
            from .live import extract_with_claude
            local = extract_with_claude(body.message, pending_key, local)
        elif mode not in ("local", "claude"):
            raise AppError(503, "mode_unavailable", "Choose a supported extraction mode before trying again.")
        turn = decide_turn(local, body.message, turn_id, request_id, timestamp, revision, facts, prior)
        with open_db(db_path, write=True) as db:
            retry = existing_request(db, conversation_id, request_id, digest)
            if retry:
                response.status_code = 200
                return retry
            latest = latest_turn(db, conversation_id)
            if current_revision(db) != revision or (latest.id if latest else None) != (newest.id if newest else None):
                raise AppError(409, "review_changed", "These details changed while reviewing. Try again.")
            insert_turn(db, conversation_id, turn, digest, reply_to)
        return turn

    @app.post("/api/conversations/{conversation_id}/turns/{turn_id}/confirm")
    def confirm_turn(conversation_id: UUID, turn_id: UUID, _: Empty) -> Conversation:
        with open_db(db_path, write=True) as db:
            apply_review(db, str(conversation_id), str(turn_id))
            return read_conversation(db, str(conversation_id))

    dist = Path(__file__).resolve().parent.parent / "frontend" / "dist"
    if dist.is_dir():
        app.mount("/", StaticFiles(directory=dist, html=True), name="frontend")

    return app


def error_response(status: int, code: str, message: str) -> JSONResponse:
    return JSONResponse(status_code=status, content={"error": {"code": code, "message": message}})


def pending_question(latest: Turn | None, reply_to: str | None, revision: int) -> Turn | None:
    if reply_to is None:
        return None
    if latest is None or latest.id != reply_to or latest.question is None or latest.base_revision != revision:
        raise AppError(409, "review_changed", "That question is from an older review. Start a new search.")
    return latest


def decide_turn(
    extracted: Extraction, message: str, turn_id: str, request_id: str, timestamp: str,
    revision: int, facts: list[Fact], prior: Turn | None,
) -> Turn:
    turn = Turn(
        id=turn_id, request_id=request_id, created_at=timestamp, base_revision=revision,
        state="saved_search", message=message, proposals=[], question=None, notice=None,
    )
    if extracted.unsupported:
        return turn.model_copy(update={
            "state": "unsupported", "message": None,
            "notice": "This demo compares routine respite matches. Ask your care team about clinical support or scheduling.",
        })

    saved = {fact.key: fact for fact in facts}
    candidates = {item.key: item for item in (prior.proposals if prior else [])}
    unresolved = extracted.unresolved
    pending = prior.question if prior else None
    language = extracted.language
    if not language and pending and not extracted.language_unclear:
        language = pending.language
    resolved_answer = False
    for candidate in extracted.proposals:
        old = saved.get(candidate.key)
        answers_question = bool(prior and prior.question and prior.question.key == candidate.key)
        if old and old.value != candidate.value and not (
            answers_question or candidate.value is None or CHANGE.search(message)
        ):
            unresolved = unresolved or candidate.key
            continue
        if old is None and candidate.value is None or old and (
            candidate.value == old.value and candidate.strength == old.strength
        ):
            candidates.pop(candidate.key, None)
        else:
            candidates[candidate.key] = candidate
        if candidate.key == "language":
            language = None
        resolved_answer |= answers_question

    if pending and not resolved_answer:
        unresolved = unresolved or pending.key
    if language:
        unresolved = unresolved or "language"
    effective = dict(saved)
    effective.update(candidates)
    unresolved = unresolved or next(
        (key for key in REQUIRED if key not in effective or effective[key].value is None), None
    )
    if unresolved:
        question = question_for(unresolved, language)
        if pending and question == pending and not resolved_answer and not extracted.proposals:
            notice = ("Choose Required or Preferred, or type your answer."
                      if pending.key == "language" and pending.language
                      else "I couldn’t use that answer. Try one of the options in the question.")
        elif not pending and not extracted.unresolved and not extracted.proposals and not extracted.search:
            notice = "I couldn’t find a care time in that note. Try Saturday afternoons, Sunday afternoons, or weekday evenings."
        else:
            notice = None
        return turn.model_copy(update={
            "state": "clarify", "question": question, "proposals": list(candidates.values()), "notice": notice,
        })
    if candidates:
        return turn.model_copy(update={"state": "review", "proposals": list(candidates.values())})
    if not extracted.search and not extracted.proposals:
        return turn.model_copy(update={
            "state": "unsupported", "message": None,
            "notice": "Try a care window or caregiver language, or ask to see your saved matches.",
        })
    return turn


app = create_app()
