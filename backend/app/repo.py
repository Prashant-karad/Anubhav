"""All SQL lives here. Every value is passed as a parameter (%s), never formatted into the text."""

from psycopg import Connection
from psycopg.types.json import Jsonb

from app.schemas import Card

_CARD_SELECT = """
    select c.id, c.machine_id, c.type, c.status, c.language, c.body, c.created_at,
           c.verified_at, c.expert_id, e.name as expert_name, v.name as verified_by_name,
           count(f.id) filter (where f.worked) as worked,
           count(f.id) as uses,
           coalesce(bool_or(f.is_sample), false) as has_sample_feedback
    from cards c
    join users e on e.id = c.expert_id
    left join users v on v.id = c.verified_by
    left join feedback f on f.card_id = c.id
"""
_CARD_GROUP = " group by c.id, e.name, v.name"


def list_users(conn: Connection) -> list[dict]:
    return conn.execute(
        "select id, name, role, is_expert, leaving_date from users order by name"
    ).fetchall()


def get_user(conn: Connection, user_id: str) -> dict | None:
    return conn.execute("select * from users where id = %s", (user_id,)).fetchone()


def list_machines(conn: Connection) -> list[dict]:
    return conn.execute(
        """select m.id, m.name, m.model, m.location,
                  count(c.id) as card_count
           from machines m left join cards c on c.machine_id = m.id
           group by m.id order by m.id"""
    ).fetchall()


def get_machine(conn: Connection, machine_id: str) -> dict | None:
    return conn.execute("select * from machines where id = %s", (machine_id,)).fetchone()


def list_cards(conn: Connection, machine_id: str, card_type: str | None = None) -> list[dict]:
    sql = _CARD_SELECT + " where c.machine_id = %s"
    params: list = [machine_id]
    if card_type:
        sql += " and c.type = %s"
        params.append(card_type)
    # verified first, then most recent
    sql += _CARD_GROUP + " order by (c.status = 'verified') desc, c.created_at desc"
    return conn.execute(sql, params).fetchall()


def get_card(conn: Connection, card_id: str) -> dict | None:
    return conn.execute(_CARD_SELECT + " where c.id = %s" + _CARD_GROUP, (card_id,)).fetchone()


def insert_card(
    conn: Connection,
    *,
    machine_id: str,
    expert_id: str,
    card: Card,
    sources: list[dict] | None = None,
    photos: list[dict] | None = None,
) -> str:
    row = conn.execute(
        """insert into cards (machine_id, type, expert_id, language, body, sources, photos)
           values (%s, %s, %s, %s, %s, %s, %s) returning id""",
        (
            machine_id,
            card.type.value,
            expert_id,
            card.language,
            Jsonb(card.model_dump(mode="json")),
            Jsonb(sources or []),
            Jsonb(photos or []),
        ),
    ).fetchone()
    return str(row["id"])


def get_card_media(conn: Connection, card_id: str) -> dict | None:
    return conn.execute("select sources, photos from cards where id = %s", (card_id,)).fetchone()


def approve_card(conn: Connection, card_id: str, verifier_id: str, card: Card) -> None:
    conn.execute(
        """update cards set status = 'verified', verified_by = %s, verified_at = now(), body = %s
           where id = %s""",
        (verifier_id, Jsonb(card.model_dump(mode="json")), card_id),
    )


def add_feedback(conn: Connection, card_id: str, user_id: str, worked: bool) -> None:
    conn.execute(
        "insert into feedback (card_id, user_id, worked) values (%s, %s, %s)",
        (card_id, user_id, worked),
    )


def risk_rows(conn: Connection) -> list[dict]:
    """Per machine: who contributed and when they leave. The level is decided in domain.py."""
    return conn.execute(
        """select m.id, m.name,
                  count(c.id) as card_count,
                  coalesce(array_agg(distinct c.expert_id) filter (where c.id is not null), '{}')
                      as expert_ids,
                  coalesce(array_agg(distinct u.name) filter (where c.id is not null), '{}')
                      as expert_names,
                  min(u.leaving_date) filter (where c.id is not null) as earliest_leaving
           from machines m
           left join cards c on c.machine_id = m.id
           left join users u on u.id = c.expert_id
           group by m.id order by m.id"""
    ).fetchall()


def leaving_user_ids(conn: Connection) -> set[str]:
    rows = conn.execute("select id from users where leaving_date is not null").fetchall()
    return {r["id"] for r in rows}


# ---- interview sessions ----------------------------------------------------------------------

# Column names come from this fixed list (never from the client); values are still parameters.
_SESSION_FIELDS = {
    "language",
    "turns",
    "status",
    "pending_job",
    "pending_audio_key",
    "complete",
    "error",
    "card_id",
    "summary",
    "missing",
    "photos",
}


def create_session(
    conn: Connection, *, machine_id: str, card_type: str, expert_id: str, language: str
) -> dict:
    return conn.execute(
        "insert into sessions (machine_id, card_type, expert_id, language) "
        "values (%s, %s, %s, %s) returning *",
        (machine_id, card_type, expert_id, language),
    ).fetchone()


def get_session(conn: Connection, session_id: str) -> dict | None:
    return conn.execute("select * from sessions where id = %s", (session_id,)).fetchone()


def update_session(conn: Connection, session_id: str, **fields) -> dict:
    unknown = set(fields) - _SESSION_FIELDS
    if unknown:
        raise ValueError(f"cannot update session fields: {unknown}")
    values = [
        Jsonb(v) if k in {"turns", "missing", "photos", "summary"} else v for k, v in fields.items()
    ]
    assignments = ", ".join(f"{k} = %s" for k in fields)
    return conn.execute(
        f"update sessions set {assignments} where id = %s returning *",  # noqa: S608
        [*values, session_id],
    ).fetchone()


def search_candidates(conn: Connection, machine_id: str | None = None) -> list[dict]:
    """Verified cards only: workers must not be pointed at unchecked procedures.
    With no machine, searches every machine (the global search box)."""
    sql = "select id, machine_id, body from cards where status = 'verified'"
    params: list = []
    if machine_id:
        sql += " and machine_id = %s"
        params.append(machine_id)
    rows = conn.execute(sql, params).fetchall()
    return [
        {
            "card_id": str(r["id"]),
            "machine": r["machine_id"],
            "title": r["body"].get("title", ""),
            "title_en": r["body"].get("title_en", ""),
            "problem": r["body"].get("problem", ""),
            "cause": r["body"].get("cause", ""),
        }
        for r in rows
    ]


def list_cards_where(
    conn: Connection, *, status: str | None = None, expert_id: str | None = None
) -> list[dict]:
    """Cards across all machines (review queue, 'my cards'), newest first."""
    clauses, params = [], []
    if status:
        clauses.append("c.status = %s")
        params.append(status)
    if expert_id:
        clauses.append("c.expert_id = %s")
        params.append(expert_id)
    where = (" where " + " and ".join(clauses)) if clauses else ""
    return conn.execute(
        _CARD_SELECT + where + _CARD_GROUP + " order by c.created_at desc limit 100", params
    ).fetchall()


def photo_entries(raw: list) -> list[dict]:
    """Photos are stored as {key, step}. Older rows held bare keys; read both."""
    return [p if isinstance(p, dict) else {"key": p, "step": None} for p in raw]


def set_card_photos(conn: Connection, card_id: str, photos: list[dict]) -> None:
    conn.execute("update cards set photos = %s where id = %s", (Jsonb(photos), card_id))


def update_draft_body(conn: Connection, card_id: str, card: Card) -> None:
    conn.execute(
        "update cards set body = %s where id = %s",
        (Jsonb(card.model_dump(mode="json")), card_id),
    )


def delete_card(conn: Connection, card_id: str) -> None:
    conn.execute("update sessions set card_id = null where card_id = %s", (card_id,))
    conn.execute("delete from cards where id = %s", (card_id,))
