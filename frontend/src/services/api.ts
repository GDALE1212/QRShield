import axios from 'axios'
import type {
  RawScanResponse,
  ScanResult,
  SecurityAnalysis,
  SecurityFinding,
} from '../types/qr'

const configuredBaseUrl = import.meta.env.VITE_API_BASE_URL?.trim()

export const API_BASE_URL = configuredBaseUrl
  ? configuredBaseUrl.replace(/\/+$/, '')
  : import.meta.env.DEV
    ? ''
    : 'http://127.0.0.1:8000'

const API_BASE_URL_LABEL = API_BASE_URL || window.location.origin

const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30000,
})

interface ApiErrorShape {
  detail?: unknown
  details?: unknown
  message?: unknown
}

function extractDetail(value: unknown, depth = 0): string | null {
  if (depth > 3) {
    return null
  }

  if (typeof value === 'string' && value.trim()) {
    return value.trim()
  }

  if (Array.isArray(value)) {
    const parts = value
      .map((item) => extractDetail(item, depth + 1))
      .filter((part): part is string => part !== null)

    return parts.length > 0 ? parts.join(' ') : null
  }

  if (value && typeof value === 'object') {
    const record = value as Record<string, unknown>

    for (const key of ['detail', 'details', 'message', 'msg', 'error']) {
      const detail = extractDetail(record[key], depth + 1)

      if (detail) {
        return detail
      }
    }
  }

  return null
}

export function toApiErrorMessage(error: unknown, fallback: string): string {
  if (axios.isAxiosError<ApiErrorShape>(error)) {
    const status = error.response?.status
    const detail = extractDetail(error.response?.data)

    if (status === 413) {
      return detail ?? 'Image size exceeds the 5 MB limit.'
    }

    if (status === 415) {
      return detail ?? 'Unsupported image format.'
    }

    if (status !== undefined && detail) {
      return `API error ${status}: ${detail}`
    }

    if (!error.response || error.code === 'ERR_NETWORK') {
      return `Cannot reach QRShield API at ${API_BASE_URL_LABEL}. Start the backend and try again.`
    }

    return detail ?? error.message ?? fallback
  }

  return error instanceof Error ? error.message : fallback
}

function isHttpUrl(value: string | null): boolean {
  if (!value) {
    return false
  }

  try {
    const parsed = new URL(value)
    return parsed.protocol === 'http:' || parsed.protocol === 'https:'
  } catch {
    return false
  }
}

function isSecurityFinding(value: unknown): value is SecurityFinding {
  if (!value || typeof value !== 'object') {
    return false
  }

  const record = value as Record<string, unknown>

  return (
    typeof record.rule === 'string' &&
    typeof record.description === 'string' &&
    typeof record.score === 'number'
  )
}

function normalizeSecurityAnalysis(value: unknown): SecurityAnalysis | null {
  if (!value || typeof value !== 'object') {
    return null
  }

  const record = value as Record<string, unknown>

  if (typeof record.status !== 'string') {
    return null
  }

  const findings = Array.isArray(record.findings)
    ? record.findings.filter(isSecurityFinding).map((finding) => ({
        ...finding,
        severity:
          typeof finding.severity === 'string' ? finding.severity : 'unknown',
        matched_keywords: Array.isArray(finding.matched_keywords)
          ? finding.matched_keywords.filter(
              (keyword): keyword is string => typeof keyword === 'string',
            )
          : undefined,
      }))
    : []

  return {
    status: record.status,
    risk_score:
      typeof record.risk_score === 'number' && Number.isFinite(record.risk_score)
        ? record.risk_score
        : 0,
    findings,
    message: typeof record.message === 'string' ? record.message : '',
  }
}

function normalizeScanResponse(
  data: RawScanResponse,
  fallbackFilename: string,
): ScanResult {
  const rawContent =
    typeof data.content === 'string' && data.content.trim()
      ? data.content.trim()
      : typeof data.decoded_data === 'string' && data.decoded_data.trim()
        ? data.decoded_data.trim()
        : null

  const legacySuccess = data.success === true || data.succes === true
  const decoded =
    typeof data.decoded === 'boolean'
      ? data.decoded
      : rawContent !== null || legacySuccess
  const detected =
    typeof data.detected === 'boolean' ? data.detected : decoded
  const processingTimeMs =
    typeof data.processing_time_ms === 'number' &&
    Number.isFinite(data.processing_time_ms)
      ? data.processing_time_ms
      : null

  return {
    detected,
    decoded,
    content: rawContent,
    engine:
      typeof data.engine === 'string' && data.engine.trim()
        ? data.engine.trim()
        : null,
    preprocessing:
      typeof data.preprocessing === 'string' && data.preprocessing.trim()
        ? data.preprocessing.trim()
        : null,
    filename:
      typeof data.filename === 'string' && data.filename.trim()
        ? data.filename.trim()
        : fallbackFilename,
    processingTimeMs,
    isUrl:
      typeof data.is_url === 'boolean' ? data.is_url : isHttpUrl(rawContent),
    analysis: normalizeSecurityAnalysis(data.analysis),
    message: typeof data.message === 'string' ? data.message : null,
  }
}

function createFormData(file: File): FormData {
  const formData = new FormData()
  formData.append('file', file, file.name)
  return formData
}

async function postScanFrame(
  path: string,
  file: File,
  signal?: AbortSignal,
): Promise<ScanResult> {
  const response = await api.post<RawScanResponse>(
    path,
    createFormData(file),
    { signal },
  )

  return normalizeScanResponse(response.data ?? {}, file.name)
}

export async function scanQrImage(
  file: File,
  signal?: AbortSignal,
): Promise<ScanResult> {
  return postScanFrame('/api/scan-qr', file, signal)
}

export async function scanCameraFrame(
  file: File,
  signal?: AbortSignal,
): Promise<ScanResult> {
  return postScanFrame('/api/scan-frame', file, signal)
}

export async function analyzeUrl(
  url: string,
  signal?: AbortSignal,
): Promise<SecurityAnalysis> {
  const response = await api.post<unknown>(
    '/api/analyze-url',
    { url },
    { signal },
  )

  const analysis = normalizeSecurityAnalysis(response.data)

  if (!analysis) {
    throw new Error('The URL analysis response was invalid.')
  }

  return analysis
}
