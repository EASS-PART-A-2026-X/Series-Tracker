import re
from datetime import UTC, datetime
from typing import Literal
from urllib.parse import urlsplit

from pydantic import ConfigDict, field_validator
from sqlmodel import Field, SQLModel

WatchStatus = Literal["Plan to Watch", "Watching", "Waiting", "Completed"]


def _utcnow() -> datetime:
    return datetime.now(UTC)


def _normalize_username(value: object) -> object:
    if isinstance(value, str):
        return value.strip().lower()
    return value


def _validate_image_url(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = value.strip()
    if not cleaned:
        return None
    if any(ch.isspace() for ch in cleaned):
        raise ValueError("image_url must be a valid http:// or https:// URL")
    parsed = urlsplit(cleaned)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ValueError("image_url must be a valid http:// or https:// URL")
    return cleaned


class User(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    username: str = Field(min_length=3, max_length=50, unique=True, index=True)
    password_hash: str = Field(max_length=255)
    created_at: datetime = Field(default_factory=_utcnow)


class UserSession(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id", index=True)
    token_hash: str = Field(max_length=64, unique=True, index=True)
    expires_at: datetime


class RegisterRequest(SQLModel):
    model_config = ConfigDict(extra="forbid")

    username: str = Field(min_length=3, max_length=50)
    password: str = Field(min_length=6, max_length=128)

    @field_validator("username", mode="before")
    @classmethod
    def normalize_username(cls, value: object) -> object:
        return _normalize_username(value)

    @field_validator("username")
    @classmethod
    def validate_username_chars(cls, value: str) -> str:
        if not re.fullmatch(r"[a-z0-9_.-]+", value):
            raise ValueError(
                "Username may only contain letters, numbers, dots, hyphens, and underscores"
            )
        return value


class LoginRequest(SQLModel):
    model_config = ConfigDict(extra="forbid")

    username: str = Field(min_length=1, max_length=50)
    password: str = Field(min_length=1, max_length=128)

    @field_validator("username", mode="before")
    @classmethod
    def normalize_username(cls, value: object) -> object:
        return _normalize_username(value)


class UserPublic(SQLModel):
    id: int
    username: str


class AuthResponse(SQLModel):
    token: str
    user: UserPublic


class SeriesBase(SQLModel):
    title: str = Field(min_length=1, max_length=200)
    genre: str = Field(min_length=1, max_length=100)
    season: int = Field(default=1, ge=0, le=500)
    episode: int = Field(default=0, ge=0, le=5000)
    status: str = Field(default="Watching", min_length=1, max_length=50)
    notes: str | None = Field(default=None, max_length=2000)
    image_url: str | None = Field(default=None, max_length=2048)


class Series(SeriesBase, table=True):
    id: int | None = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id", index=True)


class SeriesCreate(SeriesBase):
    """POST body. Unknown fields -> 422 instead of being silently ignored."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    status: WatchStatus = Field(default="Watching")

    @field_validator("image_url")
    @classmethod
    def validate_image_url(cls, value: str | None) -> str | None:
        return _validate_image_url(value)


class SeriesUpdate(SQLModel):
    """PATCH body: every field optional; send only what changes."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    title: str | None = Field(default=None, min_length=1, max_length=200)
    genre: str | None = Field(default=None, min_length=1, max_length=100)
    season: int | None = Field(default=None, ge=0, le=500)
    episode: int | None = Field(default=None, ge=0, le=5000)
    status: WatchStatus | None = Field(default=None)
    notes: str | None = Field(default=None, max_length=2000)
    image_url: str | None = Field(default=None, max_length=2048)

    @field_validator("image_url")
    @classmethod
    def validate_image_url(cls, value: str | None) -> str | None:
        return _validate_image_url(value)


class SeriesPublic(SeriesBase):
    """Response body: what clients see (always has an id)."""

    id: int


class FromTextRequest(SQLModel):
    """POST /from-text body: free text for the AI service to read."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    text: str = Field(min_length=1, max_length=5000)
