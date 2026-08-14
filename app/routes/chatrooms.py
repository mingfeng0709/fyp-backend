from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.auth.security import get_current_user
from app.database.session import get_db
from app.models.chatroom import ChatRoom
from app.models.user import User
from app.schemas.chatroom import ChatRoomCreate, ChatRoomRead
from app.services.chat_service import get_or_create_chatroom, list_user_chatrooms, user_can_access_chatroom

router = APIRouter(prefix="/chatrooms", tags=["Chat rooms"])


def build_chatroom_response(db: Session, room: ChatRoom, current_user_id: int) -> dict:
    other_user_id = room.user2_id if room.user1_id == current_user_id else room.user1_id
    other_user = db.get(User, other_user_id)
    return {
        "id": room.id,
        "user1_id": room.user1_id,
        "user2_id": room.user2_id,
        "created_at": room.created_at,
        "other_user": other_user,
    }


@router.get("", response_model=list[ChatRoomRead])
def list_chatrooms(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rooms = list_user_chatrooms(db, current_user.id)
    return [build_chatroom_response(db, room, current_user.id) for room in rooms]


@router.post("", response_model=ChatRoomRead, status_code=status.HTTP_201_CREATED)
def create_or_get_chatroom(payload: ChatRoomCreate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    target_user = db.get(User, payload.target_user_id)
    if not target_user:
        raise HTTPException(status_code=404, detail="Target user not found.")
    try:
        room = get_or_create_chatroom(db, current_user, target_user.id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return build_chatroom_response(db, room, current_user.id)


@router.get("/{chatroom_id}", response_model=ChatRoomRead)
def get_chatroom(chatroom_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    room = db.get(ChatRoom, chatroom_id)
    if not room or not user_can_access_chatroom(current_user.id, room):
        raise HTTPException(status_code=404, detail="Chat room not found.")
    return build_chatroom_response(db, room, current_user.id)
