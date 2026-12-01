# Tile Dataset Evaluation

This document records the evaluation of the individual QR images in `datasets/tile_dataset`. Unlike `qr_dataset.png`, which contains 25 QR codes in one picture, this dataset has **one QR code per image**.

## 1. What is in this dataset

| Item | Count |
| --- | ---: |
| PNG images | **25** |
| QR symbols | **25** (one per image) |
| Expected payload | `https://example.com/qrshield-test` |
| Negative/no-QR images | **0** |
| Bounding-box labels | **0** |

The expected payload and category mapping are stored in `datasets/tile_dataset/labels.json`. The categories come from the file names:

| Files | Category | What was changed |
| --- | --- | --- |
| `00_original.png` | original | Clean baseline |
| `01`–`05` | rotation | 15°, 30°, 45°, 90°, 180° rotation |
| `06`–`09` | blur | Gaussian blur k5, k11, k21, k31 |
| `10`–`12` | dark | Brightness reduced to 0.5, 0.25, 0.12 |
| `13` | bright_washed | Overexposed/washed-out image |
| `14`–`17` | resolution | 200px, 100px, 60px, 40px |
| `18`–`21` | occlusion | 5%, 10%, 20%, 30% blocked |
| `22`–`24` | noise | Gaussian noise sigma 25, 50, 80 |

## 2. What we did

From the repository root:

```powershell
cd backend
venv\Scripts\python.exe -m unittest discover -s tests -v
venv\Scripts\python.exe -m tests.evaluate --output "..\datasets\evaluation-results.json"
cd ..\frontend
npm run lint
npm run build
```

For this dataset, the evaluation runner:

1. Read `datasets/tile_dataset/labels.json` to get the expected payload and categories.
2. Found all 25 PNG files.
3. Passed each image to the real `decode_qr_image()` service used by the API.
4. Counted whether the QR was detected.
5. Counted whether the exact expected payload was recovered.
6. Grouped results by category.
7. Saved the results in `datasets/evaluation-results.json` under `tile_dataset`.

Backend tests: **20 passed**. Frontend lint and build also passed.

## 3. Results summary

### 3.1 Overall

| Check | Correct | Total | Result |
| --- | ---: | ---: | ---: |
| QR detected | 24 | 25 | **96.00%** |
| Exact payload recovered | 21 | 25 | **84.00%** |

### 3.2 QR detection

| Actual / Predicted | QR found | No QR found |
| --- | ---: | ---: |
| QR really present | **24** | 1 |
| No QR really present | 0 | 0 |

| Metric | Value |
| --- | ---: |
| Accuracy | **0.9600** |
| Precision | **1.0000** |
| Recall | **0.9600** |
| F1 | **0.9796** |
| Specificity | Not measurable |

Specificity is not measurable because every image contains a QR code. There are no true negative cases.

### 3.3 Exact payload recovery

| Actual / Predicted | Correct payload | No correct payload |
| --- | ---: | ---: |
| QR should decode | **21** | 4 |
| No QR should decode | 0 | 0 |

| Metric | Value |
| --- | ---: |
| Accuracy | **0.8400** |
| Precision | **1.0000** |
| Recall | **0.8400** |
| F1 | **0.9130** |

Every payload that was returned was correct. The app did not produce any wrong payload.

### 3.4 Results by category

| Category | Images | Detected | Payload recovered | Detection rate | Payload rate |
| --- | ---: | ---: | ---: | ---: | ---: |
| original | 1 | 1 | 1 | 100% | 100% |
| rotation | 5 | 5 | 5 | 100% | 100% |
| blur | 4 | 4 | 4 | 100% | 100% |
| dark | 3 | 3 | 3 | 100% | 100% |
| bright_washed | 1 | 1 | 1 | 100% | 100% |
| resolution | 4 | 3 | 3 | 75% | 75% |
| occlusion | 4 | 4 | 1 | 100% | 25% |
| noise | 3 | 3 | 3 | 100% | 100% |

### 3.5 Failed images

| Image | Detected | Decoded | Probable reason |
| --- | --- | --- | --- |
| `17_resolution_40px.png` | no | no | The QR was reduced too far. At 40px, the black/white modules are too small for reliable detection. |
| `19_occlusion_10pct.png` | yes | no | 10% blocked area damaged enough of the data/format modules that error correction could not recover the payload. |
| `20_occlusion_20pct.png` | yes | no | 20% blocked area removed too much QR data. |
| `21_occlusion_30pct.png` | yes | no | 30% blocked area removed too much QR data. |

The 5% occlusion case still decoded, which suggests the QR had enough error correction for a small covered area but not for 10% or more.

### 3.6 Preprocessing used

| Final preprocessing | Count | Meaning |
| --- | ---: | --- |
| original | 20 | Decoded/detected without transformation. |
| gaussian_blur | 1 | Used for `11_dark_0.25.png`. |
| otsu | 3 | Used for dark/occluded attempts. |
| none | 1 | `17_resolution_40px.png`; no attempt succeeded. |

The successful Otsu case was `12_dark_0.12.png`. The 60px image now decodes on the original frame, which shows ZXing-C++ on the unmodified image is often enough. The occluded cases still benefit from the extra candidates.

## 4. Why the results came out this way

1. **Rotation, blur, and noise all scored 100%.** The QR code has strong finder patterns and error correction. ZXing-C++ handled rotations and blur well, and the noise levels were not strong enough to destroy the module structure.
2. **Dark images still decoded.** The darkest images needed Gaussian blur or Otsu thresholding. This is why the preprocessing chain exists and why it helped here.
3. **Low resolution failed only at the smallest size.** 200px, 100px, and 60px decoded; 40px failed because individual modules became too small to sample correctly.
4. **Occlusion was the weakest category.** Only the 5% case decoded. The 10%, 20%, and 30% cases were detected because the outer QR structure remained, but the covered data modules prevented payload recovery.
5. **No wrong payloads were produced.** The decoder either returned the correct payload or returned nothing. This is the safe behavior wanted for a security tool.

## 5. Limits of this evaluation

- All 25 images come from the same QR payload, so this does not test many different payloads.
- There are no negative samples, so false-positive rate and specificity cannot be measured.
- There are no bounding-box labels, so IoU is not reported for this dataset.
- These are synthetic transformations, not real camera photos.
- Occlusion sizes are file-name labels supplied with the dataset; they were not independently re-measured.

## 6. Files involved

| File | Purpose |
| --- | --- |
| `datasets/tile_dataset/*.png` | The 25 individual QR test images. |
| `datasets/tile_dataset/labels.json` | Expected payload, image count, and category mapping. |
| `backend/tests/evaluate.py` | Reads the tile dataset and computes metrics. |
| `datasets/evaluation-results.json` | Full saved report, including the `tile_dataset` section. |
| `docs/testing.md` | Main testing guide with a short summary of this evaluation. |
