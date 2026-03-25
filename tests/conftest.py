from __future__ import annotations

import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient


TEST_DB_PATH = Path("test_banking_assistant.db")

os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB_PATH.resolve().as_posix()}"
os.environ["SECRET_KEY"] = "test-secret-key"
os.environ["RAG_INDEX_PATH"] = "backend/rag/test_index"

from backend.core.config import get_settings

get_settings.cache_clear()

from backend.database.base import Base
from backend.database.session import engine
from backend.main import app
from backend.services.rag_service import rag_service


@pytest.fixture(autouse=True)
def reset_database():
  if TEST_DB_PATH.exists():
    engine.dispose()
    TEST_DB_PATH.unlink()
  Base.metadata.drop_all(bind=engine)
  Base.metadata.create_all(bind=engine)
  yield
  Base.metadata.drop_all(bind=engine)
  engine.dispose()
  if TEST_DB_PATH.exists():
    TEST_DB_PATH.unlink()


@pytest.fixture()
def client(monkeypatch: pytest.MonkeyPatch):
  monkeypatch.setattr(rag_service, "initialize", lambda force_rebuild=False: None)
  with TestClient(app) as test_client:
    yield test_client
