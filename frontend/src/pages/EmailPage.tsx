import { useState } from 'react'
import { analyzeEmail } from '../api'
import { ErrorBox, ModalityCard, PageTitle, Spinner } from '../components'
import { buttonCls, inputCls } from '../styles'
import type { ModalityResult } from '../types'
import { useRequest } from '../useRequest'

export default function EmailPage() {
  const [subject, setSubject] = useState('')
  const [body, setBody] = useState('')
  const req = useRequest<ModalityResult>()
  const empty = !subject.trim() && !body.trim()

  return (
    <div>
      <PageTitle
        title="Email analysis"
        subtitle="Analyses the text only. Nothing you paste is stored or logged."
      />
      <form
        className="space-y-3"
        onSubmit={(e) => {
          e.preventDefault()
          void req.run(() => analyzeEmail(subject, body))
        }}
      >
        <label className="block text-sm text-slate-300" htmlFor="subject">
          Subject
        </label>
        <input
          id="subject"
          className={inputCls}
          value={subject}
          onChange={(e) => setSubject(e.target.value)}
          maxLength={998}
        />
        <label className="block text-sm text-slate-300" htmlFor="body">
          Body
        </label>
        <textarea
          id="body"
          className={`${inputCls} h-56`}
          value={body}
          onChange={(e) => setBody(e.target.value)}
          maxLength={200000}
        />
        <button className={buttonCls} disabled={req.loading || empty}>
          Analyze
        </button>
      </form>
      <Spinner show={req.loading} />
      <ErrorBox error={req.error} requestId={req.requestId} />
      {req.data && <ModalityCard r={req.data} />}
    </div>
  )
}