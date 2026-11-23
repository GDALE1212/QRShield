export function formatBytes(bytes: number): string {
  if (bytes < 1024) {
    return `${bytes} B`
  }

  if (bytes < 1024 * 1024) {
    return `${(bytes / 1024).toFixed(1)} KB`
  }

  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`
}

export function formatDuration(milliseconds: number | null): string {
  if (milliseconds === null || !Number.isFinite(milliseconds)) {
    return 'Not reported'
  }

  if (milliseconds < 1000) {
    return `${milliseconds.toFixed(1)} ms`
  }

  return `${(milliseconds / 1000).toFixed(2)} s`
}
