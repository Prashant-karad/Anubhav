"""Who is calling? Kept in one place so real login (Cognito) later replaces only this file.

Hackathon mode: the client sends `X-User-Id`. This is identification, not security, and is only
acceptable for a demo with seeded users. Authorization (what each role may do) is still enforced
on the server, so swapping in real tokens changes who we *believe*, not what each role can do.
"""

from collections.abc import Callable
from functools import lru_cache

from fastapi import Depends, Header, HTTPException
from psycopg import Connection

from app import repo
from app.db import get_conn
from app.services.asr import ASR, make_asr
from app.services.pipeline import Pipeline
from app.services.storage import Storage, make_storage
from app.services.tts import TTS, make_tts


def current_user(
    x_user_id: str | None = Header(default=None),
    conn: Connection = Depends(get_conn, scope="function"),
) -> dict:
    if not x_user_id:
        raise HTTPException(401, "missing X-User-Id header")
    user = repo.get_user(conn, x_user_id)
    if not user:
        raise HTTPException(401, "unknown user")
    return user


def require_role(*roles: str) -> Callable[..., dict]:
    """Dependency factory: `Depends(require_role("head", "supervisor"))`."""

    def check(user: dict = Depends(current_user)) -> dict:
        if user["role"] not in roles:
            raise HTTPException(403, f"requires role: {', '.join(roles)}")
        return user

    return check


# ---- AWS-backed services -----------------------------------------------------------------
# Routes ask for these through Depends(). Tests replace them with fakes (dependency injection),
# so the whole API can be tested without AWS and without paying for it.


@lru_cache
def get_storage() -> Storage:
    return make_storage()


@lru_cache
def get_asr() -> ASR:
    return make_asr()


@lru_cache
def get_pipeline() -> Pipeline:
    return Pipeline()


@lru_cache
def get_tts() -> TTS:
    return make_tts()
