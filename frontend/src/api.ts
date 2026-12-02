import type {
  AnalysisList, AnalysisReport, Evaluation, FeedbackOut, Health, ModalityResult, Stats,
} from './types'

export class ApiError extends Error {
  status: number
  requestId: string | null

  constructor(message: string, status: number, requestId: string | null) {
    super(message)
    this.status = status
    this.requestId = requestId
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let res: Response
  try {
    res = await fetch(path, init)
  } catch {
    throw new ApiError('Cannot reach the backend. Is it running on port 8000?', 0, null)
  }
  if (res.ok) return (await res.json()) as T

  let message = `Request failed (${res.status})`
  let requestId = res.headers.get('x-request-id')
  try {
    const body = await res.json()
    if (body?.error) {
      message = body.error.message ?? message
      requestId = body.error.request_id ?? requestId
      if (Array.isArray(body.error.details)) {
        message += ': ' + body.error.details.map((d: { msg: string }) => d.msg).join('; ')
      }
    } else if (typeof body?.detail === 'string') {
      message = body.detail
    } else if (Array.isArray(body?.detail)) {
      message = 'Invalid input: ' + body.detail.map((d: { msg: string }) => d.msg).join('; ')
    }
  } catch {
    // keep the default message
  }
  throw new ApiError(message, res.status, requestId)
}

function postJson<T>(path: string, payload: unknown): Promise<T> {
  return request<T>(path, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  })
}

export const MAX_IMAGE_BYTES = 5 * 1024 * 1024
const IMAGE_TYPES = ['image/png', 'image/jpeg', 'image/webp']

/** Convenience check only. The server enforces the real limits. */
export function checkImage(file: File): string | null {
  if (!IMAGE_TYPES.includes(file.type)) return 'Choose a PNG, JPEG or WebP image.'
  if (file.size > MAX_IMAGE_BYTES) return 'The image is larger than 5 MB.'
  return null
}

export const getHealth = () => request<Health>('/api/v1/health')

export const analyzeUrl = (url: string) =>
  postJson<ModalityResult>('/api/v1/analyze/url', { url })

export const analyzeEmail = (subject: string, body: string) =>
  postJson<ModalityResult>('/api/v1/analyze/email', { subject, body })

export function analyzeScreenshot(file: File, url?: string) {
  const form = new FormData() // the browser sets the multipart header itself
  form.append('file', file)
  if (url?.trim()) form.append('url', url.trim())
  return request<ModalityResult>('/api/v1/analyze/screenshot', { method: 'POST', body: form })
}

export interface CombinedInput {
  url: string
  subject: string
  body: string
  html: string
  screenshot: File | null
  save: boolean
}

export function analyzeMultimodal(input: CombinedInput) {
  const form = new FormData()
  if (input.url.trim()) form.append('url', input.url.trim())
  if (input.subject.trim()) form.append('email_subject', input.subject)
  if (input.body.trim()) form.append('email_body', input.body)
  if (input.html.trim()) form.append('html', input.html)
  if (input.screenshot) form.append('screenshot', input.screenshot)
  form.append('save', input.save ? 'true' : 'false')
  return request<AnalysisReport>('/api/v1/analyze/multimodal', { method: 'POST', body: form })
}

export const getStats = () => request<Stats>('/api/v1/analyses/stats')

export const listAnalyses = (limit: number, offset: number, category?: string) =>
  request<AnalysisList>(
    `/api/v1/analyses?limit=${limit}&offset=${offset}` +
      (category ? `&risk_category=${encodeURIComponent(category)}` : ''),
  )

export const getAnalysis = (id: string) =>
  request<AnalysisReport>(`/api/v1/analyses/${encodeURIComponent(id)}`)

export const deleteAnalysis = (id: string) =>
  request<{ deleted: boolean }>(`/api/v1/analyses/${encodeURIComponent(id)}`, { method: 'DELETE' })

export const sendFeedback = (analysisId: string, rating: string, comment: string) =>
  postJson<FeedbackOut>('/api/v1/feedback', {
    analysis_id: analysisId,
    rating,
    comment: comment.trim() || null,
  })

export const getEvaluation = () => request<Evaluation>('/api/v1/evaluation')

export const reportUrl = (id: string) => `/api/v1/analyses/${encodeURIComponent(id)}/report`