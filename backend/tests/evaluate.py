from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Sequence

import cv2
import numpy as np

from app.services.content_classifier import classify_content
from app.services.qr_decoder import decode_qr_image
from app.services.url_analyzer import analyze_url
from tests.admin_scan import URL_CASES
from tests.qr_samples import SAMPLE_CATEGORIES, apply_category, encode_png, make_qr_image


REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DATASET_DIR = REPO_ROOT / "datasets"
DEFAULT_TILE_DIR = DEFAULT_DATASET_DIR / "tile_dataset"
IMAGE_PAYLOAD = "https://example.com/verify?user=test"
EXPECTED_RISK = {
    "valid_url": "low",
    "suspicious_url": "medium",
    "ip_based_url": "high",
    "url_shortener": "medium",
    "non_url": None,
    "invalid_url": None,
}
EXPECTED_CONTENT = {
    name: "text" if name in {"non_url", "invalid_url"} else "url"
    for name, _ in URL_CASES
}
RISK_LABELS = ("low", "medium", "high", "unscored")


def _round(value: float) -> float:
    return round(value, 4)


def _binary_counts(y_true: Sequence[bool], y_pred: Sequence[bool]) -> tuple[int, int, int, int]:
    tp = fp = tn = fn = 0
    for actual, predicted in zip(y_true, y_pred):
        if actual and predicted:
            tp += 1
        elif actual and not predicted:
            fn += 1
        elif not actual and predicted:
            fp += 1
        else:
            tn += 1
    return tp, fp, tn, fn


def binary_metrics(tp: int, fp: int, tn: int, fn: int) -> dict:
    total = tp + fp + tn + fn
    accuracy = (tp + tn) / total if total else 0.0
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    specificity = tn / (tn + fp) if tn + fp else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0

    return {
        "confusion_matrix": {"tp": tp, "fp": fp, "tn": tn, "fn": fn},
        "accuracy": _round(accuracy),
        "precision": _round(precision),
        "recall": _round(recall),
        "specificity": _round(specificity),
        "f1": _round(f1),
        "support": total,
    }


def multiclass_metrics(
    y_true: Sequence[str],
    y_pred: Sequence[str],
    labels: Sequence[str],
) -> dict:
    matrix = {
        actual: {predicted: 0 for predicted in labels}
        for actual in labels
    }

    for actual, predicted in zip(y_true, y_pred):
        if actual in matrix and predicted in matrix[actual]:
            matrix[actual][predicted] += 1

    per_class: dict[str, dict] = {}
    for label in labels:
        tp = matrix[label][label]
        fp = sum(matrix[other][label] for other in labels if other != label)
        fn = sum(matrix[label][other] for other in labels if other != label)
        support = sum(matrix[label].values())
        precision = tp / (tp + fp) if tp + fp else 0.0
        recall = tp / (tp + fn) if tp + fn else 0.0
        f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0

        per_class[label] = {
            "precision": _round(precision),
            "recall": _round(recall),
            "f1": _round(f1),
            "support": support,
        }

    total = sum(sum(row.values()) for row in matrix.values())
    correct = sum(matrix[label][label] for label in labels)
    macro_f1 = (
        sum(item["f1"] for item in per_class.values()) / len(per_class)
        if per_class
        else 0.0
    )
    weighted_f1 = (
        sum(item["f1"] * item["support"] for item in per_class.values()) / total
        if total
        else 0.0
    )

    return {
        "labels": list(labels),
        "confusion_matrix": matrix,
        "accuracy": _round(correct / total if total else 0.0),
        "macro_f1": _round(macro_f1),
        "weighted_f1": _round(weighted_f1),
        "per_class": per_class,
        "support": total,
    }


def _to_quad(points: object) -> np.ndarray | None:
    try:
        quad = np.asarray(points, dtype=np.float32)
    except (TypeError, ValueError):
        return None

    if quad.ndim == 3 and quad.shape[0] == 1 and quad.shape[1:] == (4, 2):
        quad = quad[0]

    if quad.shape != (4, 2):
        return None

    return np.ascontiguousarray(quad)


def polygon_iou(predicted: np.ndarray, expected: np.ndarray) -> float:
    predicted_quad = _to_quad(predicted)
    expected_quad = _to_quad(expected)

    if predicted_quad is None or expected_quad is None:
        return 0.0

    predicted_area = abs(float(cv2.contourArea(predicted_quad)))
    expected_area = abs(float(cv2.contourArea(expected_quad)))

    if predicted_area <= 0 or expected_area <= 0:
        return 0.0

    intersection, _ = cv2.intersectConvexConvex(
        np.ascontiguousarray(predicted_quad),
        np.ascontiguousarray(expected_quad),
    )
    union = predicted_area + expected_area - float(intersection)

    return _round(float(intersection) / union) if union > 0 else 0.0


def _symbol_quad(payload: str, category: str, scale: int = 8, border: int = 40) -> np.ndarray:
    code = cv2.QRCodeEncoder_create().encode(payload)
    quiet_zone_modules = 2
    inset = quiet_zone_modules * scale
    size = (int(code.shape[0]) - 2 * quiet_zone_modules) * scale
    width = int(code.shape[0]) * scale + 2 * border
    height = width
    start = border + inset

    quad = np.float32(
        [
            [start, start],
            [start + size - 1, start],
            [start + size - 1, start + size - 1],
            [start, start + size - 1],
        ]
    )

    if category == "distorted":
        source = np.float32(
            [[0, 0], [width - 1, 0], [width - 1, height - 1], [0, height - 1]]
        )
        destination = np.float32(
            [
                [25, 10],
                [width - 35, 30],
                [width - 10, height - 25],
                [10, height - 35],
            ]
        )
        matrix = cv2.getPerspectiveTransform(source, destination)
        quad = cv2.perspectiveTransform(quad.reshape(-1, 1, 2), matrix).reshape(-1, 2)

    return quad


def evaluate_images(payload: str = IMAGE_PAYLOAD) -> dict:
    detection_true: list[bool] = []
    detection_pred: list[bool] = []
    decode_true: list[bool] = []
    decode_pred: list[bool] = []
    ious: list[float] = []
    iou_by_category: dict[str, float] = {}
    cases: list[dict] = []

    base_image = make_qr_image(payload)

    for category in SAMPLE_CATEGORIES:
        image = apply_category(base_image, category)
        result = decode_qr_image(encode_png(image))
        expected_positive = category != "unreadable"

        detection_true.append(expected_positive)
        detection_pred.append(bool(result.detected))
        decode_true.append(expected_positive)
        decode_pred.append(bool(result.decoded and result.content == payload))

        iou: float | None = None
        if expected_positive and result.corner_points:
            expected_quad = _symbol_quad(payload, category)
            iou = max(
                (
                    polygon_iou(quad, expected_quad)
                    for quad in result.corner_points
                    if _to_quad(quad) is not None
                ),
                default=0.0,
            )
            ious.append(iou)
            iou_by_category[category] = iou

        cases.append(
            {
                "category": category,
                "expected_qr": expected_positive,
                "detected": bool(result.detected),
                "decoded": bool(result.decoded),
                "payload_match": bool(result.decoded and result.content == payload),
                "engine": result.engine,
                "preprocessing": result.preprocessing,
                "iou": iou,
            }
        )

    detection = binary_metrics(*_binary_counts(detection_true, detection_pred))
    decoding = binary_metrics(*_binary_counts(decode_true, decode_pred))

    return {
        "detection": detection,
        "payload_decoding": decoding,
        "localization_iou": {
            "mean": _round(sum(ious) / len(ious)) if ious else 0.0,
            "min": _round(min(ious)) if ious else 0.0,
            "max": _round(max(ious)) if ious else 0.0,
            "support": len(ious),
            "by_category": iou_by_category,
        },
        "cases": cases,
    }


def evaluate_urls() -> dict:
    content_true: list[str] = []
    content_pred: list[str] = []
    risk_true: list[str] = []
    risk_pred: list[str] = []
    flagged_true: list[bool] = []
    flagged_pred: list[bool] = []
    cases: list[dict] = []

    for case_name, value in URL_CASES:
        classification = classify_content(value)
        predicted_content = "url" if classification.is_url else "text"
        content_true.append(EXPECTED_CONTENT[case_name])
        content_pred.append(predicted_content)

        analysis = analyze_url(value) if classification.is_url else None
        predicted_risk = str(analysis["risk_level"]) if analysis else "unscored"
        expected_risk = EXPECTED_RISK[case_name]

        if expected_risk is not None:
            risk_true.append(expected_risk)
            risk_pred.append(predicted_risk)
            flagged_true.append(expected_risk in {"medium", "high"})
            flagged_pred.append(predicted_risk in {"medium", "high"})

        cases.append(
            {
                "case": case_name,
                "input": value,
                "expected_content": EXPECTED_CONTENT[case_name],
                "predicted_content": predicted_content,
                "expected_risk": expected_risk,
                "predicted_risk": predicted_risk if analysis else None,
                "risk_score": analysis["risk_score"] if analysis else None,
            }
        )

    content_binary = binary_metrics(
        *_binary_counts(
            [value == "url" for value in content_true],
            [value == "url" for value in content_pred],
        )
    )
    flagged = binary_metrics(*_binary_counts(flagged_true, flagged_pred))

    return {
        "content_type": content_binary,
        "risk_level": multiclass_metrics(risk_true, risk_pred, RISK_LABELS),
        "flagged_for_caution": flagged,
        "cases": cases,
    }


def dataset_inventory(root: Path) -> dict:
    files = [
        {
            "path": str(path.relative_to(root)).replace("\\", "/"),
            "bytes": path.stat().st_size,
        }
        for path in sorted(root.rglob("*"))
        if path.is_file()
    ]

    return {"file_count": len(files), "files": files}


def evaluate_multi_code_image(
    image_path: Path,
    expected_count: int,
    expected_payload: str,
) -> dict:
    result = decode_qr_image(image_path.read_bytes())
    decoded_values = result.decoded_values
    exact_matches = sum(1 for value in decoded_values if value == expected_payload)
    precision = exact_matches / len(decoded_values) if decoded_values else 0.0
    recall = exact_matches / expected_count if expected_count else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    count_accuracy = (
        1 - abs(result.detected_count - expected_count) / expected_count
        if expected_count
        else 0.0
    )
    count_recall = (
        result.detected_count / expected_count if expected_count else 0.0
    )
    missed_count = max(0, expected_count - result.detected_count)

    return {
        "image": str(image_path).replace("\\", "/"),
        "expected_count": expected_count,
        "detected_count": result.detected_count,
        "missed_count": missed_count,
        "count_accuracy": _round(max(0.0, min(1.0, count_accuracy))),
        "count_recall": _round(count_recall),
        "decoded_count": len(decoded_values),
        "exact_payload_matches": exact_matches,
        "payload_precision": _round(precision),
        "payload_recall": _round(recall),
        "payload_f1": _round(f1),
        "all_decoded_payloads_match": bool(decoded_values)
        and all(value == expected_payload for value in decoded_values),
        "engine": result.engine,
    }


def _tile_category(filename: str, mapping: dict[str, str]) -> str:
    prefix = filename.split("_", 1)[0]
    return mapping.get(prefix, "other")


def evaluate_tile_dataset(tile_dir: Path = DEFAULT_TILE_DIR) -> dict:
    labels_path = tile_dir / "labels.json"
    labels: dict = {}
    if labels_path.is_file():
        labels = json.loads(labels_path.read_text(encoding="utf-8"))

    expected_payload = str(
        labels.get("expected_payload", "https://example.com/qrshield-test")
    )
    category_map = {
        str(key): str(value)
        for key, value in labels.get("category_by_prefix", {}).items()
    }
    image_paths = sorted(tile_dir.glob("*.png"))

    if not image_paths:
        return {
            "directory": str(tile_dir).replace("\\", "/"),
            "skipped": True,
            "reason": "no PNG images found",
        }

    detection_pred: list[bool] = []
    decode_pred: list[bool] = []
    by_category: dict[str, dict[str, int]] = {}
    preprocessing_counts: dict[str, int] = {}
    cases: list[dict] = []

    for path in image_paths:
        image = cv2.imread(str(path))
        result = decode_qr_image(path.read_bytes())
        detected = bool(result.detected)
        payload_match = bool(result.decoded and result.content == expected_payload)
        category = _tile_category(path.name, category_map)
        preprocessing = result.preprocessing or "none"

        category_stats = by_category.setdefault(
            category, {"images": 0, "detected": 0, "decoded": 0}
        )
        category_stats["images"] += 1
        category_stats["detected"] += int(detected)
        category_stats["decoded"] += int(payload_match)
        preprocessing_counts[preprocessing] = preprocessing_counts.get(preprocessing, 0) + 1

        detection_pred.append(detected)
        decode_pred.append(payload_match)
        cases.append(
            {
                "image": path.name,
                "category": category,
                "size": f"{image.shape[1]}x{image.shape[0]}" if image is not None else None,
                "detected": detected,
                "decoded": bool(result.decoded),
                "payload_match": payload_match,
                "content": result.content,
                "engine": result.engine,
                "preprocessing": preprocessing,
            }
        )

    detection = binary_metrics(
        *_binary_counts([True] * len(image_paths), detection_pred)
    )
    decoding = binary_metrics(
        *_binary_counts([True] * len(image_paths), decode_pred)
    )
    detection["specificity"] = None
    decoding["specificity"] = None

    declared_count = labels.get("image_count")
    count_matches_label = declared_count is None or int(declared_count) == len(image_paths)

    return {
        "directory": str(tile_dir).replace("\\", "/"),
        "image_count": len(image_paths),
        "declared_image_count": declared_count,
        "count_matches_label": count_matches_label,
        "expected_payload": expected_payload,
        "negative_samples": int(labels.get("negative_samples", 0)),
        "bounding_boxes_provided": bool(labels.get("bounding_boxes_provided", False)),
        "iou_reported": False,
        "detection": detection,
        "payload_decoding": decoding,
        "by_category": by_category,
        "final_preprocessing_counts": preprocessing_counts,
        "cases": cases,
        "note": (
            "Every image contains a QR code, so FP/TN and specificity are not "
            "meaningful. IoU is not reported because no bounding-box labels were provided."
        ),
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Evaluate QRShield decoding, localization, and URL risk metrics",
    )
    parser.add_argument(
        "--dataset-dir",
        default=str(DEFAULT_DATASET_DIR),
        help="Directory containing dataset files and labels",
    )
    parser.add_argument(
        "--labels",
        default="qr_dataset.labels.json",
        help="Ground-truth JSON filename inside the dataset directory",
    )
    parser.add_argument(
        "--multi-image",
        default="qr_dataset.png",
        help="Existing multi-code QR image to evaluate",
    )
    parser.add_argument("--expected-count", type=int, default=19)
    parser.add_argument(
        "--expected-payload",
        default="https://example.com/qrshield-test",
    )
    parser.add_argument(
        "--tile-dir",
        default=str(DEFAULT_TILE_DIR),
        help="Directory containing individual tile QR images and labels",
    )
    parser.add_argument("--output", help="Optional path for the JSON report")
    args = parser.parse_args()

    dataset_dir = Path(args.dataset_dir)
    labels_path = dataset_dir / args.labels
    expected_count = args.expected_count
    expected_payload = args.expected_payload

    if labels_path.is_file():
        labels = json.loads(labels_path.read_text(encoding="utf-8"))
        expected_count = int(labels.get("expected_count", expected_count))
        expected_payload = str(labels.get("expected_payload", expected_payload))

    multi_image = dataset_dir / args.multi_image
    multi_code = (
        evaluate_multi_code_image(multi_image, expected_count, expected_payload)
        if multi_image.is_file()
        else {
            "image": str(multi_image).replace("\\", "/"),
            "skipped": True,
            "reason": "image not found",
        }
    )

    tile_dir = Path(args.tile_dir)
    tile_dataset = (
        evaluate_tile_dataset(tile_dir)
        if tile_dir.is_dir()
        else {
            "directory": str(tile_dir).replace("\\", "/"),
            "skipped": True,
            "reason": "directory not found",
        }
    )

    report = {
        "dataset": dataset_inventory(dataset_dir),
        "synthetic_images": evaluate_images(),
        "existing_multi_code_image": multi_code,
        "tile_dataset": tile_dataset,
        "url_content": evaluate_urls(),
    }

    text = json.dumps(report, indent=2, ensure_ascii=False)
    print(text)

    if args.output:
        output_path = Path(args.output)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(text + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
