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

const configuredUrl = import.meta.env.VITE_API_BASE_URL
if (import.meta.env.PROD && !configuredUrl) {
  throw new Error('Set VITE_API_BASE_URL before building for production.')
}
export const API_BASE_URL = configuredUrl ? parseApiBaseUrl(configuredUrl) : '/api/v1'
