import { NavLink } from 'react-router-dom'
import {
  Activity,
  Bot,
  Camera,
  ClipboardCheck,
  FileText,
  Layers,
  LogOut,
  MessageSquareMore,
  Radio,
  Users,
} from 'lucide-react'
import { useAuth } from '../context/AuthContext'

export default function Sidebar({ onOpenChatbot }) {
  const { user, logout } = useAuth()
  const role = user?.role || 'Staf'

  const navItems = [
    { to: '/', label: 'Dasbor Intelijen', icon: Activity, roles: ['Admin', 'Staf', 'Pimpinan', 'Relawan'] },
    { to: '/incidents', label: 'Klaster Insiden', icon: Layers, roles: ['Admin', 'Staf', 'Pimpinan'] },
    { to: '/reports', label: 'Laporan 5W+1H', icon: FileText, roles: ['Admin', 'Staf', 'Pimpinan', 'Relawan'] },
    { to: '/whatsapp', label: 'WhatsApp Ingestion', icon: MessageSquareMore, roles: ['Admin', 'Staf', 'Pimpinan'] },
    { to: '/crowd-vision', label: 'Auto-Blur & CV', icon: Camera, roles: ['Admin', 'Staf', 'Pimpinan'] },
    { to: '/actions', label: 'Tindakan Lapangan', icon: ClipboardCheck, roles: ['Admin', 'Staf', 'Pimpinan'] },
    { to: '/team', label: 'User & Relawan', icon: Users, roles: ['Admin', 'Staf', 'Pimpinan'] },
  ].filter((item) => item.roles.includes(role))

  return (
    <aside className="w-full lg:w-64 shrink-0 bg-slate-950 text-slate-100 flex flex-col border-r border-slate-800">
      <div className="px-5 py-5 border-b border-slate-800/80 flex items-center gap-3">
        <div className="w-9 h-9 rounded-xl bg-teal-500/15 border border-teal-500/40 flex items-center justify-center text-teal-400">
          <Radio className="w-5 h-5" />
        </div>
        <div>
          <div className="text-base font-extrabold tracking-tight text-white">
            Respon<span className="text-teal-400">SIGAP</span>
          </div>
          <p className="text-[11px] text-slate-400 leading-none mt-0.5">Civic Intelligence Platform</p>
        </div>
      </div>

      <nav aria-label="Navigasi utama" className="flex-1 p-3 space-y-1 overflow-x-auto lg:overflow-y-auto flex lg:flex-col gap-1 lg:gap-0">
        {navItems.map(({ to, label, icon: Icon }) => (
          <NavLink
            key={to}
            to={to}
            end={to === '/'}
            className={({ isActive }) =>
              `flex items-center gap-3 px-3.5 py-2.5 rounded-xl text-sm font-medium whitespace-nowrap transition-colors ${
                isActive
                  ? 'bg-teal-700 text-white shadow-sm'
                  : 'text-slate-300 hover:bg-slate-900 hover:text-white'
              }`
            }
          >
            <Icon className="w-4 h-4 shrink-0" />
            <span>{label}</span>
          </NavLink>
        ))}
      </nav>

      <div className="p-3 border-t border-slate-800 space-y-2">
        {onOpenChatbot && (
          <button
            type="button"
            onClick={onOpenChatbot}
            className="w-full flex items-center justify-center gap-2 px-3 py-2.5 rounded-xl bg-slate-800 hover:bg-slate-700 text-teal-300 text-xs font-semibold border border-slate-700 transition-colors cursor-pointer"
          >
            <Bot className="w-4 h-4" />
            Tanya Asisten AI
          </button>
        )}

        <div className="flex items-center justify-between px-3 py-2 rounded-xl bg-slate-900/90 border border-slate-800">
          <div className="min-w-0">
            <p className="text-xs font-semibold text-white truncate">{user?.nama}</p>
            <p className="text-[11px] text-slate-400 truncate">{user?.role}</p>
          </div>
          <button
            type="button"
            onClick={logout}
            title="Logout"
            aria-label="Logout"
            className="p-1.5 rounded-lg text-slate-400 hover:text-red-400 hover:bg-slate-800 transition-colors cursor-pointer"
          >
            <LogOut className="w-4 h-4" />
          </button>
        </div>
      </div>
    </aside>
  )
}
