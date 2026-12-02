import { NavLink, Route, Routes } from 'react-router-dom'
import CombinedPage from './pages/CombinedPage'
import EmailPage from './pages/EmailPage'
import OverviewPage from './pages/OverviewPage'
import ScreenshotPage from './pages/ScreenshotPage'
import SettingsPage from './pages/SettingsPage'
import UrlPage from './pages/UrlPage'

const LINKS: [string, string][] = [
  ['/', 'Overview'],
  ['/url', 'URL analysis'],
  ['/email', 'Email analysis'],
  ['/screenshot', 'Screenshot'],
  ['/combined', 'Combined'],
  ['/settings', 'Settings'],
]

export default function App() {
  return (
    <div className="min-h-screen bg-slate-950 text-slate-200 md:flex">
      <nav className="flex gap-1 overflow-x-auto border-b border-slate-800 bg-slate-900 p-3 md:min-h-screen md:w-56 md:flex-col md:border-b-0 md:border-r">
        <div className="hidden px-3 py-2 text-lg font-semibold text-white md:block">PhishGuard Fusion AI</div>
        {LINKS.map(([to, label]) => (
          <NavLink
            key={to}
            to={to}
            end={to === '/'}
            className={({ isActive }) =>
              `whitespace-nowrap rounded px-3 py-2 text-sm ${
                isActive ? 'bg-slate-800 text-white' : 'text-slate-400 hover:text-white'
              }`
            }
          >
            {label}
          </NavLink>
        ))}
      </nav>
      <main className="w-full max-w-5xl flex-1 p-4 md:p-8">
        <Routes>
          <Route path="/" element={<OverviewPage />} />
          <Route path="/url" element={<UrlPage />} />
          <Route path="/email" element={<EmailPage />} />
          <Route path="/screenshot" element={<ScreenshotPage />} />
          <Route path="/combined" element={<CombinedPage />} />
          <Route path="/settings" element={<SettingsPage />} />
          <Route path="*" element={<p className="text-slate-400">Page not found.</p>} />
        </Routes>
      </main>
    </div>
  )
}