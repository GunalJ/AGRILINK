"""Shared initialization and helper functions for the AgriLink Streamlit dashboard."""

import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from backend.app.database import SessionLocal, init_db
from backend.app.db_seed import seed_initial_data


def get_session():
    """Ensure DB schema and seed data exist, then return a SQLAlchemy session."""
    init_db()
    db = SessionLocal()
    seed_initial_data(db)
    return db
