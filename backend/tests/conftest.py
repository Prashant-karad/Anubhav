"""API tests run against a real throwaway Postgres database (`anubhav_test`).

Why not mock the database? Our queries (joins, aggregates, JSONB) are the logic worth testing; a
mock would only prove we called the mock. Tests skip themselves if Postgres is not running.
"""

import os

import psycopg
import pytest
from fastapi.testclient import TestClient
from psycopg.rows import dict_row

from app import seed as seed_module
from app.db import apply_schema, get_conn
from app.deps import get_asr, get_pipeline, get_storage
from app.main import app
from tests.fakes import FakeASR, FakePipeline, FakeStorage

ADMIN_URL = os.environ.get(
    "TEST_ADMIN_DATABASE_URL", "postgresql://anubhav:anubhav@localhost:5432/postgres"
)
TEST_URL = ADMIN_URL.rsplit("/", 1)[0] + "/anubhav_test"


@pytest.fixture(scope="session")
def test_db():
    try:
        admin = psycopg.connect(ADMIN_URL, autocommit=True)
    except psycopg.OperationalError:
        pytest.skip("Postgres is not running (docker compose up -d db)")
    admin.execute("drop database if exists anubhav_test with (force)")
    admin.execute("create database anubhav_test")
    admin.close()
    with psycopg.connect(TEST_URL, autocommit=True) as conn:
        apply_schema(conn)
    return TEST_URL


@pytest.fixture
def client(test_db):
    """Fresh seed for every test, so tests cannot affect each other."""
    with psycopg.connect(test_db, row_factory=dict_row) as conn:
        conn.execute("truncate feedback, cards, machines, users cascade")
        seed_module.seed(conn)

    def override():
        with psycopg.connect(test_db, row_factory=dict_row) as conn:
            yield conn

    fake_storage, fake_asr, fake_pipeline = FakeStorage(), FakeASR(), FakePipeline()
    app.dependency_overrides[get_conn] = override
    app.dependency_overrides[get_storage] = lambda: fake_storage
    app.dependency_overrides[get_asr] = lambda: fake_asr
    app.dependency_overrides[get_pipeline] = lambda: fake_pipeline
    test_client = TestClient(app)  # no `with`: skips the lifespan that would need the real pool
    test_client.asr, test_client.pipeline = fake_asr, fake_pipeline
    yield test_client
    app.dependency_overrides.clear()


def as_user(user_id: str) -> dict[str, str]:
    return {"X-User-Id": user_id}
