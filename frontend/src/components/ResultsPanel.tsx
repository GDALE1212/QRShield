import type { ScanPhase, ScanResult, ScanSource } from '../types/qr'
import { formatDuration } from '../utils/format'
import { AlertIcon, LoaderIcon, ScanIcon } from './Icons'

interface ResultsPanelProps {
  phase: ScanPhase
  result: ScanResult | null
  error: string | null
  analysisError: string | null
  source: ScanSource | null
}

const PROCESS_STEPS = ['TRANSFER', 'CV ANALYSIS', 'URL ASSESSMENT']

const PHASE_LABELS: Record<ScanPhase, string> = {
  idle: '',
  uploading: 'TRANSFERRING',
  processing: 'PROCESSING',
  analyzing: 'ANALYZING',
  complete: 'COMPLETE',
  error: 'FAILED',
}

const VERDICT_LABELS: Record<string, string> = {
  no_known_threat_detected: 'No known threat detected',
  suspicious: 'Suspicious',
  potentially_malicious: 'Potentially malicious',
  inconclusive: 'Inconclusive',
}

const VERDICT_STYLES: Record<string, string> = {
  no_known_threat_detected: 'border-l-success bg-input text-ink',
  suspicious: 'border-l-warning bg-tile text-ink',
  potentially_malicious: 'border-l-danger bg-danger text-canvas',
  inconclusive: 'border-l-info bg-input text-muted',
}

function activeStepIndex(phase: ScanPhase): number {
  if (phase === 'uploading') return 0
  if (phase === 'processing') return 1
  if (phase === 'analyzing') return 2
  if (phase === 'complete') return 2
  return -1
}

function statusStyle(value: boolean | null): string {
  if (value === null) return 'bg-input text-muted'
  return value ? 'bg-success text-canvas' : 'bg-danger text-canvas'
}

function severityStyle(severity: string): string {
  if (severity === 'high') return 'rounded-md bg-danger px-2 py-0.5 text-canvas'
  if (severity === 'medium') return 'rounded-md bg-warning px-2 py-0.5 text-canvas'
  if (severity === 'low') return 'rounded-md bg-success px-2 py-0.5 text-canvas'
  return 'text-muted'
}

function MetadataItem({
  label,
  value,
}: {
  label: string
  value: string | null
}) {
  const displayValue = value && value.trim() ? value : 'Not reported'

  return (
    <div className="px-4 py-3">
      <dt className="font-mono text-[10px] uppercase tracking-widest text-muted">
        {label}
      </dt>
      <dd
        className="mt-1 truncate font-mono text-[11px] text-ink"
        title={displayValue}
      >
        {displayValue}
      </dd>
    </div>
  )
}

export function ResultsPanel({
  phase,
  result,
  error,
  analysisError,
  source,
}: ResultsPanelProps) {
  const isBusy =
    phase === 'uploading' || phase === 'processing' || phase === 'analyzing'
  const activeStep = activeStepIndex(phase)
  const phaseStyle = phaseStyleFor(phase, isBusy)
  const analysis = result?.analysis ?? null

  return (
    <section className="flex min-h-[560px] flex-col overflow-hidden rounded-lg border border-panel-border bg-panel shadow-panel">
      <header className="flex items-center justify-between gap-3 px-5 py-4">
        <div className="flex items-center gap-2">
          <span className="h-3 w-1 rounded-full bg-brand" aria-hidden="true" />
          <h2 className="font-mono text-sm font-semibold uppercase tracking-[0.22em] text-accent">
            Result
          </h2>
        </div>
        {phase !== 'idle' && (
          <span
            className={`rounded-md px-2 py-1 font-mono text-[10px] uppercase tracking-widest ${phaseStyle}`}
          >
            {PHASE_LABELS[phase]}
          </span>
        )}
      </header>

      {phase !== 'idle' && (
        <div className="grid grid-cols-2 gap-1 px-4 pb-3 sm:grid-cols-3">
          {PROCESS_STEPS.map((step, index) => (
            <div
              key={step}
              className={`rounded-md px-2 py-2 text-center font-mono text-[9px] uppercase tracking-wider sm:text-[10px] ${
                index === activeStep
                  ? 'bg-accent text-canvas'
                  : index < activeStep
                    ? 'text-success'
                    : 'text-muted'
              }`}
            >
              {step}
            </div>
          ))}
        </div>
      )}

      {error && (
        <div
          role="alert"
          className="mx-4 mt-1 flex items-start gap-2 rounded-md border-l-2 border-l-danger bg-input p-3"
        >
          <AlertIcon className="mt-px h-4 w-4 shrink-0 text-danger" />
          <div>
            <p className="font-mono text-[10px] uppercase tracking-widest text-danger">
              Scan failed
            </p>
            <p className="mt-1 text-xs leading-relaxed text-muted">{error}</p>
          </div>
        </div>
      )}

      {!result && (phase === 'idle' || isBusy) && (
        <div className="relative flex flex-1 flex-col items-center justify-center bg-input p-6 text-center">
          {isBusy ? (
            <>
              <LoaderIcon className="h-7 w-7 animate-spin text-muted" />
              <p className="mt-4 font-mono text-[11px] uppercase tracking-widest text-ink">
                {phase === 'analyzing'
                  ? 'Assessing URL rules'
                  : phase === 'uploading'
                    ? 'Transferring image'
                    : 'Running CV detection'}
              </p>
              <p className="mt-1 text-xs text-muted">
                Decoded payload will appear here when processing completes.
              </p>
            </>
          ) : (
            <>
              <div className="rounded-md bg-brand/10 p-3 text-brand">
                <ScanIcon className="h-6 w-6" />
              </div>
              <p className="mt-4 font-mono text-[11px] uppercase tracking-widest text-muted">
                Awaiting input
              </p>
              <p className="mt-1 max-w-xs text-xs leading-relaxed text-muted">
                Upload an image or start the camera to inspect a QR payload.
              </p>
            </>
          )}
        </div>
      )}

      {result && (
        <>
          <div className="grid gap-3 px-5 pb-4 sm:grid-cols-2">
            <div className="rounded-md bg-input px-4 py-3">
              <p className="font-mono text-[10px] uppercase tracking-widest text-muted">
                QR detection
              </p>
              <p
                className={`mt-2 inline-block rounded-md px-3 py-2 font-mono text-xs uppercase tracking-wider ${statusStyle(result.detected)}`}
                aria-live="polite"
              >
                {result.detected ? 'Detected' : 'Not detected'}
              </p>
            </div>
            <div className="rounded-md bg-input px-4 py-3">
              <p className="font-mono text-[10px] uppercase tracking-widest text-muted">
                QR decoding
              </p>
              <p
                className={`mt-2 inline-block rounded-md px-3 py-2 font-mono text-xs uppercase tracking-wider ${statusStyle(result.decoded)}`}
                aria-live="polite"
              >
                {result.decoded ? 'Decoded' : 'Not decoded'}
              </p>
            </div>
          </div>

          <dl className="grid grid-cols-2 border-y border-line/40 bg-input sm:grid-cols-3 xl:grid-cols-5">
            <MetadataItem label="Decoder" value={result.engine} />
            <MetadataItem label="Preprocessing" value={result.preprocessing} />
            <MetadataItem
              label="Processing time"
              value={formatDuration(result.processingTimeMs)}
            />
            <MetadataItem
              label="Source"
              value={source === 'camera' ? 'Live camera' : 'Image upload'}
            />
            <MetadataItem label="File" value={result.filename} />
          </dl>

          <div className="px-5 py-4">
            <div className="mb-2 flex items-center justify-between gap-3">
              <h3 className="font-mono text-[10px] uppercase tracking-widest text-muted">
                Decoded payload
              </h3>
              <span className="font-mono text-[10px] uppercase tracking-wider text-muted">
                {result.isUrl ? 'HTTP(S) URL' : 'Text'}
              </span>
            </div>

            {result.decoded && result.content ? (
              <>
                <pre className="max-h-40 overflow-auto whitespace-pre-wrap break-all rounded-md bg-input p-3 font-mono text-xs leading-relaxed text-ink">
                  {result.content}
                </pre>
                {result.isUrl && (
                  <p className="mt-2 font-mono text-[10px] uppercase leading-relaxed tracking-wider text-muted">
                    Review the assessment below before opening this link.{' '}
                    <a
                      href={result.content}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="text-accent underline decoration-accent/50 underline-offset-4 hover:decoration-accent"
                    >
                      Open payload
                    </a>
                  </p>
                )}
              </>
            ) : (
              <p className="rounded-md bg-input p-3 text-xs leading-relaxed text-muted">
                {result.message ??
                  'No QR payload was decoded. Check image focus, lighting, and QR size, then retry the scan.'}
              </p>
            )}
          </div>

          <div className="flex-1 px-5 pb-5">
            <div className="mb-3 flex items-center justify-between gap-3">
              <h3 className="font-mono text-[10px] uppercase tracking-widest text-muted">
                Security assessment
              </h3>
              <span className="font-mono text-[10px] uppercase tracking-wider text-muted">
                Rule engine
              </span>
            </div>

            {analysisError && (
              <div className="mb-3 rounded-md border-l-2 border-l-warning bg-input p-3">
                <p className="font-mono text-[10px] uppercase tracking-widest text-warning">
                  Analysis unavailable
                </p>
                <p className="mt-1 text-xs leading-relaxed text-muted">
                  {analysisError}
                </p>
              </div>
            )}

            {!result.decoded && (
              <p className="rounded-md bg-input p-3 text-xs text-muted">
                Security assessment requires decoded QR content.
              </p>
            )}

            {result.decoded && !result.isUrl && !analysis && (
              <p className="rounded-md bg-input p-3 text-xs text-muted">
                Not applicable — the decoded payload is not an HTTP(S) URL.
              </p>
            )}

            {result.isUrl &&
              !analysis &&
              !analysisError &&
              phase !== 'analyzing' && (
                <p className="rounded-md bg-input p-3 text-xs text-muted">
                  No assessment was returned by the API.
                </p>
              )}

            {analysis && (
              <>
                <div
                  className={`rounded-md border-l-2 p-4 ${VERDICT_STYLES[analysis.status] ?? VERDICT_STYLES.inconclusive}`}
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="font-mono text-xs uppercase tracking-wider">
                      {VERDICT_LABELS[analysis.status] ?? analysis.status}
                    </span>
                    <span className="font-mono text-[11px]">
                      RISK SCORE {analysis.risk_score}
                    </span>
                  </div>
                  {analysis.message && (
                    <p className="mt-2 text-xs leading-relaxed opacity-80">
                      {analysis.message}
                    </p>
                  )}
                </div>

                <div className="mt-3 overflow-hidden rounded-md bg-input">
                  <div className="hidden grid-cols-[1.1fr_0.7fr_2fr_0.5fr] gap-3 bg-tile px-3 py-2 font-mono text-[10px] uppercase tracking-wider text-muted sm:grid">
                    <span>Rule</span>
                    <span>Severity</span>
                    <span>Description</span>
                    <span className="text-right">Score</span>
                  </div>

                  {analysis.findings.length === 0 ? (
                    <p className="px-3 py-3 font-mono text-[11px] text-muted">
                      No rule findings were reported.
                    </p>
                  ) : (
                    <div className="divide-y divide-line/40">
                      {analysis.findings.map((finding) => (
                        <div
                          key={`${finding.rule}-${finding.severity}`}
                          className="grid gap-1 px-3 py-2 sm:grid-cols-[1.1fr_0.7fr_2fr_0.5fr] sm:gap-3"
                        >
                          <span className="break-all font-mono text-[11px] text-ink">
                            {finding.rule}
                          </span>
                          <span>
                            <span
                              className={`font-mono text-[10px] uppercase tracking-wider ${severityStyle(finding.severity)}`}
                            >
                              {finding.severity}
                            </span>
                          </span>
                          <span className="text-xs leading-relaxed text-muted">
                            {finding.description}
                            {finding.matched_keywords &&
                              finding.matched_keywords.length > 0 && (
                                <span className="mt-0.5 block break-all font-mono text-[10px] text-muted">
                                  Matched: {finding.matched_keywords.join(', ')}
                                </span>
                              )}
                          </span>
                          <span className="font-mono text-[11px] text-ink sm:text-right">
                            +{finding.score}
                          </span>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              </>
            )}
          </div>
        </>
      )}
    </section>
  )
}

function phaseStyleFor(phase: ScanPhase, isBusy: boolean): string {
  if (phase === 'error') return 'bg-danger text-canvas'
  if (phase === 'complete') return 'bg-success text-canvas'
  if (isBusy) return 'bg-warning text-canvas'
  return 'text-muted'
}
