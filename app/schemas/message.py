from datetime import datetime

from pydantic import BaseModel, Field

from app.schemas.user import UserRead


class MessageCreate(BaseModel):
    content: str = Field(min_length=1, max_length=2000)


class MessageRead(BaseModel):
    id: int
    content: str
    flagged: bool
    created_at: datetime
    chatroom_id: int
    sender_id: int
    sender: UserRead | None = None

    model_config = {"from_attributes": True}


class SendMessageResponse(BaseModel):
    label: str
    confidence: float
    blocked: bool
    message: str
    saved_message: MessageRead | None = None
