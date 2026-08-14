from sqlalchemy import or_, select
from sqlalchemy.orm import Session, joinedload

from app.models.chatroom import ChatRoom
from app.models.message import Message
from app.models.moderation_log import ModerationLog
from app.models.user import User


def normalize_pair(user_a_id: int, user_b_id: int) -> tuple[int, int]:
    if user_a_id == user_b_id:
        raise ValueError("You cannot create a chat room with yourself.")
    return tuple(sorted((user_a_id, user_b_id)))


def user_can_access_chatroom(user_id: int, room: ChatRoom) -> bool:
    return room.user1_id == user_id or room.user2_id == user_id


def get_or_create_chatroom(db: Session, current_user: User, target_user_id: int) -> ChatRoom:
    user1_id, user2_id = normalize_pair(current_user.id, target_user_id)
    room = db.scalar(
        select(ChatRoom).where(ChatRoom.user1_id == user1_id, ChatRoom.user2_id == user2_id)
    )
    if room:
        return room

    room = ChatRoom(user1_id=user1_id, user2_id=user2_id)
    db.add(room)
    db.commit()
    db.refresh(room)
    return room


def list_user_chatrooms(db: Session, user_id: int) -> list[ChatRoom]:
    return list(
        db.scalars(
            select(ChatRoom)
            .where(or_(ChatRoom.user1_id == user_id, ChatRoom.user2_id == user_id))
            .order_by(ChatRoom.created_at.desc())
        )
    )


def list_approved_messages(db: Session, room_id: int) -> list[Message]:
    return list(
        db.scalars(
            select(Message)
            .options(joinedload(Message.sender))
            .where(Message.chatroom_id == room_id, Message.flagged.is_(False))
            .order_by(Message.created_at.asc())
        )
    )


def create_message(db: Session, room_id: int, sender_id: int, content: str, flagged: bool = False) -> Message:
    message = Message(content=content, flagged=flagged, chatroom_id=room_id, sender_id=sender_id)
    db.add(message)
    db.commit()
    db.refresh(message)
    return message


def create_moderation_log(
    db: Session,
    *,
    content: str,
    predicted_label: str,
    confidence: float,
    blocked: bool,
    sender_id: int,
    chatroom_id: int | None,
) -> ModerationLog:
    log = ModerationLog(
        message_content=content,
        predicted_label=predicted_label,
        confidence_score=confidence,
        blocked=blocked,
        sender_id=sender_id,
        chatroom_id=chatroom_id,
    )
    db.add(log)
    db.commit()
    db.refresh(log)
    return log
