"""Database access: a connection pool and a FastAPI dependency that hands out connections."""

import os
from collections.abc import Iterator
from functools import lru_cache
from pathlib import Path

from psycopg import Connection
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

from app.config import get_settings

SCHEMA_FILE = Path(__file__).parent / "sql" / "schema.sql"


@lru_cache
def get_pool() -> ConnectionPool:
    # A pool reuses open connections; opening one per request is slow and exhausts the DB.
    # On Lambda each running copy serves one request at a time, so one connection is enough;
    # many copies x a big pool would exhaust a small hosted database.
    on_lambda = "AWS_LAMBDA_FUNCTION_NAME" in os.environ
    return ConnectionPool(
        get_settings().database_url,
        min_size=1,
        max_size=1 if on_lambda else 5,
        # a frozen Lambda can come back with dead connections: test one before handing it out
        check=ConnectionPool.check_connection,
        # needed by hosted poolers (Neon/pgbouncer) that reuse connections between clients
        kwargs={"row_factory": dict_row, "prepare_threshold": None},
    )


def get_conn() -> Iterator[Connection]:
    """One connection per request. The block commits on success and rolls back on error.

    Always injected with scope="function": the commit then happens BEFORE the response is sent.
    (Default scope commits after sending, so a client that immediately sends its next request
    could still see old data.)"""
    with get_pool().connection() as conn:
        yield conn


def apply_schema(conn: Connection) -> None:
    conn.execute(SCHEMA_FILE.read_text(encoding="utf-8"))
