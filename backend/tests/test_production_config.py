import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from auth import get_jwt_secret, hash_password
from database import Base
from main import get_allowed_origins
from models import User


def test_production_jwt_secret_fails_safely(monkeypatch):
    monkeypatch.setenv("AQUA_ENV", "production")
    monkeypatch.delenv("AQUA_JWT_SECRET", raising=False)
    with pytest.raises(RuntimeError):
        get_jwt_secret()

    monkeypatch.setenv("AQUA_JWT_SECRET", "too_short")
    with pytest.raises(RuntimeError):
        get_jwt_secret()

    monkeypatch.setenv("AQUA_JWT_SECRET", "A" * 32)
    assert get_jwt_secret() == "A" * 32


def test_production_cors_fails_closed(monkeypatch):
    monkeypatch.setenv("AQUA_ENV", "production")
    monkeypatch.delenv("ALLOWED_ORIGINS", raising=False)
    assert get_allowed_origins() == []

    monkeypatch.setenv("ALLOWED_ORIGINS", "https://app.aquasentinel.example")
    assert get_allowed_origins() == ["https://app.aquasentinel.example"]


def test_sqlite_persistence_across_restart(tmp_path):
    db_file = tmp_path / "persist_test.db"
    url = f"sqlite:///{db_file}"

    engine1 = create_engine(url, connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine1)
    Session1 = sessionmaker(bind=engine1)
    with Session1() as s1:
        s1.add(
            User(
                username="persist_admin",
                password_hash=hash_password("PersistPass!123"),
                role="AUTHORITY",
                is_active=True,
            )
        )
        s1.commit()
    engine1.dispose()

    # Simulate restart with new engine/session
    engine2 = create_engine(url, connect_args={"check_same_thread": False})
    Session2 = sessionmaker(bind=engine2)
    with Session2() as s2:
        u = s2.query(User).filter(User.username == "persist_admin").first()
        assert u is not None
        assert u.role == "AUTHORITY"
    engine2.dispose()
