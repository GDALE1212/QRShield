from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import cv2

from app.routes.qr_scanner import process_scan_result
from app.services.content_classifier import classify_content
from app.services.qr_decoder import decode_qr_image
from app.services.url_analyzer import analyze_url
from tests.qr_samples import SAMPLE_CATEGORIES, apply_category, encode_png, make_qr_image


URL_CASES = (
    ("valid_url", "https://example.com"),
    ("suspicious_url", "https://example.com/login?next=verify"),
    ("ip_based_url", "http://192.168.1.10/verify"),
    ("url_shortener", "https://bit.ly/abc123"),
    ("non_url", "QRShield offline payload"),
    ("invalid_url", "not a url"),
)


def _emit(record: dict) -> None:
    print(json.dumps(record, ensure_ascii=False))


def _run_image_cases(output_dir: Path, payload: str) -> None:
    base_image = make_qr_image(payload)

    for category in SAMPLE_CATEGORIES:
        image = apply_category(base_image, category)
        category_dir = output_dir / category
        category_dir.mkdir(parents=True, exist_ok=True)
        sample_path = category_dir / "sample.png"

        if not cv2.imwrite(str(sample_path), image):
            raise RuntimeError(f"Could not write {sample_path}")

        started_at = time.perf_counter()
        decode_result = decode_qr_image(encode_png(image))
        scan_result = process_scan_result(
            decode_result,
            sample_path.name,
            started_at,
        )
        analysis = scan_result["analysis"]

        _emit(
            {
                "case_type": "qr_image",
                "category": category,
                "sample_file": str(sample_path),
                "detected": decode_result.detected,
                "decoded": decode_result.decoded,
                "engine": decode_result.engine,
                "preprocessing": decode_result.preprocessing,
                "content": decode_result.content,
                "content_type": scan_result["content_type"],
                "risk_score": analysis["risk_score"] if analysis else None,
                "risk_level": analysis["risk_level"] if analysis else None,
                "processing_time_ms": scan_result["processing_time_ms"],
                "attempts": decode_result.attempts,
            }
        )


def _run_url_cases() -> None:
    for case_name, value in URL_CASES:
        classification = classify_content(value)
        analysis = analyze_url(value) if classification.is_url else None

        _emit(
            {
                "case_type": "url_content",
                "category": case_name,
                "input": value,
                "content_type": classification.content_type,
                "is_url": classification.is_url,
                "analysis": analysis,
            }
        )


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate QR samples and record actual QRShield scan outcomes",
    )
    parser.add_argument(
        "--output-dir",
        default="datasets",
        help="Directory where generated sample images are written",
    )
    parser.add_argument(
        "--payload",
        default="https://example.com/verify?user=test",
        help="QR payload used for generated image samples",
    )
    parser.add_argument(
        "--skip-images",
        action="store_true",
        help="Only run the URL content cases",
    )
    args = parser.parse_args()

    if not args.skip_images:
        _run_image_cases(Path(args.output_dir), args.payload)

    _run_url_cases()


if __name__ == "__main__":
    main()
