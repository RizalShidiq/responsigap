import { Suspense, lazy, useState } from 'react'
import { Navigate, Outlet, Route, Routes } from 'react-router-dom'
import { Bot } from 'lucide-react'
import { useAuth } from './context/AuthContext'
import Sidebar from './components/Sidebar'
import ChatbotDrawer from './components/ChatbotDrawer'
import LoginPage from './pages/LoginPage'

const DashboardPage = lazy(() => import('./pages/DashboardPage'))
const IncidentsPage = lazy(() => import('./pages/IncidentsPage'))
const ReportsPage = lazy(() => import('./pages/ReportsPage'))
const WhatsAppSimPage = lazy(() => import('./pages/WhatsAppSimPage'))
const CrowdVisionPage = lazy(() => import('./pages/CrowdVisionPage'))
const ActionsPage = lazy(() => import('./pages/ActionsPage'))
const TeamPage = lazy(() => import('./pages/TeamPage'))

function PageFallback() {
  return <div className="p-8 text-sm text-slate-600">Memuat modul halaman...</div>
}

const OPERATOR_ROLES = ['Admin', 'Staf', 'Pimpinan']

function ProtectedShell() {
  const { isAuthenticated, user } = useAuth()
  const [chatOpen, setChatOpen] = useState(false)
  const canUseChatbot = OPERATOR_ROLES.includes(user?.role)

  if (!isAuthenticated) {
    return <Navigate to="/login" replace />
  }

  return (
    <div className="min-h-screen flex flex-col lg:flex-row bg-slate-50">
      <Sidebar onOpenChatbot={canUseChatbot ? () => setChatOpen(true) : undefined} />
      <main className="flex-1 min-w-0 p-4 sm:p-6 lg:p-8 overflow-y-auto">
        <div className="max-w-7xl mx-auto">
          <Suspense fallback={<PageFallback />}>
            <Outlet />
          </Suspense>
        </div>
      </main>

      {canUseChatbot && !chatOpen && (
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
      {canUseChatbot && <ChatbotDrawer open={chatOpen} onClose={() => setChatOpen(false)} />}
    </div>
  )
}

function RequireRoles({ roles, children }) {
  const { user } = useAuth()
  if (!user || !roles.includes(user.role)) {
    return <Navigate to="/" replace />
  }
  return children
}

export default function App() {
  const { isAuthenticated } = useAuth()

  return (
    <Routes>
      <Route path="/login" element={isAuthenticated ? <Navigate to="/" replace /> : <LoginPage />} />
      <Route element={<ProtectedShell />}>
        <Route path="/" element={<DashboardPage />} />
        <Route
          path="/incidents"
          element={
            <RequireRoles roles={OPERATOR_ROLES}>
              <IncidentsPage />
            </RequireRoles>
          }
        />
        <Route path="/reports" element={<ReportsPage />} />
        <Route
          path="/whatsapp"
          element={
            <RequireRoles roles={OPERATOR_ROLES}>
              <WhatsAppSimPage />
            </RequireRoles>
          }
        />
        <Route
          path="/crowd-vision"
          element={
            <RequireRoles roles={OPERATOR_ROLES}>
              <CrowdVisionPage />
            </RequireRoles>
          }
        />
        <Route
          path="/actions"
          element={
            <RequireRoles roles={OPERATOR_ROLES}>
              <ActionsPage />
            </RequireRoles>
          }
        />
        <Route
          path="/team"
          element={
            <RequireRoles roles={OPERATOR_ROLES}>
              <TeamPage />
            </RequireRoles>
          }
        />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}
