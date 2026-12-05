import { useEffect, useState } from 'react'
import { getEvaluation } from '../api'
import { CountUp, EmptyState, ErrorBox, Skeleton } from '../components'
import { cardCls } from '../styles'
import type { EvalModel, EvalModule, EvalFusion, Evaluation } from '../types'
import { motion } from 'framer-motion'
import { Beaker, GitMerge, Globe, Mail, ShieldCheck } from 'lucide-react'

const container = { hidden: { opacity: 0 }, show: { opacity: 1, transition: { staggerChildren: 0.08 } } }
const item = { hidden: { opacity: 0, y: 16 }, show: { opacity: 1, y: 0 } }

export default function EvaluationPage() {
  const [data, setData] = useState<EvalModuleW | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    let cancelled = false
    getEvaluation()
      .then((d) => { if (!cancelled) { setData(d); setLoading(false) } })
      .catch((e: Error) => { if (!cancelled) { setError(e.message); setLoading(false) } })
    return () => { cancelled = true }
  }, [])

  return (
    <motion.div variants={container} initial="hidden" animate="show" className="space-y-6">
      <motion.section variants={item} className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <div className="text-xs font-semibold uppercase tracking-[0.2em] text-[#7955E8]">Security Intelligence</div>
          <h1 className="mt-1 text-2xl font-bold tracking-tight text-[#17233C]">Model Evaluation</h1>
          <p className="mt-1.5 max-w-2xl text-sm text-[#718096]">Measured performance of each detection module and the fusion layer, from held-out and independent test sets.</p>
        </div>
      </motion.section>

      {loading && (
        <div className={cardCls}>
          <div className="space-y-4">
            <Skeleton className="h-6 w-48" />
            <div className="grid gap-4 sm:grid-cols-4">
              <Skeleton className="h-20" /><Skeleton className="h-20" /><Skeleton className="h-20" /><Skeleton className="h-20" />
            </div>
            <Skeleton className="h-40" />
          </div>
        </div>
      )}
      <ErrorBox error={error} requestId={null} />
      {!loading && !error && data && (
        <>
          {data.notes.length > 0 && (
            <motion.section variants={item} className="rounded-xl border border-slate-200 bg-slate-50 p-4 text-xs text-[#718096]">
              {data.notes.map((n, i) => <p key={i}>{n}</p>)}
            </motion.section>
          )}
          {data.url && <ModuleCard title="URL Module" icon={Globe} mod={data.url} />}
          {data.email && <ModuleCard title="Email Module" icon={Mail} mod={data.email} />}
          {data.fusion && <FusionCard fusion={data.fusion} />}
          {!data.url && !data.email && !data.fusion && (
            <EmptyState title="No evaluation data" body="The backend has no evaluation results to display." />
          )}
        </>
      )}
    </motion.div>
  )
}

// page state uses the full Evaluation payload
type EvalModuleW = Evaluation

function ModuleCard({ title, icon: Icon, mod }: { title: string; icon: any; mod: EvalModule }) {
  const chosen = mod.models.find((m) => m.chosen) ?? mod.models[0]
  return (
    <motion.section variants={item} className={cardCls}>
      <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-[#3867F0]/10 text-[#3867F0]"><Icon className="h-4 w-4" /></div>
          <div>
            <div className="text-sm font-semibold text-[#17233C]">{title}</div>
            <div className="text-xs text-[#718096]">Version {mod.version}</div>
          </div>
        </div>
        {chosen && <div className="rounded-full bg-emerald-50 px-3 py-1 text-xs font-medium text-emerald-700">Chosen model: {chosen.name}</div>}
      </div>

      {chosen ? (
        <div className="grid gap-3 sm:grid-cols-3 lg:grid-cols-6">
          <Metric label="PR-AUC" value={chosen.pr_auc} />
          <Metric label="Precision" value={chosen.precision} />
          <Metric label="Recall" value={chosen.recall} />
          <Metric label="F1" value={chosen.f1} />
          <Metric label="FPR" value={chosen.false_positive_rate} />
          <Metric label="Latency" value={chosen.latency_ms} suffix=" ms" decimals={0} />
        </div>
      ) : (
        <EmptyState title="No models" body="No model metrics reported for this module." />
      )}

      <div className="mt-4 grid gap-3 md:grid-cols-2">
        <CalibrationBar raw={chosen?.ece_raw ?? null} cal={chosen?.ece_calibrated ?? null} />
        {mod.split_sizes && (
          <div className="rounded-xl bg-slate-50 p-3">
            <div className="text-xs font-semibold uppercase tracking-wide text-[#718096]">Dataset split</div>
            <div className="mt-2 flex flex-wrap gap-2">
              {Object.entries(mod.split_sizes).map(([k, v]) => (
                <span key={k} className="rounded-full bg-white px-2.5 py-1 text-xs text-[#17233C] border border-slate-200">{k}: {v}</span>
              ))}
            </div>
          </div>
        )}
      </div>

      {mod.independent.length > 0 && (
        <div className="mt-4">
          <div className="mb-2 flex items-center gap-2 text-xs font-semibold uppercase tracking-wide text-[#718096]"><ShieldCheck className="h-3.5 w-3.5" />Independent evaluation</div>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead><tr className="text-left text-xs uppercase text-[#718096]"><th className="py-2">Source</th><th>n</th><th>PR-AUC</th><th>Precision</th><th>Recall</th><th>FPR</th></tr></thead>
              <tbody>
                {mod.independent.map((row) => (
                  <tr key={row.source} className="border-t border-slate-100">
                    <td className="py-2 font-medium text-[#17233C]">{row.source}</td>
                    <td className="text-slate-600">{row.n ?? '—'}</td>
                    <td className="text-slate-600">{fmt(row.pr_auc)}</td>
                    <td className="text-slate-600">{fmt(row.precision)}</td>
                    <td className="text-slate-600">{fmt(row.recall)}</td>
                    <td className="text-slate-600">{fmt(row.false_positive_rate)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {mod.sanity_scrambled_label_pr_auc !== null && (
        <div className="mt-3 rounded-xl bg-slate-50 p-3 text-xs text-[#718096]">
          Sanity check (scrambled labels): PR-AUC <span className="font-semibold text-[#17233C]">{mod.sanity_scrambled_label_pr_auc.toFixed(3)}</span> — near 0.5 means the model is not memorising noise.
        </div>
      )}

      {mod.models.length > 1 && <AllModels models={mod.models} />}
    </motion.section>
  )
}

function AllModels({ models }: { models: EvalModel[] }) {
  return (
    <details className="mt-4 text-sm">
      <summary className="cursor-pointer text-sm font-medium text-[#3867F0]">Compare all {models.length} candidate models</summary>
      <div className="mt-2 overflow-x-auto">
        <table className="w-full text-sm">
          <thead><tr className="text-left text-xs uppercase text-[#718096]"><th className="py-2">Model</th><th>PR-AUC</th><th>Precision</th><th>Recall</th><th>F1</th><th>FPR</th><th>ECE raw</th><th>ECE cal.</th><th>Latency</th></tr></thead>
          <tbody>
            {models.map((m) => (
              <tr key={m.name} className={`border-t border-slate-100 ${m.chosen ? 'bg-[#3867F0]/5' : ''}`}>
                <td className="py-2 font-medium text-[#17233C]">{m.name}{m.chosen && <span className="ml-2 rounded-full bg-emerald-50 px-2 py-0.5 text-xs text-emerald-700">chosen</span>}</td>
                <td className="text-slate-600">{m.pr_auc.toFixed(3)}</td>
                <td className="text-slate-600">{m.precision.toFixed(3)}</td>
                <td className="text-slate-600">{m.recall.toFixed(3)}</td>
                <td className="text-slate-600">{m.f1.toFixed(3)}</td>
                <td className="text-slate-600">{fmt(m.false_positive_rate)}</td>
                <td className="text-slate-600">{m.ece_raw.toFixed(3)}</td>
                <td className="text-slate-600">{m.ece_calibrated.toFixed(3)}</td>
                <td className="text-slate-600">{m.latency_ms.toFixed(0)} ms</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </details>
  )
}

function CalibrationBar({ raw, cal }: { raw: number | null; cal: number | null }) {
  if (raw === null) return null
  const max = Math.max(raw, cal ?? 0, 0.01)
  return (
    <div className="rounded-xl bg-slate-50 p-3">
      <div className="text-xs font-semibold uppercase tracking-wide text-[#718096]">Calibration error (ECE, lower is better)</div>
      <div className="mt-2 space-y-2">
        <Bar label="Raw" value={raw} max={max} color="#F59E0B" />
        {cal !== null && <Bar label="Calibrated" value={cal} max={max} color="#16A34A" />}
      </div>
    </div>
  )
}

function Bar({ label, value, max, color }: { label: string; value: number; max: number; color: string }) {
  return (
    <div className="flex items-center gap-3">
      <span className="w-20 text-xs text-[#718096]">{label}</span>
      <div className="h-2.5 flex-1 rounded-full bg-slate-100">
        <motion.div className="h-2.5 rounded-full" style={{ background: color }} initial={{ width: 0 }} animate={{ width: `${(value / max) * 100}%` }} transition={{ duration: 0.8 }} />
      </div>
      <span className="w-14 text-right text-xs font-medium text-[#17233C]">{value.toFixed(3)}</span>
    </div>
  )
}

function FusionCard({ fusion }: { fusion: EvalFusion }) {
  return (
    <motion.section variants={item} className={cardCls}>
      <div className="mb-4 flex items-center gap-2">
        <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-[#7955E8]/10 text-[#7955E8]"><GitMerge className="h-4 w-4" /></div>
        <div>
          <div className="text-sm font-semibold text-[#17233C]">Fusion Layer</div>
          <div className="text-xs text-[#718096]">Multi-modal combination vs. best single modality</div>
        </div>
      </div>
      {fusion.caveat && <div className="mb-3 rounded-xl border border-amber-200 bg-amber-50 p-3 text-xs text-amber-700">{fusion.caveat}</div>}
      {fusion.rows.length === 0 ? (
        <EmptyState title="No fusion evaluation" body="No fusion methods have been evaluated yet." />
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead><tr className="text-left text-xs uppercase text-[#718096]"><th className="py-2">Method</th><th>PR-AUC</th><th>Precision</th><th>Recall</th><th>FPR</th></tr></thead>
            <tbody>
              {fusion.rows.map((r) => (
                <tr key={r.method} className={`border-t border-slate-100 ${r.method === fusion.best_single ? '' : 'bg-[#7955E8]/5'}`}>
                  <td className="py-2 font-medium text-[#17233C]">
                    {r.method}
                    {r.method === fusion.best_single
                      ? <span className="ml-2 rounded-full bg-slate-100 px-2 py-0.5 text-xs text-slate-600">best single</span>
                      : <span className="ml-2 rounded-full bg-[#7955E8]/10 px-2 py-0.5 text-xs text-[#7955E8]">fusion</span>}
                  </td>
                  <td className="text-slate-600">{fmt(r.pr_auc)}</td>
                  <td className="text-slate-600">{fmt(r.precision)}</td>
                  <td className="text-slate-600">{fmt(r.recall)}</td>
                  <td className="text-slate-600">{fmt(r.false_positive_rate)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {fusion.pr_auc_diff && (
        <div className="mt-3 flex items-center gap-2 rounded-xl bg-slate-50 p-3 text-xs text-[#718096]">
          <Beaker className="h-3.5 w-3.5 shrink-0" />
          <span>Fusion PR-AUC gain over best single modality: <span className="font-semibold text-[#17233C]">{fusion.pr_auc_diff.mean >= 0 ? '+' : ''}{fusion.pr_auc_diff.mean.toFixed(3)}</span> (95% CI [{fusion.pr_auc_diff.ci95[0].toFixed(3)}, {fusion.pr_auc_diff.ci95[1].toFixed(3)}])</span>
        </div>
      )}
      {fusion.not_evaluated.length > 0 && (
        <div className="mt-2 text-xs text-slate-400">Not evaluated: {fusion.not_evaluated.join(', ')}</div>
      )}
    </motion.section>
  )
}

function Metric({ label, value, suffix = '', decimals = 3 }: { label: string; value: number | null; suffix?: string; decimals?: number }) {
  return (
    <div className="rounded-xl bg-slate-50 p-3">
      <div className="text-xs text-[#718096]">{label}</div>
      <div className="mt-1 text-xl font-bold text-[#17233C]">
        {value === null ? '—' : <><CountUp value={value} decimals={decimals} />{suffix}</>}
      </div>
    </div>
  )
}

function fmt(v: number | null): string {
  return v === null ? '—' : v.toFixed(3)
}
