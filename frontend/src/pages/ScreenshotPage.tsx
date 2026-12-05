import { useState } from 'react'
import { analyzeScreenshot } from '../api'
import { ErrorBox, ModalityCard, RiskGauge, Spinner, UploadZone } from '../components'
import { buttonCls, inputCls } from '../styles'
import type { ModalityResult } from '../types'
import { useRequest } from '../useRequest'
import { motion } from 'framer-motion'

export default function ScreenshotPage() {
  const [file, setFile] = useState<File | null>(null)
  const [fileError, setFileError] = useState<string | null>(null)
  const [url, setUrl] = useState('')
  const req = useRequest<ModalityResult>()
  return (
    <motion.div variants={{ hidden: { opacity: 0 }, show: { opacity: 1, y: 20 }}} initial="hidden" animate="show" className="space-y-6">
      {/* Dashboard header */}
      <motion.section variants={{ hidden: { opacity: 0 }, show: { opacity: 1, y: 20 } }} initial="hidden" animate="show" className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <div className="text-xs font-semibold uppercase tracking-[0.2em] text-[#3867F0]">Security Intelligence</div>
          <h1 className="mt-1 text-2xl font-bold tracking-tight text-[#17233C]">Screenshot Analysis</h1>
          <p className="mt-1.5 max-w-2xl text-sm text-[#718096]">Upload a screenshot to detect brand spoofing and credential harvesting UI.</p>
        </div>
      </motion.section>

      <form className="rounded-2xl border border-slate-200/80 bg-white p-6 shadow-sm space-y-4" onSubmit={(e) => { e.preventDefault(); if (file) void req.run(() => analyzeScreenshot(file, url)) }}>
        <UploadZone file={file} setFile={setFile} fileError={fileError} setFileError={setFileError} />
        <div>
          <label className="mb-2 block text-sm font-medium text-[#17233C]" htmlFor="u">Optional URL context</label>
          <input id="u" className={inputCls} value={url} onChange={(e) => setUrl(e.target.value)} />
        </div>
        <button className={buttonCls} disabled={req.loading || !file}>Analyze Screenshot</button>
      </form>

      <Spinner show={req.loading} />
      <ErrorBox error={req.error} requestId={req.requestId} />
      {req.data && (
        <motion.div variants={{ hidden: { opacity: 0 }, show: { opacity: 1, y: 0 }}} initial="hidden" animate="show" className="grid gap-6 lg:grid-cols-[auto_1fr]">
          <div className="flex justify-center"><RiskGauge score={req.data.score} /></div>
          <ModalityCard r={req.data} />
        </motion.div>
      )}
    </motion.div>
  )
}
