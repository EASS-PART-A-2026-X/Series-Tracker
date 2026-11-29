from pydantic import ConfigDict
from sqlmodel import Field, SQLModel


class BenefitBase(SQLModel):
    """Fields shared by every benefit schema."""

    title: str = Field(min_length=1, max_length=200, index=True)
    category: str = Field(default="כללי", min_length=1, max_length=50)
    min_age: int = Field(default=0, ge=0, le=120)
    description: str = Field(default="", max_length=1000)


class Benefit(BenefitBase, table=True):
    """The database table."""

    id: int | None = Field(default=None, primary_key=True)


class BenefitCreate(BenefitBase):
    """POST body. Unknown fields -> 422 instead of being silently ignored."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class BenefitUpdate(SQLModel):
    """PATCH body: every field optional; send only what changes."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    title: str | None = Field(default=None, min_length=1, max_length=200)
    category: str | None = Field(default=None, min_length=1, max_length=50)
    min_age: int | None = Field(default=None, ge=0, le=120)
    description: str | None = Field(default=None, max_length=1000)


class BenefitPublic(BenefitBase):
    """Response body: what clients see (always has an id)."""

    id: int


class FromTextRequest(SQLModel):
    """POST /from-text body: free text for the AI service to read."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    text: str = Field(min_length=1, max_length=5000)
