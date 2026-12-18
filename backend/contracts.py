from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StringConstraints
from typing_extensions import Annotated


FieldKey = Literal["area", "age_years", "window", "language"]
Strength = Literal["must", "prefer"]
Value = str | int | None
Message = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=600)]


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class CreateTurn(StrictModel):
    request_id: UUID = Field(strict=False)
    message: Message
    reply_to: UUID | None = Field(default=None, strict=False)


class Source(StrictModel):
    turn_id: str
    quote: str
    created_at: str


class Candidate(StrictModel):
    key: FieldKey
    value: Value
    strength: Strength | None
    source: Source


class Fact(Candidate):
    id: str


class LanguageMention(StrictModel):
    value: Literal["en", "es"]
    source: Source


class Question(StrictModel):
    key: FieldKey
    text: str
    language: LanguageMention | None = None


class Turn(StrictModel):
    id: str
    request_id: str
    state: Literal["review", "clarify", "saved_search", "unsupported"]
    base_revision: int
    created_at: str
    message: str | None
    proposals: list[Candidate]
    question: Question | None
    notice: str | None
    applied_revision: int | None = None


class Reason(StrictModel):
    text: str
    fact_id: str | None


class Match(StrictModel):
    provider_id: str
    name: str
    checked_on: str
    source_id: str
    source_label: str
    reasons: list[Reason]
    checks: list[Reason]


class Groups(StrictModel):
    state: Literal["need_details", "ready"]
    documented: list[Match]
    verify: list[Match]


class Conversation(StrictModel):
    id: str
    profile_revision: int
    facts: list[Fact]
    turns: list[Turn]
    matches: Groups


class Empty(StrictModel):
    pass
