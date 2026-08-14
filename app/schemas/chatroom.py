from datetime import datetime

from pydantic import BaseModel

from app.schemas.user import UserRead


class ChatRoomCreate(BaseModel):
    target_user_id: int


class ChatRoomRead(BaseModel):
    id: int
    user1_id: int
    user2_id: int
    created_at: datetime
    other_user: UserRead | None = None

    model_config = {"from_attributes": True}
