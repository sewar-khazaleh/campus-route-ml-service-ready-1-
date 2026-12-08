"""Request / response models. FastAPI uses them to validate input
and to generate the docs at /docs."""

from pydantic import BaseModel, Field, field_validator


class PredictRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=1000, examples=["بدي اسجل مادة بس الشعبة مسكرة"])

    @field_validator("text")
    @classmethod
    def not_only_spaces(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("text must not be empty")
        return value.strip()


class DepartmentScore(BaseModel):
    department: str
    score: float


class PredictResponse(BaseModel):
    department: str
    department_name: str
    confidence: float
    needs_review: bool
    top_3: list[DepartmentScore]
    model_version: str


class HealthResponse(BaseModel):
    status: str
    model_loaded: bool
    model_version: str | None = None
