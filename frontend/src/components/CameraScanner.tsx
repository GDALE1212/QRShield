import { useCameraScanner } from '../hooks/useCameraScanner'
import type { ScanResult } from '../types/qr'
import { AlertIcon, CameraIcon, LoaderIcon, ScanIcon, StopIcon } from './Icons'

interface CameraScannerProps {
  onFrame: (file: File) => Promise<ScanResult | null>
}

export function CameraScanner({ onFrame }: CameraScannerProps) {
  const {
    videoRef,
    canvasRef,
    status,
    message,
    error,
    framesScanned,
    isActive,
    start,
    stop,
    captureAndScan,
  } = useCameraScanner(onFrame)

  const statusLabel =
    status === 'starting'
      ? 'INITIALIZING'
      : status === 'capturing'
        ? 'CAPTURING'
        : status === 'scanning'
          ? 'READY'
          : status === 'error'
            ? 'ERROR'
            : 'OFFLINE'

  return (
    <div>
      <div className="relative aspect-[4/3] overflow-hidden rounded-lg bg-input sm:aspect-video">
        <video
          ref={videoRef}
          muted
          playsInline
          className={`h-full w-full object-cover ${isActive ? 'opacity-100' : 'opacity-0'}`}
        />
        <canvas ref={canvasRef} className="hidden" aria-hidden="true" />

        <div className="pointer-events-none absolute inset-0">
          <div className="absolute inset-x-5 top-5 bottom-5 sm:inset-x-12 sm:top-8 sm:bottom-8">
            <span className="absolute left-0 top-0 h-7 w-7 rounded-tl-md border-l-2 border-t-2 border-ink/80" />
            <span className="absolute right-0 top-0 h-7 w-7 rounded-tr-md border-r-2 border-t-2 border-ink/80" />
            <span className="absolute bottom-0 left-0 h-7 w-7 rounded-bl-md border-b-2 border-l-2 border-ink/80" />
            <span className="absolute bottom-0 right-0 h-7 w-7 rounded-br-md border-b-2 border-r-2 border-ink/80" />
            {status === 'capturing' && (
              <span className="scanline absolute left-2 right-2 top-2 h-px bg-ink/70" />
            )}
          </div>
        </div>

        {!isActive && (
          <div className="absolute inset-0 grid place-items-center bg-overlay p-6 text-center">
            <div>
              <div className="mx-auto grid h-12 w-12 place-items-center rounded-md bg-tile text-muted">
                <CameraIcon className="icon-soft-red h-6 w-6" />
              </div>
              <p className="mt-3 text-sm text-ink">Camera feed idle</p>
              <p className="mt-1 text-xs text-muted">
                Preview only — decoding starts when you press Scan frame
              </p>
            </div>
          </div>
        )}

        {isActive && (
          <div className="absolute inset-x-0 bottom-0 flex items-center justify-between bg-overlay px-4 py-2 font-mono text-[10px] uppercase tracking-wider text-muted">
            <span
              className={
                status === 'capturing'
                  ? 'text-warning'
                  : status === 'scanning'
                    ? 'text-success'
                    : 'text-ink'
              }
            >
              {statusLabel}
            </span>
            <span>Frame {framesScanned.toString().padStart(3, '0')}</span>
          </div>
        )}
      </div>

      {error && (
        <div
          role="alert"
          className="mt-3 flex items-start gap-2 rounded-md border-l-2 border-l-danger bg-input p-3"
        >
          <AlertIcon className="icon-soft-red mt-px h-4 w-4 shrink-0" />
          <div>
            <p className="font-mono text-[10px] uppercase tracking-widest text-danger">
              Camera unavailable
            </p>
            <p className="mt-1 text-xs leading-relaxed text-muted">{error}</p>
          </div>
        </div>
      )}

      {!error && message && (
        <p className="mt-3 rounded-md border-l-2 border-l-line bg-input px-3 py-2 font-mono text-[11px] leading-relaxed text-muted">
          {message}
        </p>
      )}

      <div className="mt-4 grid gap-2 sm:grid-cols-2">
        <button
          type="button"
          className="focus-ring flex items-center justify-center gap-2 rounded-md bg-accent px-4 py-3 font-mono text-xs uppercase tracking-widest text-canvas transition-colors hover:bg-accent-hover disabled:cursor-not-allowed disabled:bg-disabled disabled:text-muted disabled:opacity-100"
          onClick={() => (isActive ? stop() : void start())}
          disabled={status === 'starting' || status === 'capturing'}
        >
          {status === 'starting' ? (
            <LoaderIcon className="h-4 w-4 animate-spin" />
          ) : isActive ? (
            <StopIcon className="h-4 w-4" />
          ) : (
            <CameraIcon className="h-4 w-4" />
          )}
          {isActive
            ? 'Stop camera'
            : status === 'starting'
              ? 'Starting'
              : 'Start camera'}
        </button>

        <button
          type="button"
          className="focus-ring flex items-center justify-center gap-2 rounded-md bg-info px-4 py-3 font-mono text-xs uppercase tracking-widest text-canvas transition-colors hover:bg-accent-hover disabled:cursor-not-allowed disabled:bg-disabled disabled:text-muted disabled:opacity-100"
          onClick={() => void captureAndScan()}
          disabled={!isActive || status === 'capturing'}
        >
          <ScanIcon className="h-4 w-4" />
          Scan frame
        </button>
      </div>

      <p className="mt-3 text-xs leading-relaxed text-muted">
        For laptop webcams, hold the QR 15–25 cm away, keep it flat, and avoid
        screen glare. Press Scan frame once the code looks sharp in the preview.
      </p>

      <p className="mt-3 font-mono text-[10px] uppercase leading-relaxed tracking-wider text-muted">
        One frame per click · Posted to /api/scan-frame · Camera access requires HTTPS or localhost
      </p>
    </div>
  )
}
