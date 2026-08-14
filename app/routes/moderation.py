from fastapi import APIRouter, Depends, HTTPException

from app.auth.security import get_current_user
from app.models.user import User
from app.moderation.detector import contains_emoji, predict_hate_speech
from app.schemas.moderation import ModerateRequest, ModerateResponse

router = APIRouter(prefix="/moderate", tags=["Moderation"])


@router.post("", response_model=ModerateResponse)
def moderate(payload: ModerateRequest, current_user: User = Depends(get_current_user)):
    text = payload.text.strip()
    if not text:
        raise HTTPException(status_code=400, detail="Text cannot be empty.")
    if contains_emoji(text):
        raise HTTPException(status_code=400, detail="Emojis are not allowed. Please send text only.")
    return predict_hate_speech(text)
