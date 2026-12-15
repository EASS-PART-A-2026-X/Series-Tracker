from pydantic import BaseModel, ConfigDict, Field


class ExtractRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    text: str = Field(min_length=1, max_length=5000)


class SeriesExtraction(BaseModel):
    """One series item extracted from the user's text."""

    title: str = Field(min_length=1, max_length=200, description="Series title")
    genre: str = Field(min_length=1, max_length=100, description="Series genre")
    season: int = Field(default=1, ge=0, le=500, description="Season number")
    episode: int = Field(default=0, ge=0, le=5000, description="Episode number")
    status: str = Field(
        default="Watching", min_length=1, max_length=50, description="Watch status"
    )
    notes: str | None = Field(
        default=None, max_length=2000, description="Additional notes"
    )
