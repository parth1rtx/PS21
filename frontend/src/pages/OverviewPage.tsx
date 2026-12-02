import { Link } from 'react-router-dom'
import { PageTitle } from '../components'
import { cardCls } from '../styles'
import SystemStatus from './SystemStatus'

const TOOLS = [
  ['/url', 'URL analysis', 'Lexical checks on a URL, with a trained model.'],
  ['/email', 'Email analysis', 'Text classifier plus wording hints.'],
  ['/screenshot', 'Screenshot analysis', 'OCR, brand names and brand/domain mismatch.'],
  ['/combined', 'Combined analysis', 'Any mix of inputs, fused into one assessment.'],
]

export default function OverviewPage() {
  return (
    <div>
      <PageTitle
        title="PhishGuard Fusion AI"
        subtitle="A research prototype that combines URL, email, screenshot and page-form evidence into an explainable risk assessment."
      />
      <div className="grid gap-4 sm:grid-cols-2">
        {TOOLS.map(([to, title, text]) => (
          <Link key={to} to={to} className={`${cardCls} hover:border-sky-700`}>
            <h3 className="font-semibold text-white">{title}</h3>
            <p className="mt-1 text-sm text-slate-400">{text}</p>
          </Link>
        ))}
      </div>
      <div className="mt-6"><SystemStatus /></div>
      <section className={`${cardCls} mt-4`}>
        <h3 className="font-semibold text-white">Investigation history</h3>
        <p className="mt-1 text-sm text-slate-400">
          Analyses are not saved yet, so there are no counts or statistics to show.
          History arrives with the database in Week 10.
        </p>
      </section>
      <p className="mt-6 text-xs text-slate-500">
        Baseline research prototype. Results are indicators, not verdicts, and a low result does
        not mean a message is safe.
      </p>
    </div>
  )
}