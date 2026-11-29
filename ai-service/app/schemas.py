from pydantic import BaseModel, ConfigDict, Field


class ExtractRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    text: str = Field(min_length=1, max_length=5000)


class BenefitExtraction(BaseModel):
    """One benefit or eligibility item extracted from the user's text."""

    title: str = Field(min_length=1, max_length=200, description="Short benefit name")
    category: str = Field(
        min_length=1, max_length=100, description="Allowed benefit category"
    )
    min_age: int = Field(
        default=0, ge=0, le=120, description="Minimum eligible age in years; default 0"
    )
    description: str = Field(
        default="",
        max_length=2000,
        description="Concise summary of the benefit and eligibility rules",
    )
