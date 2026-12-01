import { useCallback, useEffect, useRef, useState } from 'react'
import { toApiErrorMessage } from '../services/api'
import type { ScanResult } from '../types/qr'

const MAX_CAMERA_FRAME_BYTES = 4_500_000
const JPEG_FRAME_QUALITY = 0.95

export type CameraStatus =
  | 'idle'
  | 'starting'
  | 'scanning'
  | 'capturing'
  | 'error'
  | 'stopped'

function canvasToBlob(
  canvas: HTMLCanvasElement,
  type: string,
  quality?: number,
): Promise<Blob | null> {
  return new Promise((resolve) => {
    canvas.toBlob(resolve, type, quality)
  })
}

function cameraErrorMessage(error: unknown): string {
  if (error instanceof DOMException) {
    if (error.name === 'NotAllowedError' || error.name === 'SecurityError') {
      return 'Camera permission was denied. Allow camera access in your browser and try again.'
    }

    if (error.name === 'NotFoundError' || error.name === 'DevicesNotFoundError') {
      return 'No camera was found on this device.'
    }

    if (error.name === 'NotReadableError') {
      return 'The camera is already in use by another application.'
    }
  }

  return error instanceof Error
    ? error.message
    : 'Could not start the camera.'
}

export function useCameraScanner(
  onFrame: (file: File) => Promise<ScanResult | null>,
) {
  const videoRef = useRef<HTMLVideoElement>(null)
  const canvasRef = useRef<HTMLCanvasElement>(null)
  const streamRef = useRef<MediaStream | null>(null)
  const captureInFlightRef = useRef(false)

  const [status, setStatus] = useState<CameraStatus>('idle')
  const [message, setMessage] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [framesScanned, setFramesScanned] = useState(0)

  const stop = useCallback(() => {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((track) => track.stop())
      streamRef.current = null
    }

    if (videoRef.current) {
      videoRef.current.srcObject = null
    }

    setStatus((current) => (current === 'error' ? current : 'stopped'))
  }, [])

  const captureAndScan = useCallback(async () => {
    if (captureInFlightRef.current) {
      return
    }

    const video = videoRef.current
    const canvas = canvasRef.current

    if (
      !video ||
      !canvas ||
      video.readyState < 2 ||
      !video.videoWidth ||
      !video.videoHeight
    ) {
      setMessage('Camera preview is still loading. Wait a moment, then press Scan frame again.')
      return
    }

    captureInFlightRef.current = true
    setStatus('capturing')

    try {
      const context = canvas.getContext('2d')

      if (!context) {
        throw new Error('Canvas capture is unavailable in this browser.')
      }

      canvas.width = video.videoWidth
      canvas.height = video.videoHeight
      context.drawImage(video, 0, 0, canvas.width, canvas.height)

      let blob = await canvasToBlob(canvas, 'image/png')

      if (!blob || blob.size > MAX_CAMERA_FRAME_BYTES) {
        blob = await canvasToBlob(canvas, 'image/jpeg', JPEG_FRAME_QUALITY)
      }

      if (!blob) {
        throw new Error('Could not capture a camera frame.')
      }

      const extension = blob.type === 'image/png' ? 'png' : 'jpg'
      const frame = new File(
        [blob],
        `camera-frame-${Date.now()}.${extension}`,
        { type: blob.type },
      )
      const result = await onFrame(frame)

      setFramesScanned((count) => count + 1)

      if (!result) {
        setMessage('Frame scan failed. Check the API connection and try again.')
        setStatus('scanning')
        return
      }

      if (result.decoded && result.content) {
        setMessage('QR payload decoded. The camera stays open; press Scan frame to scan another code.')
        setStatus('scanning')
        return
      }

      setMessage(
        result.detected
          ? 'QR detected but not decoded. Hold steady, move closer, and improve lighting.'
          : result.message ??
              'No QR code detected. Hold the code inside the frame and press Scan frame again.',
      )
      setStatus('scanning')
    } catch (failure) {
      setMessage(toApiErrorMessage(failure, 'Frame capture failed.'))
      setStatus('scanning')
    } finally {
      captureInFlightRef.current = false
    }
  }, [onFrame])

  const start = useCallback(async () => {
    setError(null)
    setMessage('Requesting camera access…')
    setStatus('starting')

    if (!navigator.mediaDevices?.getUserMedia) {
      const text =
        'Camera access is not available in this browser. Use HTTPS or localhost.'
      setError(text)
      setMessage(text)
      setStatus('error')
      return
    }

    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: false,
        video: {
          width: { ideal: 1920 },
          height: { ideal: 1080 },
          frameRate: { ideal: 30 },
        },
      })

      const video = videoRef.current

      if (!video) {
        stream.getTracks().forEach((track) => track.stop())
        throw new Error('Camera preview is unavailable.')
      }

      streamRef.current = stream
      video.srcObject = stream
      await video.play()

      setStatus('scanning')
      setMessage(
        'Camera preview active. Align a QR code, then press Scan frame to decode it.',
      )
      setFramesScanned(0)
    } catch (failure) {
      stop()
      const text = cameraErrorMessage(failure)
      setError(text)
      setMessage(text)
      setStatus('error')
    }
  }, [stop])

  useEffect(() => stop, [stop])

  const isActive =
    status === 'starting' || status === 'scanning' || status === 'capturing'

  return {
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
  }
}
