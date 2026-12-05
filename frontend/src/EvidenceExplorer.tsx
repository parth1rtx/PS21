import { useState } from 'react'
import { inputCls } from './styles'
import type { ModalityResult } from './types'

export default function EvidenceExplorer({ modalities }: { modalities: ModalityResult[] }) {
  const [kind, setKind] = useState('all')
  const [severity, setSeverity] = useState('all')
  const [query, setQuery] = useState('')

  const rows = modalities.flatMap((m) => m.evidence.map((e) => ({ module: m.modality, e })))
  const q = query.trim().toLowerCase()
  const shown = rows.filter(({ e }) => {
    const isFact = e.kind === 'observation'
    if (kind === 'fact' && !isFact) return false
    if (kind === 'model' && isFact) return false
    if (severity !== 'all' && e.severity !== severity) return false
    return !q || e.description.toLowerCase().includes(q) || (e.observed_value ?? '').toLowerCase().includes(q)
  })

  return (
    <div>
      <div className="grid gap-3 sm:grid-cols-3">
        <div>
          <label htmlFor="ev-q" className="block text-xs text-[#718096]">Search evidence</label>
          <input id="ev-q" className={inputCls} value={query} onChange={(e) => setQuery(e.target.value)} />
        </div>
        <div>
          <label htmlFor="ev-kind" className="block text-xs text-[#718096]">Type</label>
          <select id="ev-kind" className={inputCls} value={kind} onChange={(e) => setKind(e.target.value)}>
            <option value="all">All</option>
            <option value="fact">Observed facts</option>
            <option value="model">Model output</option>
          </select>
        </div>
        <div>
          <label htmlFor="ev-sev" className="block text-xs text-[#718096]">Severity</label>
          <select id="ev-sev" className={inputCls} value={severity} onChange={(e) => setSeverity(e.target.value)}>
            {['all', 'high', 'medium', 'low', 'info'].map((s) => (
              <option key={s} value={s}>{s}</option>
            ))}
          </select>
        </div>
      </div>
      <p className="mt-3 text-xs text-slate-500">
        Showing {shown.length} of {rows.length} findings.
      </p>
      <ul className="mt-2 space-y-2">
        {shown.map(({ module, e }, i) => (
          <li key={`${module}-${e.id}-${i}`} className="rounded-lg border border-slate-200 bg-slate-50/50 p-2 text-sm text-[#17233C]">
            <span className="mr-2 rounded bg-[#17233C] px-1.5 py-0.5 text-xs capitalize text-white">{module}</span>
            <span className="mr-2 text-xs uppercase text-[#718096]">{e.severity}</span>
            <span className="text-xs text-slate-500">{e.kind === 'observation' ? 'fact' : 'model output'}</span>
            <div className="mt-1">{e.description}</div>
            {e.observed_value && (
              <code className="mt-1 inline-block break-all rounded bg-slate-200/70 px-1 text-xs text-slate-700">
                {e.observed_value}
              </code>
            )}
          </li>
        ))}
      </ul>
    </div>
  )
}