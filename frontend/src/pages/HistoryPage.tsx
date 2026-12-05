import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { listAnalyses } from '../api'
import { EmptyState, SkeletonTable } from '../components'
import { cardCls } from '../styles'
import type { AnalysisListItem, RiskCategory } from '../types'
import { motion, AnimatePresence } from 'framer-motion'
import { ChevronLeft, ChevronRight, Search } from 'lucide-react'

const PAGE_SIZE = 25

const CATEGORIES: { key: RiskCategory | 'all'; label: string; chip: string; active: string }[] = [
  { key: 'all', label: 'All', chip: '', active: 'bg-[#17233C] text-white border-[#17233C]' },
  { key: 'high', label: 'High', chip: '', active: 'bg-rose-600 text-white border-rose-600' },
  { key: 'medium', label: 'Medium', chip: '', active: 'bg-amber-500 text-white border-amber-500' },
  { key: 'low', label: 'Low', chip: '', active: 'bg-emerald-600 text-white border-emerald-600' },
  { key: 'insufficient_evidence', label: 'Insufficient evidence', chip: '', active: 'bg-slate-500 text-white border-slate-500' },
]

export default function HistoryPage() {
  const [items, setItems] = useState<AnalysisListItem[]>([])
  const [total, setTotal] = useState(0)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [q, setQ] = useState('')
  const [category, setCategory] = useState<RiskCategory | 'all'>('all')
  const [offset, setOffset] = useState(0)

  useEffect(() => {
    let cancelled = false
    setLoading(true)
    listAnalyses(PAGE_SIZE, offset, category === 'all' ? undefined : category)
      .then((r) => {
        if (cancelled) return
        setItems(r.items); setTotal(r.total); setLoading(false); setError(null)
      })
      .catch((e: Error) => { if (!cancelled) { setError(e.message); setLoading(false) } })
    return () => { cancelled = true }
  }, [category, offset])

  const filtered = items.filter((a) => (a.url_host ?? a.analysis_id).toLowerCase().includes(q.toLowerCase()))
  const page = Math.floor(offset / PAGE_SIZE) + 1
  const pages = Math.max(1, Math.ceil(total / PAGE_SIZE))
  const hasPrev = offset > 0
  const hasNext = offset + PAGE_SIZE < total

  function pick(c: RiskCategory | 'all') {
    setCategory(c)
    setOffset(0)
  }

  return (
    <motion.div variants={{ hidden: { opacity: 0 }, show: { opacity: 1, transition: { staggerChildren: 0.1 } } }} initial="hidden" animate="show" className="space-y-6">
      {/* Dashboard header */}
      <motion.section variants={{ hidden: { opacity: 0 }, show: { opacity: 1, y: 20 } }} initial="hidden" animate="show" className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <div className="text-xs font-semibold uppercase tracking-[0.2em] text-[#3867F0]">Security Intelligence</div>
          <h1 className="mt-1 text-2xl font-bold tracking-tight text-[#17233C]">Investigation History</h1>
          <p className="mt-1.5 max-w-2xl text-sm text-[#718096]">Browse past investigations and threat findings.</p>
        </div>
        <div className="relative"><Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" /><input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search..." className="rounded-xl border border-slate-200 bg-white py-2 pl-9 pr-3 text-sm focus:border-[#3867F0] focus:outline-none" /></div>
      </motion.section>

      {/* Risk category filter chips */}
      <motion.section variants={{ hidden: { opacity: 0 }, show: { opacity: 1, y: 20 } }} initial="hidden" animate="show" className="flex flex-wrap items-center gap-2">
        {CATEGORIES.map((c) => (
          <button key={c.key} onClick={() => pick(c.key)}
            className={`rounded-full border px-3.5 py-1.5 text-xs font-semibold transition ${category === c.key ? c.active : 'border-slate-200 bg-white text-slate-600 hover:border-slate-300 hover:bg-slate-50'}`}>
            {c.label}
          </button>
        ))}
        {!loading && <span className="ml-auto text-xs text-[#718096]">{total} saved {total === 1 ? 'analysis' : 'analyses'}</span>}
      </motion.section>

      <AnimatePresence mode="wait">
        <motion.div key={`${category}-${offset}`} initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -8 }} transition={{ duration: 0.2 }}>
          {error ? (
            <div role="alert" className="rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-700">{error}</div>
          ) : loading ? (
            <div className={cardCls}><SkeletonTable rows={6} /></div>
          ) : filtered.length === 0 ? (
            <EmptyState title="No saved analyses" body={q ? 'Nothing matches your search on this page.' : 'Saved investigations will appear here once created.'} ctaTo="/combined" ctaLabel="Run your first analysis" />
          ) : (
            <div className={cardCls}>
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead><tr className="text-left text-xs uppercase text-[#718096]"><th className="py-2">Target</th><th>Type</th><th>Risk</th><th>Score</th><th>Date</th><th></th></tr></thead>
                  <tbody>
                    {filtered.map((a) => (
                      <tr key={a.analysis_id} className="border-t border-slate-100 transition hover:bg-slate-50">
                        <td className="py-2 font-medium text-[#17233C] max-w-[200px] truncate">{a.url_host ?? a.analysis_id}</td>
                        <td className="text-slate-600">{a.inputs_provided.join(', ')}</td>
                        <td className="capitalize text-slate-600">{a.risk_category.replace('_', ' ')}</td>
                        <td className="text-slate-600">{a.risk_score?.toFixed(0) ?? '—'}</td>
                        <td className="text-slate-500 text-xs">{new Date(a.created_at).toLocaleString()}</td>
                        <td><Link to={`/history/${a.analysis_id}`} className="text-[#3867F0] hover:underline text-xs">View</Link></td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              {/* Pagination */}
              <div className="mt-4 flex items-center justify-between border-t border-slate-100 pt-3">
                <div className="text-xs text-[#718096]">Page {page} of {pages}</div>
                <div className="flex items-center gap-2">
                  <button disabled={!hasPrev} onClick={() => setOffset(Math.max(0, offset - PAGE_SIZE))}
                    className="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-600 transition enabled:hover:bg-slate-50 disabled:opacity-40">
                    <ChevronLeft className="h-3.5 w-3.5" /> Prev
                  </button>
                  <button disabled={!hasNext} onClick={() => setOffset(offset + PAGE_SIZE)}
                    className="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-600 transition enabled:hover:bg-slate-50 disabled:opacity-40">
                    Next <ChevronRight className="h-3.5 w-3.5" />
                  </button>
                </div>
              </div>
            </div>
          )}
        </motion.div>
      </AnimatePresence>
    </motion.div>
  )
}
