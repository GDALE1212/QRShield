from __future__ import annotations

import cv2
import numpy as np


SAMPLE_CATEGORIES = (
    "clean",
    "distorted",
    "blurred",
    "occluded",
    "low_light",
    "real_world",
    "unreadable",
)


def make_qr_image(payload: str, scale: int = 8, border: int = 40) -> np.ndarray:
    encoder = cv2.QRCodeEncoder_create()
    code = encoder.encode(payload)
    upscaled = cv2.resize(
        code,
        None,
        fx=scale,
        fy=scale,
        interpolation=cv2.INTER_NEAREST,
    )

    return cv2.copyMakeBorder(
        upscaled,
        border,
        border,
        border,
        border,
        cv2.BORDER_CONSTANT,
        value=255,
    )


def apply_category(image: np.ndarray, category: str) -> np.ndarray:
    if category == "clean":
        return image.copy()

    if category == "blurred":
        return cv2.GaussianBlur(image, (9, 9), 0)

    if category == "distorted":
        height, width = image.shape[:2]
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
        return cv2.warpPerspective(
            image,
            matrix,
            (width, height),
            borderValue=255,
        )

    if category == "occluded":
        occluded = image.copy()
        height, width = occluded.shape[:2]
        cv2.rectangle(
            occluded,
            (width // 2 - 30, height // 2 - 30),
            (width // 2 + 30, height // 2 + 30),
            255,
            -1,
        )
        return occluded

    if category == "low_light":
        dimmed = image.astype(np.float32) * 0.35
        return np.clip(dimmed, 0, 255).astype(np.uint8)

    if category == "real_world":
        height, width = image.shape[:2]
        small = cv2.resize(
            image,
            None,
            fx=0.4,
            fy=0.4,
            interpolation=cv2.INTER_AREA,
        )
        restored = cv2.resize(
            small,
            (width, height),
            interpolation=cv2.INTER_CUBIC,
        )
        return cv2.GaussianBlur(restored, (3, 3), 0)

    if category == "unreadable":
        generator = np.random.default_rng(7)
        return generator.integers(180, 255, size=image.shape, dtype=np.uint8)

    raise ValueError(f"Unknown sample category: {category}")


def encode_png(image: np.ndarray) -> bytes:
    success, buffer = cv2.imencode(".png", image)
    if not success:
        raise ValueError("Could not encode the generated sample image")
    return buffer.tobytes()
