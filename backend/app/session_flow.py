"""The interview, step by step. Orchestrates repo + ASR + AI; contains no HTTP code.

Lifecycle of one answer:
  submit_answer()  -> audio: start a Transcribe job, status 'processing' (returns at once)
                   -> text:  handled immediately
  advance()        -> called whenever the client asks for the session; if the job has finished it
                      adds the transcript, asks the AI for the next question or marks complete
  finish()         -> builds the draft card from everything the expert said
"""

from psycopg import Connection

from app import repo
from app.domain import PermissionDenied, RuleViolation
from app.questions import LANGUAGE_NAMES
from app.schemas import CardType
from app.services.asr import ASR, TranscriptionError
from app.services.pipeline import Pipeline

DEFAULT_LANGUAGE = "hi-IN"


def interview_language(current: str, heard: str) -> str:
    """Workers mix English into their speech, and the speech service sometimes guesses nonsense
    (it has returned "latin"). Only a clearly different Indian language changes the interview."""
    if heard in LANGUAGE_NAMES and heard not in {"hi-IN", "en-IN"}:
        return heard
    return current


def _conversation(turns: list[dict]) -> list[str]:
    """Interviewer-readable history: the AI's questions and the expert's answers in order."""
    return [("Question: " if t["who"] == "ai" else "Expert: ") + t["text"] for t in turns]


def _after_expert_turn(
    conn: Connection,
    session: dict,
    *,
    text: str,
    audio_key: str | None,
    language: str,
    pipeline: Pipeline,
) -> dict:
    """Record what the expert said, then let the AI decide: ask another question, or done."""
    machine = repo.get_machine(conn, session["machine_id"])
    turns = [*session["turns"], {"who": "expert", "text": text, "audio_key": audio_key}]
    asked_items = [t["item"] for t in turns if t["who"] == "ai" and t.get("item")]
    decision = pipeline.next_turn(
        CardType(session["card_type"]),
        machine["name"],
        machine["context"],
        language,
        _conversation(turns),
        asked_items=asked_items,
    )
    complete = decision.complete or not decision.next_question
    if not complete:
        turns.append(
            {"who": "ai", "text": decision.next_question, "audio_key": None, "item": decision.item}
        )
    summary = {
        "problem": decision.problem or session["summary"].get("problem", ""),
        "fix": decision.fix or session["summary"].get("fix", ""),
    }
    return repo.update_session(
        conn,
        session["id"],
        summary=summary,
        turns=turns,
        missing=decision.missing,
        language=language,
        complete=complete,
        status="awaiting_answer",
        pending_job=None,
        pending_audio_key=None,
        error=None,
    )


def submit_answer(
    conn: Connection,
    session: dict,
    user_id: str,
    *,
    text: str | None,
    audio_key: str | None,
    asr: ASR,
    pipeline: Pipeline,
) -> dict:
    if session["expert_id"] != user_id:
        raise PermissionDenied("only the person being interviewed can answer")
    if session["status"] not in {"awaiting_answer", "failed"}:  # a failed upload may be retried
        raise RuleViolation(f"session is {session['status']}, not waiting for an answer")
    if bool(text) == bool(audio_key):
        raise RuleViolation("send either text or audio_key")

    if text:
        return _after_expert_turn(
            conn,
            session,
            text=text,
            audio_key=None,
            language=session["language"],
            pipeline=pipeline,
        )

    # Never trust a key from the client: it must be inside this session's own folder.
    if not audio_key.startswith(f"audio/{session['id']}/"):
        raise RuleViolation("audio_key does not belong to this session")
    job = f"s-{session['id']}-{len(session['turns'])}"
    asr.start(job, audio_key)
    return repo.update_session(
        conn,
        session["id"],
        status="processing",
        pending_job=job,
        pending_audio_key=audio_key,
        error=None,
    )


def advance(conn: Connection, session: dict, *, asr: ASR, pipeline: Pipeline) -> dict:
    """If we are waiting on Transcribe, check once and move on if it is done. Safe to call often."""
    if session["status"] != "processing" or not session["pending_job"]:
        return session
    try:
        transcript = asr.poll(session["pending_job"])
    except TranscriptionError as exc:
        return repo.update_session(
            conn,
            session["id"],
            status="failed",
            error=str(exc),
            pending_job=None,
            pending_audio_key=None,
        )
    if transcript is None:
        return session
    if not transcript.text.strip():
        # silence or only machine noise: do not feed an empty answer to the AI
        return repo.update_session(
            conn,
            session["id"],
            status="failed",
            error="We could not hear any speech. Please record again, closer to your mouth.",
            pending_job=None,
            pending_audio_key=None,
        )
    return _after_expert_turn(
        conn,
        session,
        text=transcript.text,
        audio_key=session["pending_audio_key"],
        language=interview_language(session["language"], transcript.language),
        pipeline=pipeline,
    )


def attach_photo(conn: Connection, session: dict, key: str, *, max_photos: int) -> dict:
    # Same rule as audio: never trust a key from the client, it must be in this session's folder.
    if not key.startswith(f"photos/{session['id']}/"):
        raise RuleViolation("photo key does not belong to this session")
    if key in session["photos"]:
        return session
    if len(session["photos"]) >= max_photos:
        raise RuleViolation(f"at most {max_photos} photos per card")
    return repo.update_session(conn, session["id"], photos=[*session["photos"], key])


def finish(conn: Connection, session: dict, user_id: str, *, pipeline: Pipeline) -> str:
    """Build the draft card from everything the expert said. Returns the new card id."""
    if session["expert_id"] != user_id:
        raise PermissionDenied("only the person being interviewed can finish")
    if session["status"] == "done":
        return str(session["card_id"])
    if session["status"] != "awaiting_answer":
        raise RuleViolation(f"session is {session['status']}; wait for the answer to be processed")
    expert_text = "\n".join(t["text"] for t in session["turns"] if t["who"] == "expert")
    if not expert_text.strip():
        raise RuleViolation("nothing recorded yet")

    machine = repo.get_machine(conn, session["machine_id"])
    transcript = "\n".join(_conversation(session["turns"]))
    card = pipeline.build_card(
        CardType(session["card_type"]), machine["name"], session["language"], transcript
    )
    card.language = session["language"]
    sources = [
        {"audio_key": t["audio_key"], "text": t["text"]}
        for t in session["turns"]
        if t["who"] == "expert" and t.get("audio_key")
    ]
    card_id = repo.insert_card(
        conn,
        machine_id=session["machine_id"],
        expert_id=session["expert_id"],
        card=card,
        sources=sources,
        photos=[{"key": k, "step": None} for k in session["photos"]],
    )
    repo.update_session(conn, session["id"], status="done", card_id=card_id)
    return card_id
