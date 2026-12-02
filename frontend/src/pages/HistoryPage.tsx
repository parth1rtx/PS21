import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { listAnalyses } from '../api'
import { PageTitle, RiskBadge } from '../components'
import { buttonCls, cardCls, inputCls } from '../styles'
import type { AnalysisList } from '../types'

const PAGE = 20

export default function HistoryPage() {
  const [category, setCategory] = useState('')
  const [offset, setOffset] = useState(0)
  const [result, setResult] = useState<{ key: string; data: AnalysisList | null; error: string | null } | null>(null)

  const key = `${category}|${offset}`
  useEffect(() => {
    let cancelled = false
    listAnalyses(PAGE, offset, category || undefined)
      .then((data) => { if (!cancelled) setResult({ key, data, error: null }) })
      .catch((e: Error) => { if (!cancelled) setResult({ key, data: null, error: e.message }) })
    return () => { cancelled = true }
  }, [key, offset, category])

  const loading = result?.key !== key
  const data = result?.data

  return (
    <div>
      <PageTitle
        title="Investigation history"
        subtitle="Saved findings from Combined analyses. The text, HTML and images you submitted are never stored."
      />
      <div className="mb-4 flex items-center gap-3">
        <label htmlFor="cat" className="text-sm text-slate-300">Risk category</label>
        <select id="cat" className={`${inputCls} max-w-xs`} value={category}
          onChange={(e) => { setCategory(e.target.value); setOffset(0) }}>
          <option value="">All</option>
          <option value="high">High</option>
          <option value="medium">Medium</option>
          <option value="low">Low</option>
          <option value="insufficient_evidence">Insufficient evidence</option>
        </select>
      </div>

      {loading && <p className="text-sm text-slate-400">Loading…</p>}
      {result?.error && <p role="alert" className="text-sm text-red-300">{result.error}</p>}
      {data && data.items.length === 0 && (
        <p className={`${cardCls} text-sm text-slate-400`}>
          No saved analyses{category ? ' in this category' : ' yet'}. Run a Combined analysis with
          saving switched on.
        </p>
      )}
      {data && data.items.length > 0 && (
        <ul className="space-y-3">
          {data.items.map((a) => (
            <li key={a.analysis_id}>
              <Link to={`/history/${a.analysis_id}`} className={`${cardCls} block hover:border-sky-700`}>
                <div className="flex flex-wrap items-center gap-3">
                  <RiskBadge category={a.risk_category} />
                  {a.risk_score !== null && <span className="text-sm text-slate-300">Score {a.risk_score.toFixed(0)}</span>}
                  <span className="text-sm text-slate-400">Confidence {a.confidence.toFixed(2)}</span>
                </div>
                <div className="mt-2 text-xs text-slate-400">
                  {new Date(a.created_at).toLocaleString()} · inputs: {a.inputs_provided.join(', ') || 'none'}
                  {a.url_host && <> · host: <code>{a.url_host}</code></>}
                </div>
              </Link>
            </li>
          ))}
        </ul>
      )}
      {data && data.total > PAGE && (
        <div className="mt-4 flex items-center gap-3 text-sm text-slate-400">
          <button className={buttonCls} disabled={offset === 0} onClick={() => setOffset(Math.max(0, offset - PAGE))}>
            Previous
          </button>
          <span>{offset + 1}–{Math.min(offset + PAGE, data.total)} of {data.total}</span>
          <button className={buttonCls} disabled={offset + PAGE >= data.total} onClick={() => setOffset(offset + PAGE)}>
            Next
          </button>
        </div>
      )}
    </div>
  )
}