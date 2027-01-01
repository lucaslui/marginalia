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

export type KnowledgeBase = {
  id: string
  name: string
  created_at: string
}

// Shared by every Knowledge Base call below: parses the JSON body, and turns a non-2xx
// status into an ApiError carrying the API's `detail` message when there is one.
async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${BASE}${path}`, {
    ...init,
    headers: { Accept: 'application/json', ...init?.headers },
  })
  if (response.status === 204) {
    if (!response.ok) throw new ApiError(response.status, `Error ${response.status}`)
    return undefined as T
  }
  const body = await response.json().catch(() => null)
  if (!response.ok) {
    const detail = body && typeof body.detail === 'string' ? body.detail : `Error ${response.status}`
    throw new ApiError(response.status, detail)
  }
  return body as T
}

export function listKnowledgeBases(): Promise<KnowledgeBase[]> {
  return request('/knowledge-bases')
}

export function createKnowledgeBase(name: string): Promise<KnowledgeBase> {
  return request('/knowledge-bases', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ name }),
  })
}

export function getKnowledgeBase(id: string): Promise<KnowledgeBase> {
  return request(`/knowledge-bases/${id}`)
}

export function deleteKnowledgeBase(id: string): Promise<void> {
  return request(`/knowledge-bases/${id}`, { method: 'DELETE' })
}

export type PaperStatus = 'processing' | 'ready' | 'failed'

export type CopyrightGuardrailVerdict = 'clear' | 'needs_reconfirmation'

export type Paper = {
  id: string
  filename: string
  status: PaperStatus
  error_message: string | null
  title: string | null
  authors: string[]
  year: number | null
  venue: string | null
  copyright_guardrail_verdict: CopyrightGuardrailVerdict | null
  copyright_guardrail_reason: string | null
  copyright_confirmed_at: string
  created_at: string
}

export function listPapers(knowledgeBaseId: string): Promise<Paper[]> {
  return request(`/knowledge-bases/${knowledgeBaseId}/papers`)
}

export function deletePaper(knowledgeBaseId: string, paperId: string): Promise<void> {
  return request(`/knowledge-bases/${knowledgeBaseId}/papers/${paperId}`, { method: 'DELETE' })
}

// Records a renewed copyright confirmation after the Researcher sees the Copyright
// Guardrail's warning (user story 6) — an audit-trail action, not a re-ingestion trigger.
export function reconfirmCopyright(knowledgeBaseId: string, paperId: string): Promise<Paper> {
  return request(`/knowledge-bases/${knowledgeBaseId}/papers/${paperId}/reconfirm-copyright`, {
    method: 'POST',
  })
}

// Multipart upload: a PDF file plus the copyright confirmation checkbox (user story 3).
// Not routed through `request()` — a non-2xx response here still carries a useful
// `detail` (e.g. the 422 for an unconfirmed upload), handled the same way below.
export async function uploadPaper(
  knowledgeBaseId: string,
  file: File,
  copyrightConfirmed: boolean,
): Promise<Paper> {
  const body = new FormData()
  body.append('file', file)
  body.append('copyright_confirmed', String(copyrightConfirmed))
  const response = await fetch(`${BASE}/knowledge-bases/${knowledgeBaseId}/papers`, {
    method: 'POST',
    headers: { Accept: 'application/json' },
    body,
  })
  const responseBody = await response.json().catch(() => null)
  if (!response.ok) {
    const detail =
      responseBody && typeof responseBody.detail === 'string'
        ? responseBody.detail
        : `Error ${response.status}`
    throw new ApiError(response.status, detail)
  }
  return responseBody as Paper
}
