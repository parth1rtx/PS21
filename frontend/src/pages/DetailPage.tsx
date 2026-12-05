import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { deleteAnalysis, getAnalysis, reportUrl } from '../api'
import { FusionPanel, ModalityCard, PageTitle } from '../components'
import EvidenceExplorer from '../EvidenceExplorer'
import FeedbackBox from '../FeedbackBox'
import { cardCls } from '../styles'
import type { AnalysisReport } from '../types'

export default function DetailPage() {
  const { id = '' } = useParams()
  const navigate = useNavigate()
  const [result, setResult] = useState<{ id: string; report: AnalysisReport | null; error: string | null } | null>(null)
  const [actionError, setActionError] = useState<string | null>(null)

  useEffect(() => {
    let cancelled = false
    getAnalysis(id)
      .then((report) => { if (!cancelled) setResult({ id, report, error: null }) })
      .catch((e: Error) => { if (!cancelled) setResult({ id, report: null, error: e.message }) })
    return () => { cancelled = true }
  }, [id])

  async function remove() {
    if (!window.confirm('Delete this saved analysis and its feedback? This cannot be undone.')) return
    try {
      await deleteAnalysis(id)
      navigate('/history')
    } catch (e) {
      setActionError(e instanceof Error ? e.message : 'Delete failed')
    }
  }

  if (result?.id !== id) return <p className="text-sm text-[#718096]">Loading…</p>
  if (result.error || !result.report) {
    return (
      <div>
        <p role="alert" className="text-sm text-rose-600">{result.error ?? 'Not found'}</p>
        <Link to="/history" className="text-sm text-[#3867F0] underline">Back to history</Link>
      </div>
    )
  }
  const r = result.report

  return (
    <div>
      <PageTitle title="Analysis detail" subtitle={`Saved ${new Date(r.created_at).toLocaleString()}`} />
      <div className="mb-4 flex flex-wrap gap-3 text-sm">
        <Link to="/history" className="text-[#3867F0] underline">Back to history</Link>
        <a href={reportUrl(id)} download className="text-[#3867F0] underline">Download JSON report</a>
        <button type="button" onClick={() => void remove()} className="text-rose-600 underline">Delete</button>
      </div>
      {actionError && <p role="alert" className="mb-3 text-sm text-rose-600">{actionError}</p>}

      <FusionPanel fusion={r.fusion} summary={r.summary} action={r.recommended_action} />
      <p className="mt-3 text-xs text-slate-500">
        Inputs provided: {r.inputs_provided.join(', ') || 'none'} · versions:{' '}
        {Object.entries(r.model_versions).map(([k, v]) => `${k} ${v}`).join(', ')} · ID {r.analysis_id}
      </p>

      <h2 className="mt-6 text-lg font-semibold text-[#17233C]">Evidence explorer</h2>
      <section className={`${cardCls} mt-2`}><EvidenceExplorer modalities={r.modalities} /></section>

      <h2 className="mt-6 text-lg font-semibold text-[#17233C]">Findings by module</h2>
      {r.modalities.map((m) => <ModalityCard key={m.modality} r={m} />)}

      <FeedbackBox id={id} />
      <p className="mt-4 text-xs text-slate-500">
        This stored copy contains findings only. Raw inputs are not kept and URL query strings were removed.
      </p>
    </div>
  )
}