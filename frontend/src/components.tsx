import { useEffect, useRef, useState } from 'react'
import { Link, NavLink } from 'react-router-dom'
import {
  Activity, BarChart3, Clock, FileText, Globe, HelpCircle, Home, Mail, Menu, Monitor, Search,
  Settings, Shield, Upload, X, Zap,
} from 'lucide-react'
import type { Evidence, FusionResult, Label, ModalityResult, RiskCategory } from './types'

const RISK: Record<RiskCategory, { cls: string; text: string; color: string }> = {
  high: { cls: 'bg-rose-50 text-rose-700 border-rose-200', text: 'High risk', color: '#F43F5E' },
  medium: { cls: 'bg-amber-50 text-amber-700 border-amber-200', text: 'Medium risk', color: '#F59E0B' },
  low: { cls: 'bg-emerald-50 text-emerald-700 border-emerald-200', text: 'No strong indicators found', color: '#16A34A' },
  insufficient_evidence: { cls: 'bg-slate-100 text-slate-600 border-slate-200', text: 'Insufficient evidence', color: '#718096' },
}

const LABEL: Record<Label, { cls: string; text: string }> = {
  phishing: { cls: 'bg-rose-50 text-rose-700 border-rose-200', text: 'Phishing indicators' },
  legitimate: { cls: 'bg-emerald-50 text-emerald-700 border-emerald-200', text: 'No phishing pattern found' },
  unknown: { cls: 'bg-slate-100 text-slate-600 border-slate-200', text: 'Unknown (not a safety verdict)' },
}

const DOT: Record<string, string> = { high: 'bg-rose-500', medium: 'bg-amber-500', low: 'bg-emerald-500', info: 'bg-slate-400' }

export function PageTitle({ title, subtitle }: { title: string; subtitle: string }) {
  return (
    <div className="mb-6">
      <h1 className="text-2xl font-bold tracking-tight text-[#17233C]">{title}</h1>
      <p className="mt-1 text-sm text-[#718096]">{subtitle}</p>
    </div>
  )
}

/** Animated count-up for statistics. Respects reduced motion via the CSS layer. */
export function CountUp({ value, decimals = 0 }: { value: number; decimals?: number }) {
  const [display, setDisplay] = useState(0)
  const prev = useRef(0)
  useEffect(() => {
    const from = prev.current
    prev.current = value
    if (from === value) return
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) { setDisplay(value); return }
    const duration = 700
    const t0 = performance.now()
    let raf = 0
    const tick = (t: number) => {
      const p = Math.min(1, (t - t0) / duration)
      const eased = 1 - Math.pow(1 - p, 3)
      setDisplay(from + (value - from) * eased)
      if (p < 1) raf = requestAnimationFrame(tick)
    }
    raf = requestAnimationFrame(tick)
    return () => cancelAnimationFrame(raf)
  }, [value])
  return <>{display.toFixed(decimals)}</>
}

/** Shimmering skeleton block for loading sections. */
export function Skeleton({ className = '' }: { className?: string }) {
  return <div className={`pg-shimmer rounded-xl bg-slate-100 ${className}`} aria-hidden="true" />
}

/** Table skeleton rows. */
export function SkeletonTable({ rows = 5 }: { rows?: number }) {
  return (
    <div className="space-y-3">
      {Array.from({ length: rows }).map((_, i) => (
        <div key={i} className="flex items-center gap-4">
          <Skeleton className="h-4 w-40" />
          <Skeleton className="h-4 w-24" />
          <Skeleton className="ml-auto h-4 w-16" />
        </div>
      ))}
    </div>
  )
}

export function RiskBadge({ category }: { category: RiskCategory }) {
  const r = RISK[category]
  return <span className={`inline-flex items-center rounded-full border px-3 py-1 text-sm font-semibold ${r.cls}`}>{r.text}</span>
}

export function LabelChip({ label }: { label: Label }) {
  const l = LABEL[label]
  return <span className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-medium ${l.cls}`}>{l.text}</span>
}

export function ErrorBox({ error, requestId }: { error: string | null; requestId: string | null }) {
  if (!error) return null
  return (
    <div role="alert" className="mt-4 rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-700">
      {error}
      {requestId && <div className="mt-1 text-xs text-rose-500">Request ID: {requestId}</div>}
    </div>
  )
}

export function Spinner({ show }: { show: boolean }) {
  return show ? (
    <div className="mt-4 flex items-center gap-2 text-sm text-[#718096]">
      <div className="h-4 w-4 animate-spin rounded-full border-2 border-[#3867F0] border-t-transparent" />
      Analysing…
    </div>
  ) : null
}

function EvidenceGroup({ title, note, items }: { title: string; note: string; items: Evidence[] }) {
  if (items.length === 0) return null
  return (
    <div className="mt-4">
      <h4 className="text-xs font-semibold uppercase tracking-wide text-[#718096]">{title}</h4>
      <p className="text-xs text-slate-400">{note}</p>
      <ul className="mt-2 space-y-2">
        {items.map((e, i) => (
          <li key={`${e.id}-${i}`} className="flex gap-2 text-sm text-[#17233C]">
            <span className={`mt-1.5 h-2 w-2 shrink-0 rounded-full ${DOT[e.severity] ?? DOT.info}`} />
            <span>
              {e.description}
              {e.observed_value && (
                <code className="ml-2 break-all rounded bg-slate-100 px-1.5 py-0.5 text-xs text-slate-600">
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
      <EvidenceGroup title="Observed facts" note="Things seen directly in the input." items={items.filter((e) => e.kind === 'observation')} />
      <EvidenceGroup title="Model output" note="Estimates from a trained model. Not facts." items={items.filter((e) => e.kind !== 'observation')} />
    </>
  )
}

export function ModalityCard({ r }: { r: ModalityResult }) {
  return (
    <section className="rounded-2xl border border-slate-200/80 bg-white p-5 shadow-sm mt-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3 className="text-lg font-semibold capitalize text-[#17233C]">{r.modality} analysis</h3>
        {r.available ? <LabelChip label={r.label} /> : <span className="text-sm text-[#718096]">Not analysed</span>}
      </div>
      {r.available && (
        <div className="mt-3 grid gap-1 text-sm text-slate-600 sm:grid-cols-2">
          {r.score !== null && <div className="flex items-center gap-2"><span className="text-[#718096]">Score</span><span className="font-semibold text-[#17233C]">{r.score.toFixed(0)} / 100</span></div>}
          {r.probability !== null && r.probability_calibrated ? (
            <div className="flex items-center gap-2"><span className="text-[#718096]">Calibrated phishing probability</span><span className="font-semibold text-[#17233C]">{r.probability.toFixed(2)}</span></div>
          ) : (
            <div className="text-[#718096] text-xs">No calibrated probability (rule-based result).</div>
          )}
          <div className="text-xs text-slate-400 sm:col-span-2">
            {r.model_version ? `Version ${r.model_version}` : ''}{r.latency_ms !== null ? ` · ${r.latency_ms.toFixed(0)} ms` : ''}
          </div>
        </div>
      )}
      <EvidenceList items={r.evidence} />
      {r.limitations.length > 0 && (
        <details className="mt-3 text-sm">
          <summary className="cursor-pointer text-[#718096]">Limitations ({r.limitations.length})</summary>
          <ul className="mt-2 list-disc space-y-1 pl-5 text-slate-500">
            {r.limitations.map((l) => <li key={l}>{l}</li>)}
          </ul>
        </details>
      )}
    </section>
  )
}

export function FusionPanel({ fusion, summary, action }: { fusion: FusionResult; summary: string; action: string }) {
  return (
    <section className="rounded-2xl border border-slate-200/80 bg-white p-6 shadow-sm">
      <div className="flex flex-wrap items-center gap-3">
        <RiskBadge category={fusion.risk_category} />
        {fusion.risk_score !== null && <span className="text-sm text-slate-600">Risk score <span className="font-semibold text-[#17233C]">{fusion.risk_score.toFixed(0)} / 100</span></span>}
        <span className="text-sm text-slate-600">Confidence <span className="font-semibold text-[#17233C]">{fusion.confidence.toFixed(2)}</span></span>
      </div>
      {summary && <p className="mt-3 text-sm text-[#17233C]">{summary}</p>}
      <div className="mt-4 grid gap-3 md:grid-cols-2">
        <Block title="Recommended action" items={[action]} />
        <Block title="Contradictory evidence" items={fusion.contradictions} tone="text-amber-700" />
        <Block title="Missing evidence" items={fusion.missing_modalities.length ? [`No usable result from: ${fusion.missing_modalities.join(', ')}. Missing evidence is never counted as safe.`] : []} />
        <Block title="Why the confidence is limited" items={fusion.uncertainty_reasons} />
      </div>
      <details className="mt-4 text-sm">
        <summary className="cursor-pointer text-[#718096]">How the risk score is defined</summary>
        <p className="mt-2 text-slate-500">{fusion.risk_score_definition}</p>
        <p className="mt-2 text-slate-400 text-xs">Method: {fusion.fusion_method}. Calibrated probability: {fusion.calibrated_probability === null ? 'not available for fusion' : fusion.calibrated_probability.toFixed(2)}.</p>
      </details>
    </section>
  )
}

function Block({ title, items, tone = 'text-slate-600' }: { title: string; items: React.ReactNode[]; tone?: string }) {
  if (items.length === 0) return null
  return (
    <div className="rounded-xl bg-slate-50 p-3">
      <h4 className="text-xs font-semibold uppercase tracking-wide text-[#718096]">{title}</h4>
      <ul className={`mt-1 list-disc space-y-1 pl-5 text-sm ${tone}`}>
        {items.map((t, i) => <li key={i}>{t}</li>)}
      </ul>
    </div>
  )
}

export function RiskGauge({ score }: { score: number | null }) {
  const v = score ?? 0
  const color = v >= 70 ? '#F43F5E' : v >= 40 ? '#F59E0B' : '#16A34A'
  const r = 56
  const c = 2 * Math.PI * r
  const offset = c - (v / 100) * c
  return (
    <div className="relative inline-flex h-36 w-36 items-center justify-center">
      <svg className="h-36 w-36 -rotate-90">
        <circle cx="72" cy="72" r={r} stroke="#e2e8f0" strokeWidth="10" fill="none" />
        <circle cx="72" cy="72" r={r} stroke={color} strokeWidth="10" fill="none" strokeLinecap="round"
          strokeDasharray={c} strokeDashoffset={offset} style={{ transition: 'stroke-dashoffset 1s ease' }} />
      </svg>
      <div className="absolute text-center">
        <div className="text-3xl font-bold" style={{ color }}>{v.toFixed(0)}</div>
        <div className="text-xs text-[#718096]">/ 100</div>
      </div>
    </div>
  )
}

export function Sidebar({ open, onClose }: { open: boolean; onClose: () => void }) {
  const links = [
    { to: '/', label: 'Overview', icon: Home },
    { to: '/url', label: 'URL Analysis', icon: Globe },
    { to: '/email', label: 'Email Analysis', icon: Mail },
    { to: '/screenshot', label: 'Screenshot Analysis', icon: Monitor },
    { to: '/combined', label: 'Combined Analysis', icon: Zap },
    { to: '/history', label: 'Investigation History', icon: Clock },
    { to: '/evaluation', label: 'Model Evaluation', icon: BarChart3 },
    { to: '/settings', label: 'Settings', icon: Settings },
  ]
  return (
    <>
      {open && <div className="fixed inset-0 z-30 bg-black/30 md:hidden" onClick={onClose} />}
      <aside className={`fixed z-40 flex h-full w-64 flex-col border-r border-slate-200 bg-white transition-transform duration-300 md:static md:translate-x-0 ${open ? 'translate-x-0' : '-translate-x-full'}`}>
        <div className="flex h-16 shrink-0 items-center gap-3 border-b border-slate-200 px-5">
          <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-[#3867F0] text-white">
            <Shield className="h-5 w-5" />
          </div>
          <div className="leading-tight">
            <div className="text-sm font-bold tracking-tight text-[#17233C]">PhishGuard</div>
            <div className="text-[10px] font-semibold uppercase tracking-[0.18em] text-[#718096]">Fusion AI</div>
          </div>
          <button className="ml-auto md:hidden" onClick={onClose} aria-label="Close menu"><X className="h-5 w-5 text-slate-500" /></button>
        </div>
        <nav className="flex-1 overflow-y-auto p-3">
          <ul className="space-y-1">
            {links.map(({ to, label, icon: Icon }) => (
              <li key={to}>
                <NavLink to={to} end={to === '/'} onClick={onClose}
                  className={({ isActive }) => `group flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-colors ${isActive ? 'bg-[#3867F0]/10 text-[#3867F0]' : 'text-slate-600 hover:bg-slate-50 hover:text-[#17233C]'}`}>
                  <Icon className="h-4 w-4 shrink-0" />
                  <span>{label}</span>
                </NavLink>
              </li>
            ))}
          </ul>
        </nav>
        <div className="shrink-0 border-t border-slate-200 p-4">
          <div className="rounded-lg bg-slate-50 p-3 text-xs text-[#718096]">
            <div className="flex items-center gap-2 font-medium text-[#17233C]">
              <span className="h-2 w-2 rounded-full bg-emerald-500" /> Backend connected
            </div>
            <div className="mt-1">LightGBM Fusion · v1.0</div>
          </div>
        </div>
      </aside>
    </>
  )
}

export function TopNavbar({ onMenu }: { onMenu: () => void }) {
  const [notif, setNotif] = useState(false)
  return (
    <header className="sticky top-0 z-20 flex h-16 items-center gap-3 border-b border-slate-200 bg-white/80 px-4 backdrop-blur md:px-6">
      <button className="md:hidden" onClick={onMenu} aria-label="Open menu"><Menu className="h-5 w-5 text-slate-600" /></button>
      <div className="relative hidden flex-1 max-w-md md:block">
        <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
        <input placeholder="Search investigations..." className="w-full rounded-xl border border-slate-200 bg-slate-50 py-2 pl-9 pr-3 text-sm focus:border-[#3867F0] focus:outline-none" />
      </div>
      <div className="ml-auto flex items-center gap-2">
        <div className="flex items-center gap-1.5 rounded-full bg-emerald-50 px-3 py-1 text-xs font-medium text-emerald-700">
          <span className="h-2 w-2 rounded-full bg-emerald-500" />Healthy
        </div>
        <button onClick={() => setNotif(!notif)} className="relative rounded-xl p-2 hover:bg-slate-50" aria-label="Notifications">
          <Activity className="h-5 w-5 text-slate-600" />
          <span className="absolute right-1.5 top-1.5 h-2 w-2 rounded-full bg-rose-500" />
        </button>
        <button className="rounded-xl p-2 hover:bg-slate-50" aria-label="Help"><HelpCircle className="h-5 w-5 text-slate-600" /></button>
        <div className="flex h-9 w-9 items-center justify-center rounded-full bg-[#3867F0] text-white text-sm font-bold">P</div>
      </div>
      {notif && (
        <div className="absolute right-4 top-16 w-80 rounded-2xl border border-slate-200 bg-white p-4 shadow-lg">
          <div className="mb-2 text-sm font-semibold text-[#17233C]">Notifications</div>
          <div className="text-xs text-[#718096]">No new alerts. System operating normally.</div>
        </div>
      )}
    </header>
  )
}

export function StatCard({ label, value, icon: Icon, color }: { label: string; value: number | string; icon: any; color: string }) {
  return (
    <div className="rounded-2xl border border-slate-200/80 bg-white p-5 shadow-sm transition hover:-translate-y-0.5 hover:shadow-md">
      <div className="flex items-center justify-between">
        <div className="text-sm text-[#718096]">{label}</div>
        <div className="flex h-9 w-9 items-center justify-center rounded-xl" style={{ background: color + '15', color }}>
          <Icon className="h-4 w-4" />
        </div>
      </div>
      <div className="mt-2 text-3xl font-bold text-[#17233C]">{value}</div>
    </div>
  )
}

export function EmptyState({ title, body, ctaTo, ctaLabel }: { title: string; body: string; ctaTo?: string; ctaLabel?: string }) {
  return (
    <div className="rounded-2xl border border-dashed border-slate-300 bg-white p-8 text-center">
      <div className="mx-auto mb-3 flex h-12 w-12 items-center justify-center rounded-full bg-slate-100">
        <FileText className="h-5 w-5 text-slate-400" />
      </div>
      <div className="font-semibold text-[#17233C]">{title}</div>
      <div className="mt-1 text-sm text-[#718096]">{body}</div>
      {ctaTo && ctaLabel && (
        <Link to={ctaTo} className="mt-4 inline-flex items-center gap-2 rounded-xl bg-[#3867F0] px-4 py-2 text-sm font-semibold text-white shadow-md shadow-[#3867F0]/20 transition hover:-translate-y-0.5 hover:shadow-lg">
          <Zap className="h-4 w-4" /> {ctaLabel}
        </Link>
      )}
    </div>
  )
}

export function UploadZone({ file, setFile, fileError, setFileError }: any) {
  return (
    <label className="flex cursor-pointer flex-col items-center justify-center rounded-2xl border-2 border-dashed border-slate-300 bg-slate-50 p-8 text-center transition hover:border-[#3867F0] hover:bg-[#3867F0]/5">
      <Upload className="mb-2 h-8 w-8 text-[#3867F0]" />
      <div className="text-sm font-medium text-[#17233C]">Drag & drop or click to upload</div>
      <div className="text-xs text-[#718096]">PNG, JPEG, WebP · max 5 MB</div>
      <input type="file" accept="image/png,image/jpeg,image/webp" className="hidden" onChange={(e) => {
        const f = e.target.files?.[0] ?? null
        const problem = f ? (f.type.startsWith('image/') ? (f.size > 5 * 1024 * 1024 ? 'Too large' : null) : 'Bad type') : null
        setFileError(problem); setFile(problem ? null : f)
      }} />
      {file && <div className="mt-2 text-xs text-emerald-600">{file.name}</div>}
      {fileError && <div className="mt-2 text-xs text-rose-600">{fileError}</div>}
    </label>
  )
}