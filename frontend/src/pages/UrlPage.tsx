import { useState } from 'react'
import { analyzeUrl } from '../api'
import { ErrorBox, ModalityCard, PageTitle, RiskGauge, Spinner } from '../components'
import { buttonCls, inputCls } from '../styles'
import type { ModalityResult } from '../types'
import { useRequest } from '../useRequest'
import { Link2 } from 'lucide-react'

export default function UrlPage() {
  const [url, setUrl] = useState('')
  const req = useRequest<ModalityResult>()
  return (
    <div className="space-y-6">
      <PageTitle title="URL Analysis" subtitle="Scan a URL for phishing, brand spoofing and malicious indicators." />
      <form className="rounded-2xl border border-slate-200/80 bg-white p-6 shadow-sm" onSubmit={(e) => { e.preventDefault(); void req.run(() => analyzeUrl(url)) }}>
        <label className="mb-2 block text-sm font-medium text-[#17233C]" htmlFor="u">URL to analyse</label>
        <div className="flex flex-col gap-3 sm:flex-row">
          <div className="relative flex-1">
            <Link2 className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
            <input id="u" className={`${inputCls} pl-9`} value={url} onChange={(e) => setUrl(e.target.value)} maxLength={2048} placeholder="https://example.com/login" />
          </div>
          <button className={buttonCls} disabled={req.loading || !url.trim()}>Analyze URL</button>
          <button type="button" className="rounded-xl border border-slate-200 bg-white px-4 py-2.5 text-sm text-slate-600 hover:bg-slate-50" onClick={() => setUrl('')}>Clear</button>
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
