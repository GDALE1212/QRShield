import { useEffect, useRef, useState } from 'react'
import type { DragEvent } from 'react'
import { formatBytes } from '../utils/format'
import { validateImageFile } from '../utils/image'
import { AlertIcon, LoaderIcon, ScanIcon, UploadIcon } from './Icons'

interface ImageUploaderProps {
  onScan: (file: File) => void
  isBusy: boolean
}

const ACCEPTED_TYPES =
  'image/png,image/jpeg,image/webp,image/bmp,image/tiff,.png,.jpg,.jpeg,.webp,.bmp,.tif,.tiff'

export function ImageUploader({ onScan, isBusy }: ImageUploaderProps) {
  const [selectedFile, setSelectedFile] = useState<File | null>(null)
  const [previewUrl, setPreviewUrl] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [dragging, setDragging] = useState(false)
  const inputRef = useRef<HTMLInputElement>(null)
  const previewUrlRef = useRef<string | null>(null)

  useEffect(
    () => () => {
      if (previewUrlRef.current) {
        URL.revokeObjectURL(previewUrlRef.current)
      }
    },
    [],
  )

  const releasePreview = () => {
    if (previewUrlRef.current) {
      URL.revokeObjectURL(previewUrlRef.current)
      previewUrlRef.current = null
    }
  }

  const acceptFile = (file: File | undefined) => {
    if (!file) {
      return
    }

    const validationError = validateImageFile(file)

    if (validationError) {
      setError(validationError)
      return
    }

    releasePreview()

    const url = URL.createObjectURL(file)
    previewUrlRef.current = url
    setPreviewUrl(url)
    setError(null)
    setSelectedFile(file)
  }

  const handleDrop = (event: DragEvent<HTMLDivElement>) => {
    event.preventDefault()
    setDragging(false)
    acceptFile(event.dataTransfer.files[0])
  }

  const handleDragLeave = (event: DragEvent<HTMLDivElement>) => {
    if (
      event.relatedTarget instanceof Node &&
      event.currentTarget.contains(event.relatedTarget)
    ) {
      return
    }

    setDragging(false)
  }

  const clearSelection = () => {
    releasePreview()
    setPreviewUrl(null)
    setSelectedFile(null)
    setError(null)

    if (inputRef.current) {
      inputRef.current.value = ''
    }
  }

  return (
    <div>
      <input
        ref={inputRef}
        type="file"
        accept={ACCEPTED_TYPES}
        className="sr-only"
        aria-label="Choose a QR code image"
        onChange={(event) => acceptFile(event.target.files?.[0])}
      />

      <div
        className={`relative flex min-h-64 flex-col items-center justify-center rounded-lg border p-5 text-center transition-colors sm:min-h-72 ${
          dragging ? 'border-brand/60 bg-active' : 'border-line/60 bg-input'
        }`}
        onDragEnter={(event) => {
          event.preventDefault()
          setDragging(true)
        }}
        onDragOver={(event) => {
          event.preventDefault()
          setDragging(true)
        }}
        onDragLeave={handleDragLeave}
        onDrop={handleDrop}
      >
        {previewUrl && selectedFile ? (
          <div className="flex w-full flex-col items-center gap-3">
            <img
              src={previewUrl}
              alt="Selected QR code preview"
              className="max-h-56 max-w-full rounded-md object-contain"
            />
            <span className="font-mono text-[10px] uppercase tracking-widest text-muted">
              Image preview — ready for scan
            </span>
          </div>
        ) : (
          <div className="flex flex-col items-center gap-3">
            <div className="rounded-md bg-brand/10 p-3 text-brand">
              <UploadIcon className="h-6 w-6" />
            </div>
            <div>
              <p className="text-sm font-medium text-ink">
                Drop a QR code image here
              </p>
              <p className="mt-1 text-xs text-muted">
                or choose a file from your device
              </p>
            </div>
            <button
              type="button"
              className="focus-ring rounded-md bg-accent px-4 py-2 font-mono text-[11px] uppercase tracking-wider text-canvas transition-colors hover:bg-accent-hover disabled:cursor-not-allowed disabled:bg-disabled disabled:text-muted disabled:opacity-100"
              onClick={() => inputRef.current?.click()}
              disabled={isBusy}
            >
              Choose image
            </button>
          </div>
        )}
      </div>

      <div className="mt-3 flex flex-wrap items-center justify-between gap-2 font-mono text-[10px] uppercase tracking-wider text-muted">
        <span>PNG · JPEG · WEBP · BMP · TIFF</span>
        <span>Max 5 MB</span>
      </div>

      {selectedFile && (
        <div className="mt-3 flex items-center gap-3 rounded-md bg-input px-3 py-2">
          <div className="min-w-0 flex-1">
            <p className="font-mono text-[10px] uppercase tracking-wider text-muted">
              Selected file
            </p>
            <p className="truncate text-xs text-ink" title={selectedFile.name}>
              {selectedFile.name}
            </p>
          </div>
          <span className="whitespace-nowrap font-mono text-[11px] text-muted">
            {formatBytes(selectedFile.size)}
          </span>
          <button
            type="button"
            className="focus-ring rounded-md px-2 py-1 font-mono text-[10px] uppercase tracking-wider text-muted transition-colors hover:bg-hover hover:text-ink disabled:cursor-not-allowed disabled:bg-disabled disabled:text-muted disabled:opacity-100"
            onClick={clearSelection}
            disabled={isBusy}
          >
            Clear
          </button>
        </div>
      )}

      {error && (
        <div
          role="alert"
          className="mt-3 flex items-start gap-2 rounded-md border-l-2 border-l-danger bg-input p-3 text-xs text-ink"
        >
          <AlertIcon className="mt-px h-4 w-4 shrink-0 text-danger" />
          <div>
            <p className="font-mono text-[10px] uppercase tracking-widest text-danger">
              Invalid image
            </p>
            <p className="mt-1 text-muted">{error}</p>
          </div>
        </div>
      )}

      <button
        type="button"
        className="focus-ring mt-4 flex w-full items-center justify-center gap-2 rounded-md bg-accent px-4 py-3 font-mono text-xs uppercase tracking-widest text-canvas transition-colors hover:bg-accent-hover disabled:cursor-not-allowed disabled:bg-disabled disabled:text-muted disabled:opacity-100"
        onClick={() => selectedFile && onScan(selectedFile)}
        disabled={!selectedFile || isBusy}
      >
        {isBusy ? (
          <LoaderIcon className="h-4 w-4 animate-spin" />
        ) : (
          <ScanIcon className="h-4 w-4" />
        )}
        {isBusy ? 'Scanning image' : 'Scan image'}
      </button>
    </div>
  )
}
