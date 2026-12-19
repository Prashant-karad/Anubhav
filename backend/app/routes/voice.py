"""Voice in and out: the app reads a card aloud, and turns a spoken question into search text."""

import hashlib
import uuid

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from psycopg import Connection

from app import repo
from app.db import get_conn
from app.deps import current_user, get_asr, get_storage, get_tts
from app.schemas import Card
from app.services.asr import ASR, TranscriptionError
from app.services.storage import Storage
from app.services.tts import TTS, SpeechError

router = APIRouter()

AUDIO_TYPES = {"audio/webm": "webm", "audio/mp4": "m4a", "audio/ogg": "ogg", "audio/wav": "wav"}
MAX_QUESTION_BYTES = 2_000_000  # about a minute of phone audio


def _sentences(*parts: str) -> str:
    return " ".join(p.strip().rstrip("।.") + "।" for p in parts if p and p.strip())


def script_for(card: Card, part: str, number: int) -> str:
    """What the guide says: a colleague's few linking words around the card's own text. Every
    instruction comes from the card, so the guide cannot tell anyone anything unchecked."""
    if part == "safety":
        if not card.safety:
            return _sentences("देखो, इस card में safety के लिए कुछ नहीं लिखा है", "ध्यान से करना")
        return _sentences("रुको, हाथ लगाने से पहले ये कर लो", *card.safety, "हो गया तो आगे बढ़ो")
    if part == "step" and 1 <= number <= len(card.steps):
        step = card.steps[number - 1]
        if number == 1:
            opening = "चलो, सबसे पहले"
        elif number == len(card.steps):
            opening = "बस आख़िरी काम"
        else:
            opening = ("अब", "फिर", "इसके बाद")[number % 3]
        return _sentences(
            f"{opening}, {step.text}",
            f"और हाँ, {step.warning}" if step.warning else "",
            f"ध्यान रखना, {step.key_point}" if step.key_point else "",
        )
    if part == "done":
        checks = card.checks[:3]
        return _sentences(
            "बस, हो गया",
            "एक बार देख लो" if checks else "",
            *checks,
            "अब बताओ, काम बना या नहीं",
        )
    raise HTTPException(404, "nothing to read")


@router.get("/cards/{card_id}/speech")
def speech(
    card_id: uuid.UUID,
    part: str,
    number: int = 0,
    _: dict = Depends(current_user),
    conn: Connection = Depends(get_conn, scope="function"),
    storage: Storage = Depends(get_storage),
    tts: TTS = Depends(get_tts),
):
    row = repo.get_card(conn, str(card_id))
    if not row:
        raise HTTPException(404, "card not found")
    return _spoken(script_for(Card.model_validate(row["body"]), part, number), storage, tts)


@router.get("/sessions/{session_id}/speech")
def question_speech(
    session_id: uuid.UUID,
    user: dict = Depends(current_user),
    conn: Connection = Depends(get_conn, scope="function"),
    storage: Storage = Depends(get_storage),
    tts: TTS = Depends(get_tts),
):
    """The interview question waiting for an answer, in the same voice as the guide."""
    session = repo.get_session(conn, str(session_id))
    if not session or session["expert_id"] != user["id"]:
        raise HTTPException(404, "session not found")
    turns = session["turns"]
    if not turns or turns[-1]["who"] != "ai":
        raise HTTPException(404, "no question to read")
    return _spoken(turns[-1]["text"], storage, tts)


def _spoken(text: str, storage: Storage, tts: TTS) -> dict:
    # The same words in the same voice are generated once: cheaper, and instant next time.
    digest = hashlib.sha256(f"{type(tts).__name__}|{tts.voice}|{text}".encode()).hexdigest()
    key = f"speech/{digest}.mp3"
    if storage.get_bytes_or_none(key) is None:
        try:
            storage.put_bytes(key, tts.speak(text), "audio/mpeg")
        except SpeechError as exc:
            raise HTTPException(503, "voice is not available right now") from exc
    return {"url": storage.presign_download(key), "text": text}


@router.post("/transcribe")
async def transcribe(
    request: Request,
    _: dict = Depends(current_user),
    storage: Storage = Depends(get_storage),
    asr: ASR = Depends(get_asr),
):
    """A short spoken search question in, its text out."""
    content_type = request.headers.get("content-type", "").split(";")[0]
    if content_type not in AUDIO_TYPES:
        raise HTTPException(415, "send audio")
    audio = await request.body()
    if not audio or len(audio) > MAX_QUESTION_BYTES:
        raise HTTPException(413, "the recording is empty or too long")
    job = f"search-{uuid.uuid4().hex}"
    key = f"search/{job}.{AUDIO_TYPES[content_type]}"

    def run() -> str:
        storage.put_bytes(key, audio, content_type)
        asr.start(job, key)
        return asr.wait(job, timeout=25, interval=1).text

    try:
        return {"text": await run_in_threadpool(run)}
    except TranscriptionError as exc:
        raise HTTPException(503, "could not hear that, please try again") from exc
