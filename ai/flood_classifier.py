from __future__ import annotations

import io
import os
from functools import lru_cache

from PIL import Image, ImageStat

MODEL_NAME = os.getenv("FLOOD_MODEL", "prithivMLmods/Flood-Image-Detection")


@lru_cache(maxsize=1)
def _pipeline():
    from transformers import pipeline

    return pipeline("image-classification", model=MODEL_NAME)


def _demo_heuristic(image: Image.Image) -> dict:
    """Offline fallback for presentation continuity. This is NOT the AI model."""
    image = image.convert("RGB").resize((192, 192))
    stat = ImageStat.Stat(image)
    r, g, b = stat.mean
    # Water/flood scenes often skew blue/gray. This is intentionally simple and clearly labeled.
    water_signal = max(0.0, min(1.0, ((b - r) + (b - g) + 45) / 150))
    brightness = sum(stat.mean) / 3
    low_contrast_boost = 0.08 if brightness < 170 else 0.0
    confidence = max(0.52, min(0.86, 0.55 + 0.28 * water_signal + low_contrast_boost))
    flooded = water_signal > 0.28
    return {
        "label": "Flooded Scene" if flooded else "Non Flooded",
        "confidence": round(confidence, 4),
        "engine": "offline-demo-heuristic",
        "is_demo": True,
    }


def analyze_image(image_bytes: bytes, demo: bool) -> dict:
    image = Image.open(io.BytesIO(image_bytes)).convert("RGB")

    if demo:
        return _demo_heuristic(image)

    try:
        results = _pipeline()(image)
    except Exception as exc:
        raise RuntimeError(
            "LIVE AI model is unavailable. Install requirements-ai.txt and allow the model to download once, "
            "or switch to DEMO mode."
        ) from exc

    top = max(results, key=lambda x: float(x["score"]))
    return {
        "label": str(top["label"]),
        "confidence": round(float(top["score"]), 4),
        "engine": MODEL_NAME,
        "is_demo": False,
    }
