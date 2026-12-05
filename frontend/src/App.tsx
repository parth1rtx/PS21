import { useState } from 'react'
import { Route, Routes, useLocation } from 'react-router-dom'
import { AnimatePresence, motion } from 'framer-motion'
import CombinedPage from './pages/CombinedPage'
import EmailPage from './pages/EmailPage'
import EvaluationPage from './pages/EvaluationPage'
import OverviewPage from './pages/OverviewPage'
import ScreenshotPage from './pages/ScreenshotPage'
import SettingsPage from './pages/SettingsPage'
import UrlPage from './pages/UrlPage'
import HistoryPage from './pages/HistoryPage'
import DetailPage from './pages/DetailPage'
import { Sidebar, TopNavbar } from './components'

export default function App() {
  const [menuOpen, setMenuOpen] = useState(false)
  const location = useLocation()
  return (
    <div className="flex min-h-screen bg-[#F4F7FB] text-[#0F1B33]">
      <Sidebar open={menuOpen} onClose={() => setMenuOpen(false)} />
      <div className="flex min-w-0 flex-1 flex-col">
        <TopNavbar onMenu={() => setMenuOpen(true)} />
        <main className="flex-1 overflow-x-hidden p-4 md:p-8">
          <AnimatePresence mode="wait">
            <motion.div key={location.pathname} initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -8 }} transition={{ duration: 0.25 }}>
              <Routes location={location}>
                <Route path="/" element={<OverviewPage />} />
                <Route path="/url" element={<UrlPage />} />
                <Route path="/email" element={<EmailPage />} />
                <Route path="/screenshot" element={<ScreenshotPage />} />
                <Route path="/combined" element={<CombinedPage />} />
                <Route path="/history" element={<HistoryPage />} />
                <Route path="/history/:id" element={<DetailPage />} />
                <Route path="/evaluation" element={<EvaluationPage />} />
                <Route path="/settings" element={<SettingsPage />} />
                <Route path="*" element={<p className="text-[#5B6B86]">Page not found.</p>} />
              </Routes>
            </motion.div>
          </AnimatePresence>
        </main>
      </div>
    </div>
  )
}