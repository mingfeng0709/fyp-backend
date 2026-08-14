import os
import re
from pathlib import Path
from typing import Any

import torch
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

# Label mapping: 0 = NON_HATE, 1 = HATE
LABEL_NAMES = {
    0: "NON_HATE",
    1: "HATE",
}

# ============================================================
# Model loading (load once at module import)
# ============================================================

_print = print  # Keep reference to built-in print

def _print_once(message: str):
    """Print only once to avoid duplicate logs during module reload."""
    if not hasattr(_print_once, "_printed"):
        _print(f"[Detector] {message}")
        _print_once._printed = True

def _load_model():
    _print_once(f"Loading hate speech detection model from: {MODEL_PATH}")
    _print_once(f"Using device: {DEVICE}")
    
    tokenizer = AutoTokenizer.from_pretrained(MODEL_PATH, token=HF_TOKEN)
    model = (
        AutoModelForSequenceClassification
        .from_pretrained(MODEL_PATH, token=HF_TOKEN)
        .to(DEVICE)
    )
    model.eval()
    _print_once("Model loaded successfully.")
    return tokenizer, model

# Load model once when module is imported
try:
    tokenizer, model = _load_model()
    MODEL_LOADED = True
except Exception as e:
    _print(f"[Detector] ERROR: Failed to load model: {e}")
    _print("[Detector] Falling back to keyword-based detection.")
    MODEL_LOADED = False
    tokenizer = None
    model = None


# ============================================================
# Emoji detection (kept from original)
# ============================================================

EMOJI_PATTERN = re.compile(
    "["
    "\U0001F600-\U0001F64F"
    "\U0001F300-\U0001F5FF"
    "\U0001F680-\U0001F6FF"
    "\U0001F1E0-\U0001F1FF"
    "\U00002700-\U000027BF"
    "\U00002600-\U000026FF"
    "]+",
    flags=re.UNICODE,
)


def contains_emoji(text: str) -> bool:
    return bool(EMOJI_PATTERN.search(text))


# ============================================================
# ML-based prediction using the actual RoBERTa model
# ============================================================

def _predict_with_model(text: str) -> dict[str, Any]:
    """Run inference using the loaded RoBERTa model."""
    encoded = tokenizer(
        text,
        truncation=True,
        padding=True,
        max_length=MAX_SEQUENCE_LENGTH,
        return_tensors="pt",
    )
    encoded = {key: value.to(DEVICE) for key, value in encoded.items()}

    with torch.inference_mode():
        outputs = model(**encoded)
        probabilities = torch.softmax(outputs.logits, dim=-1)

    probabilities = probabilities[0].detach().cpu()
    predicted_label = int(torch.argmax(probabilities).item())
    confidence = float(probabilities[predicted_label].item())
    probability_hate = float(probabilities[1].item())

    predicted_class = LABEL_NAMES[predicted_label]
    blocked = predicted_class == "HATE"

    if blocked:
        return {
            "label": "hate_speech",
            "confidence": confidence,
            "blocked": True,
            "message": "Your message was detected as hate speech and has been blocked.",
        }
    else:
        return {
            "label": "normal",
            "confidence": confidence,
            "blocked": False,
            "message": "Message sent successfully.",
        }


# ============================================================
# Fallback keyword-based detection (if model fails to load)
# ============================================================

BLOCK_ALWAYS = {"blocked-demo", "dehumanize"}
NEGATIVE_TERMS = {"hate", "destroy", "attack"}
TARGET_TERMS = {
    "race",
    "religion",
    "gender",
    "ethnicity",
    "nationality",
    "disabled",
    "disability",
    "women",
    "men",
    "people",
    "transgender",
}
OFFENSIVE_TERMS = {"stupid", "idiot", "trash"}


def _predict_with_keywords(text: str) -> dict[str, Any]:
    """Fallback keyword-based detection if ML model is not available."""
    normalized = text.lower().strip()

    if any(term in normalized for term in BLOCK_ALWAYS):
        return {
            "label": "hate_speech",
            "confidence": 0.95,
            "blocked": True,
            "message": "Your message was detected as hate speech and has been blocked.",
        }

    has_negative = any(re.search(rf"\b{re.escape(term)}\b", normalized) for term in NEGATIVE_TERMS)
    has_target = any(re.search(rf"\b{re.escape(term)}\b", normalized) for term in TARGET_TERMS)
    if has_negative and has_target:
        return {
            "label": "hate_speech",
            "confidence": 0.91,
            "blocked": True,
            "message": "Your message was detected as hate speech and has been blocked.",
        }

    if any(re.search(rf"\b{re.escape(term)}\b", normalized) for term in OFFENSIVE_TERMS):
        return {
            "label": "offensive",
            "confidence": 0.72,
            "blocked": False,
            "message": "Message sent successfully, but the content may be offensive.",
        }

    return {
        "label": "normal",
        "confidence": 0.88,
        "blocked": False,
        "message": "Message sent successfully.",
    }


# ============================================================
# Main prediction function (used by the chat routes)
# ============================================================

def predict_hate_speech(text: str) -> dict[str, Any]:
    """Return a moderation decision using the RoBERTa model.
    
    If the ML model is loaded, it uses the model for prediction.
    Otherwise, it falls back to keyword-based detection.
    """
    if MODEL_LOADED and model is not None and tokenizer is not None:
        return _predict_with_model(text)
    else:
        return _predict_with_keywords(text)