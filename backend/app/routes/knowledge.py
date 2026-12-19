"""Read and review routes: users, machines, cards, approval, feedback, risk table."""

import uuid

from fastapi import APIRouter, Depends, HTTPException
from psycopg import Connection

from app import domain, repo
from app.api_models import (
    ApproveIn,
    CardOut,
    CardPhotoAttachIn,
    FeedbackIn,
    MachineOut,
    MediaOut,
    PhotoOut,
    PhotoUrlIn,
    RiskOut,
    SourceOut,
    UploadUrlOut,
    UserOut,
)
from app.db import get_conn
from app.deps import current_user, get_storage, require_role
from app.schemas import Card
from app.services.storage import Storage

router = APIRouter()

# Who may call what, declared once and reused (least privilege).
SUPERVISOR_ONLY = Depends(require_role("supervisor"))
HEAD_OR_SUPERVISOR = Depends(require_role("head", "supervisor"))


@router.get("/users", response_model=list[UserOut])
def users(conn: Connection = Depends(get_conn, scope="function")):
    """Used by the demo role switcher on the login screen (no auth by design)."""
    return repo.list_users(conn)


@router.get("/machines", response_model=list[MachineOut])
def machines(
    _: dict = Depends(current_user), conn: Connection = Depends(get_conn, scope="function")
):
    return repo.list_machines(conn)


@router.get("/machines/{machine_id}/cards", response_model=list[CardOut])
def machine_cards(
    machine_id: str,
    type: str | None = None,
    _: dict = Depends(current_user),
    conn: Connection = Depends(get_conn, scope="function"),
):
    if not repo.get_machine(conn, machine_id):
        raise HTTPException(404, "machine not found")
    return repo.list_cards(conn, machine_id, type)


@router.get("/cards", response_model=list[CardOut])
def cards(
    status: str | None = None,
    mine: bool = False,
    user: dict = Depends(current_user),
    conn: Connection = Depends(get_conn, scope="function"),
):
    """Review queue (`status=draft`) and 'my cards' (`mine=true`).

    Technicians may only see their own cards here; supervisors and the plant head see all.
    """
    if status not in (None, "draft", "verified"):
        raise domain.RuleViolation("status must be draft or verified")
    own_only = mine or user["role"] == "technician"
    return repo.list_cards_where(conn, status=status, expert_id=user["id"] if own_only else None)


@router.get("/cards/{card_id}", response_model=CardOut)
def card(
    card_id: str,
    _: dict = Depends(current_user),
    conn: Connection = Depends(get_conn, scope="function"),
):
    row = repo.get_card(conn, card_id)
    if not row:
        raise HTTPException(404, "card not found")
    return row


@router.get("/cards/{card_id}/media", response_model=MediaOut)
def card_media(
    card_id: str,
    _: dict = Depends(current_user),
    conn: Connection = Depends(get_conn, scope="function"),
    storage: Storage = Depends(get_storage),
):
    """Links to hear the expert's original voice and see their photos. Links expire in an hour,
    so the bucket itself stays private."""
    media = repo.get_card_media(conn, card_id)
    if not media:
        raise HTTPException(404, "card not found")
    return MediaOut(
        sources=[
            SourceOut(text=s["text"], url=storage.presign_download(s["audio_key"]))
            for s in media["sources"]
        ],
        photos=[
            PhotoOut(key=p["key"], url=storage.presign_download(p["key"]), step=p["step"])
            for p in repo.photo_entries(media["photos"])
        ],
    )


PHOTO_TYPES = {"image/jpeg": "jpg", "image/png": "png", "image/webp": "webp"}
MAX_CARD_PHOTOS = 12


def _editable_card(conn: Connection, card_id: str, user: dict) -> dict:
    row = repo.get_card(conn, card_id) if _is_uuid(card_id) else None
    if not row:
        raise HTTPException(404, "card not found")
    domain.check_can_manage_card_media(
        expert_id=row["expert_id"], editor=domain.Approver(id=user["id"], role=user["role"])
    )
    return row


def _is_uuid(value: str) -> bool:
    try:
        uuid.UUID(value)
    except ValueError:
        return False
    return True


@router.post("/cards/{card_id}/photo-url", response_model=UploadUrlOut)
def card_photo_url(
    card_id: str,
    payload: PhotoUrlIn,
    user: dict = Depends(current_user),
    conn: Connection = Depends(get_conn, scope="function"),
    storage: Storage = Depends(get_storage),
):
    """Add a photo to an existing card (for example a close-up of the part)."""
    _editable_card(conn, card_id, user)
    if payload.content_type not in PHOTO_TYPES:
        raise domain.RuleViolation(f"unsupported image type; use one of {sorted(PHOTO_TYPES)}")
    key = f"cardphotos/{card_id}/{uuid.uuid4().hex}.{PHOTO_TYPES[payload.content_type]}"
    return UploadUrlOut(key=key, url=storage.presign_upload(key, payload.content_type))


@router.post("/cards/{card_id}/photos", status_code=204)
def card_photo_attach(
    card_id: str,
    payload: CardPhotoAttachIn,
    user: dict = Depends(current_user),
    conn: Connection = Depends(get_conn, scope="function"),
):
    row = _editable_card(conn, card_id, user)
    if not payload.key.startswith(f"cardphotos/{card_id}/"):
        raise domain.RuleViolation("photo key does not belong to this card")
    steps = len(row["body"].get("steps", []))
    if payload.step is not None and not 0 <= payload.step < steps:
        raise domain.RuleViolation("that step does not exist")
    photos = repo.photo_entries(repo.get_card_media(conn, card_id)["photos"])
    if any(p["key"] == payload.key for p in photos):
        return
    if len(photos) >= MAX_CARD_PHOTOS:
        raise domain.RuleViolation(f"at most {MAX_CARD_PHOTOS} photos per card")
    repo.set_card_photos(conn, card_id, [*photos, {"key": payload.key, "step": payload.step}])


@router.delete("/cards/{card_id}/photos", status_code=204)
def card_photo_remove(
    card_id: str,
    key: str,
    user: dict = Depends(current_user),
    conn: Connection = Depends(get_conn, scope="function"),
):
    _editable_card(conn, card_id, user)
    photos = repo.photo_entries(repo.get_card_media(conn, card_id)["photos"])
    repo.set_card_photos(conn, card_id, [p for p in photos if p["key"] != key])


@router.patch("/cards/{card_id}", response_model=CardOut)
def edit_card(
    card_id: str,
    payload: Card,
    user: dict = Depends(current_user),
    conn: Connection = Depends(get_conn, scope="function"),
):
    """Correct a draft (wrong word, missing safety line, a wrong step) before it is checked."""
    row = repo.get_card(conn, card_id) if _is_uuid(card_id) else None
    if not row:
        raise HTTPException(404, "card not found")
    domain.check_can_edit_card(
        status=row["status"],
        expert_id=row["expert_id"],
        editor=domain.Approver(id=user["id"], role=user["role"]),
        card=payload,
    )
    payload.type = Card.model_validate(row["body"]).type  # the kind of card cannot be changed
    payload.language = row["language"]
    repo.update_draft_body(conn, card_id, payload)
    return repo.get_card(conn, card_id)


@router.delete("/cards/{card_id}", status_code=204)
def discard_card(
    card_id: str,
    user: dict = Depends(current_user),
    conn: Connection = Depends(get_conn, scope="function"),
):
    """Throw away a draft that is wrong. Verified cards stay: they carry a safety record."""
    row = repo.get_card(conn, card_id) if _is_uuid(card_id) else None
    if not row:
        raise HTTPException(404, "card not found")
    if row["status"] == "verified":
        raise domain.RuleViolation("a verified card cannot be deleted")
    domain.check_can_manage_card_media(
        expert_id=row["expert_id"], editor=domain.Approver(id=user["id"], role=user["role"])
    )
    repo.delete_card(conn, card_id)


@router.post("/cards/{card_id}/approve", response_model=CardOut)
def approve(
    card_id: str,
    payload: ApproveIn,
    user: dict = SUPERVISOR_ONLY,
    conn: Connection = Depends(get_conn, scope="function"),
):
    row = repo.get_card(conn, card_id)
    if not row:
        raise HTTPException(404, "card not found")
    final: Card = payload.edited or Card.model_validate(row["body"])
    domain.check_can_approve(
        status=row["status"],
        expert_id=row["expert_id"],
        approver=domain.Approver(id=user["id"], role=user["role"]),
        card=final,
        no_hazard_confirmed=payload.no_hazard_confirmed,
    )
    repo.approve_card(conn, card_id, user["id"], final)
    return repo.get_card(conn, card_id)


@router.post("/cards/{card_id}/feedback", status_code=204)
def feedback(
    card_id: str,
    payload: FeedbackIn,
    user: dict = Depends(current_user),
    conn: Connection = Depends(get_conn, scope="function"),
):
    row = repo.get_card(conn, card_id)
    if not row:
        raise HTTPException(404, "card not found")
    if row["status"] != "verified":
        # Only checked cards earn a success record; drafts are not trusted yet.
        raise domain.RuleViolation("feedback is only accepted on verified cards")
    repo.add_feedback(conn, card_id, user["id"], payload.worked)


@router.get("/risk", response_model=list[RiskOut])
def risk(_: dict = HEAD_OR_SUPERVISOR, conn: Connection = Depends(get_conn, scope="function")):
    leaving = repo.leaving_user_ids(conn)
    out = []
    for r in repo.risk_rows(conn):
        level = domain.risk_level(
            card_count=r["card_count"], expert_ids=r["expert_ids"], leaving_expert_ids=leaving
        )
        out.append(
            RiskOut(
                machine_id=r["id"],
                machine_name=r["name"],
                level=level,
                card_count=r["card_count"],
                experts=r["expert_names"],
                earliest_leaving=r["earliest_leaving"],
            )
        )
    order = {"red": 0, "gap": 1, "amber": 2, "green": 3}
    return sorted(out, key=lambda x: order[x.level])
