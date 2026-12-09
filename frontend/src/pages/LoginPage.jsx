import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Radio, ShieldCheck } from 'lucide-react'
import { useAuth } from '../context/AuthContext'

const DEMO_ACCOUNTS = [
  { label: 'Admin', u: 'admin', p: 'admin123' },
  { label: 'Staf', u: 'staf', p: 'staf123' },
  { label: 'Pimpinan', u: 'pimpinan', p: 'pimpinan123' },
  { label: 'Relawan', u: 'relawan1', p: 'relawan123' },
]

export default function LoginPage() {
  const { login } = useAuth()
  const navigate = useNavigate()
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  async function handleSubmit(e) {
    e.preventDefault()
    setError('')
    setLoading(true)
    try {
      await login(username, password)
      navigate('/', { replace: true })
    } catch (err) {
      setError(err.message || 'Gagal login.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen bg-slate-950 flex flex-col lg:flex-row">
      <div className="lg:w-1/2 p-8 lg:p-16 flex flex-col justify-between text-white bg-gradient-to-br from-slate-950 via-slate-900 to-teal-950 border-b lg:border-b-0 lg:border-r border-slate-800">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-teal-500/20 border border-teal-400/40 flex items-center justify-center text-teal-300">
            <Radio className="w-5 h-5" />
          </div>
          <span className="text-xl font-extrabold tracking-tight">
            Respon<span className="text-teal-400">SIGAP</span>
          </span>
        </div>

        <div className="my-12 max-w-lg">
          <p className="text-xs font-mono uppercase tracking-widest text-teal-400 mb-3">
            Turning Public Service Noise into Actionable Intelligence
          </p>
          <h1 className="text-3xl lg:text-4xl font-extrabold tracking-tight leading-tight text-white">
            Platform Intelijen Laporan Warga untuk Tata Kelola Publik yang Responsif
          </h1>
          <p className="mt-4 text-slate-300 text-sm leading-relaxed">
            Mengubah banjir pesan WhatsApp informal menjadi struktur 5W+1H, mengelompokkan insiden serupa secara semantik,
            menyaring hoax, melindungi privasi media dengan auto-blur, dan menyajikan analisis langsung melalui Asisten AI.
          </p>
        </div>

        <div className="flex items-center gap-2 text-xs text-slate-400">
          <ShieldCheck className="w-4 h-4 text-teal-400" />
          <span>Tim Sinergi ISTN · Developerday.id / .idFest 2025</span>
        </div>
      </div>

      <div className="flex-1 flex items-center justify-center p-6 lg:p-12 bg-slate-50">
        <div className="w-full max-w-md bg-white rounded-2xl shadow-lg border border-slate-200 p-8">
          <h2 className="text-xl font-bold text-slate-900">Masuk Command Center</h2>
          <p className="text-sm text-slate-500 mt-1">Gunakan akun operator, pimpinan, atau relawan Anda.</p>

          {error && (
            <div role="alert" className="mt-4 p-3 rounded-xl bg-red-50 border border-red-200 text-red-700 text-sm">
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="mt-6 space-y-4">
            <div className="form-field">
              <label htmlFor="login-username" className="block text-sm font-semibold text-slate-700 mb-1">
                Username
              </label>
              <input
                id="login-username"
                type="text"
                required
                minLength={2}
                autoComplete="username"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                placeholder="Masukkan username"
                className="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 text-sm focus:outline-none focus:border-teal-600"
              />
              <div className="field-error">Error: Username wajib diisi minimal 2 karakter.</div>
            </div>

            <div className="form-field">
              <label htmlFor="login-password" className="block text-sm font-semibold text-slate-700 mb-1">
                Password
              </label>
              <input
                id="login-password"
                type="password"
                required
                minLength={4}
                autoComplete="current-password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="Masukkan password"
                className="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 text-sm focus:outline-none focus:border-teal-600"
              />
              <div className="field-error">Error: Password minimal 4 karakter.</div>
            </div>

            <button
              type="submit"
              disabled={loading}
              className="w-full py-2.5 px-4 rounded-xl bg-teal-600 hover:bg-teal-700 disabled:opacity-50 text-white font-semibold text-sm transition-colors cursor-pointer"
            >
              {loading ? 'Memverifikasi...' : 'Masuk ke Dasbor'}
            </button>
          </form>

          <div className="mt-6 pt-5 border-t border-slate-100">
            <p className="text-xs font-semibold text-slate-500 uppercase tracking-wider mb-2.5">
              Akses Cepat Demo (Klik untuk isi):
            </p>
            <div className="grid grid-cols-2 gap-2">
              {DEMO_ACCOUNTS.map((acc) => (
                <button
                  key={acc.u}
                  type="button"
                  onClick={() => {
                    setUsername(acc.u)
                    setPassword(acc.p)
                  }}
                  className="text-left px-3 py-2 rounded-xl border border-slate-200 hover:border-teal-500 hover:bg-teal-50/50 transition-colors cursor-pointer"
                >
                  <div className="text-xs font-bold text-slate-800">{acc.label}</div>
                  <div className="text-[11px] font-mono text-slate-500">
                    {acc.u} / {acc.p}
                  </div>
                </button>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
