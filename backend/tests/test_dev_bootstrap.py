import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from database import Base
from models import User
from auth import bootstrap_dev_field_team, verify_password


def _make_session():
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    return SessionLocal()


def test_bootstrap_dev_field_team_skipped_without_env(monkeypatch):
    monkeypatch.delenv("AQUA_BOOTSTRAP_FIELD_USER", raising=False)
    monkeypatch.delenv("AQUA_BOOTSTRAP_FIELD_PASSWORD", raising=False)
    monkeypatch.setenv("AQUA_ENV", "development")

    db = _make_session()
    bootstrap_dev_field_team(db)
    assert db.query(User).count() == 0


def test_bootstrap_dev_field_team_skipped_in_production(monkeypatch):
    monkeypatch.setenv("AQUA_ENV", "production")
    monkeypatch.setenv("AQUA_BOOTSTRAP_FIELD_USER", "field_prod")
    monkeypatch.setenv("AQUA_BOOTSTRAP_FIELD_PASSWORD", "SecretPass123!")

    db = _make_session()
    bootstrap_dev_field_team(db)
    assert db.query(User).count() == 0


def test_bootstrap_dev_field_team_creates_user_in_dev(monkeypatch):
    monkeypatch.setenv("AQUA_ENV", "development")
    monkeypatch.setenv("AQUA_BOOTSTRAP_FIELD_USER", "field_alpha")
    monkeypatch.setenv("AQUA_BOOTSTRAP_FIELD_PASSWORD", "FieldPass123!")
    monkeypatch.setenv("AQUA_BOOTSTRAP_FIELD_TEAM", "Team Alpha")

    db = _make_session()
    bootstrap_dev_field_team(db)

    user = db.query(User).filter(User.username == "field_alpha").first()
    assert user is not None
    assert user.role == "FIELD_TEAM"
    assert user.team_name == "Team Alpha"
    assert user.is_active is True
    assert verify_password("FieldPass123!", user.password_hash)


def test_bootstrap_initial_authority_reset_only_when_flagged(monkeypatch):
    from auth import bootstrap_initial_authority, hash_password

    db = _make_session()
    db.add(
        User(
            username="authority_admin",
            password_hash=hash_password("OldPassword123!"),
            role="AUTHORITY",
            team_name=None,
            is_active=True,
        )
    )
    db.commit()

    monkeypatch.setenv("AQUA_BOOTSTRAP_ADMIN_USER", "authority_admin")
    monkeypatch.setenv("AQUA_BOOTSTRAP_ADMIN_PASSWORD", "NewPassword123!")
    monkeypatch.delenv("AQUA_BOOTSTRAP_ADMIN_RESET", raising=False)
    bootstrap_initial_authority(db)

    user = db.query(User).filter(User.username == "authority_admin").first()
    assert verify_password("OldPassword123!", user.password_hash)

    monkeypatch.setenv("AQUA_BOOTSTRAP_ADMIN_RESET", "true")
    bootstrap_initial_authority(db)
    db.refresh(user)
    assert verify_password("NewPassword123!", user.password_hash)
