import pytest
from fastapi.testclient import TestClient

from app.database import SessionLocal
from app.main import app
from app.seed import seed_db


@pytest.fixture
def client():
    seed_db()
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def db():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()

