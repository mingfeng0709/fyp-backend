from sqlalchemy.orm import Session

from app.services.chat_service import create_message, get_or_create_chatroom
from app.services.user_service import create_user, get_user_by_email

DEMO_USERS = [
    ("alice@example.com", "password123"),
    ("bob@example.com", "password123"),
    ("charlie@example.com", "password123"),
]


def seed_demo_data(db: Session) -> None:
    users = []
    for email, password in DEMO_USERS:
        user = get_user_by_email(db, email)
        if not user:
            user = create_user(db, email, password)
        users.append(user)

    alice, bob, _ = users
    room = get_or_create_chatroom(db, alice, bob.id)
    if not room.messages:
        create_message(db, room.id, alice.id, "Hi Bob, this is a safe demo message.")
        create_message(db, room.id, bob.id, "Hi Alice, I can receive approved messages only.")
