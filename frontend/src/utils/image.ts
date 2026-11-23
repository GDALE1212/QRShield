export const MAX_IMAGE_BYTES = 5 * 1024 * 1024

const ACCEPTED_MIME_TYPES = new Set([
  'image/png',
  'image/jpeg',
  'image/webp',
  'image/bmp',
  'image/tiff',
])

const ACCEPTED_EXTENSION = /\.(png|jpe?g|webp|bmp|tiff?)$/i

export function validateImageFile(file: File): string | null {
  const type = file.type.toLowerCase()

  if (!ACCEPTED_MIME_TYPES.has(type) && !ACCEPTED_EXTENSION.test(file.name)) {
    return 'Unsupported file type. Use PNG, JPEG, WEBP, BMP, or TIFF.'
  }

  if (file.size === 0) {
    return 'The selected file is empty.'
  }

  if (file.size > MAX_IMAGE_BYTES) {
    return 'Image size exceeds the 5 MB limit.'
  }

  return null
}
