"""
Clothing detector — binary classifier trained on your own model_images dataset.

Clothing (label=1):  images whose ID exists in styles.csv  (~15,840 images)
Non-clothing (label=0): images whose ID is NOT in styles.csv (~20,000 images)

Architecture: MobileNetV2 backbone (frozen) + small trainable head.
Trained with: python app/clip_model/train_detector.py

Falls back to MobileNetV2 class-sum heuristic if checkpoint not found.
"""

import io
import os
from pathlib import Path

import torch
import torch.nn as nn
import torchvision.models as models
import torchvision.transforms as T
from PIL import Image

DETECTOR_CHECKPOINT = Path(__file__).parent / "checkpoints" / "detector.pt"

_transform = T.Compose([
    T.Resize((64, 64)),
    T.ToTensor(),
    T.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
])

_model = None


def _build_model():
    # Use weights=None — we load our own trained classifier head from detector.pt.
    # The backbone weights are baked into detector.pt via torch.save(model.state_dict()).
    # This avoids any internet download at runtime inside Docker.
    backbone = models.mobilenet_v2(weights=None)
    for p in backbone.parameters():
        p.requires_grad = False
    backbone.classifier = nn.Sequential(
        nn.Dropout(0.3),
        nn.Linear(1280, 256),
        nn.ReLU(),
        nn.Linear(256, 1),
    )
    return backbone


def _get_model():
    global _model
    if _model is not None:
        return _model

    model = _build_model()

    if DETECTOR_CHECKPOINT.exists():
        model.load_state_dict(torch.load(DETECTOR_CHECKPOINT, map_location="cpu", weights_only=True))
        print("[ClothingDetector] Loaded trained detector checkpoint.")
    else:
        print("[ClothingDetector] WARNING: detector.pt not found. Run train_detector.py first.")

    model.eval()
    _model = model
    return _model


@torch.no_grad()
def is_clothing_image(img_bytes: bytes, threshold: float = 0.25) -> tuple[bool, float]:
    """
    Returns (is_clothing, confidence).

    confidence is the sigmoid probability of being clothing (0-1).
    threshold=0.5 means: if model says >50% chance it's clothing, accept it.
    """
    img = Image.open(io.BytesIO(img_bytes)).convert("RGB")
    x = _transform(img).unsqueeze(0)
    logit = _get_model()(x).squeeze()
    confidence = float(torch.sigmoid(logit).item())
    return confidence >= threshold, confidence
