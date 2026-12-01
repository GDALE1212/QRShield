from __future__ import annotations

import unittest

import numpy as np
from fastapi.testclient import TestClient

from app.main import app
from tests.qr_samples import encode_png, make_qr_image


class TestScanWorkflow(unittest.TestCase):
    def setUp(self) -> None:
        self.client = TestClient(app)

    def test_scan_qr_endpoint_returns_metadata_and_analysis(self) -> None:
        payload = "https://example.com/verify?user=test"
        image_bytes = encode_png(make_qr_image(payload))

        response = self.client.post(
            "/api/scan-qr",
            files={"file": ("clean.png", image_bytes, "image/png")},
        )

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data["success"])
        self.assertEqual(data["succes"], data["success"])
        self.assertTrue(data["detected"])
        self.assertTrue(data["decoded"])
        self.assertEqual(data["content"], payload)
        self.assertEqual(data["content_type"], "url")
        self.assertTrue(data["is_url"])
        self.assertIsNotNone(data["analysis"])
        self.assertIsNotNone(data["engine"])
        self.assertIsNotNone(data["preprocessing"])
        self.assertIn("processing_time_ms", data)
        self.assertIn("attempts", data)

    def test_no_qr_response_includes_legacy_keys(self) -> None:
        blank = np.full((200, 200, 3), 255, dtype=np.uint8)

        response = self.client.post(
            "/api/scan-qr",
            files={"file": ("blank.png", encode_png(blank), "image/png")},
        )

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertFalse(data["success"])
        self.assertFalse(data["detected"])
        self.assertIsNone(data["content"])
        self.assertIsNone(data["analysis"])
        self.assertIsNone(data["analyis"])

    def test_cors_allows_ipv6_localhost_origin(self) -> None:
        response = self.client.options(
            "/api/scan-qr",
            headers={
                "Origin": "http://[::1]:5173",
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "content-type",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.headers.get("access-control-allow-origin"),
            "http://[::1]:5173",
        )

    def test_invalid_image_returns_400_with_detail(self) -> None:
        response = self.client.post(
            "/api/scan-qr",
            files={"file": ("bad.bin", b"not an image", "application/octet-stream")},
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("detail", response.json())

    def test_analyze_url_endpoint_uses_weighted_score(self) -> None:
        response = self.client.post(
            "/api/analyze-url",
            json={"url": "https://bit.ly/abc123"},
        )

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["risk_level"], "medium")
        self.assertGreaterEqual(data["risk_score"], 25)
        self.assertIn("recommended_action", data)


if __name__ == "__main__":
    unittest.main()
