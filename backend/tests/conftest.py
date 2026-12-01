"""Shared pytest fixtures for AgriLink unit and integration tests."""

import os
from pathlib import Path
import sys

import pytest

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

# Use isolated test SQLite database
TEST_DB_PATH = ROOT_DIR / "test_agrilink.db"
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB_PATH.as_posix()}"

from fastapi.testclient import TestClient  # noqa: E402
from backend.app.database import Base, SessionLocal, engine  # noqa: E402
from backend.app.db_seed import seed_initial_data  # noqa: E402
from backend.app.main import app  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def setup_test_db():
    """Initialize fresh test database once per test session."""
    if TEST_DB_PATH.exists():
        TEST_DB_PATH.unlink()
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_initial_data(db)
    finally:
        db.close()
    yield
    engine.dispose()
    if TEST_DB_PATH.exists():
        TEST_DB_PATH.unlink()


@pytest.fixture()
def client():
    """Return a FastAPI TestClient."""
    with TestClient(app) as c:
        yield c
