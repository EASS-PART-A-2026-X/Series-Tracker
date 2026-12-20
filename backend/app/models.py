from typing import Literal
from urllib.parse import urlsplit

from pydantic import ConfigDict, field_validator
from sqlmodel import Field, SQLModel

WatchStatus = Literal["Plan to Watch", "Watching", "Completed"]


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
