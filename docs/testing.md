# QRShield Testing Guide

This guide is for the administrator/developer who owns the local QRShield deployment. It explains how to test the QR image pipeline and the URL risk engine without inventing results.

## 1. Automated checks

From the repository root:

```powershell
cd backend
venv\Scripts\python.exe -m unittest discover -s tests -v
```

The suite uses Python's built-in `unittest`; no test framework needs to be installed. It covers:

- CLAHE, Gaussian blur, Otsu, adaptive threshold, upscaling, and center-crop candidate generation.
- OpenCV detection plus ZXing-C++ attempted on every candidate, including a noisy webcam-like JPEG regression case.
- Invalid images and unreadable images.
- Weighted URL scoring, deduplication, thresholds, and config overrides.
- `POST /api/scan-qr`, `POST /api/analyze-url`, error responses, and legacy response keys.
- Metric helpers, polygon IoU, and tile-category helpers used by the evaluation runner (22 total tests).

Frontend static checks remain:

```powershell
cd frontend
npm run lint
npm run build
```

## 2. Generate and scan sample QR images

The admin runner generates deterministic synthetic QR images, scans them through the same service functions used by the API, and prints one JSON record per case.

```powershell
cd backend
venv\Scripts\python.exe -m tests.admin_scan --output-dir datasets
```

To save the actual outcomes:

```powershell
venv\Scripts\python.exe -m tests.admin_scan --output-dir datasets |
  Tee-Object -FilePath .\datasets\actual-results.jsonl
```

`--payload` changes the QR payload. `--skip-images` runs only the URL cases.

Generated images are written to:

```text
datasets/
├── clean/sample.png
├── distorted/sample.png
├── blurred/sample.png
├── occluded/sample.png
├── low_light/sample.png
├── real_world/sample.png
└── unreadable/sample.png
```

### Image categories

| Category | What the generated sample simulates |
| --- | --- |
| Clean | High-contrast, upright QR code |
| Distorted | Perspective warp |
| Blurred | Gaussian blur |
| Occluded | Solid block covering part of the code |
| Low-light | Uniform brightness reduction |
| Real-world | Downscale, upscale, and mild blur approximation |
| Unreadable | Random light noise with no QR code |

These are controlled synthetic approximations, not a substitute for real camera photos or a detection-rate benchmark. Add your own photos to the same folders for realistic admin testing.

### Scan a generated image through the API

Start the backend:

```powershell
venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Then use Swagger UI at <http://127.0.0.1:8000/docs> or:

```powershell
curl.exe -X POST http://127.0.0.1:8000/api/scan-qr `
  -F "file=@datasets\clean\sample.png"
```

Repeat with each category folder. Record the returned `detected`, `decoded`, `engine`, `preprocessing`, `attempts`, and `analysis` fields rather than assuming the same result for every image.

## 3. URL content cases

The admin runner also prints results for these payloads:

| Case | Example | Expected behavior |
| --- | --- | --- |
| Valid URL | `https://example.com` | Low risk, score 0 |
| Suspicious URL | `https://example.com/login?next=verify` | Medium risk from keyword indicator |
| IP-based URL | `http://192.168.1.10/verify` | High risk from IP, keyword, and HTTP indicators |
| URL shortener | `https://bit.ly/abc123` | Medium risk from shortener indicator |
| Non-URL content | `QRShield offline payload` | `content_type: text`, analysis skipped |
| Invalid URL | `not a url` | Classified as text; direct analysis returns `inconclusive` |

Direct endpoint test:

```powershell
curl.exe -X POST http://127.0.0.1:8000/api/analyze-url `
  -H "Content-Type: application/json" `
  -d '{"url":"http://192.168.1.10/verify"}'
```

## 4. Invalid image and unreadable QR checks

- Invalid bytes: post a `.txt` file renamed as `.png`. The API should return HTTP 400 with `detail`.
- Oversized upload: post a file larger than 5 MB. The API should return HTTP 413 with `detail`.
- Unreadable image: post `datasets/unreadable/sample.png`. The API should return `detected: false`, `decoded: false`, and `analysis: null`.
- Detected but undecodable: post `datasets/occluded/sample.png`. `detected` may be true while `decoded` is false; no payload is fabricated.

## 5. Recorded local run

The following is the actual output of:

```powershell
venv\Scripts\python.exe -m tests.admin_scan --output-dir "C:\Users\MARGIE~1\AppData\Local\Temp\opencode\qrshield-samples-final" |
  Tee-Object -FilePath "C:\Users\MARGIE~1\AppData\Local\Temp\opencode\qrshield-admin-results.jsonl"
```

It was recorded on 2026-11-23 using the deterministic synthetic samples. The full JSONL is saved at `C:\Users\MARGIE~1\AppData\Local\Temp\opencode\qrshield-admin-results.jsonl`. It is not a detection-rate study.

| Category | Detected | Decoded | Decoder used | Preprocessing used | Risk |
| --- | --- | --- | --- | --- | --- |
| clean | yes | yes | zxing-cpp | original | medium, 25 |
| distorted | yes | yes | zxing-cpp | original | medium, 25 |
| blurred | yes | yes | zxing-cpp | original | medium, 25 |
| occluded | yes | no | none | original | no analysis |
| low_light | yes | yes | zxing-cpp | original | medium, 25 |
| real_world | yes | yes | zxing-cpp | original | medium, 25 |
| unreadable | no | no | none | none | no analysis |

URL cases: valid URL score 0/low; suspicious keyword URL score 25/medium; IP URL score 75/high; shortener score 25/medium; non-URL and invalid input skipped by URL analysis.

Observed notes:

- OpenCV detected the generated clean-style QR codes but did not decode them in this run; the ZXing-C++ fallback decoded them.
- CLAHE, Gaussian blur, and Otsu candidates were attempted for occluded and unreadable samples, but none produced a decoded payload in this run.
- No claim is made that CLAHE, blur, or Otsu improved detection for these samples.
- Processing times are printed per case in the JSONL output and should not be treated as benchmark measurements.

## 6. Evaluation: what we did and what we found (2026-11-24)

This section explains the evaluation in plain language. QRShield has **no trained machine-learning model**, so we did not measure model training accuracy. We measured two things instead:

1. How well the QR decoder finds and reads QR codes.
2. How well the URL rule engine classifies and scores URLs.

The machine-readable report is saved at `datasets/evaluation-results.json`.

### 6.1 How many samples did we use?

| Input | How many | What it means |
| --- | ---: | --- |
| Existing QR image `datasets/qr_dataset.png` | **1 image, 25 QR symbols** | One 1137×882 image containing 25 QR codes. All readable codes carry `https://example.com/qrshield-test`. |
| Individual tile images `datasets/tile_dataset/` | **25 images, 1 QR each** | Added after the first evaluation; see section 7 and `datasets/EVALUATION.md`. |
| Generated synthetic images | **7 images** | Created in memory by the test runner: 6 with a QR code and 1 with no QR code (`unreadable`). |
| URL payloads | **6 cases** | 4 real URLs and 2 non-URL strings, taken from the test cases in section 3. |
| `datasets/shd` | **1 empty file, 0 bytes** | Skipped because it contains no data. |
| Backend tests | **20 tests** | 17 existing tests plus 3 new tests for the metric helpers. |

**Important clarification:** the earlier **7** refers only to the generated test images, not to the number of QR codes in the dataset image. The dataset image contains **25** QR symbols. We first counted 19 because that is how many ZXing-C++ decoded in one full-image pass. A deeper check found 6 more damaged or partial symbols, so the corrected ground truth is 25.

### 6.2 What we did, step by step

Run these from the repository root:

```powershell
cd backend
venv\Scripts\python.exe -m unittest discover -s tests -v
venv\Scripts\python.exe -m tests.evaluate --output "..\datasets\evaluation-results.json"
cd ..\frontend
npm run lint
npm run build
```

The order was:

1. **Ran 20 backend unit tests** to make sure preprocessing, decoding, URL scoring, and API routes still worked.
2. **Generated 7 synthetic QR images** with OpenCV. Six had a QR code; one was random light noise with no QR.
3. **Decoded the 7 images** using the real `decode_qr_image()` service from the app.
4. **Read `qr_dataset.png`** and compared the app result with the corrected label file (`25` expected codes).
5. **Ran the 6 URL cases** through `classify_content()` and `analyze_url()`.
6. **Calculated the metrics** and saved them to `datasets/evaluation-results.json`.
7. **Ran frontend lint and build** to confirm the UI still compiles; the build transformed **84 modules**.

Tools used:

| Tool | What it was used for |
| --- | --- |
| Python `unittest` | The 20 backend checks. |
| OpenCV | Generating QR images, adding blur/warp/noise, and QR detection. |
| NumPy | Storing image pixels and corner coordinates. |
| ZXing-C++ | Fallback QR decoder used when OpenCV could not decode. |
| `backend/tests/evaluate.py` | Counting results and calculating accuracy, precision, recall, F1, and IoU. |
| FastAPI `TestClient` | Testing API routes without starting a server. |
| ESLint, TypeScript, Vite | Linting and building the frontend. |

### 6.3 How to read the numbers

| Term | Simple meaning |
| --- | --- |
| Accuracy | Correct answers ÷ all answers. |
| Precision | When the app says “yes,” how often it is right. |
| Recall | Of all real positives, how many the app found. |
| F1 | One number that balances precision and recall. |
| Confusion matrix | A table of correct and incorrect counts. |
| IoU | How much the predicted QR box overlaps the real QR box. `1.0` means perfect overlap. |
| Count recall | Found QR symbols ÷ real QR symbols. For the dataset image: `19 ÷ 25 = 0.76`. |

### 6.4 Results, with the probable reason for each

#### A. Generated QR images: 7 images

| What we checked | Result | Count | Probable reason |
| --- | --- | ---: | --- |
| Did the app correctly decide whether a QR was present? | **7/7 correct = 100%** | 6 QR images detected, 1 noise image rejected | The generated QR codes have strong black/white patterns, and the noise image has no QR pattern at all. |
| Did the app recover the exact payload? | **6/7 correct = 85.71%** | 5 of 6 QR images decoded correctly | One image was `occluded`: a white block covered the middle of the QR code. The app still detected a QR but refused to guess a payload. |
| Was the QR box placed correctly? | **Average IoU 0.9932** | Measured on 6 QR images | The generator knows the exact QR location, and the decoders placed the box almost perfectly. `distorted` was lowest at 0.9848 because perspective warp changes the shape. |

Confusion matrix for “is there a QR code?”:

| Actual / Predicted | QR found | No QR found |
| --- | ---: | ---: |
| QR really present | **6** | 0 |
| No QR really present | 0 | **1** |

Confusion matrix for “was the exact payload recovered?”:

| Actual / Predicted | Correct payload | No correct payload |
| --- | ---: | ---: |
| QR should decode | **5** | 1 |
| No QR should decode | 0 | **1** |

Simple scores:

| Check | Accuracy | Precision | Recall | F1 |
| --- | ---: | ---: | ---: | ---: |
| QR present or not | **1.0000** | **1.0000** | **1.0000** | **1.0000** |
| Exact payload recovered | **0.8571** | **1.0000** | **0.8333** | **0.9091** |

IoU by image:

| Image | IoU |
| --- | ---: |
| clean | 0.9914 |
| distorted | 0.9848 |
| blurred | 0.9914 |
| occluded | 1.0000 |
| low_light | 0.9914 |
| real_world | 1.0000 |

#### B. Existing dataset image: `qr_dataset.png` with 25 QR symbols

| What we checked | Result | Probable reason |
| --- | --- | --- |
| How many QR symbols should be there? | **25** | Counting required several passes; see the note below this table. |
| How many did the app find? | **19** | The default full-image pass only found the clean, readable codes. |
| How many were missed? | **6** | They are damaged, partial, or too distorted for the default pass. |
| How many payloads were decoded? | **19** | Same as the number found. |
| How many decoded payloads were correct? | **19/19 = 100%** | The decoder does not guess; it only returns payloads it can actually read. |

| Metric | Value | Meaning |
| --- | ---: | --- |
| Count recall | **0.7600** | The app found 19 of the 25 real codes (`19 ÷ 25`). |
| Payload precision | **1.0000** | Every payload it returned was correct. |
| Payload recall | **0.7600** | It recovered 19 of the 25 expected payloads. |
| Payload F1 | **0.8636** | Balanced score between perfect precision and 0.76 recall. |

Why the app missed 6 codes:

| Type of miss | How many | Probable reason |
| --- | ---: | --- |
| Recoverable when cropped/preprocessed | 2 | They decoded when isolated and preprocessed, so the default full-image scan missed them because of size, position, or nearby interference. |
| QR evidence only | 4 | ZXing found QR-like positions but could not decode them. They are likely damaged or partially visible. No payload was invented. |

How we confirmed there are 25: ZXing decoded **19** in the full image; OpenCV crop-by-crop detection found **2 more** that decode when isolated; the remaining **4** produced ZXing error candidates, which is still QR evidence. The 25 positions are a 6-column × 5-row layout with empty cells.

This evaluation also fixed a reporting bug: the app previously reported only **6** detected codes because it reused OpenCV’s first-detection count even though ZXing decoded **19**. The count now uses the larger of the two counts at `backend/app/services/qr_decoder.py:287`.

#### C. URL cases: 6 payloads

| What we checked | Result | Count | Probable reason |
| --- | --- | ---: | --- |
| URL vs text classification | **6/6 correct = 100%** | 4 URLs, 2 text strings | The strings are simple and clearly match URL or text patterns. |
| Correct risk level | **4/4 correct = 100%** | 1 low, 2 medium, 1 high | The cases directly match the configured rules: keyword, IP address, and shortener. |
| Correct caution decision | **4/4 correct = 100%** | 3 flagged, 1 not flagged | Medium and high are treated as “flag for caution,” and the cases were designed that way. |

Risk confusion matrix:

| Expected / Predicted | low | medium | high |
| --- | ---: | ---: | ---: |
| low | **1** | 0 | 0 |
| medium | 0 | **2** | 0 |
| high | 0 | 0 | **1** |

The 4 scored URLs were:

| URL case | Expected | App result | Score |
| --- | --- | --- | ---: |
| `https://example.com` | low | low | 0 |
| `https://example.com/login?next=verify` | medium | medium | 25 |
| `http://192.168.1.10/verify` | high | high | 75 |
| `https://bit.ly/abc123` | medium | medium | 25 |

The report shows `macro F1 = 0.7500` for risk level. This is **not** a misclassification: the report includes an extra `unscored` class with 0 samples, which pulls the simple average down. Since all 4 real cases were correct, accuracy and weighted F1 are both **1.0000**.

### 6.5 Overall conclusion

1. **QR detection is reliable for clean and moderately affected images.** All 7 synthetic images were classified correctly as QR or no QR.
2. **Reading the payload is harder than detecting the QR.** The occluded image was detected but not decoded, which is safe behavior because the app does not fabricate a payload.
3. **The dataset image is only partly decodable by the current default pipeline.** It found 19 of 25 QR symbols. The 6 misses are probably damaged, partial, or distorted codes; 2 can be recovered with extra preprocessing, and 4 only leave QR-like error evidence.
4. **The URL rule engine matched all hand-picked cases.** This is encouraging, but it is not proof against real phishing URLs because the cases were simple and designed around the current rules.
5. **IoU is very high, but it is measured against generated ground truth.** It shows the decoder boxes match the known QR area; it does not prove performance on real camera photos.

Limits: `datasets/shd` was empty and skipped. The URL set had only 6 cases. The synthetic images were controlled approximations. A stronger study would need real camera photos, more damaged codes, human-verified labels, and a larger labeled URL dataset.

### 6.6 Files added or changed for this evaluation

| File | Change |
| --- | --- |
| `backend/tests/evaluate.py` | Added the evaluation runner: counts results, calculates accuracy/precision/recall/F1/IoU, and writes the JSON report. |
| `backend/tests/test_evaluate.py` | Added 3 tests for the metric helpers. |
| `datasets/qr_dataset.labels.json` | Added the corrected ground truth: 25 QR symbols total, 19 decoded by default, 6 damaged or partial. |
| `datasets/evaluation-results.json` | Saved the corrected result report. |
| `backend/app/services/qr_decoder.py` | Fixed the multi-code `detected_count` bug at line 287. |

## 7. Individual tile dataset evaluation

After the combined-image evaluation, the QR codes were also provided as **25 individual images** in `datasets/tile_dataset/`. This made each sample easier to label and compare. The full plain-language report is kept next to the data at `datasets/EVALUATION.md`.

The evaluation runner was extended so the same command now also reads this folder:

```powershell
cd backend
venv\Scripts\python.exe -m tests.evaluate --output "..\datasets\evaluation-results.json"
```

Results:

| Check | Correct | Total | Result |
| --- | ---: | ---: | ---: |
| QR detected | 24 | 25 | **96.00%** |
| Exact payload recovered | 21 | 25 | **84.00%** |

| Metric | Detection | Payload recovery |
| --- | ---: | ---: |
| Accuracy | **0.9600** | **0.8400** |
| Precision | **1.0000** | **1.0000** |
| Recall | **0.9600** | **0.8400** |
| F1 | **0.9796** | **0.9130** |
| Specificity | Not measurable | Not measurable |

Specificity is not measurable because all 25 images contain a QR code; there are no negative samples. IoU is also not reported because no bounding-box labels were provided.

| Category | Images | Detected | Payload recovered |
| --- | ---: | ---: | ---: |
| original | 1 | 1 | 1 |
| rotation | 5 | 5 | 5 |
| blur | 4 | 4 | 4 |
| dark | 3 | 3 | 3 |
| bright_washed | 1 | 1 | 1 |
| resolution | 4 | 3 | 3 |
| occlusion | 4 | 4 | 1 |
| noise | 3 | 3 | 3 |

Probable reasons:

- Rotation, blur, and noise stayed at 100% because the QR structure remained readable.
- Dark images decoded because Gaussian blur or Otsu thresholding helped.
- The 40px resolution image failed because the modules became too small.
- Occlusion was the weakest category: only the 5% case decoded; 10%, 20%, and 30% were detected but not decodable.
- No wrong payload was returned; the app either decoded the expected payload or returned nothing.

## 8. Admin checklist

- [ ] Automated backend tests pass.
- [ ] Frontend lint and build pass.
- [ ] Six image categories plus unreadable were scanned.
- [ ] Valid, suspicious, IP, shortener, non-URL, and invalid URL payloads were checked.
- [ ] Invalid and oversized uploads returned the expected HTTP errors.
- [ ] Actual results were saved to `datasets/actual-results.jsonl` or equivalent.
- [ ] Metric-based evaluation report was saved to `datasets/evaluation-results.json`.
- [ ] Individual tile dataset report was reviewed at `datasets/EVALUATION.md`.
