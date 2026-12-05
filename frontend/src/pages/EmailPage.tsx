import { useState } from 'react'
import { analyzeEmail } from '../api'
import { ErrorBox, ModalityCard, PageTitle, RiskGauge, Spinner } from '../components'
import { buttonCls, inputCls } from '../styles'
import type { ModalityResult } from '../types'
import { useRequest } from '../useRequest'

export default function EmailPage() {
  const [subject, setSubject] = useState('')
  const [body, setBody] = useState('')
  const req = useRequest<ModalityResult>()
  const empty = !subject.trim() && !body.trim()
  return (
    <div className="space-y-6">
      <PageTitle title="Email Analysis" subtitle="Analyse email text for phishing wording, urgency and impersonation." />
      <form className="rounded-2xl border border-slate-200/80 bg-white p-6 shadow-sm space-y-3" onSubmit={(e) => { e.preventDefault(); void req.run(() => analyzeEmail(subject, body)) }}>
        <div>
          <label className="mb-2 block text-sm font-medium text-[#17233C]" htmlFor="s">Subject</label>
          <input id="s" className={inputCls} value={subject} onChange={(e) => setSubject(e.target.value)} maxLength={998} />
        </div>
        <div>
          <label className="mb-2 block text-sm font-medium text-[#17233C]" htmlFor="b">Body</label>
          <textarea id="b" className={`${inputCls} h-40`} value={body} onChange={(e) => setBody(e.target.value)} maxLength={200000} />
          <div className="mt-1 text-xs text-[#718096]">{body.length} characters</div>
        </div>
        <div className="flex gap-3">
          <button className={buttonCls} disabled={req.loading || empty}>Analyze Email</button>
          <button type="button" className="rounded-xl border border-slate-200 bg-white px-4 py-2.5 text-sm text-slate-600 hover:bg-slate-50" onClick={() => { setSubject(''); setBody('') }}>Clear</button>
        </div>
      </form>
      <Spinner show={req.loading} />
      <ErrorBox error={req.error} requestId={req.requestId} />
      {req.data && (
        <div className="grid gap-6 lg:grid-cols-[auto_1fr]">
          <div className="flex justify-center"><RiskGauge score={req.data.score} /></div>
          <ModalityCard r={req.data} />
        </div>
      )}
    </div>
  )
}
