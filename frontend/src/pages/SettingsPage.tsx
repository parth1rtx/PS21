import { PageTitle } from '../components'
import { cardCls } from '../styles'
import SystemStatus from './SystemStatus'

export default function SettingsPage() {
  return (
    <div>
      <PageTitle title="Settings and system information" subtitle="Read-only information about this installation." />
      <SystemStatus />
      <section className={`${cardCls} mt-4 text-sm text-slate-300`}>
        <h3 className="text-lg font-semibold text-white">Privacy</h3>
        <ul className="mt-2 list-disc space-y-1 pl-5 text-slate-400">
          <li>Text, HTML and images you submit are analysed in memory and are not saved at this stage.</li>
          <li>The browser does not keep what you type.</li>
          <li>No analysis step visits a website or submits a form.</li>
        </ul>
      </section>
      <section className={`${cardCls} mt-4 text-sm text-slate-300`}>
        <h3 className="text-lg font-semibold text-white">Model versions</h3>
        <p className="mt-1 text-slate-400">
          Every analysis result lists the model versions that produced it.
        </p>
      </section>
    </div>
  )
}