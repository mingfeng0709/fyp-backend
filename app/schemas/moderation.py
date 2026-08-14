from pydantic import BaseModel, Field


class ModerateRequest(BaseModel):
    text: str = Field(min_length=1)


class ModerateResponse(BaseModel):
    label: str
    confidence: float
    blocked: bool
    message: str
