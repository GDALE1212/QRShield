import { useCallback, useEffect, useRef, useState } from 'react'
import {
  analyzeUrl,
  scanCameraFrame,
  scanQrImage,
  toApiErrorMessage,
} from '../services/api'
import type { ScanPhase, ScanResult, ScanSource } from '../types/qr'

export function useQrScan() {
  const [phase, setPhase] = useState<ScanPhase>('idle')
  const [result, setResult] = useState<ScanResult | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [analysisError, setAnalysisError] = useState<string | null>(null)
  const [source, setSource] = useState<ScanSource | null>(null)
  const controllerRef = useRef<AbortController | null>(null)

  useEffect(() => () => controllerRef.current?.abort(), [])

  const reset = useCallback(() => {
    controllerRef.current?.abort()
    controllerRef.current = null
    setPhase('idle')
    setResult(null)
    setError(null)
    setAnalysisError(null)
    setSource(null)
  }, [])

  const scanFile = useCallback(
    async (file: File, scanSource: ScanSource): Promise<ScanResult | null> => {
      controllerRef.current?.abort()

      const controller = new AbortController()
      controllerRef.current = controller

      setSource(scanSource)
      setError(null)
      setAnalysisError(null)
      setResult(null)
      setPhase('uploading')

      try {
        const scanResult =
          scanSource === 'camera'
            ? await scanCameraFrame(file, controller.signal)
            : await scanQrImage(file, controller.signal)

        if (controller.signal.aborted) {
          return null
        }

        setResult(scanResult)
        setPhase('processing')

        let finalResult = scanResult

        if (scanResult.decoded && scanResult.isUrl && !scanResult.analysis) {
          setPhase('analyzing')

          try {
            const analysis = await analyzeUrl(
              scanResult.content as string,
              controller.signal,
            )

            if (controller.signal.aborted) {
              return null
            }

            finalResult = { ...finalResult, analysis }
            setResult(finalResult)
          } catch (failure) {
            if (controller.signal.aborted) {
              return null
            }

            setAnalysisError(
              toApiErrorMessage(
                failure,
                'Security analysis could not be loaded.',
              ),
            )
          }
        }

        if (!controller.signal.aborted) {
          setPhase('complete')
        }

        return finalResult
      } catch (failure) {
        if (controller.signal.aborted) {
          return null
        }

        setError(toApiErrorMessage(failure, 'The QR scan could not be completed.'))
        setPhase('error')
        return null
      }
    },
    [],
  )

  const isBusy =
    phase === 'uploading' || phase === 'processing' || phase === 'analyzing'

  return {
    phase,
    result,
    error,
    analysisError,
    source,
    isBusy,
    scanFile,
    reset,
  }
}
