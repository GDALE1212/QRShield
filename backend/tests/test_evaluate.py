from __future__ import annotations

import unittest

import numpy as np

from tests.evaluate import _tile_category, binary_metrics, multiclass_metrics, polygon_iou


class TestEvaluate(unittest.TestCase):
    def test_binary_metrics(self) -> None:
        metrics = binary_metrics(8, 1, 10, 1)

        self.assertEqual(metrics["confusion_matrix"], {"tp": 8, "fp": 1, "tn": 10, "fn": 1})
        self.assertAlmostEqual(metrics["accuracy"], 0.9)
        self.assertAlmostEqual(metrics["precision"], 8 / 9, places=4)
        self.assertAlmostEqual(metrics["recall"], 8 / 9, places=4)

    def test_multiclass_metrics(self) -> None:
        metrics = multiclass_metrics(
            ["low", "medium", "high"],
            ["low", "medium", "medium"],
            ["low", "medium", "high"],
        )

        self.assertAlmostEqual(metrics["accuracy"], 2 / 3, places=4)
        self.assertEqual(metrics["confusion_matrix"]["medium"]["high"], 0)
        self.assertEqual(metrics["confusion_matrix"]["high"]["medium"], 1)

    def test_polygon_iou(self) -> None:
        quad = np.float32([[0, 0], [10, 0], [10, 10], [0, 10]])
        other = np.float32([[20, 20], [30, 20], [30, 30], [20, 30]])

        self.assertAlmostEqual(polygon_iou(quad, quad), 1.0)
        self.assertAlmostEqual(polygon_iou(quad, other), 0.0)

    def test_tile_category_from_filename(self) -> None:
        mapping = {"00": "original", "06": "blur", "18": "occlusion"}

        self.assertEqual(_tile_category("00_original.png", mapping), "original")
        self.assertEqual(_tile_category("06_blur_k5.png", mapping), "blur")
        self.assertEqual(_tile_category("18_occlusion_5pct.png", mapping), "occlusion")
        self.assertEqual(_tile_category("99_unknown.png", mapping), "other")


if __name__ == "__main__":
    unittest.main()
