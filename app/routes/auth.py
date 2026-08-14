import re
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.auth.security import create_access_token, get_current_user, verify_password
from app.database.session import get_db
from app.models.user import User
from app.schemas.auth import LoginRequest, RegisterRequest, ResetPasswordRequest, TokenResponse
from app.schemas.user import UserRead
from app.services.user_service import create_user, get_user_by_email, update_password

router = APIRouter(prefix="/auth", tags=["Authentication"])

GENERIC_LOGIN_ERROR = "Error found in the login credentials. Please insert the correct credentials."


def validate_password(password: str) -> str | None:
    """Validate password strength. Returns error message if invalid, None if valid."""
    if len(password) < 8:
        return "Password must be at least 8 characters."
    if not re.search(r"\d", password):
        return "Password must contain at least one number."
    if not re.search(r"[A-Z]", password):
        return "Password must contain at least one uppercase letter."
    if not re.search(r"[a-z]", password):
        return "Password must contain at least one lowercase letter."
    return None


def validate_email(email: str) -> bool:
    """Basic email format validation."""
    pattern = r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"
    return bool(re.match(pattern, email))


@router.post("/register", response_model=UserRead, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    # Validate email format
    if not validate_email(payload.email):
        raise HTTPException(status_code=400, detail="Invalid email format.")
    
    # Validate password strength
    password_error = validate_password(payload.password)
    if password_error:
        raise HTTPException(status_code=400, detail=password_error)
    
    # Check if password matches confirm_password
    if hasattr(payload, 'confirm_password') and payload.password != payload.confirm_password:
        raise HTTPException(status_code=400, detail="Password and confirm password must match.")
    
    existing_user = get_user_by_email(db, payload.email)
    if existing_user:
        raise HTTPException(status_code=400, detail="Email is already registered.")
    return create_user(db, payload.email, payload.password)


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = get_user_by_email(db, payload.email)
    if not user or not verify_password(payload.password, user.password_hash):
        # Generic error, so the system does not reveal whether email or password is wrong.
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=GENERIC_LOGIN_ERROR)

    token = create_access_token(subject=str(user.id))
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {"id": user.id, "email": user.email, "created_at": user.created_at.isoformat()},
    }


@router.post("/logout")
def logout(current_user: User = Depends(get_current_user)):
    # JWT logout is handled on the frontend by deleting the stored token.
    return {"message": f"User {current_user.email} logged out successfully."}


@router.post("/reset-password")
def reset_password(payload: ResetPasswordRequest, db: Session = Depends(get_db)):
    user = get_user_by_email(db, payload.email)
    # Do not reveal whether the email exists.
    if not payload.new_password:
        return {"message": "If the email exists, a demo password reset link has been sent."}

    if user:
        update_password(db, user, payload.new_password)
    return {"message": "If the email exists, the password has been reset."}
