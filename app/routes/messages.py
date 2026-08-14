from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.auth.security import get_current_user
from app.database.session import get_db
from app.models.chatroom import ChatRoom
from app.models.user import User
from app.moderation.detector import contains_emoji, predict_hate_speech
from app.schemas.message import MessageCreate, MessageRead, SendMessageResponse
from app.services.chat_service import (
    create_message,
    create_moderation_log,
    list_approved_messages,
    user_can_access_chatroom,
)

router = APIRouter(prefix="/chatrooms/{chatroom_id}/messages", tags=["Messages"])


def get_accessible_room(db: Session, chatroom_id: int, user_id: int) -> ChatRoom:
    room = db.get(ChatRoom, chatroom_id)
    if not room or not user_can_access_chatroom(user_id, room):
        raise HTTPException(status_code=404, detail="Chat room not found or access denied.")
    return room


@router.get("", response_model=list[MessageRead])
def get_messages(chatroom_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    get_accessible_room(db, chatroom_id, current_user.id)
    return list_approved_messages(db, chatroom_id)


@router.post("", response_model=SendMessageResponse, status_code=status.HTTP_201_CREATED)
def send_message(
    chatroom_id: int,
    payload: MessageCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    get_accessible_room(db, chatroom_id, current_user.id)

    content = payload.content.strip()
    if not content:
        raise HTTPException(status_code=400, detail="Message cannot be empty.")
    if contains_emoji(content):
        raise HTTPException(status_code=400, detail="Emojis are not allowed. Please send text only.")

    moderation = predict_hate_speech(content)
    create_moderation_log(
        db,
        content=content,
        predicted_label=moderation["label"],
        confidence=moderation["confidence"],
        blocked=moderation["blocked"],
        sender_id=current_user.id,
        chatroom_id=chatroom_id,
    )

    if moderation["blocked"]:
        return {
            "label": moderation["label"],
            "confidence": moderation["confidence"],
            "blocked": True,
            "message": moderation["message"],
            "saved_message": None,
        }

    saved_message = create_message(db, chatroom_id, current_user.id, content, flagged=False)
    return {
        "label": moderation["label"],
        "confidence": moderation["confidence"],
        "blocked": False,
        "message": moderation["message"],
        "saved_message": saved_message,
    }
