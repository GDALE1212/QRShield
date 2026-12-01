from __future__ import annotations

import unittest

import cv2
import numpy as np

from app.services.qr_decoder import decode_qr_image
from tests.qr_samples import encode_png, make_qr_image


def make_webcam_like_jpeg(payload: str) -> bytes:
    qr = make_qr_image(payload, scale=6, border=20)
    size = int(qr.shape[1] * 0.5)
    small = cv2.resize(qr, (size, size), interpolation=cv2.INTER_AREA)
    rotation = cv2.getRotationMatrix2D(
        (size / 2, size / 2),
        8,
        1,
    )
    small = cv2.warpAffine(small, rotation, (size, size), borderValue=205)

    frame = np.full((720, 1280), 205, dtype=np.uint8)
    noise = np.random.default_rng(11).normal(0, 7, frame.shape)
    frame = np.clip(frame.astype(np.float32) + noise, 0, 255).astype(np.uint8)

    top = (frame.shape[0] - size) // 2
    left = (frame.shape[1] - size) // 2
    frame[top : top + size, left : left + size] = small
    frame = cv2.GaussianBlur(frame, (9, 9), 0)

    color = cv2.cvtColor(frame, cv2.COLOR_GRAY2BGR)
    success, buffer = cv2.imencode(
        ".jpg",
        color,
        [int(cv2.IMWRITE_JPEG_QUALITY), 85],
    )

    if not success:
        raise ValueError("Could not encode the webcam-like sample")

    return buffer.tobytes()


class TestQrDecoder(unittest.TestCase):
    def test_clean_qr_decodes_with_metadata(self) -> None:
        payload = "https://example.com/verify?user=test"
        image_bytes = encode_png(make_qr_image(payload))

        result = decode_qr_image(image_bytes)

        self.assertTrue(result.detected)
        self.assertTrue(result.decoded)
        self.assertEqual(result.content, payload)
        self.assertIn(result.engine, {"opencv", "zxing-cpp"})
        self.assertIsNotNone(result.preprocessing)
        self.assertGreater(result.detected_count, 0)
        self.assertTrue(result.corner_points)
        self.assertTrue(result.decoded_values)
        self.assertTrue(result.attempts)

    def test_webcam_like_jpeg_frame_decodes(self) -> None:
        payload = "https://example.com/qrshield-test"

        result = decode_qr_image(make_webcam_like_jpeg(payload))

        self.assertTrue(result.decoded)
        self.assertEqual(result.content, payload)
        self.assertEqual(result.engine, "zxing-cpp")
        self.assertTrue(result.attempts)

    def test_invalid_image_bytes_raise_value_error(self) -> None:
        with self.assertRaises(ValueError):
            decode_qr_image(b"not an image")

    def test_blank_image_is_not_reported_as_qr(self) -> None:
        blank = np.full((200, 200, 3), 255, dtype=np.uint8)

        result = decode_qr_image(encode_png(blank))

        self.assertFalse(result.detected)
        self.assertFalse(result.decoded)
        self.assertIsNone(result.content)
        self.assertIsNone(result.engine)


if __name__ == "__main__":
    unittest.main()
