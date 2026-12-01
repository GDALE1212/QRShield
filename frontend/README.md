# QRShield Frontend

React + TypeScript + Vite frontend for QRShield's Computer Vision QR scanning workflow. The interface sends uploaded images and live camera frames to the FastAPI backend, then displays detection, decoding, processing metadata, and rule-based URL security analysis.

## Requirements

### Frontend

- Node.js `^20.19.0` or `>=22.12.0`
- npm
- A modern browser with `getUserMedia` support for live camera scanning

### Backend

- QRShield FastAPI backend running at `http://127.0.0.1:8000`
- Vite proxies `/api` to that backend in `dev` and `preview`, so the default local setup is same-origin
- CORS is needed only if `VITE_API_BASE_URL` points directly at an absolute backend URL; the backend allows these origins by default:
  - `http://localhost:5173`
  - `http://127.0.0.1:5173`
  - `http://[::1]:5173`
  - the same hosts on preview port `4173`
- `POST /api/scan-qr` accepting `multipart/form-data` with field name `file`
- `POST /api/analyze-url` accepting `{ "url": string }`

Camera access requires `localhost` or HTTPS. Other hosts will not be able to start the camera unless served over HTTPS.

## How to run frontend

From the repository root:

```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`.

To use a non-default backend address:

```powershell
$env:VITE_API_BASE_URL="http://127.0.0.1:8000"
npm run dev
```

The backend can be started separately from the repository root:

```powershell
cd backend
venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

## Available commands

```powershell
npm run dev
npm run build
npm run lint
npm run preview
```

## Backend API contract

### QR scan

`POST /api/scan-qr`

Request: `multipart/form-data`

```text
file: <image>
```

Documented response:

```json
{
  "detected": true,
  "decoded": true,
  "content": "https://example.com",
  "engine": "opencv",
  "preprocessing": "original",
  "filename": "clean_01.png",
  "processing_time_ms": 25.4
}
```

The frontend also accepts the legacy response shape using `decoded_data`, `success`/`succes`, `is_url`, and `analysis`. The backend now returns `engine`, `preprocessing`, `processing_time_ms`, `filename`, `attempts`, and decoder metadata; older responses still display `Not reported` for missing fields.

If a decoded URL does not include an `analysis` object, the frontend calls `POST /api/analyze-url` to load the real rule-based assessment. Security verdicts are never hardcoded.

## Implemented changes

### Files created

- `src/types/qr.ts` — shared TypeScript types for scan responses, results, and security findings.
- `src/services/api.ts` — Axios client, response normalization, API error handling, `/api/scan-qr`, and `/api/analyze-url`.
- `src/hooks/useQrScan.ts` — shared scan state, loading phases, result handling, and optional URL analysis.
- `src/hooks/useCameraScanner.ts` — camera lifecycle, frame capture, interval scanning, and camera error handling.
- `src/utils/image.ts` — image type and 5 MB size validation.
- `src/utils/format.ts` — file size and processing time formatting.
- `src/components/Icons.tsx` — inline SVG interface icons.
- `src/components/ImageUploader.tsx` — drag-and-drop upload, preview, validation, and scan action.
- `src/components/CameraScanner.tsx` — live video, QR reticle, frame status, and camera controls.
- `src/components/ResultsPanel.tsx` — detection/decoding status, technical metadata, decoded payload, and security assessment.

### Files modified

- `src/App.tsx` — replaced the Vite starter screen with a compact top nav, full-width About section, and QRShield scanning console.
- `src/components/ImageUploader.tsx` — applied semantic input, disabled, hover, and accent states with restrained radii.
- `src/components/CameraScanner.tsx` — applied overlay, status, and control styling with a portrait-aware reticle.
- `src/components/ResultsPanel.tsx` — applied semantic status colors and technical table styling; removed the decorative grid.
- `src/components/Icons.tsx` — added light and dark mode icons.
- `index.html` — applies stored, OS-preferred, or dark theme before React mounts.
- `src/index.css` — centralizes dark/light palettes and semantic CSS variables for all colors.
- `src/App.css` — keeps focus and scanline behavior, adds scroll-reveal motion with reduced-motion fallback, and uses no gradient backgrounds.

### Features completed

- Compact top navigation with the logo, Scanner/Results/About links, active section state, and a dark/light icon toggle
- OS-aware dark/light mode toggle persisted in local storage
- Full-width About section with a left intro covering Squishing/QR phishing, a tampered QR visual on the right, then stacked Our Objective, Fun Fact, How It Works, and technology stack sections with scroll-triggered slide-in effects
- Image upload with drag-and-drop support
- Image preview before scanning
- Live camera QR scanning
- Loading and processing states
- QR detection and decoding status
- Decoded QR content display
- Decoder engine display
- Preprocessing method display
- Processing time display
- Existing rule-based security analysis display
- Invalid image and undecodable QR error handling
- Responsive desktop, tablet, and mobile layout
- Restrained 4–8px radii, semantic status colors, and solid technical surfaces without random gradients

## Design system

All colors are defined once in `src/index.css` and consumed through semantic Tailwind tokens. No component hardcodes hex values or introduces one-off palettes.

### Core palette

| Token | Dark | Light | Use |
| --- | --- | --- | --- |
| `--color-background` | `#080F1C` | `#F2F7FB` | Primary background |
| `--color-surface` | `#101D30` | `#FFFFFF` | Panels and navigation surface |
| `--color-card` | `#14243A` | `#E6EFF6` | Cards and input containers |
| `--color-border` | `#29425E` | `#C9D6E3` | Borders and dividers |
| `--color-text-primary` | `#E8F3FA` | `#101D30` | Headings and primary text |
| `--color-text-secondary` | `#91A4B8` | `#4F647A` | Muted text and icons |

### Accent and status tokens

| Token | Dark | Light | Use |
| --- | --- | --- | --- |
| `--color-accent` / `--color-accent-hover` | `#27B5D8` / `#1F9FBE` | `#178BAB` / `#126F8A` | Primary actions, active navigation, focus, links |
| `--color-accent-secondary` | `#70DDF2` | `#2FAFCB` | Secondary highlights and informational accents |
| `--color-warning` | `#F2B84B` | `#9A6700` | Capturing state, analysis unavailable, medium severity |
| `--color-success` | `#35C98A` | `#1F8F60` | Safe verdict, completed steps, low severity |
| `--color-danger` | `#F16D75` | `#C4444E` | Errors, failed phase, high severity, dangerous verdict |
| `--color-info` | `#70DDF2` | `#2F7E96` | Neutral informational states |
| `--color-disabled` | `#2A3D57` | `#D7E2EC` | Disabled controls |
| `--color-focus` | `#27B5D8` | `#178BAB` | Keyboard focus ring |
| `--color-input` | `#0B1728` | `#F8FAFD` | Inputs, drop zones, payload, and table backgrounds |
| `--color-hover` | `#172A42` | `#E6EFF6` | Hover surfaces |
| `--color-active-nav` | `#153A49` | `#DCEFF6` | Active navigation item |
| `--color-overlay` | `rgba(8, 15, 28, 0.92)` | `rgba(242, 247, 251, 0.94)` | Camera and mobile header overlays |

Theme precedence is stored preference, then OS `prefers-color-scheme`, then dark. The theme is applied before React mounts to avoid flashing. Typography uses Space Grotesk for text at a 500 base weight and IBM Plex Mono for technical labels. Layout uses a single-row top navigation with an accent underline indicator, solid backgrounds, restrained dividers, and restrained radii on larger surfaces; decorative gradients, glow, and the technical grid are not used.

## Troubleshooting

- **Cannot reach the API**: confirm the backend is running on `127.0.0.1:8000` or set `VITE_API_BASE_URL`.
- **CORS error**: confirm the backend allows the exact Vite origin shown in your browser address bar. If Vite binds to IPv6, use `http://localhost:5173` or allow `http://[::1]:5173`.
- **Camera unavailable**: use `localhost` or HTTPS and allow camera permission in the browser.
- **Not detected / Not decoded**: improve lighting, reduce motion, and fill the reticle with a complete QR code.
- **Analysis unavailable**: confirm `POST /api/analyze-url` is available.
