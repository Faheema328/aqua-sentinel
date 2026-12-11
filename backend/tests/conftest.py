import os
import sys
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from fastapi.testclient import TestClient

# Ensure backend/ is on sys.path
BACKEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

from database import Base, get_db
import models  # noqa: F401
from main import app


@pytest.fixture()
def test_db(tmp_path):
    """Create an isolated temporary SQLite database for each test."""
    db_file = tmp_path / "test_aqua_sentinel.db"
    engine = create_engine(f"sqlite:///{db_file}", connect_args={"check_same_thread": False})
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()
        app.dependency_overrides.clear()
        engine.dispose()


@pytest.fixture()
def client(test_db):
    """FastAPI TestClient backed by the isolated temporary SQLite database."""
    from rate_limit import rate_limiter

    rate_limiter.reset()
    with TestClient(app) as c:
        yield c


@pytest.fixture()
def authority_user(test_db):
    from models import User
    from auth import hash_password

    user = User(
        username="test_authority",
        password_hash=hash_password("StrongAuthPass!123"),
        role="AUTHORITY",
        team_name=None,
        is_active=True,
    )
    test_db.add(user)
    test_db.commit()
    test_db.refresh(user)
    return user


@pytest.fixture()
def authority_headers(authority_user):
    from auth import create_access_token

    token = create_access_token(authority_user)
    return {"Authorization": f"Bearer {token}"}
