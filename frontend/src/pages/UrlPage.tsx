import { useState } from 'react'
import { analyzeUrl } from '../api'
import { ErrorBox, ModalityCard, PageTitle, Spinner } from '../components'
import { buttonCls, inputCls } from '../styles'
import type { ModalityResult } from '../types'
import { useRequest } from '../useRequest'

export default function UrlPage() {
  const [url, setUrl] = useState('')
  const req = useRequest<ModalityResult>()

  return (
    <div>
      <PageTitle
        title="URL analysis"
        subtitle="Checks the text of a URL. The site is never visited."
      />
      <form
        className="space-y-3"
        onSubmit={(e) => {
          e.preventDefault()
          void req.run(() => analyzeUrl(url))
        }}
      >
        <label className="block text-sm text-slate-300" htmlFor="url">
          URL to check
        </label>
        <input
          id="url"
          className={inputCls}
          value={url}
          onChange={(e) => setUrl(e.target.value)}
          placeholder="http://example.com/login"
          maxLength={2048}
        />
        <button className={buttonCls} disabled={req.loading || !url.trim()}>
          Analyze
        </button>
      </form>
      <Spinner show={req.loading} />
      <ErrorBox error={req.error} requestId={req.requestId} />
      {req.data && <ModalityCard r={req.data} />}
    </div>
  )
}