"""Interview and search routes."""

import uuid

from fastapi import APIRouter, Depends, HTTPException
from psycopg import Connection

from app import repo, session_flow
from app.api_models import (
    AnswerIn,
    CardOut,
    FinishOut,
    PhotoAttachIn,
    PhotoUrlIn,
    SearchIn,
    SessionCreate,
    SessionOut,
    UploadUrlIn,
    UploadUrlOut,
)
from app.checklists import items_for
from app.db import get_conn
from app.deps import current_user, get_asr, get_pipeline, get_storage
from app.domain import PermissionDenied, RuleViolation
from app.schemas import CardType
from app.services.asr import ASR
from app.services.pipeline import Pipeline
from app.services.storage import Storage

router = APIRouter()

ALLOWED_AUDIO = {"audio/webm", "audio/mp4", "audio/mpeg", "audio/wav", "audio/ogg"}
ALLOWED_PHOTO = {"image/jpeg": "jpg", "image/png": "png", "image/webp": "webp"}
MAX_PHOTOS = 6
EXTENSIONS = {
    "audio/webm": "webm",
    "audio/mp4": "m4a",
    "audio/mpeg": "mp3",
    "audio/wav": "wav",
    "audio/ogg": "ogg",
}


def _view(session: dict) -> SessionOut:
    """Turn a database row into what the phone needs, including the question to show now."""
    turns = session["turns"]
    question = None
    if session["status"] == "awaiting_answer" and turns and turns[-1]["who"] == "ai":
        question = turns[-1]["text"]
    total = len(items_for(CardType(session["card_type"])))
    done = 0 if not turns else max(0, total - len(session["missing"]))
    return SessionOut(
        id=session["id"],
        machine_id=session["machine_id"],
        card_type=session["card_type"],
        status=session["status"],
        language=session["language"],
        complete=session["complete"],
        turns=[{"who": t["who"], "text": t["text"]} for t in turns],
        question=question,
        error=session["error"],
        card_id=session["card_id"],
        progress_done=done,
        progress_total=total,
        photo_count=len(session["photos"]),
        problem=session["summary"].get("problem", ""),
        fix=session["summary"].get("fix", ""),
        asking_about=turns[-1].get("item") if question else None,
        checklist=[
            {"key": key, "done": bool(turns) and key not in session["missing"]}
            for key, _ in items_for(CardType(session["card_type"]))
        ],
    )


def _load(conn: Connection, session_id: str, user: dict) -> dict:
    try:
        uuid.UUID(session_id)
    except ValueError:
        raise HTTPException(404, "session not found") from None
    session = repo.get_session(conn, session_id)
    if not session:
        raise HTTPException(404, "session not found")
    if session["expert_id"] != user["id"]:
        raise PermissionDenied("this interview belongs to someone else")
    return session


@router.post("/sessions", response_model=SessionOut, status_code=201)
def create_session(
    payload: SessionCreate,
    user: dict = Depends(current_user),
    conn: Connection = Depends(get_conn, scope="function"),
):
    if payload.card_type not in {"fix", "setup", "tuning"}:
        raise RuleViolation("card_type must be fix, setup or tuning")
    if not repo.get_machine(conn, payload.machine_id):
        raise HTTPException(404, "machine not found")
    return _view(
        repo.create_session(
            conn,
            machine_id=payload.machine_id,
            card_type=payload.card_type,
            expert_id=user["id"],
            language=payload.language,
        )
    )


@router.get("/sessions/{session_id}", response_model=SessionOut)
def get_session(
    session_id: str,
    user: dict = Depends(current_user),
    conn: Connection = Depends(get_conn, scope="function"),
    asr: ASR = Depends(get_asr),
    pipeline: Pipeline = Depends(get_pipeline),
):
    """The phone polls this while status is 'processing'. Each call checks Transcribe once."""
    session = _load(conn, session_id, user)
    return _view(session_flow.advance(conn, session, asr=asr, pipeline=pipeline))


@router.post("/sessions/{session_id}/upload-url", response_model=UploadUrlOut)
def upload_url(
    session_id: str,
    payload: UploadUrlIn,
    user: dict = Depends(current_user),
    conn: Connection = Depends(get_conn, scope="function"),
    storage: Storage = Depends(get_storage),
):
    """Give the phone a short-lived link to upload audio straight to S3."""
    session = _load(conn, session_id, user)
    if payload.content_type not in ALLOWED_AUDIO:
        raise RuleViolation(f"unsupported audio type; use one of {sorted(ALLOWED_AUDIO)}")
    key = f"audio/{session['id']}/{uuid.uuid4().hex}.{EXTENSIONS[payload.content_type]}"
    return UploadUrlOut(key=key, url=storage.presign_upload(key, payload.content_type))


@router.post("/sessions/{session_id}/photo-url", response_model=UploadUrlOut)
def photo_url(
    session_id: str,
    payload: PhotoUrlIn,
    user: dict = Depends(current_user),
    conn: Connection = Depends(get_conn, scope="function"),
    storage: Storage = Depends(get_storage),
):
    """Same idea as audio: the phone uploads the picture straight to S3."""
    session = _load(conn, session_id, user)
    if payload.content_type not in ALLOWED_PHOTO:
        raise RuleViolation(f"unsupported image type; use one of {sorted(ALLOWED_PHOTO)}")
    key = f"photos/{session['id']}/{uuid.uuid4().hex}.{ALLOWED_PHOTO[payload.content_type]}"
    return UploadUrlOut(key=key, url=storage.presign_upload(key, payload.content_type))


@router.post("/sessions/{session_id}/photos", response_model=SessionOut)
def attach_photo(
    session_id: str,
    payload: PhotoAttachIn,
    user: dict = Depends(current_user),
    conn: Connection = Depends(get_conn, scope="function"),
):
    session = _load(conn, session_id, user)
    return _view(session_flow.attach_photo(conn, session, payload.key, max_photos=MAX_PHOTOS))


@router.post("/sessions/{session_id}/answer", response_model=SessionOut)
def answer(
    session_id: str,
    payload: AnswerIn,
    user: dict = Depends(current_user),
    conn: Connection = Depends(get_conn, scope="function"),
    asr: ASR = Depends(get_asr),
    pipeline: Pipeline = Depends(get_pipeline),
):
    session = _load(conn, session_id, user)
    updated = session_flow.submit_answer(
        conn,
        session,
        user["id"],
        text=payload.text,
        audio_key=payload.audio_key,
        asr=asr,
        pipeline=pipeline,
    )
    return _view(updated)


@router.post("/sessions/{session_id}/finish", response_model=FinishOut)
def finish(
    session_id: str,
    user: dict = Depends(current_user),
    conn: Connection = Depends(get_conn, scope="function"),
    pipeline: Pipeline = Depends(get_pipeline),
):
    session = _load(conn, session_id, user)
    return FinishOut(card_id=session_flow.finish(conn, session, user["id"], pipeline=pipeline))


@router.post("/search", response_model=list[CardOut])
def search_everywhere(
    payload: SearchIn,
    _: dict = Depends(current_user),
    conn: Connection = Depends(get_conn, scope="function"),
    pipeline: Pipeline = Depends(get_pipeline),
) -> list[dict]:
    """Same as machine search, across every machine. Returns the cards themselves, best first.
    Verified cards only: ranking can only pick from candidates that SQL already filtered."""
    if not payload.query.strip():
        return []
    ids = pipeline.rank(payload.query, repo.search_candidates(conn))
    return [row for i in ids if (row := repo.get_card(conn, i))]


@router.post("/machines/{machine_id}/search")
def search(
    machine_id: str,
    payload: SearchIn,
    _: dict = Depends(current_user),
    conn: Connection = Depends(get_conn, scope="function"),
    pipeline: Pipeline = Depends(get_pipeline),
) -> list[str]:
    """Returns verified card ids, best match first."""
    if not repo.get_machine(conn, machine_id):
        raise HTTPException(404, "machine not found")
    if not payload.query.strip():
        return []
    return pipeline.rank(payload.query, repo.search_candidates(conn, machine_id))
