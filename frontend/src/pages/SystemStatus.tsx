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
      <h3 className="text-lg font-semibold text-[#17233C]">System status</h3>
      {error && <p className="mt-2 text-sm text-rose-600">{error}</p>}
      {!error && !health && <p className="mt-2 text-sm text-[#718096]">Checking…</p>}
      {health && (
        <dl className="mt-2 grid grid-cols-[auto_1fr] gap-x-4 gap-y-1 text-sm">
          <dt className="text-[#718096]">Backend</dt><dd className="text-[#17233C]">{health.status}</dd>
          <dt className="text-[#718096]">Version</dt><dd className="text-[#17233C]">{health.version}</dd>
          {health.env && (<><dt className="text-[#718096]">Environment</dt><dd className="text-[#17233C]">{health.env}</dd></>)}
          <dt className="text-[#718096]">Server time</dt><dd className="text-[#17233C]">{new Date(health.time).toLocaleString()}</dd>
        </dl>
      )}
    </section>
  )
}