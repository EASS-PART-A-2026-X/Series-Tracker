"""Password hashing (stdlib scrypt) and revocable SHA-256 bearer sessions."""

import hashlib
import hmac
import secrets
from datetime import UTC, datetime, timedelta
from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlmodel import Session, select

from app import db
from app.models import User, UserSession

SCRYPT_N = 2**14
SCRYPT_R = 8
SCRYPT_P = 1
SCRYPT_DKLEN = 32
SESSION_TTL = timedelta(days=7)

_bearer_scheme = HTTPBearer(auto_error=False)


def utcnow() -> datetime:
    return datetime.now(UTC)


def hash_password(password: str) -> str:
    """Hash a password with a fresh 16-byte random salt using stdlib scrypt."""
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt,
        n=SCRYPT_N,
        r=SCRYPT_R,
        p=SCRYPT_P,
        dklen=SCRYPT_DKLEN,
    )
    return f"scrypt${SCRYPT_N}${SCRYPT_R}${SCRYPT_P}${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Verify a password against a stored scrypt hash in constant time."""
    parts = stored_hash.split("$")
    if len(parts) != 6 or parts[0] != "scrypt":
        return False
    try:
        n, r, p = int(parts[1]), int(parts[2]), int(parts[3])
        salt = bytes.fromhex(parts[4])
        expected = bytes.fromhex(parts[5])
    except ValueError:
        return False
    candidate = hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt,
        n=n,
        r=r,
        p=p,
        dklen=len(expected),
    )
    return hmac.compare_digest(candidate, expected)


# Dummy hash checked when a username does not exist to reduce timing side-channels.
DUMMY_PASSWORD_HASH = hash_password("dummy-timing-guard-password")


def hash_token(token: str) -> str:
    """Store only SHA-256 digests of opaque session tokens in SQLite."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def create_session(session: Session, user_id: int) -> str:
    """Create a revocable bearer session in SQLite and return the raw token once."""
    raw_token = secrets.token_urlsafe(32)
    row = UserSession(
        user_id=user_id,
        token_hash=hash_token(raw_token),
        expires_at=utcnow() + SESSION_TTL,
    )
    session.add(row)
    session.commit()
    return raw_token


def revoke_session(session: Session, raw_token: str) -> None:
    """Delete the matching session row so the bearer token is immediately invalid."""
    digest = hash_token(raw_token)
    row = session.exec(
        select(UserSession).where(UserSession.token_hash == digest)
    ).first()
    if row is not None:
        session.delete(row)
        session.commit()


def _unauthenticated() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Not authenticated",
        headers={"WWW-Authenticate": "Bearer"},
    )


def get_bearer_token(
    credentials: Annotated[
        HTTPAuthorizationCredentials | None, Depends(_bearer_scheme)
    ],
) -> str:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise _unauthenticated()
    token = credentials.credentials.strip()
    if not token:
        raise _unauthenticated()
    return token


def get_current_user(
    token: Annotated[str, Depends(get_bearer_token)],
    session: db.SessionDep,
) -> User:
    digest = hash_token(token)
    user_session = session.exec(
        select(UserSession).where(UserSession.token_hash == digest)
    ).first()
    if user_session is None:
        raise _unauthenticated()

    expires_at = user_session.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=UTC)
    if expires_at <= utcnow():
        session.delete(user_session)
        session.commit()
        raise _unauthenticated()

    user = session.get(User, user_session.user_id)
    if user is None:
        raise _unauthenticated()
    return user


BearerTokenDep = Annotated[str, Depends(get_bearer_token)]
CurrentUserDep = Annotated[User, Depends(get_current_user)]
