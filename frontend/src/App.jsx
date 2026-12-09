import { useState } from 'react'
import { Navigate, Outlet, Route, Routes } from 'react-router-dom'
import { Bot } from 'lucide-react'
import { useAuth } from './context/AuthContext'
import Sidebar from './components/Sidebar'
import ChatbotDrawer from './components/ChatbotDrawer'
import LoginPage from './pages/LoginPage'
import DashboardPage from './pages/DashboardPage'
import IncidentsPage from './pages/IncidentsPage'
import ReportsPage from './pages/ReportsPage'
import WhatsAppSimPage from './pages/WhatsAppSimPage'
import CrowdVisionPage from './pages/CrowdVisionPage'
import ActionsPage from './pages/ActionsPage'
import TeamPage from './pages/TeamPage'

function ProtectedShell() {
  const { isAuthenticated } = useAuth()
  const [chatOpen, setChatOpen] = useState(false)

  if (!isAuthenticated) {
    return <Navigate to="/login" replace />
  }

  return (
    <div className="min-h-screen flex flex-col lg:flex-row bg-slate-50">
      <Sidebar onOpenChatbot={() => setChatOpen(true)} />
      <main className="flex-1 min-w-0 p-4 sm:p-6 lg:p-8 overflow-y-auto">
        <div className="max-w-7xl mx-auto">
          <Outlet />
        </div>
      </main>

      {!chatOpen && (
        <button
          type="button"
          onClick={() => setChatOpen(true)}
          aria-label="Buka Asisten Analitik AI"
          className="fixed bottom-5 right-5 z-40 inline-flex items-center gap-2 px-4 py-3 rounded-full bg-slate-900 hover:bg-teal-700 text-white text-xs font-bold shadow-xl border border-slate-700 transition-colors cursor-pointer"
        >
          <Bot className="w-4 h-4 text-teal-300" />
          Tanya Data AI
        </button>
      )}
      <ChatbotDrawer open={chatOpen} onClose={() => setChatOpen(false)} />
    </div>
  )
}

export default function App() {
  const { isAuthenticated } = useAuth()

  return (
    <Routes>
      <Route path="/login" element={isAuthenticated ? <Navigate to="/" replace /> : <LoginPage />} />
      <Route element={<ProtectedShell />}>
        <Route path="/" element={<DashboardPage />} />
        <Route path="/incidents" element={<IncidentsPage />} />
        <Route path="/reports" element={<ReportsPage />} />
        <Route path="/whatsapp" element={<WhatsAppSimPage />} />
        <Route path="/crowd-vision" element={<CrowdVisionPage />} />
        <Route path="/actions" element={<ActionsPage />} />
        <Route path="/team" element={<TeamPage />} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}
