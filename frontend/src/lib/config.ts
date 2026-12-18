export function parseApiBaseUrl(value: string): string {
  const url = new URL(value)
  if (
    !['http:', 'https:'].includes(url.protocol) ||
    url.username ||
    url.password ||
    url.search ||
    url.hash
  ) {
    throw new Error(
      'VITE_API_BASE_URL must be an HTTP(S) URL without credentials, query, or hash.',
    )
  }
  return url.toString().replace(/\/+$/, '')
}

export const API_BASE_URL = parseApiBaseUrl(
  import.meta.env.VITE_API_BASE_URL ?? 'http://127.0.0.1:8000/api/v1',
)
