"""Phase 7 tests: Tesseract OCR extraction, blank/no-text guardrails, and /query/image."""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Sequence

import numpy as np
from fastapi.testclient import TestClient
from PIL import Image, ImageDraw, ImageFont

from app.api.main import create_app
from app.core.config import load_config
from app.core.models import BudgetMode, Query, StopReason, TaskType
from app.core.traces import TraceStore
from app.models.base import (
    BaseChatModel,
    BaseEmbeddingModel,
    EmbeddingResponse,
    ModelResponse,
)
from app.models.registry import ModelRegistry
from app.router.controller import NeuroRouteController
from app.tools.ocr import extract_text_from_image
from app.tools.retrieval import HybridRetriever


FONT_PATH = "/System/Library/Fonts/Supplemental/Arial.ttf"


def _make_text_image(path: Path, text: str) -> Path:
    img = Image.new("RGB", (820, 140), "white")
    font = (
        ImageFont.truetype(FONT_PATH, 34)
        if Path(FONT_PATH).exists()
        else ImageFont.load_default()
    )
    ImageDraw.Draw(img).text((24, 42), text, fill="black", font=font)
    img.save(path)
    return path


def _make_blank_image(path: Path) -> Path:
    Image.new("RGB", (500, 200), "white").save(path)
    return path


def _make_photo_no_text(path: Path) -> Path:
    rng = np.random.default_rng(7)
    arr = np.zeros((300, 500, 3), dtype=np.uint8)
    arr[:150, :, 0] = 80
    arr[:150, :, 1] = 140
    arr[:150, :, 2] = 220
    arr[150:, :, 0] = 45
    arr[150:, :, 1] = 110
    arr[150:, :, 2] = 55
    arr = np.clip(arr.astype(int) + rng.integers(-18, 19, size=arr.shape), 0, 255).astype(
        np.uint8
    )
    img = Image.fromarray(arr)
    dr = ImageDraw.Draw(img)
    dr.polygon([(0, 180), (140, 80), (280, 180)], fill=(90, 95, 110))
    dr.polygon([(200, 190), (350, 70), (500, 190)], fill=(75, 80, 95))
    dr.ellipse([(390, 30), (450, 90)], fill=(250, 220, 100))
    img.save(path)
    return path


class _FakeEmbed(BaseEmbeddingModel):
    model_key = "embeddings"
    model_name = "fake-embed"

    def embed(self, texts: Sequence[str]) -> EmbeddingResponse:
        vectors = []
        for t in texts:
            vec = [0.0] * 64
            for tok in t.lower().split():
                vec[int(hashlib.md5(tok.encode()).hexdigest(), 16) % 64] += 1.0
            vectors.append(vec)
        return EmbeddingResponse(
            model_key=self.model_key,
            model_name=self.model_name,
            embeddings=vectors,
            latency_ms=4.0,
            cost_units_estimate=0.5,
            success=True,
        )


class _FakeImageChat(BaseChatModel):
    def __init__(self, key: str) -> None:
        self.model_key = key
        self.model_name = f"fake-{key}"
        self.calls: list[str] = []

    def generate(
        self,
        prompt: str,
        *,
        system: str | None = None,
        temperature: float | None = None,
        seed: int | None = None,
        max_tokens: int | None = None,
    ) -> ModelResponse:
        self.calls.append(prompt)
        if "EXPR:" in (system or ""):
            return ModelResponse(
                model_key=self.model_key,
                model_name=self.model_name,
                text="EXPR: (48 + 12) * 7 - 35",
                total_tokens=15,
                latency_ms=10.0,
                inference_latency_ms=10.0,
                cost_units_estimate=15.0,
                success=True,
            )
        if "385" in prompt or "48 + 12" in prompt:
            ans = "FINAL: 385"
        else:
            ans = "FINAL: Lisbon"
        return ModelResponse(
            model_key=self.model_key,
            model_name=self.model_name,
            text=ans,
            total_tokens=20,
            latency_ms=15.0,
            inference_latency_ms=15.0,
            cost_units_estimate=20.0,
            success=True,
        )


def test_tesseract_ocr_on_all_four_image_types(tmp_path: Path) -> None:
    text_img = _make_text_image(tmp_path / "text.png", "The capital of Portugal is Lisbon.")
    r_text = extract_text_from_image(text_img)
    assert r_text.success is True
    assert r_text.readable is True
    assert "Lisbon" in r_text.text

    math_img = _make_text_image(tmp_path / "math.png", "Calculate: (48 + 12) * 7 - 35")
    r_math = extract_text_from_image(math_img)
    assert r_math.success is True
    assert r_math.readable is True
    assert "48" in r_math.text and "35" in r_math.text

    blank_img = _make_blank_image(tmp_path / "blank.png")
    r_blank = extract_text_from_image(blank_img)
    assert r_blank.success is False
    assert r_blank.readable is False
    assert "Empty or unreadable" in (r_blank.error or "")

    photo_img = _make_photo_no_text(tmp_path / "photo.png")
    r_photo = extract_text_from_image(photo_img)
    assert r_photo.success is False
    assert r_photo.readable is False
    assert "Empty or unreadable" in (r_photo.error or "")


def test_controller_and_api_handle_readable_and_unreadable_images(tmp_path: Path) -> None:
    cfg = load_config()
    small = _FakeImageChat("small")
    reg = ModelRegistry(config=cfg, chat_models={"small": small}, embeddings=_FakeEmbed())
    ret = HybridRetriever(reg.embeddings)
    ret.build_index()
    ctrl = NeuroRouteController(cfg, reg, ret)

    # 1. Clear text image
    text_img = _make_text_image(tmp_path / "text.png", "The capital of Portugal is Lisbon.")
    tr_text = ctrl.run(
        Query(text="Read the text and answer.", image_path=str(text_img), budget=BudgetMode.BALANCED)
    )
    assert tr_text.estimate.task_type == TaskType.IMAGE
    assert tr_text.low_confidence is False
    assert tr_text.stop_reason == StopReason.CONFIDENCE_MET
    assert "Lisbon" in tr_text.final_answer

    # 2. Math problem image -> calculator runs cleanly
    math_img = _make_text_image(tmp_path / "math.png", "Calculate: (48 + 12) * 7 - 35")
    tr_math = ctrl.run(
        Query(text="Solve the problem in the image.", image_path=str(math_img), budget=BudgetMode.BALANCED)
    )
    assert tr_math.low_confidence is False
    assert tr_math.stop_reason == StopReason.CONFIDENCE_MET
    assert "add_calculator" in tr_math.escalations
    assert "385" in tr_math.final_answer

    # 3 & 4. Blank & photo without text -> MUST NOT call model to guess; low_confidence warning
    calls_before = len(small.calls)
    app = create_app(
        config=cfg,
        registry=reg,
        retriever=ret,
        trace_store=TraceStore(tmp_path / "img_traces.db"),
    )
    client = TestClient(app)

    for img_path in (
        _make_blank_image(tmp_path / "blank.png"),
        _make_photo_no_text(tmp_path / "photo.png"),
    ):
        with img_path.open("rb") as fh:
            resp = client.post(
                "/query/image",
                data={"text": "Answer the image.", "budget": "balanced"},
                files={"file": (img_path.name, fh, "image/png")},
            )
        assert resp.status_code == 200
        body = resp.json()
        assert body["trace"]["final_answer"] == ""
        assert body["trace"]["low_confidence"] is True
        assert body["trace"]["has_errors"] is True
        assert body["warning"] is not None
        assert "Low confidence" in body["warning"]
        assert body["error_summary"] is not None

    assert len(small.calls) == calls_before, "Model must not run to guess on unreadable images"
