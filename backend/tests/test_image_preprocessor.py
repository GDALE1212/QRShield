from __future__ import annotations

import unittest

import numpy as np

from app.services.image_preprocessor import iter_image_candidates


class TestImagePreprocessor(unittest.TestCase):
    def test_candidate_order_and_output_types(self) -> None:
        image = np.full((80, 80, 3), 120, dtype=np.uint8)

        candidates = list(iter_image_candidates(image))

        self.assertEqual(
            [candidate.name for candidate in candidates],
            [
                "original",
                "gray",
                "clahe",
                "gaussian_blur",
                "otsu",
                "adaptive_threshold",
                "upscaled_gray",
                "center_crop_80",
                "center_crop_80_adaptive",
                "center_crop_60",
                "center_crop_60_adaptive",
            ],
        )
        self.assertTrue(np.array_equal(candidates[0].image, image))
        self.assertEqual(candidates[1].image.ndim, 2)
        self.assertEqual(candidates[2].image.ndim, 2)
        self.assertEqual(candidates[3].image.ndim, 2)
        self.assertTrue(
            set(np.unique(candidates[4].image)).issubset({0, 255})
        )
        self.assertTrue(
            set(np.unique(candidates[5].image)).issubset({0, 255})
        )
        self.assertGreater(candidates[6].image.shape[0], image.shape[0])
        self.assertGreater(candidates[6].image.shape[1], image.shape[1])


if __name__ == "__main__":
    unittest.main()
