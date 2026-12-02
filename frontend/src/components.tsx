import type { ReactNode } from 'react'
import type { Evidence, FusionResult, Label, ModalityResult, RiskCategory } from './types'
import { cardCls } from './styles'

const RISK: Record<RiskCategory, { cls: string; text: string }> = {
  high: { cls: 'border-red-700 bg-red-950 text-red-200', text: 'High risk' },
  medium: { cls: 'border-amber-700 bg-amber-950 text-amber-200', text: 'Medium risk' },
  low: { cls: 'border-sky-700 bg-sky-950 text-sky-200', text: 'Low: no strong indicators found' },
  insufficient_evidence: {
    cls: 'border-slate-600 bg-slate-800 text-slate-300',
    text: 'Insufficient evidence',
  },
}

const LABEL: Record<Label, { cls: string; text: string }> = {
  phishing: { cls: 'border-red-700 text-red-300', text: 'Phishing indicators' },
  legitimate: { cls: 'border-sky-700 text-sky-300', text: 'No phishing pattern found' },
  unknown: { cls: 'border-slate-600 text-slate-300', text: 'Unknown (not a safety verdict)' },
}

const DOT: Record<string, string> = {
  high: 'bg-red-500',
  medium: 'bg-amber-500',
  low: 'bg-yellow-400',
  info: 'bg-slate-500',
}

export function PageTitle({ title, subtitle }: { title: string; subtitle: string }) {
  return (
    <div className="mb-6">
      <h1 className="text-2xl font-semibold text-white">{title}</h1>
      <p className="mt-1 text-sm text-slate-400">{subtitle}</p>
    </div>
  )
}

export function RiskBadge({ category }: { category: RiskCategory }) {
  const r = RISK[category]
  return (
    <span className={`inline-block rounded border px-3 py-1 text-sm font-semibold ${r.cls}`}>
      {r.text}
    </span>
  )
}

export function LabelChip({ label }: { label: Label }) {
  const l = LABEL[label]
  return <span className={`rounded border px-2 py-0.5 text-xs ${l.cls}`}>{l.text}</span>
}

export function ErrorBox({ error, requestId }: { error: string | null; requestId: string | null }) {
  if (!error) return null
  return (
    <div role="alert" className="mt-4 rounded border border-red-800 bg-red-950 p-3 text-sm text-red-200">
      {error}
      {requestId && <div className="mt-1 text-xs text-red-300">Request ID: {requestId}</div>}
    </div>
  )
}

export function Spinner({ show }: { show: boolean }) {
  return show ? <p className="mt-4 text-sm text-slate-400">Analysing…</p> : null
}

function EvidenceGroup({ title, note, items }: { title: string; note: string; items: Evidence[] }) {
  if (items.length === 0) return null
  return (
    <div className="mt-3">
      <h4 className="text-xs font-semibold uppercase tracking-wide text-slate-400">{title}</h4>
      <p className="text-xs text-slate-500">{note}</p>
      <ul className="mt-2 space-y-2">
        {items.map((e, i) => (
          <li key={`${e.id}-${i}`} className="flex gap-2 text-sm">
            <span className={`mt-1.5 h-2 w-2 shrink-0 rounded-full ${DOT[e.severity] ?? DOT.info}`} />
            <span>
              {e.description}
              {e.observed_value && (
                <code className="ml-2 break-all rounded bg-slate-800 px-1 text-xs text-slate-300">
                  {e.observed_value}
                </code>
              )}
            </span>
          </li>
        ))}
      </ul>
    </div>
  )
}

export function EvidenceList({ items }: { items: Evidence[] }) {
  return (
    <>
      <EvidenceGroup
        title="Observed facts"
        note="Things seen directly in the input."
        items={items.filter((e) => e.kind === 'observation')}
      />
      <EvidenceGroup
        title="Model output"
        note="Estimates from a trained model. Not facts."
        items={items.filter((e) => e.kind !== 'observation')}
      />
    </>
  )
}

export function ModalityCard({ r }: { r: ModalityResult }) {
  return (
    <section className={`${cardCls} mt-4`}>
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3 className="text-lg font-semibold capitalize text-white">{r.modality} analysis</h3>
        {r.available ? <LabelChip label={r.label} /> : <span className="text-sm text-slate-400">Not analysed</span>}
      </div>

      {r.available && (
        <div className="mt-2 space-y-1 text-sm text-slate-300">
          {r.score !== null && <div>Score: {r.score.toFixed(0)} / 100</div>}
          {r.probability !== null && r.probability_calibrated ? (
            <div>Calibrated phishing probability: {r.probability.toFixed(2)}</div>
          ) : (
            <div className="text-slate-400">No calibrated probability (rule-based result).</div>
          )}
          <div className="text-xs text-slate-500">
            {r.model_version ? `Version ${r.model_version}` : ''}
            {r.latency_ms !== null ? ` · ${r.latency_ms.toFixed(0)} ms` : ''}
          </div>
        </div>
      )}

      <EvidenceList items={r.evidence} />

      {r.limitations.length > 0 && (
        <details className="mt-3 text-sm">
          <summary className="cursor-pointer text-slate-400">Limitations ({r.limitations.length})</summary>
          <ul className="mt-2 list-disc space-y-1 pl-5 text-slate-400">
            {r.limitations.map((l) => (
              <li key={l}>{l}</li>
            ))}
          </ul>
        </details>
      )}
    </section>
  )
}

export function FusionPanel({
  fusion, summary, action,
}: { fusion: FusionResult; summary: string; action: string }) {
  return (
    <section className={cardCls}>
      <div className="flex flex-wrap items-center gap-3">
        <RiskBadge category={fusion.risk_category} />
        {fusion.risk_score !== null && (
          <span className="text-sm text-slate-300">Risk score {fusion.risk_score.toFixed(0)} / 100</span>
        )}
        <span className="text-sm text-slate-300">Confidence {fusion.confidence.toFixed(2)}</span>
      </div>
      {summary && <p className="mt-3 text-sm text-slate-200">{summary}</p>}

      <Block title="Recommended action" items={[action]} />
      <Block title="Contradictory evidence" items={fusion.contradictions} tone="text-amber-300" />
      <Block
        title="Missing evidence"
        items={fusion.missing_modalities.length
          ? [`No usable result from: ${fusion.missing_modalities.join(', ')}. Missing evidence is never counted as safe.`]
          : []}
      />
      <Block title="Why the confidence is limited" items={fusion.uncertainty_reasons} />

      <details className="mt-3 text-sm">
        <summary className="cursor-pointer text-slate-400">How the risk score is defined</summary>
        <p className="mt-2 text-slate-400">{fusion.risk_score_definition}</p>
        <p className="mt-2 text-slate-500">
          Method: {fusion.fusion_method}. Calibrated probability:{' '}
          {fusion.calibrated_probability === null ? 'not available for fusion' : fusion.calibrated_probability.toFixed(2)}.
        </p>
      </details>
    </section>
  )
}

function Block({ title, items, tone = 'text-slate-300' }: { title: string; items: ReactNode[]; tone?: string }) {
  if (items.length === 0) return null
  return (
    <div className="mt-3">
      <h4 className="text-xs font-semibold uppercase tracking-wide text-slate-400">{title}</h4>
      <ul className={`mt-1 list-disc space-y-1 pl-5 text-sm ${tone}`}>
        {items.map((t, i) => (
          <li key={i}>{t}</li>
        ))}
      </ul>
    </div>
  )
}