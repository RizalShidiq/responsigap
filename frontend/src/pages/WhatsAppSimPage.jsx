import { useEffect, useState } from 'react'
import { CheckCircle2, Layers, MessageSquareMore, Send, ShieldAlert } from 'lucide-react'
import { apiRequest } from '../api'

const SAMPLE_PRESETS = [
  {
    label: 'Uji Semantic Clustering (Banjir Garut)',
    name: 'Siti Aminah',
    sender: '6281234567801',
    message:
      'Pak tolong air sungai meluap lagi di kampung Ciburial Garut dari jam 5 sore, warga mulai mengungsi ke mushola karena genangan air sudah setinggi pinggang.',
  },
  {
    label: 'Uji Eskalasi Kritis (Kebakaran)',
    name: 'Budi Pratama',
    sender: '6281234567802',
    message:
      'Darurat pak! Kebakaran besar di dekat pasar Cikarang Barat barusan jam 8 malam, katanya korslet listrik, api besar banget warga panik butuh damkar segera.',
  },
  {
    label: 'Uji Filter Hoax (Satire/Tidak Logis)',
    name: 'Anonim',
    sender: '6281234567803',
    message:
      'Bos ada pohon jatuh di Bekasi kemarin sore gara-gara ada dangdutan datengin mbah dukun sakti, wajib share sebarkan ke 10 grup!',
  },
  {
    label: 'Uji Filter Noise (Pesan Singkat)',
    name: 'Pengguna Baru',
    sender: '6281234567804',
    message: 'p',
  },
]

export default function WhatsAppSimPage() {
  const [name, setName] = useState('Warga Demo')
  const [sender, setSender] = useState('6281200001234')
  const [message, setMessage] = useState('')
  const [sending, setSending] = useState(false)
  const [error, setError] = useState('')
  const [result, setResult] = useState(null)
  const [logs, setLogs] = useState([])

  async function loadLogs(signal) {
    try {
      const res = await apiRequest('/api/webhook/whatsapp/logs?limit=25', { signal })
      setLogs(res)
    } catch (err) {
      if (err.name === 'AbortError') return
      setError(err.message || 'Gagal memuat log WhatsApp.')
    }
  }

  useEffect(() => {
    const controller = new AbortController()
    loadLogs(controller.signal)
    return () => controller.abort()
  }, [])

  async function handleSend(e) {
    e.preventDefault()
    if (!message.trim()) return
    setSending(true)
    setError('')
    try {
      const res = await apiRequest('/api/webhook/whatsapp', {
        method: 'POST',
        body: { name, sender, message, simulate: true },
      })
      setResult(res)
      setMessage('')
      loadLogs()
    } catch (err) {
      setError(err.message || 'Gagal memproses pesan WhatsApp.')
    } finally {
      setSending(false)
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-extrabold text-slate-900 tracking-tight">WhatsApp Ingestion & Simulator</h1>
        <p className="text-sm text-slate-500">
          Uji langsung pipeline webhook WhatsApp → Ekstraksi 5W+1H → Filter Hoax → Semantic Clustering → Balasan Otomatis.
        </p>
      </div>

      {error && (
        <div role="alert" className="p-3.5 rounded-xl bg-red-50 border border-red-200 text-red-700 text-sm">
          {error}
        </div>
      )}

      <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
        {/* Form Simulator */}
        <section className="bg-white rounded-2xl border border-slate-200 p-5 shadow-2xs space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-base font-bold text-slate-900 inline-flex items-center gap-2">
              <MessageSquareMore className="w-4 h-4 text-emerald-600" />
              Kirim Simulasi Pesan Warga
            </h2>
            <span className="text-[11px] font-mono text-slate-500">POST /api/webhook/whatsapp</span>
          </div>

          <div className="flex flex-wrap gap-1.5">
            {SAMPLE_PRESETS.map((p) => (
              <button
                key={p.label}
                type="button"
                onClick={() => {
                  setName(p.name)
                  setSender(p.sender)
                  setMessage(p.message)
                }}
                className="text-[11px] font-semibold px-2.5 py-1 rounded-full bg-slate-100 hover:bg-teal-50 hover:text-teal-800 border border-slate-200 text-slate-700 cursor-pointer"
              >
                {p.label}
              </button>
            ))}
          </div>

          <form onSubmit={handleSend} className="space-y-3">
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <div className="form-field">
                <label htmlFor="wa-name" className="block text-xs font-semibold text-slate-700 mb-1">Nama Pengirim</label>
                <input
                  id="wa-name"
                  type="text"
                  required
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  className="w-full px-3 py-2 rounded-xl border border-slate-500 text-sm"
                />
                <div className="field-error">Error: Nama wajib diisi.</div>
              </div>
              <div className="form-field">
                <label htmlFor="wa-phone" className="block text-xs font-semibold text-slate-700 mb-1">Nomor WhatsApp</label>
                <input
                  id="wa-phone"
                  type="text"
                  required
                  value={sender}
                  onChange={(e) => setSender(e.target.value)}
                  className="w-full px-3 py-2 rounded-xl border border-slate-500 text-sm font-mono"
                />
                <div className="field-error">Error: Nomor wajib diisi.</div>
              </div>
            </div>

            <div className="form-field">
              <label htmlFor="wa-msg" className="block text-xs font-semibold text-slate-700 mb-1">Pesan WhatsApp (Bahasa Informal)</label>
              <textarea
                id="wa-msg"
                required
                rows={4}
                value={message}
                onChange={(e) => setMessage(e.target.value)}
                placeholder="Ketik pesan warga seperti di WhatsApp sehari-hari..."
                className="w-full px-3 py-2 rounded-xl border border-slate-500 text-sm"
              />
              <div className="field-error">Error: Pesan tidak boleh kosong.</div>
            </div>

            <button
              type="submit"
              disabled={sending}
              className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-emerald-700 hover:bg-emerald-800 disabled:opacity-50 text-white text-sm font-semibold cursor-pointer"
            >
              <Send className="w-4 h-4" />
              {sending ? 'Memproses AI Pipeline...' : 'Kirim ke Webhook ResponSIGAP'}
            </button>
          </form>
        </section>

        {/* Live Output Preview */}
        <section className="bg-white rounded-2xl border border-slate-200 p-5 shadow-2xs space-y-4">
          <h2 className="text-base font-bold text-slate-900">Hasil Pipeline AI & Balasan Otomatis</h2>
          {!result ? (
            <div className="h-64 rounded-xl border border-dashed border-slate-300 flex items-center justify-center text-xs text-slate-500 p-6 text-center">
              Pilih salah satu preset uji atau ketik pesan warga di samping untuk melihat ekstraksi 5W+1H, skor kemiripan klaster, dan balasan WhatsApp instan.
            </div>
          ) : (
            <div className="space-y-3">
              <div className="flex flex-wrap items-center gap-2 text-xs">
                <span className="px-2.5 py-1 rounded-full bg-slate-900 text-white font-semibold">
                  Status: {result.status}
                </span>
                <span className="px-2.5 py-1 rounded-full bg-slate-100 text-slate-700 font-mono">
                  {result.analysis?.nlp_engine}
                </span>
                {result.cluster && (
                  <span className="px-2.5 py-1 rounded-full bg-teal-50 text-teal-800 border border-teal-200 font-semibold inline-flex items-center gap-1">
                    <Layers className="w-3.5 h-3.5" />
                    {result.cluster.is_new_cluster ? 'Klaster Baru' : `Tergabung (sim ${result.cluster.similarity_score})`}: {result.cluster.code}
                  </span>
                )}
                {result.analysis?.is_hoax && (
                  <span className="px-2.5 py-1 rounded-full bg-amber-100 text-amber-900 font-semibold inline-flex items-center gap-1">
                    <ShieldAlert className="w-3.5 h-3.5" /> Hoax ({result.analysis.hoax_score})
                  </span>
                )}
              </div>

              <div className="rounded-xl bg-[#e7ffdb] border border-emerald-200 p-4 text-xs text-slate-800 whitespace-pre-line leading-relaxed">
                <div className="text-[11px] font-bold text-emerald-800 mb-1 inline-flex items-center gap-1">
                  <CheckCircle2 className="w-3.5 h-3.5" /> Balasan Otomatis WhatsApp
                </div>
                <div>{result.reply}</div>
              </div>

              {result.analysis?.data && (
                <div className="grid grid-cols-2 gap-2 text-xs bg-slate-50 p-3 rounded-xl border border-slate-200">
                  <div><strong>What:</strong> {result.analysis.data.what || '-'}</div>
                  <div><strong>Where:</strong> {result.analysis.data.where || '-'}</div>
                  <div><strong>When:</strong> {result.analysis.data.when || '-'}</div>
                  <div><strong>Who:</strong> {result.analysis.data.who || '-'}</div>
                  <div><strong>Why:</strong> {result.analysis.data.why || '-'}</div>
                  <div><strong>How:</strong> {result.analysis.data.how || '-'}</div>
                </div>
              )}
            </div>
          )}
        </section>
      </div>

      {/* WA Logs */}
      <section className="bg-white rounded-2xl border border-slate-200 p-5 shadow-2xs">
        <h2 className="text-base font-bold text-slate-900 mb-3">Log Pesan WhatsApp Terbaru ({logs.length})</h2>
        <div className="space-y-2.5 max-h-96 overflow-y-auto">
          {logs.map((log) => (
            <div key={log.id} className="p-3 rounded-xl bg-slate-50 border border-slate-200 text-xs flex flex-col sm:flex-row sm:items-start justify-between gap-2">
              <div className="space-y-1">
                <div className="font-bold text-slate-800">
                  {log.sender_name} <span className="font-mono font-normal text-slate-500">({log.sender_phone})</span>
                </div>
                <p className="text-slate-700">{log.message}</p>
              </div>
              <span
                className={`shrink-0 px-2.5 py-1 rounded-full font-semibold text-[11px] ${
                  log.status === 'Diproses'
                    ? 'bg-emerald-100 text-emerald-800'
                    : log.status === 'Hoax/Noise'
                      ? 'bg-amber-100 text-amber-800'
                      : 'bg-slate-200 text-slate-700'
                }`}
              >
                {log.status}
              </span>
            </div>
          ))}
        </div>
      </section>
    </div>
  )
}
