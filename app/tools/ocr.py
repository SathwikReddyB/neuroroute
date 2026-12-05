"""Local Tesseract OCR wrapper for extracting readable text from images."""

from __future__ import annotations

import re
import time
from pathlib import Path

import pytesseract
from PIL import Image, UnidentifiedImageError
from pydantic import BaseModel


_VALID_TOKEN_RE = re.compile(r"[A-Za-z]{2,}|\d+")


class OcrResult(BaseModel):
    """Structured result of running Tesseract OCR on an image file."""

    success: bool
    text: str = ""
    readable: bool = False
    mean_confidence: float = 0.0
    latency_ms: float = 0.0
    error: str | None = None


def extract_text_from_image(
    image_path: str | Path,
    *,
    min_confidence: float = 30.0,
) -> OcrResult:
    """Extract text via Tesseract and reject empty or unreadable images."""
    path = Path(image_path)
    started = time.perf_counter()

    if not path.exists() or not path.is_file():
        return OcrResult(
            success=False,
            readable=False,
            error=f"Image file not found: {path}",
        )

    try:
        with Image.open(path) as img:
            rgb = img.convert("RGB")
            raw_text = pytesseract.image_to_string(rgb)
            data = pytesseract.image_to_data(rgb, output_type=pytesseract.Output.DICT)
    except UnidentifiedImageError as exc:
        elapsed_ms = round((time.perf_counter() - started) * 1000.0, 2)
        return OcrResult(
            success=False,
            readable=False,
            latency_ms=elapsed_ms,
            error=f"Unreadable image file: {exc}",
        )
    except Exception as exc:
        elapsed_ms = round((time.perf_counter() - started) * 1000.0, 2)
        return OcrResult(
            success=False,
            readable=False,
            latency_ms=elapsed_ms,
            error=f"OCR failure ({type(exc).__name__}): {exc}",
        )

    elapsed_ms = round((time.perf_counter() - started) * 1000.0, 2)
    cleaned = raw_text.strip()

    confs: list[float] = []
    for tok, conf_raw in zip(data.get("text", []), data.get("conf", [])):
        if not str(tok).strip():
            continue
        try:
            conf_val = float(conf_raw)
        except (TypeError, ValueError):
            continue
        if conf_val >= 0:
            confs.append(conf_val)

    mean_conf = round(sum(confs) / len(confs), 2) if confs else 0.0
    alnum_count = sum(1 for ch in cleaned if ch.isalnum())
    valid_tokens = _VALID_TOKEN_RE.findall(cleaned)

    is_readable = bool(
        cleaned
        and alnum_count >= 2
        and valid_tokens
        and (not confs or mean_conf >= min_confidence)
    )

    if not is_readable:
        return OcrResult(
            success=False,
            text=cleaned,
            readable=False,
            mean_confidence=mean_conf,
            latency_ms=elapsed_ms,
            error="Empty or unreadable OCR output: no clear text found in image.",
        )

    return OcrResult(
        success=True,
        text=cleaned,
        readable=True,
        mean_confidence=mean_conf,
        latency_ms=elapsed_ms,
    )
