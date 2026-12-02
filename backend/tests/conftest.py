"""Pytest fixtures providing an isolated SQLite database and temporary upload directory."""

import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

# Ensure backend/ is on sys.path
BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))


@pytest.fixture()
def client(tmp_path, monkeypatch):
    """Create an isolated FastAPI TestClient with fresh SQLite DB and uploads folder."""
    db_path = tmp_path / "test_resumex.db"
    upload_dir = tmp_path / "uploads"
    upload_dir.mkdir(parents=True, exist_ok=True)

    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_path.as_posix()}")
    monkeypatch.setenv("UPLOAD_DIR", str(upload_dir))
    monkeypatch.setenv("JWT_SECRET_KEY", "test-only-ephemeral-secret-key-for-pytest-suite-12345")

    from app.config import get_settings
    get_settings.cache_clear()

    # Rebuild engine/session with temporary test settings
    from sqlalchemy import create_engine, event
    from sqlalchemy.orm import sessionmaker
    import app.database as db_module

    test_engine = create_engine(
        f"sqlite:///{db_path.as_posix()}",
        connect_args={"check_same_thread": False},
        future=True,
    )

    @event.listens_for(test_engine, "connect")
    def _pragma(dbapi_connection, _rec):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    TestSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine, future=True)

    monkeypatch.setattr(db_module, "engine", test_engine)
    monkeypatch.setattr(db_module, "SessionLocal", TestSessionLocal)

    from app.database import Base
    from app.models import analysis, job, resume, user  # noqa: F401
    Base.metadata.create_all(bind=test_engine)

    from app.main import create_app

    app = create_app()

    def _override_get_db():
        session = TestSessionLocal()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[db_module.get_db] = _override_get_db

    with TestClient(app) as test_client:
        yield test_client

    test_engine.dispose()
    get_settings.cache_clear()
