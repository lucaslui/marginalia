// Thin HTTP client for the Marginalia API. No domain logic — each function calls one
// route and returns what the API answered. No BFF: the browser talks to FastAPI directly,
// at VITE_API_URL (CORS is open on the API side for local development).

const BASE = import.meta.env.VITE_API_URL ?? 'http://localhost:8000'

export class ApiError extends Error {
  status: number

  constructor(status: number, message: string) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

export function errorMessage(error: unknown): string {
  if (error instanceof ApiError) return error.message
  if (error instanceof TypeError) return 'Could not reach the API. Is it running?'
  return error instanceof Error ? error.message : String(error)
}

export type Health = { status: 'ok' | 'degraded'; postgres: boolean; qdrant: boolean }

// A 503 here is still a meaningful answer (which dependency is down), not an error to
// throw away — only a response with no JSON body at all is one.
export async function getHealth(): Promise<Health> {
  const response = await fetch(`${BASE}/health`, { headers: { Accept: 'application/json' } })
  const body = await response.json().catch(() => null)
  if (body === null) throw new ApiError(response.status, `Error ${response.status}`)
  return body as Health
}
