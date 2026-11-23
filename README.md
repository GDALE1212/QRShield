# QRShield

Computer Vision based Malicious QR code detection.

QRShield decodes QR codes from uploaded images or live camera frames, then evaluates any embedded HTTP(S) URL with a rule-based risk engine before the user opens it. The app is split into a Python FastAPI backend and a React/TypeScript single-page frontend.

## Tech stack

| Layer | Technologies |
| --- | --- |
| Frontend | React 19, TypeScript 6, Vite 8, Tailwind CSS 4, Axios, vite-plugin-pwa, ESLint 10 |
| Backend | Python 3, FastAPI, Pydantic v2, Uvicorn, OpenCV (`cv2`), NumPy |
| API | REST over HTTP: multipart image uploads and JSON URL analysis |
| Data | None — stateless request/response, no database, no authentication |
| Tooling | npm scripts (frontend), pip + `requirements.txt` (backend), FastAPI's generated Swagger UI |

## How it works

```text
Image upload / camera frame
        |
        v  POST /api/scan-qr (multipart/form-data, field: file)
OpenCV QRCodeDetector -> decoded payload
        |
        v  HTTP(S) URL?
Rule engine (7 heuristics) -> risk score -> verdict
        |
        v
Results panel (payload, severity, findings, verdict)
```

The frontend can also call `POST /api/analyze-url` directly when a scan response does not include an analysis object. See [backend documentation](docs/backend.md#url-analysis-engine) for the rules and score thresholds.

## Repository layout

```text
QRShield/
├── README.md              This overview
├── docs/
│   ├── backend.md         Backend architecture, API reference, rules, setup
│   └── frontend.md        Frontend architecture, components, hooks, setup
├── backend/
│   ├── requirements.txt   Python dependencies
│   └── app/               Routes, services, and security rules
└── frontend/
    ├── package.json       npm scripts and dependencies
    ├── README.md          Frontend design system and implementation notes
    └── src/               Application source
```

## Quick start

Backend — <http://127.0.0.1:8000> (interactive docs at `/docs`):

```powershell
cd backend
python -m venv venv
venv\Scripts\python.exe -m pip install -r requirements.txt
venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Frontend — <http://localhost:5173>:

```powershell
cd frontend
npm install
npm run dev
```

Set `VITE_API_BASE_URL` before `npm run dev` or `npm run build` to point at a different backend. Detailed instructions are in the [backend](docs/backend.md#setup-and-running) and [frontend](docs/frontend.md#setup-and-scripts) guides.

## Documentation

- [Backend documentation](docs/backend.md)
- [Frontend documentation](docs/frontend.md)
- [Frontend design system and UI notes](frontend/README.md)

## Current limitations

- Heuristic rule engine only; it never fetches the decoded URL and cannot guarantee a site is safe.
- No database, user accounts, authentication, or rate limiting — intended for local/trusted use.
- Response field drift between frontend and backend is handled by normalization; some metadata fields display as `Not reported`.
- No automated test suites; verify with the backend Swagger UI plus `npm run lint` and `npm run build`.
