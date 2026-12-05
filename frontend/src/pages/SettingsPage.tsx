import { useEffect, useState } from 'react'
import { getHealth } from '../api'
import { EmptyState } from '../components'
import { cardCls } from '../styles'
import type { Health } from '../types'
import { motion } from 'framer-motion'

export default function SettingsPage() {
  const [health, setHealth] = useState<Health | null>(null)
  useEffect(() => { getHealth().then(setHealth).catch(() => setHealth(null)) }, [])
  return (
    <motion.div variants={{ hidden: { opacity: 0 }, show: { opacity: 1, y: 20 }}} initial="hidden" animate="show" className="space-y-6">
      {/* Dashboard header */}
      <motion.section variants={{ hidden: { opacity: 0 }, show: { opacity: 1, y: 20 } }} initial="hidden" animate="show" className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <div className="text-xs font-semibold uppercase tracking-[0.2em] text-[#3867F0]">Security Intelligence</div>
          <h1 className="mt-1 text-2xl font-bold tracking-tight text-[#17233C]">Settings</h1>
          <p className="mt-1.5 max-w-2xl text-sm text-[#718096]">Configure appearance, notifications and analysis preferences.</p>
        </div>
      </motion.section>

      <div className="grid gap-6 lg:grid-cols-2">
        <div className={cardCls}>
          <div className="mb-3 flex items-center gap-2 font-semibold text-[#17233C]"><svg className="h-4 w-4 text-[#3867F0]" viewBox="0 0 24 24"><path fill="none" stroke="currentColor" strokeWidth="2" d="M3 4h18M3 12h18M3 20h18"/><circle cx="9" cy="9" r="3"/><circle cx="15" cy="15" r="3"/></svg> Backend connection</div>
          <div className="text-sm text-slate-600">Status: {health?.status ?? 'unknown'} · Version: {health?.version ?? '—'} · Env: {health?.env ?? '—'}</div>
        </div>

        <div className={cardCls}>
          <div className="mb-2 font-semibold text-[#17233C]">Model information</div>
          <div className="text-sm text-slate-600">URL & Email LightGBM models served from /app/ml/artifacts. Fusion via calibrated OR + confidence weighting.</div>
        </div>
      </div>

      <EmptyState title="More settings coming soon" body="Appearance, notification and analysis preferences will be configurable here." />
    </motion.div>
  )
}
