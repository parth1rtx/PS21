import { useEffect, useState } from 'react'
import { getHealth } from '../api'
import { cardCls } from '../styles'
import type { Health } from '../types'

export default function SystemStatus() {
  const [health, setHealth] = useState<Health | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    getHealth().then(setHealth).catch((e: Error) => setError(e.message))
  }, [])

  return (
    <section className={cardCls}>
      <h3 className="text-lg font-semibold text-white">System status</h3>
      {error && <p className="mt-2 text-sm text-red-300">{error}</p>}
      {!error && !health && <p className="mt-2 text-sm text-slate-400">Checking…</p>}
      {health && (
        <dl className="mt-2 grid grid-cols-[auto_1fr] gap-x-4 gap-y-1 text-sm">
          <dt className="text-slate-400">Backend</dt><dd>{health.status}</dd>
          <dt className="text-slate-400">Version</dt><dd>{health.version}</dd>
          {health.env && (<><dt className="text-slate-400">Environment</dt><dd>{health.env}</dd></>)}
          <dt className="text-slate-400">Server time</dt><dd>{new Date(health.time).toLocaleString()}</dd>
        </dl>
      )}
    </section>
  )
}