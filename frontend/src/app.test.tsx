import { render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { analyzeUrl } from './api'
import { ModalityCard, RiskBadge } from './components'
import type { ModalityResult } from './types'

const base: ModalityResult = {
  modality: 'url', available: true, label: 'unknown', probability: null,
  probability_calibrated: false, score: 42, confidence: null, evidence: [],
  limitations: ['Rule-based baseline'], model_version: 'test_v1', latency_ms: 3,
}

afterEach(() => vi.unstubAllGlobals())

describe('wording', () => {
  it('low risk never claims the content is safe', () => {
    render(<RiskBadge category="low" />)
    expect(screen.getByText(/no strong indicators found/i)).toBeInTheDocument()
    expect(document.body.textContent).not.toMatch(/\bsafe\b/i)
  })

  it('shows insufficient evidence plainly', () => {
    render(<RiskBadge category="insufficient_evidence" />)
    expect(screen.getByText('Insufficient evidence')).toBeInTheDocument()
  })
})

describe('ModalityCard', () => {
  it('shows "Not analysed" and no score for an unavailable module', () => {
    render(<ModalityCard r={{ ...base, available: false, score: null }} />)
    expect(screen.getByText('Not analysed')).toBeInTheDocument()
    expect(screen.queryByText(/Score:/)).toBeNull()
  })

  it('does not invent a probability for rule-based results', () => {
    render(<ModalityCard r={base} />)
    expect(screen.getByText(/No calibrated probability/)).toBeInTheDocument()
  })

  it('renders untrusted text as plain text, not HTML', () => {
    const evil = '<img src=x onerror=alert(1)>'
    const r = { ...base, evidence: [{ id: 'x', description: evil, severity: 'info',
      observed_value: null, kind: 'observation', source: null, observed_at: '' }] }
    const { container } = render(<ModalityCard r={r} />)
    expect(container.querySelector('img')).toBeNull()
    expect(screen.getByText(evil)).toBeInTheDocument()
  })
})

describe('api errors', () => {
  it('shows the backend message and request id', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({
      ok: false, status: 422, headers: new Headers(),
      json: async () => ({ error: { message: 'Only http and https URLs are supported', request_id: 'abc' } }),
    }))
    await expect(analyzeUrl('ftp://x')).rejects.toMatchObject({
      message: 'Only http and https URLs are supported', requestId: 'abc',
    })
  })

  it('explains when the backend is unreachable', async () => {
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new TypeError('fail')))
    await expect(analyzeUrl('http://a.com')).rejects.toMatchObject({ status: 0 })
  })
})