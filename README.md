# QRShield

Computer Vision based Malicious QR code detection.

QRShield decodes QR codes from uploaded images or live camera frames, then evaluates any embedded HTTP(S) URL with QRShield's custom weighted rule engine before the user opens it. The app is split into a Python FastAPI backend and a React/TypeScript single-page frontend.

## Tech stack

| Layer | Technologies |
| --- | --- |
| Frontend | React 19, TypeScript 6, Vite 8, Tailwind CSS 4, Axios, vite-plugin-pwa, ESLint 10 |
| Backend | Python 3, FastAPI, Pydantic v2, Uvicorn, OpenCV (`cv2`), NumPy, ZXing-C++ fallback |
| Algorithms | CLAHE, Gaussian blur, Otsu thresholding, OpenCV `QRCodeDetector`, ZXing-C++, custom weighted URL rules |
| API | REST over HTTP: multipart image uploads and JSON URL analysis |
| Data | None — stateless request/response, no database, no authentication |
| Tooling | npm scripts (frontend), pip + `requirements.txt` (backend), Python `unittest`, FastAPI Swagger UI |

OpenCV and ZXing-C++ are third-party libraries. The weighted URL risk assessment is custom QRShield code. No machine learning or deep learning is used.

## How it works

```text
Image upload / camera frame
        |
        v  POST /api/scan-qr (multipart/form-data, field: file)
Original image -> CLAHE -> Gaussian blur -> Otsu (lazy candidates)
        |
        v
OpenCV QRCodeDetector -> ZXing-C++ fallback -> decoded payload + metadata
        |
        v
Payload classification: url / text / other_uri / empty
        |
        v  HTTP(S) URL only
Weighted rule engine (configurable weights) -> score -> low/medium/high
        |
        v
Results panel (payload, findings, score, recommendation, decoder metadata)
```

The frontend can also call `POST /api/analyze-url` directly when a scan response does not include an analysis object. See [backend documentation](docs/backend.md#url-risk-assessment) for the rules and score thresholds.

## Repository layout

```text
QRShield/
├── README.md              This overview
├── docs/
│   ├── backend.md         Backend architecture, pipeline, API, algorithms, config
│   ├── frontend.md        Frontend architecture, components, hooks, setup
│   └── testing.md         Admin testing guide and recorded local results
├── backend/
│   ├── requirements.txt   Python dependencies
│   ├── app/               Routes, services, rules, and configuration
│   └── tests/             unittest suite and admin sample runner
└── frontend/
    ├── package.json       npm scripts and dependencies
    ├── README.md          Frontend design system and implementation notes
    └── src/               Application source
```

## How to run

Run both servers from the repository root: `C:\Users\Margiedale Morada\dev\QRShield`. Keep both terminals open while using the app.

### 1. First-time setup (once)

Backend:

```powershell
cd backend
python -m venv venv
venv\Scripts\python.exe -m pip install -r requirements.txt
cd ..
```

If `python` is not on your PATH, use `py -3` instead, for example `py -3 -m venv venv`.

Frontend:

```powershell
cd frontend
npm install
cd ..
```

### 2. Start the backend

Terminal 1 — API at <http://127.0.0.1:8000>, Swagger docs at <http://127.0.0.1:8000/docs>:

```powershell
cd backend
venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Confirm it is running by opening <http://127.0.0.1:8000/health>. You should see:

```json
{"status":"healthy"}
```

### 3. Start the frontend

Terminal 2 — UI at <http://localhost:5173>:

```powershell
cd frontend
npm run dev
```

Open <http://localhost:5173>, upload a QR image, or use live camera scanning. Camera access requires `localhost` or HTTPS and browser permission. Vite proxies `/api` to the backend, so no CORS setup is needed for this default local setup. Restart `npm run dev` after changing `vite.config.ts`.

### 4. Subsequent runs

You do not need to install dependencies again. Just repeat step 2 in one terminal and step 3 in another.

The default dev setup calls same-origin `/api/*` through the Vite proxy. To bypass the proxy and call a different backend directly:

```powershell
cd frontend
$env:VITE_API_BASE_URL="http://127.0.0.1:8000"
npm run dev
```

When using an absolute `VITE_API_BASE_URL`, the backend must allow the exact frontend origin via `QRSHIELD_CORS_ORIGINS`.

For a production-style local build:

```powershell
cd frontend
npm run build
npm run preview
```

Detailed instructions are in the [backend](docs/backend.md#setup-and-running) and [frontend](docs/frontend.md#setup-and-scripts) guides.

## Verification

```powershell
cd backend
venv\Scripts\python.exe -m unittest discover -s tests -v
```

Then run the frontend checks and the admin scan guide:

```powershell
cd frontend
npm run lint
npm run build
```

See [testing guide](docs/testing.md) for six QR image categories, unreadable QR codes, invalid images, URL cases, and how to save actual results.

## Documentation

- [Plain-language presentation guide](docs/QRShield_documentation.md)
- [Backend documentation](docs/backend.md)
- [Frontend documentation](docs/frontend.md)
- [Testing and admin guide](docs/testing.md)
- [Frontend design system and UI notes](frontend/README.md)

## Current limitations

- Heuristic rule engine only; it never fetches the decoded URL and cannot guarantee a site is safe.
- No database, user accounts, authentication, or rate limiting — intended for local/trusted use.
- Shortener domains, suspicious TLDs, and keywords are static lists, not live threat intelligence.
- Rule weights and thresholds are initial values that require calibration with real deployment data.
- Response field drift between frontend and backend is handled by normalization; legacy keys are retained for compatibility.
