# QRShield Backend

FastAPI service that decodes QR codes from images and assesses embedded HTTP(S) URLs with QRShield's custom weighted rule engine. The backend is stateless: every request is handled independently and no data is persisted.

- [Tech stack](#tech-stack)
- [Project structure](#project-structure)
- [Setup and running](#setup-and-running)
- [Computer vision pipeline](#computer-vision-pipeline)
- [QR detection and decoding](#qr-detection-and-decoding)
- [URL risk assessment](#url-risk-assessment)
- [Architecture](#architecture)
- [API reference](#api-reference)
- [Configuration](#configuration)
- [Verification](#verification)
- [Known limitations](#known-limitations)

## Tech stack

| Component | Technology | Role |
| --- | --- | --- |
| Language | Python 3 | Application code |
| Web framework | FastAPI | HTTP routing, validation, OpenAPI docs |
| Validation | Pydantic v2 | Request model (`URLRequest`) |
| ASGI server | Uvicorn | Local/dev serving |
| Numerics | NumPy | Image byte buffer conversion |
| Computer vision | OpenCV (`cv2`) | CLAHE, Gaussian blur, Otsu, QR detection/decoding |
| Fallback decoder | ZXing-C++ Python bindings (`zxingcpp`) | QR decoding fallback |
| Multipart uploads | `python-multipart` | Required by FastAPI `UploadFile` |
| Tests | Python `unittest` | Backend automated checks |

OpenCV and ZXing-C++ are third-party libraries. The weighted URL risk assessment in `app/services/url_analyzer.py` and `app/rules/security_rules.py` is QRShield's custom-developed algorithm. No machine learning or deep learning is used.

`requirements.txt` is encoded as UTF-16 LE with a BOM; use an encoding-aware editor if modifying it.

## Project structure

```text
backend/
├── requirements.txt
├── app/
│   ├── main.py                    FastAPI app, CORS, router registration
│   ├── config.py                  CV and risk configuration from environment
│   ├── routes/
│   │   ├── analysis.py            POST /api/analyze-url
│   │   └── qr_scanner.py          POST /api/scan-qr, POST /api/scan-frame
│   ├── services/
│   │   ├── content_classifier.py  URL/text payload classification
│   │   ├── image_preprocessor.py  CLAHE, Gaussian blur, Otsu candidates
│   │   ├── qr_decoder.py          OpenCV + ZXing-C++ decode orchestration
│   │   └── url_analyzer.py        Weighted scoring orchestration
│   └── rules/
│       └── security_rules.py      Heuristic URL indicators
└── tests/
    ├── admin_scan.py              Admin sample generator and result recorder
    ├── qr_samples.py              Synthetic QR image helpers
    ├── test_image_preprocessor.py
    ├── test_qr_decoder.py
    ├── test_scan_workflow.py
    └── test_url_analyzer.py
```

The `app/` and `tests/` directories are implicit namespace packages; there are no `__init__.py` files under `app/`.

## Setup and running

```powershell
cd backend
python -m venv venv
venv\Scripts\python.exe -m pip install -r requirements.txt
venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Interactive API documentation:

- Swagger UI: <http://127.0.0.1:8000/docs>
- OpenAPI JSON: <http://127.0.0.1:8000/openapi.json>

`python-multipart` and `zxing-cpp` must be installed for upload endpoints and fallback decoding. Avoid installing both `opencv-python` and `opencv-python-headless` in one environment; use the distribution that matches your deployment.

## Computer vision pipeline

```text
Uploaded image bytes (max 5 MB)
        |
        v
cv2.imdecode -> BGR image
        |
        v
Candidate generator (lazy, in order):
  1. original
  2. grayscale
  3. CLAHE on grayscale
  4. Gaussian blur on grayscale
  5. Otsu threshold on CLAHE grayscale
  6. adaptive threshold on grayscale
  7. upscaled grayscale
  8. center crop 80% + adaptive variant
  9. center crop 60% + adaptive variant
         |
         v
For each candidate:
  OpenCV QRCodeDetector.detectMulti() -> decode() / decodeCurved()
  ZXing-C++ on the same candidate (every time, not only after OpenCV detection)

        |
        v
Stop at first decoded payload; record attempts and metadata
        |
        v
Classify payload as url / text / other_uri / empty
        |
        v
Run weighted URL analysis only for HTTP(S) URLs
```

### Image enhancement details

| Technique | Implementation | Purpose | Defaults |
| --- | --- | --- | --- |
| CLAHE | `cv2.createCLAHE(...).apply(grayscale)` | Improve local contrast in uneven lighting | clip limit `2.0`, tile grid `8x8` |
| Gaussian blur | `cv2.GaussianBlur(grayscale, kernel, 0)` | Reduce noise that interferes with detection | `3x3` kernel |
| Otsu thresholding | `cv2.threshold(clahe, 0, 255, THRESH_BINARY + THRESH_OTSU)` | Produce a binary QR image automatically | applied to CLAHE output |
| Adaptive thresholding | `cv2.adaptiveThreshold(gray, 255, ADAPTIVE_THRESH_GAUSSIAN_C, ...)` | Handle uneven laptop-webcam lighting where Otsu fails | block `31`, constant `5` |
| Upscaled grayscale | `cv2.resize(gray, fx, fy, INTER_CUBIC)` | Give small QR codes more pixels | up to `2x`, max dimension `1600` |
| Center crops | crop central 80% / 60%, enlarge, then adaptive threshold | Remove background and enlarge codes aligned inside the reticle | up to `2.5x`, max dimension `2000` |

Candidates are generated lazily and attempted in order. The original image is always attempted first. Transformations are not applied indiscriminately to decide the final result: decoding stops at the first successful attempt, and preprocessing is reported in the response. If no earlier candidate succeeds, the pipeline tries the remaining candidates. This design preserves original-image decoding and makes it possible to see which variant worked.

There is no claim that a transformation improves detection unless an actual test run shows it. See [testing guide](../docs/testing.md#5-recorded-local-run).

## QR detection and decoding

### Primary: OpenCV

`decode_qr_image()` in `app/services/qr_decoder.py`:

1. Converts uploaded bytes into a BGR image with `cv2.imdecode`.
2. Uses `cv2.QRCodeDetector.detectMulti()` to find QR quadrangles.
3. Uses `decode()` for each detected quadrangle, then `decodeCurved()` if needed.
4. Supports multiple QR codes by collecting every non-empty decoded value.
5. Records corner coordinates from the successful quadrangle when available.
6. Distinguishes detection failure (`detected: false`) from decoding failure (`detected: true`, `decoded: false`).

### Fallback: ZXing-C++

ZXing-C++ is invoked on **every** candidate, including the original image, right after the OpenCV attempt. This matters for laptop webcam frames because OpenCV often fails to find the QR quadrangle while ZXing-C++ can still decode the same pixels.

The decoder records `engine: "zxing-cpp"` only when ZXing-C++ actually returns non-empty text. No value is fabricated. If `zxingcpp` is not installed, the fallback is skipped and the attempt list records `available: false`.

### Decode result metadata

`QrDecodeResult` carries:

- `detected`, `decoded`, `content`
- `engine` (`opencv`, `zxing-cpp`, or `null`)
- `detected_by`
- `preprocessing` (`original`, `gray`, `clahe`, `gaussian_blur`, `otsu`, `adaptive_threshold`, `upscaled_gray`, `center_crop_80`, `center_crop_80_adaptive`, `center_crop_60`, `center_crop_60_adaptive`, or `null`)
- `corner_points`
- `detected_count`, `decoded_values`
- `attempts` (per-candidate decoder outcomes)
- `processing_time_ms`, `message`

## URL risk assessment

`classify_content()` classifies decoded payloads as `url`, `text`, `other_uri`, or `empty`. Only HTTP(S) URLs are sent to `analyze_url()`. Non-URL content returns `analysis: null` and an appropriate message.

This is a local heuristic assessment. The URL is never fetched, executed, or checked against a threat feed. Results are explanations of indicators, not confirmed maliciousness verdicts.

### Scoring formula

```text
R = min(100, Σ(wᵢ × xᵢ))
```

- `R` is the overall risk score.
- `wᵢ` is the configured weight for indicator `i`.
- `xᵢ` is `1` when the indicator triggered, otherwise `0`.
- Duplicate indicator IDs are removed before summing.

### Classification thresholds

| Risk score | `risk_level` | `status` returned to frontend |
| --- | --- | --- |
| 0–24 | `low` | `no_known_threat_detected` |
| 25–49 | `medium` | `suspicious` |
| 50–100 | `high` | `potentially_malicious` |
| Invalid input | `inconclusive` | `inconclusive` |

HTTPS alone does not reduce risk, and HTTP alone is only a low-weight indicator. A single HTTP URL is not classified as malicious.

### Indicators and initial weights

| Rule | Severity | Weight | Trigger |
| --- | --- | ---: | --- |
| `excessive_url_length` | low | 10 | URL longer than 120 characters |
| `ip_based_url` | high | 45 | Hostname parses as IPv4/IPv6 address |
| `suspicious_keywords` | medium | 25 | Phishing keyword found with non-alphanumeric boundaries |
| `excessive_subdomains` | medium | 25 | Hostname has more than 4 labels |
| `embedded_credentials` | high | 45 | URL contains username/password |
| `excessive_encoding` | medium | 15 | More than 3 `%XX` sequences |
| `unencrypted_connection` | low | 5 | Scheme is `http` |
| `known_url_shortener` | medium | 25 | Host is a known shortening service |
| `suspicious_tld` | medium | 25 | TLD is in the configured high-abuse list |
| `suspicious_domain_structure` | medium | 25 | Punycode, heavy hyphenation, or leading hyphen label |
| `misleading_url_structure` | medium | 25 | Path/query embeds another URL-like destination or `@` |
| `double_encoding` | medium | 20 | Contains `%25XX` sequence |

These are initial heuristic values that require testing and calibration. Weights and thresholds are configurable; see [Configuration](#configuration).

Each finding contains `rule`, `severity`, `description`, and `score`. The keyword rule also includes `matched_keywords`. Analysis responses include `risk_score`, `risk_level`, `findings`, `message`, `recommended_action`, and `normalized_url`.

## Architecture

- **Routes** (`app/routes`) handle transport concerns: multipart reads, size limits, HTTP errors, and the `URLRequest` body model.
- **Services** (`app/services`) contain reusable logic: image decoding, content classification, and URL validation/scoring.
- **Rules** (`app/rules`) hold the pure URL heuristic functions and keyword list.
- **Config** (`app/config.py`) holds CV defaults, rule weights, thresholds, shortener domains, and suspicious TLDs.

Responses are plain dictionaries; no Pydantic response models are declared, so OpenAPI does not describe response shapes.

## API reference

### `GET /`

```json
{ "message": "QRShield API is running", "status": "online" }
```

### `GET /health`

```json
{ "status": "healthy" }
```

### `POST /api/scan-qr`

Upload an image, decode it, and analyze the payload if it is HTTP(S).

- Content type: `multipart/form-data`
- Field: `file` (required)
- Size limit: 5 MB by default

Decoded URL response (abridged):

```json
{
  "success": true,
  "succes": true,
  "detected": true,
  "decoded": true,
  "decoded_data": "https://example.com/verify?user=test",
  "content": "https://example.com/verify?user=test",
  "content_type": "url",
  "is_url": true,
  "analysis": {
    "status": "suspicious",
    "risk_score": 25,
    "risk_level": "medium",
    "findings": [],
    "message": "Some heuristic indicators were detected...",
    "recommended_action": "Inspect the destination carefully...",
    "normalized_url": "https://example.com/verify?user=test"
  },
  "engine": "zxing-cpp",
  "preprocessing": "original",
  "detected_by": "zxing-cpp",
  "corner_points": [],
  "codes_detected": 1,
  "decoded_values": [],
  "attempts": [],
  "filename": "sample.png",
  "processing_time_ms": 41.65,
  "message": "QR code decoded and URL analyzed."
}
```

No QR, detected-but-undecodable, and non-URL responses use the same keys with `success: false`, `decoded: false`, `content: null`, and `analysis: null` as appropriate. The legacy keys `succes` and `analyis` are retained for the existing frontend normalizer.

Error responses:

| Status | Cause |
| --- | --- |
| 400 | Empty upload, invalid image bytes, or other decoder `ValueError` |
| 413 | Payload larger than the configured image size limit |

### `POST /api/scan-frame`

Same request and response shape as `/api/scan-qr`, intended for individual camera frames. The frontend posts manual camera captures here and uses `/api/scan-qr` for uploaded images.

### `POST /api/analyze-url`

Request:

```json
{ "url": "http://192.168.1.10/verify" }
```

Response fields match the `analysis` object above. Invalid URLs return an `inconclusive` analysis with score `0`.

### Example requests

```powershell
curl.exe http://127.0.0.1:8000/health

curl.exe -X POST http://127.0.0.1:8000/api/scan-qr `
  -F "file=@C:\path\to\qr.png"

curl.exe -X POST http://127.0.0.1:8000/api/analyze-url `
  -H "Content-Type: application/json" `
  -d '{"url":"http://192.168.1.10/verify"}'
```

## Configuration

| Environment variable | Default | Purpose |
| --- | --- | --- |
| `QRSHIELD_CLAHE_CLIP_LIMIT` | `2.0` | CLAHE contrast limit |
| `QRSHIELD_CLAHE_TILE_ROWS` | `8` | CLAHE tile grid rows |
| `QRSHIELD_CLAHE_TILE_COLS` | `8` | CLAHE tile grid columns |
| `QRSHIELD_GAUSSIAN_KERNEL` | `3` | Odd blur kernel size |
| `QRSHIELD_MAX_IMAGE_SIZE_BYTES` | `5242880` | Upload limit |
| `QRSHIELD_LOW_RISK_MAX` | `24` | Upper bound of low risk |
| `QRSHIELD_MEDIUM_RISK_MAX` | `49` | Upper bound of medium risk |
| `QRSHIELD_WEIGHT_<RULE_UPPER>` | See table | Override one indicator weight |
| `QRSHIELD_CORS_ORIGINS` | localhost/127.0.0.1/`[::1]` on 5173 and 4173 | Comma-separated allowed browser origins |

Examples:

```text
QRSHIELD_WEIGHT_IP_BASED_URL=50
QRSHIELD_LOW_RISK_MAX=20
QRSHIELD_MEDIUM_RISK_MAX=45
QRSHIELD_GAUSSIAN_KERNEL=5
```

Invalid numeric values fall back to defaults. Weights are clamped to `0..100`; tile rows/columns to `1..64`; blur kernel to an odd value from `3..31`. If `QRSHIELD_MEDIUM_RISK_MAX` is less than or equal to the low threshold, it is raised to `low + 1`.

CORS origins come from `CORS_ORIGINS` in `app/config.py`. Defaults cover `http://localhost:5173`, `http://127.0.0.1:5173`, `http://[::1]:5173`, and the same hosts on preview port 4173. Set `QRSHIELD_CORS_ORIGINS` to a comma-separated list to replace the defaults.

## Verification

Run automated checks:

```powershell
cd backend
venv\Scripts\python.exe -m unittest discover -s tests -v
```

See [docs/testing.md](../docs/testing.md) for the admin guide covering the six QR image categories, unreadable QR codes, invalid images, URL cases, and how to save actual results.

## Known limitations

- The rule engine never fetches the decoded URL. It cannot detect compromised legitimate domains and may flag legitimate security-related URLs.
- Shortener domains, suspicious TLDs, and keywords are local lists; they are not a live threat intelligence feed.
- Heuristic outputs are not confirmed maliciousness verdicts and require calibration with real deployment data.
- OpenCV detected but did not decode the deterministic generated QR samples in the recorded local run; ZXing-C++ decoded them. This is one observed result, not a general performance claim.
- CLAHE, Gaussian blur, and Otsu candidates were exercised in tests, but the recorded synthetic run did not demonstrate an improvement from them.
- No machine learning, deep learning, database, authentication, or rate limiting is used. The service is intended for local/trusted use.
- Response keys retain the legacy `succes`/`analyis` spellings for frontend compatibility.
