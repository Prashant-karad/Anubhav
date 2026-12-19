"""HTTP request/response shapes. Kept separate from the database rows and AI schemas on purpose:
the API contract should not change just because a table or a prompt does."""

from datetime import date, datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel

from app.schemas import Card


class UserOut(BaseModel):
    id: str
    name: str
    role: str
    is_expert: bool
    leaving_date: date | None


class MachineOut(BaseModel):
    id: str
    name: str
    model: str
    location: str
    card_count: int


class CardOut(BaseModel):
    id: UUID
    machine_id: str
    type: str
    status: str
    language: str
    expert_name: str
    verified_by_name: str | None
    verified_at: datetime | None
    expert_id: str
    created_at: datetime
    worked: int
    uses: int
    has_sample_feedback: bool  # UI must label sample counts as sample data
    body: Card


class ApproveIn(BaseModel):
    edited: Card | None = None  # the supervisor's corrected version, if they changed anything
    no_hazard_confirmed: bool = False


class FeedbackIn(BaseModel):
    worked: bool


class RiskOut(BaseModel):
    machine_id: str
    machine_name: str
    level: str
    card_count: int
    experts: list[str]
    earliest_leaving: date | None


class SessionCreate(BaseModel):
    machine_id: str
    card_type: str
    language: Literal["hi-IN", "en-IN"] = "hi-IN"


class TurnOut(BaseModel):
    who: str
    text: str


class CheckOut(BaseModel):
    key: str
    done: bool


class SessionOut(BaseModel):
    id: UUID
    machine_id: str
    card_type: str
    status: str  # awaiting_answer | processing | done | failed
    language: str
    complete: bool  # the AI has enough; the UI should offer "Make card" prominently
    turns: list[TurnOut]
    question: str | None  # the question the expert should answer now, if any
    error: str | None
    card_id: UUID | None
    progress_done: int  # checklist items covered so far
    progress_total: int  # checklist items for this card type
    photo_count: int
    problem: str  # what the app has understood so far, shown above each question
    fix: str
    asking_about: str | None  # checklist item of the current question
    checklist: list[CheckOut]


class UploadUrlIn(BaseModel):
    content_type: str = "audio/webm"


class UploadUrlOut(BaseModel):
    key: str
    url: str


class AnswerIn(BaseModel):
    text: str | None = None
    audio_key: str | None = None


class FinishOut(BaseModel):
    card_id: UUID


class SearchIn(BaseModel):
    query: str


class PhotoUrlIn(BaseModel):
    content_type: str = "image/jpeg"


class PhotoAttachIn(BaseModel):
    key: str


class SourceOut(BaseModel):
    text: str  # what the expert said in this clip (the step quotes are matched against it)
    url: str  # short-lived link to play the original voice


class PhotoOut(BaseModel):
    key: str
    url: str
    step: int | None  # which step it belongs to, or None for the card as a whole


class MediaOut(BaseModel):
    sources: list[SourceOut]
    photos: list[PhotoOut]


class CardPhotoAttachIn(BaseModel):
    key: str
    step: int | None = None


class SearchOut(BaseModel):
    card_ids: list[str]
