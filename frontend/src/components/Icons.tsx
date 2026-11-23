import type { SVGProps } from 'react'

type IconProps = SVGProps<SVGSVGElement>

const baseProps = {
  viewBox: '0 0 24 24',
  fill: 'none',
  stroke: 'currentColor',
  strokeWidth: 1.7,
  strokeLinecap: 'round',
  strokeLinejoin: 'round',
  'aria-hidden': true,
  focusable: 'false',
} satisfies IconProps

export function QrMarkIcon(props: IconProps) {
  return (
    <svg {...baseProps} {...props}>
      <rect x="3.5" y="3.5" width="6" height="6" rx="1" />
      <rect
        x="5.5"
        y="5.5"
        width="2"
        height="2"
        rx="0.4"
        fill="currentColor"
        stroke="none"
      />
      <rect x="14.5" y="3.5" width="6" height="6" rx="1" />
      <rect
        x="16.5"
        y="5.5"
        width="2"
        height="2"
        rx="0.4"
        fill="currentColor"
        stroke="none"
      />
      <rect x="3.5" y="14.5" width="6" height="6" rx="1" />
      <rect
        x="5.5"
        y="16.5"
        width="2"
        height="2"
        rx="0.4"
        fill="currentColor"
        stroke="none"
      />
      <rect
        x="14.5"
        y="14.5"
        width="2"
        height="2"
        rx="0.4"
        fill="currentColor"
        stroke="none"
      />
      <rect
        x="18.5"
        y="14.5"
        width="2"
        height="2"
        rx="0.4"
        fill="currentColor"
        stroke="none"
      />
      <rect
        x="14.5"
        y="18.5"
        width="2"
        height="2"
        rx="0.4"
        fill="currentColor"
        stroke="none"
      />
    </svg>
  )
}

export function UploadIcon(props: IconProps) {
  return (
    <svg {...baseProps} {...props}>
      <path d="M12 16V4m0 0L7.5 8.5M12 4l4.5 4.5" />
      <path d="M5 15.5V20h14v-4.5" />
    </svg>
  )
}

export function CameraIcon(props: IconProps) {
  return (
    <svg {...baseProps} {...props}>
      <path d="M4 8h3l1.5-2h7L17 8h3v11H4V8z" />
      <circle cx="12" cy="13" r="3.2" />
    </svg>
  )
}

export function ScanIcon(props: IconProps) {
  return (
    <svg {...baseProps} {...props}>
      <path d="M4 9V5h4M16 5h4v4M20 15v4h-4M8 19H4v-4" />
      <path d="M4 12h16" />
    </svg>
  )
}

export function AlertIcon(props: IconProps) {
  return (
    <svg {...baseProps} {...props}>
      <path d="M12 4l8.5 15h-17L12 4z" />
      <path d="M12 10v4.5M12 17.2h.01" />
    </svg>
  )
}

export function LoaderIcon(props: IconProps) {
  return (
    <svg {...baseProps} {...props}>
      <path d="M12 3a9 9 0 1 0 9 9" />
      <path d="M21 12a9 9 0 0 0-6.2-8.6" />
    </svg>
  )
}

export function StopIcon(props: IconProps) {
  return (
    <svg {...baseProps} {...props}>
      <rect x="7" y="7" width="10" height="10" rx="1" />
    </svg>
  )
}

export function SunIcon(props: IconProps) {
  return (
    <svg {...baseProps} {...props}>
      <circle cx="12" cy="12" r="4" />
      <path d="M12 3v2m0 14v2M3 12h2m14 0h2M5.6 5.6l1.4 1.4m10 10l1.4 1.4m0-12.8L17 7M7 17l-1.4 1.4" />
    </svg>
  )
}

export function MoonIcon(props: IconProps) {
  return (
    <svg {...baseProps} {...props}>
      <path d="M20 14.5A8 8 0 1 1 9.5 4a6.4 6.4 0 0 0 10.5 10.5z" />
    </svg>
  )
}
