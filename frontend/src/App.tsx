import { useCallback, useEffect, useState } from 'react'
import { CameraScanner } from './components/CameraScanner'
import { ImageUploader } from './components/ImageUploader'
import { ResultsPanel } from './components/ResultsPanel'
import {
  CameraIcon,
  MoonIcon,
  QrMarkIcon,
  SunIcon,
  UploadIcon,
} from './components/Icons'
import { useQrScan } from './hooks/useQrScan'
import './App.css'

type ScanMode = 'image' | 'camera'
type Theme = 'dark' | 'light'

const NAV_ITEMS = [
  { id: 'scanner', label: 'Scanner', href: '#scanner' },
  { id: 'results', label: 'Results', href: '#results' },
  { id: 'about', label: 'About', href: '#about' },
] as const

const HOW_IT_WORKS = [
  {
    number: '01',
    title: 'QR Detection and Decoding',
    description:
      'Using OpenCV and ZXing-C++, QRShield processes QR code images through image preprocessing, detection, and decoding techniques. It aims to handle different image conditions, including distortion, blur, partial obstruction, and poor lighting.',
  },
  {
    number: '02',
    title: 'URL Security Analysis',
    description:
      'After decoding, extracted URLs are evaluated using predefined security rules to identify suspicious patterns and potentially malicious characteristics.',
  },
  {
    number: '03',
    title: 'Security Assessment',
    description:
      'QRShield presents the analysis results to users, helping them understand potential risks before proceeding to an embedded URL.',
  },
] as const

const QR_GRID_SIZE = 9
const TAMPERED_CELLS = new Set([28, 39, 50, 58, 70])

function isFinderCell(row: number, col: number, top: number, left: number) {
  const r = row - top
  const c = col - left

  if (r < 0 || r > 2 || c < 0 || c > 2) {
    return null
  }

  return r === 0 || r === 2 || c === 0 || c === 2 || (r === 1 && c === 1)
}

function isQrCell(row: number, col: number) {
  const finder =
    isFinderCell(row, col, 0, 0) ??
    isFinderCell(row, col, 0, 6) ??
    isFinderCell(row, col, 6, 0)

  if (finder !== null) {
    return finder
  }

  if (
    (row === 2 && col >= 3 && col <= 5) ||
    (col === 2 && row >= 3 && row <= 5)
  ) {
    return false
  }

  return (row * 5 + col * 3 + row * col) % 4 !== 0
}

function AboutVisual() {
  return (
    <div
      data-reveal="right"
      role="img"
      aria-label="QR code with five tampered modules highlighted in red"
      className="mx-auto grid aspect-square w-64 max-w-full grid-cols-9 justify-self-center gap-0.5 rounded-md bg-input p-4 sm:w-72 sm:p-5"
    >
      {Array.from({ length: QR_GRID_SIZE * QR_GRID_SIZE }, (_, index) => {
        const row = Math.floor(index / QR_GRID_SIZE)
        const col = index % QR_GRID_SIZE

        return (
          <span
            key={index}
            className={`rounded-[1px] ${
              TAMPERED_CELLS.has(index)
                ? 'bg-danger'
                : isQrCell(row, col)
                  ? 'bg-ink'
                  : 'bg-transparent'
            }`}
          />
        )
      })}
    </div>
  )
}

type SectionId = (typeof NAV_ITEMS)[number]['id']

interface ThemeToggleProps {
  theme: Theme
  onToggle: () => void
}

function ThemeToggle({ theme, onToggle }: ThemeToggleProps) {
  return (
    <button
      type="button"
      onClick={onToggle}
      aria-label={
        theme === 'dark' ? 'Switch to light mode' : 'Switch to dark mode'
      }
      aria-pressed={theme === 'light'}
      className="focus-ring inline-flex h-9 w-9 shrink-0 items-center justify-center rounded-lg border border-line bg-transparent text-ink transition-all duration-300 ease-out hover:border-accent hover:text-accent"
    >
      {theme === 'dark' ? (
        <SunIcon className="h-4 w-4" />
      ) : (
        <MoonIcon className="h-4 w-4" />
      )}
    </button>
  )
}

function App() {
  const [mode, setMode] = useState<ScanMode>('image')
  const [theme, setTheme] = useState<Theme>(() =>
    document.documentElement.dataset.theme === 'light' ? 'light' : 'dark',
  )
  const [activeSection, setActiveSection] = useState<SectionId>('scanner')

  useEffect(() => {
    document.documentElement.dataset.theme = theme
    localStorage.setItem('qrshield-theme', theme)
  }, [theme])

  useEffect(() => {
    const observer = new IntersectionObserver(
      (entries) => {
        const visible = entries
          .filter((entry) => entry.isIntersecting)
          .sort((a, b) => b.intersectionRatio - a.intersectionRatio)[0]

        if (visible) {
          setActiveSection(visible.target.id as SectionId)
        }
      },
      { rootMargin: '-15% 0px -65% 0px', threshold: [0, 0.25, 0.5] },
    )

    NAV_ITEMS.forEach(({ id }) => {
      const element = document.getElementById(id)
      if (element) {
        observer.observe(element)
      }
    })

    return () => observer.disconnect()
  }, [])

  useEffect(() => {
    const elements = document.querySelectorAll<HTMLElement>('[data-reveal]')
    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            entry.target.classList.add('is-revealed')
            observer.unobserve(entry.target)
          }
        })
      },
      { threshold: 0.15 },
    )

    elements.forEach((element) => observer.observe(element))

    return () => observer.disconnect()
  }, [])

  const { phase, result, error, analysisError, source, isBusy, scanFile } =
    useQrScan()

  const toggleTheme = useCallback(() => {
    setTheme((current) => (current === 'dark' ? 'light' : 'dark'))
  }, [])

  const handleImageScan = useCallback(
    (file: File) => {
      void scanFile(file, 'image')
    },
    [scanFile],
  )

  const handleCameraFrame = useCallback(
    (file: File) => scanFile(file, 'camera'),
    [scanFile],
  )

  return (
    <div id="top" className="page-shell min-h-screen text-ink">
      <header className="sticky top-0 z-20 border-b border-line bg-canvas/95 backdrop-blur-md">
        <nav
          className="mx-auto grid max-w-[1440px] grid-cols-[auto_minmax(0,1fr)_auto] items-center gap-2 px-4 py-3 sm:grid-cols-[1fr_auto_1fr] sm:gap-3 sm:px-6"
          aria-label="Primary navigation"
        >
          <a href="#top" className="focus-ring flex items-center gap-2 rounded-lg pr-2">
            <QrMarkIcon className="h-7 w-7 shrink-0 text-danger sm:h-8 sm:w-8" />
            <span className="text-xs font-semibold uppercase tracking-[0.16em] text-ink sm:text-sm">
              QRShield
            </span>
          </a>

          <div className="flex items-center justify-center gap-2 sm:gap-6">
            {NAV_ITEMS.map((item) => {
              const isActive = activeSection === item.id

              return (
                <a
                  key={item.id}
                  href={item.href}
                  onClick={() => setActiveSection(item.id)}
                  aria-current={isActive ? 'page' : undefined}
                  className={`group focus-ring relative rounded-sm px-1 py-2 font-sans text-[10px] font-semibold uppercase tracking-[0.12em] transition-colors duration-300 ease-out sm:text-xs ${
                    isActive ? 'text-accent' : 'text-muted hover:text-ink'
                  }`}
                >
                  {item.label}
                  <span
                    className={`absolute inset-x-1 -bottom-0.5 h-0.5 rounded-full transition-colors duration-300 ease-out ${
                      isActive
                        ? 'bg-accent'
                        : 'bg-transparent group-hover:bg-line'
                    }`}
                  />
                </a>
              )
            })}
          </div>

          <div className="flex justify-end">
            <ThemeToggle theme={theme} onToggle={toggleTheme} />
          </div>
        </nav>
      </header>

      <main className="mx-auto min-w-0 max-w-[1440px] px-3 pb-4 pt-5 sm:px-6 sm:pt-8">
        <div
          id="scanner"
          className="grid scroll-mt-24 items-start gap-5 lg:grid-cols-[minmax(0,1.05fr)_minmax(0,0.95fr)]"
        >
          <section className="panel-card rounded-lg p-4 sm:p-6">
            <h2 className="mb-4 font-mono text-xs font-semibold uppercase tracking-[0.2em] text-ink sm:text-sm">
              Scanner
            </h2>
            <div
              className="flex gap-1 rounded-md bg-input p-1"
              role="tablist"
              aria-label="Scan input method"
            >
              <button
                type="button"
                role="tab"
                aria-selected={mode === 'image'}
                className={`focus-ring flex flex-1 items-center justify-center gap-2 rounded-md px-3 py-2.5 font-mono text-[11px] uppercase tracking-widest transition-colors ${
                  mode === 'image'
                    ? 'bg-accent text-canvas'
                    : 'text-muted hover:bg-hover hover:text-ink'
                }`}
                onClick={() => setMode('image')}
              >
                <UploadIcon className="h-4 w-4" />
                Image upload
              </button>
              <button
                type="button"
                role="tab"
                aria-selected={mode === 'camera'}
                className={`focus-ring flex flex-1 items-center justify-center gap-2 rounded-md px-3 py-2.5 font-mono text-[11px] uppercase tracking-widest transition-colors ${
                  mode === 'camera'
                    ? 'bg-accent text-canvas'
                    : 'text-muted hover:bg-hover hover:text-ink'
                }`}
                onClick={() => setMode('camera')}
              >
                <CameraIcon className="h-4 w-4" />
                Live camera
              </button>
            </div>

            <div className="mt-5">
              {mode === 'image' ? (
                <ImageUploader onScan={handleImageScan} isBusy={isBusy} />
              ) : (
                <CameraScanner onFrame={handleCameraFrame} />
              )}
            </div>
          </section>

          <div id="results" className="scroll-mt-24">
            <ResultsPanel
              phase={phase}
              result={result}
              error={error}
              analysisError={analysisError}
              source={source}
            />
          </div>
        </div>

      </main>

      <section
        id="about"
        className="mt-4 scroll-mt-24 border-t border-accent bg-card"
      >
        <div className="mx-auto max-w-[1440px] px-3 py-10 sm:px-6 sm:py-14 lg:px-8">
          <div className="mx-auto max-w-5xl space-y-10">
            <div className="grid gap-8 md:grid-cols-[minmax(0,1fr)_240px] md:items-center md:gap-10 lg:gap-12">
              <div data-reveal="up">
                <p className="font-mono text-[11px] uppercase tracking-[0.24em] text-accent">
                  About
                </p>
                <h2 className="mt-4 whitespace-nowrap text-[13px] font-semibold leading-snug tracking-tight text-ink sm:text-lg md:text-[20px] lg:text-3xl">
                  Understand the risk in every scan.
                </h2>
                <div className="mt-5 h-0.5 w-10 bg-accent" />

                <div className="mt-6 space-y-4 text-base leading-8 text-muted sm:text-lg sm:leading-9">
                  <p>
                    <span className="font-bold text-ink">QRShield</span> is a QR
                    code security scanning application designed to help users
                    identify{' '}
                    <span className="font-semibold text-danger">
                      malicious URLs
                    </span>{' '}
                    embedded in QR codes.
                  </p>
                  <p>
                    <span className="font-bold text-ink">QRShield</span> is
                    crucial because QR codes can hide{' '}
                    <span className="font-semibold text-danger">
                      malicious links
                    </span>{' '}
                    behind an innocent-looking image. This is known as{' '}
                    <span className="font-semibold text-accent underline decoration-accent decoration-2 underline-offset-4">
                      Squishing
                    </span>
                    , or{' '}
                    <span className="font-semibold text-accent">
                      QR phishing
                    </span>
                    , and it is a growing problem in{' '}
                    <span className="font-semibold text-accent">
                      cybersecurity
                    </span>
                    .{' '}
                    <span className="font-bold text-ink">QRShield</span> helps
                    users inspect the destination and identify suspicious URL
                    patterns before opening the link.
                  </p>
                  <p>
                    Combining Computer Vision techniques with rule-based URL
                    analysis,{' '}
                    <span className="font-bold text-ink">QRShield</span> provides
                    a two-stage approach to QR code security: detecting and
                    decoding QR codes from images, then
                    examining their extracted URLs for potentially suspicious
                    characteristics.
                  </p>
                </div>
              </div>

              <AboutVisual />
            </div>

            <div
              data-reveal="left"
              className="panel-card rounded-lg border-l-2 border-accent p-6 sm:p-8"
            >
              <h3 className="font-mono text-lg font-semibold uppercase tracking-[0.18em] text-accent sm:text-xl">
                Our Objective
              </h3>
              <div className="mt-4 space-y-3 text-sm leading-7 text-ink sm:text-base">
                <p>
                  QRShield aims to encourage safer QR code scanning through
                  visibility, awareness, and informed decision-making.
                </p>
              </div>
            </div>

            <div
              data-reveal="left"
              className="panel-card rounded-lg border-l-2 border-accent p-6 sm:p-8"
            >
              <h3 className="font-mono text-lg font-semibold uppercase tracking-[0.18em] text-accent sm:text-xl">
                Fun Fact
              </h3>
              <p className="mt-4 text-sm leading-7 text-ink sm:text-base">
                The QR code was inspired by the board game Go. Its black-and-white
                modules echo Go stones on a grid, making the pattern compact and
                easy for machines to read.
              </p>
            </div>

            <div data-reveal="up">
              <h3 className="font-mono text-base font-semibold uppercase tracking-[0.18em] text-accent sm:text-lg">
                How It Works
              </h3>
              <div className="mt-4 divide-y divide-line/60 border-y border-line/60">
                {HOW_IT_WORKS.map((step, index) => (
                  <article
                    key={step.number}
                    data-reveal="up"
                    style={{ transitionDelay: `${index * 100}ms` }}
                    className="grid gap-2 py-6 sm:grid-cols-[80px_minmax(0,1fr)] sm:gap-5"
                  >
                    <span className="font-mono text-2xl font-semibold tracking-tight text-accent sm:text-3xl">
                      {step.number}
                    </span>
                    <div>
                      <h4 className="text-lg font-semibold leading-snug text-ink sm:text-xl">
                        {step.title}
                      </h4>
                      <p className="mt-2 text-sm leading-7 text-muted sm:text-base">
                        {step.description}
                      </p>
                    </div>
                  </article>
                ))}
              </div>
            </div>

            <div data-reveal="up">
              <p className="font-mono text-xs font-semibold uppercase tracking-[0.18em] text-muted sm:text-sm">
                Technology stack
              </p>
              <div
                className="mt-4 flex flex-wrap gap-2"
                aria-label="Technology stack"
              >
                {[
                  'React',
                  'TypeScript',
                  'Vite',
                  'Python',
                  'FastAPI',
                  'OpenCV',
                  'ZXing-C++',
                ].map((technology) => (
                  <span
                    key={technology}
                    className="rounded-md border border-line bg-panel px-3 py-2 font-mono text-xs uppercase tracking-wider text-ink sm:text-sm"
                  >
                    {technology}
                  </span>
                ))}
              </div>
            </div>
          </div>
        </div>
      </section>
    </div>
  )
}

export default App
