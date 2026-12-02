import { useEffect, useMemo, useState } from 'react'
import { analyzeScreenshot, checkImage } from '../api'
import { ErrorBox, ModalityCard, PageTitle, Spinner } from '../components'
import { buttonCls, inputCls } from '../styles'
import type { ModalityResult } from '../types'
import { useRequest } from '../useRequest'

export default function ScreenshotPage() {
  const [file, setFile] = useState<File | null>(null)
  const [url, setUrl] = useState('')
  const [fileError, setFileError] = useState<string | null>(null)
  const req = useRequest<ModalityResult>()

  const preview = useMemo(() => (file ? URL.createObjectURL(file) : null), [file])
  useEffect(() => () => { if (preview) URL.revokeObjectURL(preview) }, [preview])

  return (
    <div>
      <PageTitle
        title="Screenshot analysis"
        subtitle="Reads the text in a page screenshot and compares any brand it mentions with the URL. The image is processed in memory and is not saved."
      />
      <form
        className="space-y-3"
        onSubmit={(e) => {
          e.preventDefault()
          if (file) void req.run(() => analyzeScreenshot(file, url))
        }}
      >
        <label className="block text-sm text-slate-300" htmlFor="shot">
          Screenshot (PNG, JPEG or WebP, up to 5 MB)
        </label>
        <input
          id="shot"
          type="file"
          accept="image/png,image/jpeg,image/webp"
          className="block text-sm text-slate-300"
          onChange={(e) => {
            const f = e.target.files?.[0] ?? null
            const problem = f ? checkImage(f) : null
            setFileError(problem)
            setFile(problem ? null : f)
          }}
        />
        {fileError && <p className="text-sm text-red-300">{fileError}</p>}
        {preview && <img src={preview} alt="Selected screenshot preview" className="max-h-64 rounded border border-slate-700" />}

        <label className="block text-sm text-slate-300" htmlFor="shot-url">
          URL the screenshot came from (optional, enables the brand/domain check)
        </label>
        <input
          id="shot-url"
          className={inputCls}
          value={url}
          onChange={(e) => setUrl(e.target.value)}
          placeholder="http://example.com/login"
          maxLength={2048}
        />
        <button className={buttonCls} disabled={req.loading || !file}>
          Analyze
        </button>
      </form>
      <Spinner show={req.loading} />
      <ErrorBox error={req.error} requestId={req.requestId} />
      {req.data && <ModalityCard r={req.data} />}
    </div>
  )
}