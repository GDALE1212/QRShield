from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass

import cv2
import numpy as np

from app.config import CV_CONFIG, CvConfig


@dataclass(frozen=True)
class ImageCandidate:
    name: str
    image: np.ndarray
    description: str


def _to_grayscale(image: np.ndarray) -> np.ndarray:
    if image.ndim == 2:
        return image
    return cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)


def iter_image_candidates(
    image: np.ndarray,
    config: CvConfig = CV_CONFIG,
) -> Iterator[ImageCandidate]:
    yield ImageCandidate(
        name="original",
        image=image,
        description="Original decoded image without transformation",
    )

    gray = _to_grayscale(image)
    yield ImageCandidate(
        name="gray",
        image=gray,
        description="Grayscale conversion without contrast changes",
    )

    clahe = cv2.createCLAHE(
        clipLimit=config.clahe_clip_limit,
        tileGridSize=config.clahe_tile_grid,
    )
    contrast = clahe.apply(gray)
    yield ImageCandidate(
        name="clahe",
        image=contrast,
        description="Grayscale image with contrast-limited adaptive histogram equalization",
    )

    blurred = cv2.GaussianBlur(gray, config.gaussian_kernel, 0)
    yield ImageCandidate(
        name="gaussian_blur",
        image=blurred,
        description="Grayscale image with a small Gaussian blur",
    )

    _, otsu = cv2.threshold(
        contrast,
        0,
        255,
        cv2.THRESH_BINARY + cv2.THRESH_OTSU,
    )
    yield ImageCandidate(
        name="otsu",
        image=otsu,
        description="CLAHE image binarized with Otsu thresholding",
    )

    adaptive = cv2.adaptiveThreshold(
        gray,
        255,
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY,
        31,
        5,
    )
    yield ImageCandidate(
        name="adaptive_threshold",
        image=adaptive,
        description="Grayscale image binarized with adaptive thresholding",
    )

    height, width = gray.shape[:2]
    scale = min(2.0, 1600 / max(height, width))

    if scale > 1.05:
        enlarged = cv2.resize(
            gray,
            None,
            fx=scale,
            fy=scale,
            interpolation=cv2.INTER_CUBIC,
        )
        yield ImageCandidate(
            name="upscaled_gray",
            image=enlarged,
            description="Grayscale image enlarged to help small QR codes",
        )

    for ratio in (0.8, 0.6):
        crop_height = max(8, int(height * ratio))
        crop_width = max(8, int(width * ratio))
        top = (height - crop_height) // 2
        left = (width - crop_width) // 2
        crop = gray[top : top + crop_height, left : left + crop_width]
        crop_scale = min(2.5, max(1.0, 2000 / max(crop_height, crop_width)))
        crop = cv2.resize(
            crop,
            None,
            fx=crop_scale,
            fy=crop_scale,
            interpolation=cv2.INTER_CUBIC,
        )

        label = str(int(ratio * 100))
        yield ImageCandidate(
            name=f"center_crop_{label}",
            image=crop,
            description=f"Central {label}% of the frame, enlarged for small QR codes",
        )

        block_size = min(31, min(crop.shape[:2]) - 1)
        if block_size % 2 == 0:
            block_size -= 1
        block_size = max(3, block_size)
        crop_adaptive = cv2.adaptiveThreshold(
            crop,
            255,
            cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY,
            block_size,
            5,
        )
        yield ImageCandidate(
            name=f"center_crop_{label}_adaptive",
            image=crop_adaptive,
            description=f"Central {label}% of the frame with adaptive thresholding",
        )
