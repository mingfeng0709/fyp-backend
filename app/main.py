import os
from contextlib import asynccontextmanager
from pathlib import Path

import torch
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from transformers import (
    AutoModelForSequenceClassification,
    AutoTokenizer,
)

from app.config import settings
from app.database.session import Base, SessionLocal, engine
from app.models import ChatRoom, Message, ModerationLog, User  # noqa: F401 - ensure models are imported
from app.routes import auth, chatrooms, messages, moderation, users
from app.services.seed_service import seed_demo_data


# ============================================================
# ML Model Configuration
# ============================================================

MODEL_PATH = os.getenv("MODEL_PATH", "mf79/RoBERTa_binary_English_hate_speech_detection")
HF_TOKEN = os.getenv("HF_TOKEN")

MAX_SEQUENCE_LENGTH = 128

DEVICE = torch.device(
    "cuda"
    if torch.cuda.is_available()
    else "cpu"
)


# ============================================================
# ML Request / Response Schemas
# ============================================================

class PredictionRequest(BaseModel):
    text: str = Field(
        ...,
        min_length=1,
        description="Text to classify"
    )


class ClassProbabilities(BaseModel):
    non_hate: float
    hate: float


class PredictionResponse(BaseModel):
    text: str
    predicted_label: int
    predicted_class: str
    confidence: float
    probabilities: ClassProbabilities


# ============================================================
# ML Model storage
# ============================================================

ml_models = {}


# ============================================================
# Load model only when it is actually needed
# ============================================================

def load_ml_model():
    if "tokenizer" in ml_models and "model" in ml_models:
        return

    print(f"Loading model from: {MODEL_PATH}")
    print(f"Using device: {DEVICE}")

    try:
        tokenizer = AutoTokenizer.from_pretrained(MODEL_PATH, token=HF_TOKEN)
        model = (
            AutoModelForSequenceClassification
            .from_pretrained(MODEL_PATH, token=HF_TOKEN)
            .to(DEVICE)
        )
        model.eval()

        ml_models["tokenizer"] = tokenizer
        ml_models["model"] = model
        print("Model loaded successfully.")
    except Exception as exc:
        print(f"Warning: could not load model from {MODEL_PATH}: {exc}")
        print("Starting app in keyword fallback mode.")
        raise


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Create database tables in Supabase PostgreSQL.
    try:
        Base.metadata.create_all(bind=engine)
        print("Database tables are ready (Supabase PostgreSQL)")
    except Exception as e:
        # If tables already exist, or schema mismatch, log but don't crash
        print(f"Warning: Could not auto-create tables: {e}")
        print("If using Supabase, ensure the migration script (supabase_migration.sql) has been run in the Supabase SQL Editor.")

    # Seed demo data
    db = SessionLocal()
    try:
        seed_demo_data(db)
    finally:
        db.close()

    yield

    ml_models.clear()

    if torch.cuda.is_available():
        torch.cuda.empty_cache()


# ============================================================
# FastAPI App
# ============================================================

app = FastAPI(
    title="1-to-1 Chat Application with Hate Speech Detection",
    description="FYP prototype: React + FastAPI chat system with moderation before message delivery.",
    version="1.0.0",
    lifespan=lifespan,
)


# ============================================================
# CORS
# ============================================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_origin, "http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================================
# Include routers
# ============================================================

app.include_router(auth.router)
app.include_router(users.router)
app.include_router(chatrooms.router)
app.include_router(messages.router)
app.include_router(moderation.router)


# ============================================================
# Root endpoint
# ============================================================

@app.get("/")
def root():
    return {
        "message": "1-to-1 Chat Application with Hate Speech Detection API is running.",
        "docs": "/docs",
        "model_loaded": "model" in ml_models and "tokenizer" in ml_models,
    }


# ============================================================
# Health check
# ============================================================

@app.get("/health")
def health():
    return {
        "status": "healthy",
        "model_loaded": "model" in ml_models and "tokenizer" in ml_models,
        "device": str(DEVICE),
    }


# ============================================================
# ML Prediction endpoint
# ============================================================

@app.post(
    "/predict",
    response_model=PredictionResponse,
    tags=["ML Model"],
)
def predict(request: PredictionRequest):
    text = request.text.strip()

    if not text:
        raise HTTPException(
            status_code=400,
            detail="Text cannot be empty.",
        )

    if "tokenizer" not in ml_models or "model" not in ml_models:
        try:
            load_ml_model()
        except Exception as exc:
            raise HTTPException(
                status_code=503,
                detail=f"Model is not available right now: {exc}",
            ) from exc

    tokenizer = ml_models["tokenizer"]
    model = ml_models["model"]

    # Tokenize exactly as expected by RoBERTa
    encoded = tokenizer(
        text,
        truncation=True,
        padding=True,
        max_length=MAX_SEQUENCE_LENGTH,
        return_tensors="pt",
    )

    encoded = {
        key: value.to(DEVICE)
        for key, value in encoded.items()
    }

    # Inference
    with torch.inference_mode():
        outputs = model(**encoded)
        probabilities = torch.softmax(
            outputs.logits,
            dim=-1,
        )

    probabilities = (
        probabilities[0]
        .detach()
        .cpu()
    )

    predicted_label = int(
        torch.argmax(
            probabilities
        ).item()
    )

    confidence = float(
        probabilities[
            predicted_label
        ].item()
    )

    probability_non_hate = float(
        probabilities[0].item()
    )

    probability_hate = float(
        probabilities[1].item()
    )

    # Label mapping: 0 = NON_HATE, 1 = HATE
    label_names = {
        0: "NON_HATE",
        1: "HATE",
    }

    predicted_class = label_names[predicted_label]

    return PredictionResponse(
        text=text,
        predicted_label=predicted_label,
        predicted_class=predicted_class,
        confidence=confidence,
        probabilities=ClassProbabilities(
            non_hate=probability_non_hate,
            hate=probability_hate,
        ),
    )