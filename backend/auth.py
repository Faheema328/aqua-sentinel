import os
import secrets
import datetime
from typing import Optional, Callable
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

from database import get_db
from models import User

VALID_ROLES = {"CITIZEN", "AUTHORITY", "FIELD_TEAM"}
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.environ.get("AQUA_TOKEN_EXPIRE_MINUTES", "60"))

# Never hardcode a secret; use env var or ephemeral per-process secret
_EPHEMERAL_SECRET = secrets.token_urlsafe(32)


def get_jwt_secret() -> str:
    env = os.environ.get("AQUA_ENV", "development").lower()
    secret = os.environ.get("AQUA_JWT_SECRET")
    if env == "production":
        if not secret or len(secret) < 32:
            raise RuntimeError("AQUA_JWT_SECRET must be set (>= 32 chars) in production")
        return secret
    return secret or _EPHEMERAL_SECRET


_ph = PasswordHasher()
_bearer = HTTPBearer(auto_error=False)


def hash_password(plain_password: str) -> str:
    return _ph.hash(plain_password)


def verify_password(plain_password: str, password_hash: str) -> bool:
    try:
        return _ph.verify(password_hash, plain_password)
    except VerifyMismatchError:
        return False


def create_access_token(
    user: User,
    expires_delta: Optional[datetime.timedelta] = None,
) -> str:
    now = datetime.datetime.now(datetime.UTC)
    expire = now + (expires_delta or datetime.timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES))
    payload = {
        "sub": user.username,
        "role": user.role,
        "team_name": user.team_name,
        "iat": now,
        "exp": expire,
    }
    return jwt.encode(payload, get_jwt_secret(), algorithm=ALGORITHM)


def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(_bearer),
    db: Session = Depends(get_db),
) -> User:
    if not credentials or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing authentication token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    token = credentials.credentials
    try:
        payload = jwt.decode(token, get_jwt_secret(), algorithms=[ALGORITHM])
        username: Optional[str] = payload.get("sub")
        if not username:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")

    user = db.query(User).filter(User.username == username, User.is_active == True).first()  # noqa: E712
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found or inactive")
    return user


def require_roles(*allowed_roles: str) -> Callable:
    def _guard(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions for this operation",
            )
        return current_user

    return _guard


def bootstrap_initial_authority(db: Session) -> None:
    """Provision initial AUTHORITY user only when explicitly configured via env vars."""
    username = os.environ.get("AQUA_BOOTSTRAP_ADMIN_USER")
    password = os.environ.get("AQUA_BOOTSTRAP_ADMIN_PASSWORD")
    if not username or not password:
        return
    existing = db.query(User).filter(User.username == username).first()
    if not existing:
        db.add(
            User(
                username=username,
                password_hash=hash_password(password),
                role="AUTHORITY",
                team_name=None,
                is_active=True,
            )
        )
        db.commit()
    elif os.environ.get("AQUA_BOOTSTRAP_ADMIN_RESET", "").lower() == "true":
        if not verify_password(password, existing.password_hash) or existing.role != "AUTHORITY" or not existing.is_active:
            existing.password_hash = hash_password(password)
            existing.role = "AUTHORITY"
            existing.is_active = True
            db.commit()


def bootstrap_dev_field_team(db: Session) -> None:
    """Provision a dev-only FIELD_TEAM user when explicitly configured via env vars outside production."""
    if os.environ.get("AQUA_ENV", "development").lower() == "production":
        return
    username = os.environ.get("AQUA_BOOTSTRAP_FIELD_USER")
    password = os.environ.get("AQUA_BOOTSTRAP_FIELD_PASSWORD")
    if not username or not password:
        return
    team_name = os.environ.get("AQUA_BOOTSTRAP_FIELD_TEAM", "Team Alpha")
    existing = db.query(User).filter(User.username == username).first()
    if not existing:
        db.add(
            User(
                username=username,
                password_hash=hash_password(password),
                role="FIELD_TEAM",
                team_name=team_name,
                is_active=True,
            )
        )
        db.commit()
