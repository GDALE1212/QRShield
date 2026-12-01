from __future__ import annotations

import time
from dataclasses import dataclass, field

import cv2
import numpy as np

from app.config import CV_CONFIG, CvConfig
from app.services.image_preprocessor import iter_image_candidates

try:
    import zxingcpp
except ImportError:
    zxingcpp = None


ZXING_AVAILABLE = zxingcpp is not None


@dataclass
class QrDecodeResult:
    detected: bool
    decoded: bool
    content: str | None
    engine: str | None
    detected_by: str | None
    preprocessing: str | None
    corner_points: list[list[list[float]]] | None
    detected_count: int
    decoded_values: list[str]
    attempts: list[dict[str, object]] = field(default_factory=list)
    processing_time_ms: float = 0.0
    message: str | None = None

    def as_dict(self) -> dict[str, object]:
        return {
            "detected": self.detected,
            "decoded": self.decoded,
            "content": self.content,
            "engine": self.engine,
            "detected_by": self.detected_by,
            "preprocessing": self.preprocessing,
            "corner_points": self.corner_points,
            "detected_count": self.detected_count,
            "decoded_values": self.decoded_values,
            "attempts": self.attempts,
            "processing_time_ms": self.processing_time_ms,
            "message": self.message,
        }


def _load_image(image_bytes: bytes) -> np.ndarray:
    if not image_bytes:
        raise ValueError("The uploaded image is empty")

    image_array = np.frombuffer(image_bytes, dtype=np.uint8)
    image = cv2.imdecode(image_array, cv2.IMREAD_COLOR)

    if image is None:
        raise ValueError("The uploaded file is not a valid image")

    return image


def _serialize_quads(quads: object) -> list[list[list[float]]] | None:
    if quads is None:
        return None

    try:
        rounded = np.asarray(quads, dtype=float)
    except (TypeError, ValueError):
        return None

    if rounded.size == 0:
        return None

    if rounded.ndim == 2:
        rounded = rounded[np.newaxis, :, :]

    if rounded.ndim != 3 or rounded.shape[1:] != (4, 2):
        return None

    return [[[float(x), float(y)] for x, y in quad] for quad in rounded]


def _zxing_corners(barcode: object) -> list[list[list[float]]] | None:
    position = getattr(barcode, "position", None)
    if position is None:
        return None

    points: list[list[float]] = []
    for name in ("top_left", "top_right", "bottom_right", "bottom_left"):
        point = getattr(position, name, None)
        x = getattr(point, "x", None)
        y = getattr(point, "y", None)
        if x is None or y is None:
            return None
        points.append([float(x), float(y)])

    if len(points) != 4:
        return None

    return [points]


def _opencv_attempt(
    detector: cv2.QRCodeDetector,
    image: np.ndarray,
) -> tuple[list[list[list[float]]], list[str], list[list[list[float]]] | None]:
    found, quads = detector.detectMulti(image)

    if not found or quads is None or len(quads) == 0:
        return [], [], None

    serialized = _serialize_quads(quads) or []
    decoded_values: list[str] = []
    decoded_quad: list[list[list[float]]] | None = None

    for index, quad in enumerate(quads):
        text = ""

        try:
            result = detector.decode(image, quad)
            text = result[0] if isinstance(result, tuple) else str(result)
        except (cv2.error, TypeError, ValueError):
            text = ""

        if not text:
            try:
                result = detector.decodeCurved(image, quad)
                text = result[0] if isinstance(result, tuple) else str(result)
            except (cv2.error, TypeError, ValueError):
                text = ""

        if isinstance(text, str) and text.strip():
            decoded_values.append(text.strip())
            if decoded_quad is None and index < len(serialized):
                decoded_quad = [serialized[index]]

    return serialized, decoded_values, decoded_quad


def _zxing_attempt(
    image: np.ndarray,
) -> tuple[list[str], list[list[list[float]]] | None]:
    if zxingcpp is None:
        return [], None

    try:
        barcodes = zxingcpp.read_barcodes(
            np.ascontiguousarray(image),
            formats=zxingcpp.BarcodeFormat.QRCode,
            text_mode=zxingcpp.TextMode.HRI,
        )
    except (TypeError, ValueError, RuntimeError):
        return [], None

    values: list[str] = []
    corners: list[list[list[float]]] | None = None

    for barcode in barcodes:
        text = getattr(barcode, "text", "") or ""
        if isinstance(text, str) and text.strip():
            values.append(text.strip())
            if corners is None:
                corners = _zxing_corners(barcode)

    return values, corners


def _result(
    *,
    detected: bool,
    content: str | None,
    engine: str | None,
    detected_by: str | None,
    preprocessing: str | None,
    corner_points: list[list[list[float]]] | None,
    detected_count: int,
    decoded_values: list[str],
    attempts: list[dict[str, object]],
    started_at: float,
) -> QrDecodeResult:
    if content:
        message = "QR code decoded successfully."
    elif detected:
        message = "QR code was detected but its content could not be decoded."
    else:
        message = "No QR code was detected."

    return QrDecodeResult(
        detected=detected,
        decoded=content is not None,
        content=content,
        engine=engine,
        detected_by=detected_by,
        preprocessing=preprocessing,
        corner_points=corner_points,
        detected_count=detected_count,
        decoded_values=decoded_values,
        attempts=attempts,
        processing_time_ms=round((time.perf_counter() - started_at) * 1000, 2),
        message=message,
    )


def decode_qr_image(
    image_bytes: bytes,
    config: CvConfig = CV_CONFIG,
) -> QrDecodeResult:
    started_at = time.perf_counter()
    image = _load_image(image_bytes)
    detector = cv2.QRCodeDetector()
    attempts: list[dict[str, object]] = []
    first_detection: dict[str, object] | None = None
    max_detected = 0

    for candidate in iter_image_candidates(image, config):
        quads, decoded_values, decoded_quad = _opencv_attempt(
            detector,
            candidate.image,
        )

        attempts.append(
            {
                "preprocessing": candidate.name,
                "description": candidate.description,
                "decoder": "opencv",
                "detected_count": len(quads),
                "decoded_count": len(decoded_values),
                "successful": bool(decoded_values),
            }
        )

        if quads:
            max_detected = max(max_detected, len(quads))
            if first_detection is None:
                first_detection = {
                    "preprocessing": candidate.name,
                    "corner_points": quads,
                }

        if decoded_values:
            corners = decoded_quad or (
                first_detection["corner_points"]
                if first_detection is not None
                else None
            )
            return _result(
                detected=True,
                content=decoded_values[0],
                engine="opencv",
                detected_by="opencv",
                preprocessing=candidate.name,
                corner_points=corners,
                detected_count=max_detected,
                decoded_values=decoded_values,
                attempts=attempts,
                started_at=started_at,
            )

        zxing_values, zxing_corners = _zxing_attempt(candidate.image)
        if zxing_values:
            max_detected = max(max_detected, len(zxing_values))
        attempts.append(
            {
                "preprocessing": candidate.name,
                "description": candidate.description,
                "decoder": "zxing-cpp",
                "available": ZXING_AVAILABLE,
                "detected_count": len(zxing_values),
                "decoded_count": len(zxing_values),
                "successful": bool(zxing_values),
            }
        )

        if zxing_values:
            return _result(
                detected=True,
                content=zxing_values[0],
                engine="zxing-cpp",
                detected_by="zxing-cpp",
                preprocessing=candidate.name,
                corner_points=zxing_corners,
                detected_count=max(max_detected, len(zxing_values)),
                decoded_values=zxing_values,
                attempts=attempts,
                started_at=started_at,
            )

    detected = first_detection is not None
    return _result(
        detected=detected,
        content=None,
        engine=None,
        detected_by="opencv" if detected else None,
        preprocessing=(
            str(first_detection["preprocessing"]) if first_detection else None
        ),
        corner_points=(
            first_detection["corner_points"] if first_detection else None
        ),
        detected_count=max_detected,
        decoded_values=[],
        attempts=attempts,
        started_at=started_at,
    )


def decode_qr_content(image_bytes: bytes) -> str | None:
    return decode_qr_image(image_bytes).content
