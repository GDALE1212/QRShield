# QRShield Frontend

React single-page application for uploading a QR image or scanning with a live camera, then presenting the decoded payload and rule-based security assessment returned by the FastAPI backend.

- [Tech stack](#tech-stack)
- [Project structure](#project-structure)
- [Setup and scripts](#setup-and-scripts)
- [Architecture and data flow](#architecture-and-data-flow)
- [State and hooks](#state-and-hooks)
- [Components](#components)
- [API client](#api-client)
- [Types](#types)
- [Styling and theming](#styling-and-theming)
- [PWA](#pwa)
- [Verification](#verification)
- [Known limitations](#known-limitations)

## Tech stack

| Component | Technology | Version (declared) | Role |
| --- | --- | --- | --- |
| UI library | React | 19.3.1 | Component rendering |
| Language | TypeScript | ~6.0.3 | Static typing, strict config |
| Build tool | Vite | 8.3.6 | Dev server and production bundling |
| Styling | Tailwind CSS | 4.3.5 | Utility classes via `@tailwindcss/vite` |
| HTTP client | Axios | 1.21.1 | API requests, abort signals, error handling |
| PWA | vite-plugin-pwa | 2.0.0 | Web app manifest and auto-update service worker |
| Linting | ESLint 10 with `typescript-eslint`, `react-hooks`, `react-refresh` | — | Static checks |
| React plugin | @vitejs/plugin-react | 6.1.2 | Fast Refresh / JSX transform |

There is no router, state-management library, component library, or test framework. Navigation uses anchor links, and application state is held in React hooks.

## Project structure

```text
frontend/
├── index.html                 HTML shell, pre-mount theme script
├── package.json               Scripts and dependencies
├── vite.config.ts             React + Tailwind + PWA plugins, manifest
├── tsconfig*.json             App and Node TypeScript configs
├── eslint.config.js           Flat lint configuration
├── public/                    Static assets (favicon.svg, icons.svg)
└── src/
    ├── main.tsx               React root, StrictMode, global CSS import
    ├── App.tsx                Layout, nav, scan mode tabs, About section, theme
    ├── App.css                Focus rings, scroll reveal, scanline animation
    ├── index.css              Fonts, Tailwind import, light/dark design tokens
    ├── components/
    │   ├── ImageUploader.tsx  Drag-and-drop upload, preview, validation
    │   ├── CameraScanner.tsx  Video preview, reticle, camera controls
    │   ├── ResultsPanel.tsx   Phases, metadata, payload, security findings
    │   └── Icons.tsx          Inline SVG icon set
    ├── hooks/
    │   ├── useQrScan.ts       Scan lifecycle and result/analysis state
    │   └── useCameraScanner.ts getUserMedia lifecycle and frame capture
    ├── services/api.ts        Axios client, normalization, error messages
    ├── types/qr.ts            API and view-model types
    └── utils/
        ├── image.ts           Image type/size validation (5 MB)
        └── format.ts          Byte and duration formatting
```

See `frontend/README.md` for the full design-system token table and a detailed changelog of the UI implementation.

## Setup and scripts

Requirements: Node.js `^20.19.0` or `>=22.12.0`, npm, and a browser with `getUserMedia` for camera scanning. Camera access requires `localhost` or HTTPS.

```powershell
cd frontend
npm install
npm run dev
```

Open <http://localhost:5173>. The backend must still be running at `http://127.0.0.1:8000`, but Vite proxies `/api` to it for both `dev` and `preview`, so the default local setup is same-origin and avoids browser CORS issues.

| Command | Action |
| --- | --- |
| `npm run dev` | Start the Vite dev server on port 5173 |
| `npm run build` | Run `tsc -b`, then build production assets into `dist/` |
| `npm run lint` | Run ESLint over the project |
| `npm run preview` | Serve the production build locally |

The frontend uses relative `/api` URLs in development. Set `VITE_API_BASE_URL` only when calling a backend not covered by the Vite proxy:

```powershell
$env:VITE_API_BASE_URL="http://127.0.0.1:8000"
npm run dev
```

When an absolute `VITE_API_BASE_URL` is used, the backend CORS configuration must allow the exact browser origin. Restart the Vite server after changing `vite.config.ts` or `VITE_API_BASE_URL`.

## Architecture and data flow

```text
ImageUploader (file) ─┐
                      ├─> App.scanFile(file, source) ─> useQrScan
CameraScanner (frame) ┘                                     │
                                                            v
                                              POST /api/scan-qr (FormData)
                                                            │
                                                            v
                                                  normalizeScanResponse()
                                                            │
                                       decoded URL without analysis?
                                            │ yes             │ no
                                            v                  v
                                  POST /api/analyze-url     ScanResult
                                            │                  │
                                            +--------+---------+
                                                     v
                                              ResultsPanel
```

- `App.tsx` owns the selected scan mode (`image | camera`), theme, active nav section, and the shared `useQrScan` instance.
- Both input components hand a `File` to the same `scanFile()` callback, so results behave identically for uploads and camera frames.
- Image uploads post to `/api/scan-qr`; camera captures post to the dedicated `/api/scan-frame` endpoint. Both return the same normalized `ScanResult`.
- The camera is preview-only until the user presses **Scan frame**; no automatic/interval decoding runs.
- There are no hardcoded verdicts: the security card always renders data returned by `/api/analyze-url` (either inline in the scan response or via a follow-up call).

## State and hooks

### `useQrScan()`

Central scan state and request coordination.

| State | Type | Meaning |
| --- | --- | --- |
| `phase` | `idle \| uploading \| processing \| analyzing \| complete \| error` | Drives the progress rail and labels |
| `result` | `ScanResult \| null` | Normalized scan result |
| `error` | `string \| null` | Scan request failure message |
| `analysisError` | `string \| null` | Separate failure message for the follow-up URL analysis |
| `source` | `image \| camera \| null` | Where the scanned file came from |

Returned helpers: `scanFile(file, source)`, `reset()`, and `isBusy`. `scanFile()` aborts any previous in-flight request with an `AbortController`, calls `POST /api/scan-qr` for `image` or `POST /api/scan-frame` for `camera`, and, when the decoded payload is an HTTP(S) URL with no `analysis`, calls `POST /api/analyze-url` and merges the result. Unmounting aborts pending requests.

### `useCameraScanner(onFrame)`

Manages camera lifecycle and manual frame capture. Decoding happens **only** when `captureAndScan()` is called by the **Scan frame** button.

| Status | Meaning |
| --- | --- |
| `idle` | Camera not started |
| `starting` | Waiting for `getUserMedia` permission |
| `scanning` | Preview active and ready for a manual scan |
| `capturing` | A frame is being encoded and posted |
| `error` | Permission/device failure or no camera API |
| `stopped` | Stopped by the user |

- Requests the default camera at an ideal 1920×1080 / 30 fps, audio off. No `facingMode` constraint is set, so laptop webcams are not forced to select a rear camera.
- Captures at the video's native resolution into a hidden canvas. It prefers lossless PNG; if the PNG would exceed the 4.5 MB safety margin, it falls back to JPEG at quality `0.95`. The `File` is named `camera-frame-<timestamp>.png` or `.jpg`.
- Prevents overlapping captures, keeps the camera open after a successful decode, and releases tracks on Stop/unmount.
- If the video frame is not ready, the user gets a retry message instead of a silent no-op.
- Maps `NotAllowedError`/`SecurityError`, `NotFoundError`, and `NotReadableError` to user-friendly messages.

## Components

| File | Props | Responsibility |
| --- | --- | --- |
| `App.tsx` | — | Sticky nav with active-section indicator, theme toggle, image/camera tabs (ARIA tablist), two-column scanner/results layout, full-width About section with QR-tampering illustration and tech chips |
| `ImageUploader.tsx` | `onScan`, `isBusy` | Hidden file input, drag-and-drop dropzone, object-URL preview with cleanup, MIME/size validation, Scan button |
| `CameraScanner.tsx` | `onFrame` | Video element, QR reticle, ready/capturing status bar with capture count, Start/Stop and the only decode trigger ("Scan frame"), plus laptop-camera guidance |
| `ResultsPanel.tsx` | `phase`, `result`, `error`, `analysisError`, `source` | Progress rail, detection/decoding pills, metadata table, decoded payload with "Open payload" link, verdict card, findings table |
| `Icons.tsx` | SVG props | Reusable inline icons (QR mark, upload, camera, scan, alert, loader, stop, sun, moon) |

Verdict styling maps backend statuses as follows: `no_known_threat_detected` → success, `suspicious` → warning, `potentially_malicious` → danger, `inconclusive` → info. Findings are color-coded by severity (`high`, `medium`, `low`).

## API client

`src/services/api.ts` exports a configured Axios instance with `baseURL` from `VITE_API_BASE_URL` (default `http://127.0.0.1:8000`, trailing slashes removed) and a 30-second timeout.

| Function | Request | Returns |
| --- | --- | --- |
| `scanQrImage(file, signal?)` | `POST /api/scan-qr`, `FormData` field `file` | Normalized `ScanResult` |
| `analyzeUrl(url, signal?)` | `POST /api/analyze-url`, JSON `{ url }` | `SecurityAnalysis` |
| `toApiErrorMessage(error, fallback)` | — | Human-readable error string |

`normalizeScanResponse()` bridges the documented response shape and the current backend response shape:

| `ScanResult` field | Preferred source | Fallback |
| --- | --- | --- |
| `content` | `content` | `decoded_data` |
| `detected` | `detected` | derived from `decoded` |
| `decoded` | `decoded` | non-empty content or `success`/`succes` |
| `isUrl` | `is_url` | URL protocol heuristic on `content` |
| `analysis` | `analysis` (validated) | `null` → triggers follow-up analysis |
| `engine`, `preprocessing`, `processingTimeMs` | matching fields | `null` → UI shows `Not reported`; backend now supplies these for scan responses |
| `filename` | `filename` | selected/uploaded file name |

`normalizeSecurityAnalysis()` type-checks `status`, `risk_score`, `findings`, and `message`; malformed findings are dropped. `toApiErrorMessage()` recursively extracts `detail`/`details`/`message`/`msg`/`error` from error payloads, adds specific text for 413/415, and reports unreachable-backend errors with the configured base URL.

## Types

`src/types/qr.ts` defines:

- `ScanSource`, `ScanPhase`
- `SecurityFinding` (`rule`, `severity`, `description`, optional `matched_keywords`, `score`)
- `SecurityAnalysis` (`status`, `risk_score`, `findings`, `message`)
- `RawScanResponse` — wire format, containing both current and documented field names
- `ScanResult` — normalized view model consumed by `ResultsPanel`

## Styling and theming

- `index.css` imports Google Fonts (Space Grotesk for UI text, IBM Plex Mono for technical labels) and Tailwind CSS v4.
- Dark and light palettes are declared as CSS variables; `@theme inline` exposes them as Tailwind tokens such as `canvas`, `panel`, `tile`, `line`, `ink`, `muted`, `accent`, `warning`, `success`, `danger`, `info`, `input`, `hover`, and `overlay`. Components use these tokens instead of raw hex values.
- Theme precedence: `localStorage['qrshield-theme']`, then OS `prefers-color-scheme`, then dark. `index.html` applies the theme before React mounts to avoid a flash. Toggling updates both the `data-theme` attribute and local storage.
- `App.css` provides focus-visible rings, scroll-reveal transitions on `[data-reveal]`, the `.scanline` animation, and a `prefers-reduced-motion` fallback.

## PWA

`vite.config.ts` registers a service worker with `registerType: 'autoUpdate'` and a manifest named `QRShield` (`display: standalone`, theme/background `#080F1C`, `start_url: /`). The production output in `dist/` includes the service worker and manifest.

## Verification

```powershell
cd frontend
npm run lint
npm run build
npm run preview
```

Manual smoke test: start the backend, open the dev server, scan a sample QR image, confirm that decoded content and security findings appear, then switch to camera mode, start the preview, confirm nothing decodes automatically, and press **Scan frame** to decode one captured frame (requires camera permission on `localhost` or HTTPS).

## Known limitations

- The normalizer still accepts legacy response shapes without decoder metadata; those rows display `Not reported` only when an older backend or an error response omits the fields.
- The manifest references `/pwa-192x192.png` and `/pwa-512x512.png`, but those PNG files are not present in `public/`; add them before relying on install prompts.
- The backend now uses OpenCV detection/decoding with CLAHE, Gaussian blur, Otsu, adaptive thresholding, upscaling, center-crop candidates, and ZXing-C++ attempted on every candidate. See [backend documentation](backend.md#computer-vision-pipeline) for details.
- Camera capture still depends on browser `getUserMedia` autofocus quality; very small or badly lit codes may need a second manual frame.
- No frontend test suite exists; verification relies on lint, build, and manual checks.
