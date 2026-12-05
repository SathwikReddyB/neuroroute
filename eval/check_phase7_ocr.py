"""Phase 7 live end-to-end check across 4 image types via FastAPI + Ollama."""

from __future__ import annotations

import tempfile
from pathlib import Path

from fastapi.testclient import TestClient

from app.api.main import create_app
from app.models.registry import build_registry
from eval.baselines import warmup_all_models
from tests.test_ocr import _make_blank_image, _make_photo_no_text, _make_text_image


def run_ocr_check() -> None:
    registry = build_registry()
    warmup_all_models(registry)
    app = create_app(registry=registry)
    client = TestClient(app)

    with tempfile.TemporaryDirectory(prefix="neuroroute_p7_") as d:
        tmp = Path(d)
        images = [
            (
                "clear_text",
                _make_text_image(tmp / "clear_text.png", "The capital of Portugal is Lisbon."),
                "Read the statement in the image and state the capital city.",
            ),
            (
                "math_image",
                _make_text_image(tmp / "math.png", "Calculate: (48 + 12) * 7 - 35"),
                "Solve the math expression shown in the image.",
            ),
            (
                "blank_image",
                _make_blank_image(tmp / "blank.png"),
                "What does this image say?",
            ),
            (
                "photo_no_text",
                _make_photo_no_text(tmp / "photo.png"),
                "Read any text in this photo.",
            ),
        ]

        print("=== Phase 7 Live OCR End-to-End Check ===")
        for label, path, prompt in images:
            with path.open("rb") as fh:
                resp = client.post(
                    "/query/image",
                    data={"text": prompt, "budget": "balanced"},
                    files={"file": (path.name, fh, "image/png")},
                )
            resp.raise_for_status()
            body = resp.json()
            tr = body["trace"]
            path_str = " -> ".join(f"{n['node_type']}:{n['target']}" for n in tr["nodes"])
            ocr_out = tr["results"][0]["output"] if tr["results"] else ""
            print(
                f"[{label}] ocr={ocr_out!r} | path=[{path_str}] | esc={tr['escalations']} | "
                f"conf={tr['final_confidence']} | low_conf={tr['low_confidence']} | "
                f"stop={tr['stop_reason']} | total={tr['total_latency_ms']}ms"
            )
            print(f"  answer={tr['final_answer']!r}")
            if body["warning"]:
                print(f"  warning={body['warning']!r}")
            if body["error_summary"]:
                print(f"  error_summary={body['error_summary']!r}")


if __name__ == "__main__":
    run_ocr_check()
