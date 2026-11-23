export type ScanSource = 'image' | 'camera'

export type ScanPhase =
  | 'idle'
  | 'uploading'
  | 'processing'
  | 'analyzing'
  | 'complete'
  | 'error'

export interface SecurityFinding {
  rule: string
  severity: string
  description: string
  matched_keywords?: string[]
  score: number
}

export interface SecurityAnalysis {
  status: string
  risk_score: number
  findings: SecurityFinding[]
  message: string
}

export interface RawScanResponse {
  detected?: boolean
  decoded?: boolean
  content?: string | null
  engine?: string | null
  preprocessing?: string | null
  filename?: string | null
  processing_time_ms?: number | null
  success?: boolean
  succes?: boolean
  decoded_data?: string | null
  is_url?: boolean
  analysis?: unknown
  message?: string | null
  detail?: unknown
  details?: unknown
}

export interface ScanResult {
  detected: boolean
  decoded: boolean
  content: string | null
  engine: string | null
  preprocessing: string | null
  filename: string | null
  processingTimeMs: number | null
  isUrl: boolean
  analysis: SecurityAnalysis | null
  message: string | null
}
