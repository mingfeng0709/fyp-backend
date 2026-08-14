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


# ============================================================
# Configuration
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
# Request / Response Schemas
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
# Model storage
# ============================================================

ml_models = {}


# ============================================================
# Load model once when FastAPI starts
# ============================================================

@asynccontextmanager
async def lifespan(app: FastAPI):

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

    yield

    ml_models.clear()

    if torch.cuda.is_available():
        torch.cuda.empty_cache()


# ============================================================
# FastAPI
# ============================================================

app = FastAPI(
    title="Hate Speech Detection API",
    description=(
        "RoBERTa-based binary hate speech classification API."
    ),
    version="1.0.0",
    lifespan=lifespan,
)


# ============================================================
# CORS
# ============================================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================================
# Health check
# ============================================================

@app.get("/")
def root():
    return {
        "message": "Hate Speech Detection API",
        "status": "running",
        "device": str(DEVICE),
    }


@app.get("/health")
def health():
    return {
        "status": "healthy",
        "model_loaded": (
            "model" in ml_models
            and "tokenizer" in ml_models
        ),
        "device": str(DEVICE),
    }


# ============================================================
# Prediction
# ============================================================

@app.post(
    "/predict",
    response_model=PredictionResponse,
)
def predict(
    request: PredictionRequest
):

    text = request.text.strip()

    if not text:
        raise HTTPException(
            status_code=400,
            detail="Text cannot be empty.",
        )

    tokenizer = ml_models["tokenizer"]
    model = ml_models["model"]

    # --------------------------------------------------------
    # Tokenize exactly as expected by RoBERTa
    # --------------------------------------------------------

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

    # --------------------------------------------------------
    # Inference
    # --------------------------------------------------------

    with torch.inference_mode():

        outputs = model(
            **encoded
        )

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

    # Your project label mapping:
    # 0 = NON_HATE
    # 1 = HATE

    label_names = {
        0: "NON_HATE",
        1: "HATE",
    }

    predicted_class = label_names[
        predicted_label
    ]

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