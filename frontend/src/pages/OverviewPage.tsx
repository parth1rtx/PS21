import { useEffect, useState } from 'react'
import { getHealth, getStats, listAnalyses } from '../api'
import { CountUp, EmptyState, Skeleton, SkeletonTable } from '../components'
import { cardCls } from '../styles'
import type { AnalysisListItem, Health, Stats } from '../types'
import { Activity, BarChart3, Plus } from 'lucide-react'
import { motion } from 'framer-motion'

export default function OverviewPage() {
  const [health, setHealth] = useState<Health | null>(null)
  const [stats, setStats] = useState<Stats | null>(null)
  const [recent, setRecent] = useState<AnalysisListItem[]>([])
  const [loading, setLoading] = useState(true)
  const [lastUpdated, setLastUpdated] = useState<string>('')

  useEffect(() => {
    let cancelled = false
    Promise.all([getHealth().catch(() => null), getStats().catch(() => null), listAnalyses(8, 0).catch(() => null)])
      .then(([h, s, a]) => {
        if (cancelled) return
        setHealth(h); setStats(s); setRecent(a?.items ?? []); setLoading(false)
        setLastUpdated(new Date().toLocaleTimeString())
      })
    return () => { cancelled = true }
  }, [])

  const total = stats?.total ?? 0
  const byCat = stats?.by_category ?? {}
  const threats = (byCat.high ?? 0) + (byCat.medium ?? 0)
  const safe = byCat.low ?? 0
  const highRisk = byCat.high ?? 0

  const container = {
    hidden: { opacity: 0 },
    show: { opacity: 1, transition: { staggerChildren: 0.1 } },
  }
  const item = { hidden: { opacity: 0, y: 20 }, show: { opacity: 1, y: 0 } }

  return (
    <motion.div variants={container} initial="hidden" animate="show" className="space-y-6">
      {/* Dashboard header */}
      <motion.section variants={item} className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <div className="text-xs font-semibold uppercase tracking-[0.2em] text-[#7955E8]">Security Intelligence</div>
          <h1 className="mt-1 text-3xl font-bold tracking-tight text-[#17233C]">Threat Intelligence Overview</h1>
          <p className="mt-1.5 max-w-2xl text-sm text-[#718096]">Monitor investigations, identify malicious activity, and understand your security posture.</p>
        </div>
        <div className="flex items-center gap-3">
          <div className="flex items-center gap-2 rounded-xl border border-slate-200 bg-white px-3 py-2 text-xs">
            <span className={`h-2 w-2 rounded-full ${health ? 'bg-emerald-500' : 'bg-slate-400'}`} />
            <span className="text-slate-600">{health ? `Backend ${health.status}` : 'Checking backend…'}</span>
            {lastUpdated && <span className="text-slate-400">· {lastUpdated}</span>}
          </div>
          <a href="/combined" className="inline-flex items-center gap-2 rounded-xl bg-[#3867F0] px-5 py-2.5 text-sm font-semibold text-white shadow-md shadow-[#3867F0]/20 transition hover:-translate-y-0.5 hover:shadow-lg">
            <Plus className="h-4 w-4" /> New Investigation
          </a>
        </div>
      </motion.section>

      {/* Main threat intelligence section */}
      <motion.section variants={item} className="grid gap-6 lg:grid-cols-[65%_35%]">
        {/* Fusion network visualization */}
        <div className={cardCls}>
          <div className="mb-4 flex items-center justify-between">
            <div>
              <div className="text-xs font-semibold uppercase tracking-widest text-[#3867F0]">Fusion Threat Intelligence Network</div>
              <div className="mt-1 text-sm text-[#718096]">Live multi-modal analysis pipeline</div>
            </div>
            <div className="flex items-center gap-1.5 rounded-full bg-emerald-50 px-3 py-1 text-xs font-medium text-emerald-700">
              <span className="h-2 w-2 rounded-full bg-emerald-500 animate-pulse" /> Monitoring
            </div>
          </div>
          <div className="relative flex items-center justify-center py-8">
            <svg viewBox="0 0 400 300" className="h-64 w-full max-w-lg">
              {/* Connection lines */}
              {[
                { x1: 200, y1: 150, x2: 80, y2: 60 },
                { x1: 200, y1: 150, x2: 320, y2: 60 },
                { x1: 200, y1: 150, x2: 80, y2: 240 },
                { x1: 200, y1: 150, x2: 320, y2: 240 },
              ].map((l, i) => (
                <g key={i}>
                  <line x1={l.x1} y1={l.y1} x2={l.x2} y2={l.y2} stroke="#E2E8F0" strokeWidth="2" />
                  <circle r="3" fill="#3867F0">
                    <animateMotion dur={`${2 + i * 0.3}s`} repeatCount="indefinite" path={`M${l.x1},${l.y1} L${l.x2},${l.y2}`} />
                  </circle>
                </g>
              ))}
              {/* Center engine */}
              <circle cx="200" cy="150" r="36" fill="#3867F0" />
              <text x="200" y="145" textAnchor="middle" fill="white" fontSize="11" fontWeight="700">Fusion</text>
              <text x="200" y="160" textAnchor="middle" fill="white" fontSize="9">Engine</text>
              {/* Nodes */}
              {[
                { x: 80, y: 60, label: 'URL' },
                { x: 320, y: 60, label: 'Email' },
                { x: 80, y: 240, label: 'HTML' },
                { x: 320, y: 240, label: 'Visual' },
              ].map((n, i) => (
                <g key={i}>
                  <circle cx={n.x} cy={n.y} r="24" fill="white" stroke="#3867F0" strokeWidth="2" />
                  <text x={n.x} y={n.y + 4} textAnchor="middle" fill="#17233C" fontSize="10" fontWeight="600">{n.label}</text>
                  <circle cx={n.x + 16} cy={n.y - 16} r="4" fill="#16A34A" />
                </g>
              ))}
            </svg>
          </div>
          <div className="grid grid-cols-2 gap-2 text-xs text-[#718096] sm:grid-cols-4">
            {['URL Intelligence', 'Email Intelligence', 'HTML Inspection', 'Visual Analysis'].map((n) => (
              <div key={n} className="rounded-lg bg-slate-50 px-3 py-2 text-center font-medium text-[#17233C]">{n}</div>
            ))}
          </div>
        </div>

        {/* Security posture panel */}
        <div className={cardCls}>
          <div className="mb-4 text-xs font-semibold uppercase tracking-widest text-[#7955E8]">Security Posture</div>
          <div className="space-y-3">
            <PostureRow label="Total Investigations" value={loading ? <Skeleton className="h-6 w-10" /> : <CountUp value={total} />} color="#3867F0" />
            <PostureRow label="Threats Identified" value={loading ? <Skeleton className="h-6 w-10" /> : <CountUp value={threats} />} color="#F43F5E" />
            <PostureRow label="Safe Detections" value={loading ? <Skeleton className="h-6 w-10" /> : <CountUp value={safe} />} color="#16A34A" />
            <PostureRow label="High-Risk Findings" value={loading ? <Skeleton className="h-6 w-10" /> : <CountUp value={highRisk} />} color="#F59E0B" />
            <div className="mt-4 rounded-xl bg-slate-50 p-3">
              <div className="flex items-center justify-between text-xs">
                <span className="text-[#718096]">Backend Health</span>
                <span className={`font-semibold ${health ? 'text-emerald-600' : 'text-slate-400'}`}>{health ? health.status : '—'}</span>
              </div>
              <div className="mt-2 flex items-center justify-between text-xs">
                <span className="text-[#718096]">Active Model</span>
                <span className="font-semibold text-[#17233C]">LightGBM Fusion · v1.0</span>
              </div>
            </div>
          </div>
        </div>
      </motion.section>

      {/* Advanced analytics section */}
      <motion.section variants={item} className="grid gap-6 lg:grid-cols-2">
        <div className={cardCls}>
          <div className="mb-3 flex items-center gap-2 text-sm font-semibold text-[#17233C]"><BarChart3 className="h-4 w-4 text-[#3867F0]" />Threat Distribution</div>
          {loading ? <Skeleton className="h-32" /> : total === 0 ? <EmptyState title="No analyses yet" body="Run a scan to see threat distribution." ctaTo="/combined" ctaLabel="Run your first analysis" /> : (
            <div className="space-y-3">
              {Object.entries(byCat).map(([k, v]) => (
                <div key={k} className="flex items-center gap-3">
                  <span className="w-28 text-xs capitalize text-[#718096]">{k.replace('_', ' ')}</span>
                  <div className="h-2.5 flex-1 rounded-full bg-slate-100">
                    <motion.div className="h-2.5 rounded-full bg-gradient-to-r from-[#3867F0] to-[#7955E8]" initial={{ width: 0 }} animate={{ width: `${(v / total) * 100}%` }} transition={{ duration: 0.8 }} />
                  </div>
                  <span className="text-xs font-medium text-[#17233C]">{v} ({((v / total) * 100).toFixed(0)}%)</span>
                </div>
              ))}
            </div>
          )}
        </div>
        <div className={cardCls}>
          <div className="mb-3 flex items-center gap-2 text-sm font-semibold text-[#17233C]"><Activity className="h-4 w-4 text-[#7955E8]" />Investigation Activity</div>
          {loading ? <SkeletonTable rows={4} /> : recent.length === 0 ? <EmptyState title="No activity yet" body="Investigation activity will appear here." ctaTo="/combined" ctaLabel="Run your first analysis" /> : (
            <ul className="space-y-2">
              {recent.slice(0, 6).map((a) => (
                <li key={a.analysis_id} className="flex items-center justify-between rounded-xl bg-slate-50 px-3 py-2 text-sm transition hover:bg-slate-100">
                  <div className="truncate">
                    <div className="font-medium text-[#17233C] truncate">{a.url_host ?? a.analysis_id}</div>
                    <div className="text-xs text-[#718096]">{a.inputs_provided.join(', ')} · {new Date(a.created_at).toLocaleString()}</div>
                  </div>
                  <span className={`rounded-full px-2 py-0.5 text-xs font-medium ${a.risk_category === 'high' ? 'bg-rose-50 text-rose-700' : a.risk_category === 'medium' ? 'bg-amber-50 text-amber-700' : 'bg-emerald-50 text-emerald-700'}`}>
                    {a.risk_category}
                  </span>
                </li>
              ))}
            </ul>
          )}
        </div>
      </motion.section>

      {/* Recent investigation table */}
      <motion.section variants={item} className={cardCls}>
        <div className="mb-4 flex items-center justify-between">
          <div className="text-sm font-semibold text-[#17233C]">Recent Investigations</div>
          <a href="/history" className="text-xs font-medium text-[#3867F0] hover:underline">View all →</a>
        </div>
        {loading ? <SkeletonTable rows={5} /> : recent.length === 0 ? <EmptyState title="No investigations" body="Your recent scans will appear here." ctaTo="/combined" ctaLabel="Run your first analysis" /> : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead><tr className="text-left text-xs uppercase text-[#718096]">
                <th className="py-2">Target / Domain</th><th>Analysis Type</th><th>Threat Level</th><th>Score</th><th>Date</th><th></th>
              </tr></thead>
              <tbody>
                {recent.map((a) => (
                  <tr key={a.analysis_id} className="border-t border-slate-100 transition hover:bg-slate-50">
                    <td className="py-3 font-medium text-[#17233C] max-w-[200px] truncate">{a.url_host ?? a.analysis_id}</td>
                    <td className="text-slate-600">{a.inputs_provided.join(', ')}</td>
                    <td className="capitalize text-slate-600">{a.risk_category.replace('_', ' ')}</td>
                    <td className="text-slate-600">{a.risk_score?.toFixed(0) ?? '—'}</td>
                    <td className="text-slate-500 text-xs">{new Date(a.created_at).toLocaleString()}</td>
                    <td><a href={`/history/${a.analysis_id}`} className="text-[#3867F0] hover:underline text-xs">View</a></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </motion.section>
    </motion.div>
  )
}

function PostureRow({ label, value, color }: { label: string; value: React.ReactNode; color: string }) {
  return (
    <div className="flex items-center justify-between rounded-xl bg-slate-50 px-4 py-3 transition hover:bg-slate-100">
      <span className="text-sm text-[#718096]">{label}</span>
      <span className="text-xl font-bold" style={{ color }}>{value}</span>
    </div>
  )
}