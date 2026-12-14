import { useEffect, useRef, useState } from 'react'
import { Bot, Send, Sparkles, X } from 'lucide-react'
import { apiRequest } from '../api'

const DEFAULT_SUGGESTIONS = [
  'Ringkasan kondisi insiden kritis & eskalasi saat ini',
  'Kategori masalah apa yang paling banyak dilaporkan?',
  'Bandingkan jumlah laporan antara Garut dan Sukabumi',
  'Berapa laporan yang terdeteksi hoax dan kenapa?',
]

export default function ChatbotDrawer({ open, onClose }) {
  const [messages, setMessages] = useState([
    {
      id: 'welcome-msg',
      role: 'assistant',
      text: 'Halo! Saya Asisten Analitik ResponSIGAP. Ajukan pertanyaan dalam bahasa alami tentang tren laporan, perbandingan wilayah, klaster insiden kritis, atau audit hoax.',
      engine: 'hybrid-analytics',
      highlights: [],
    },
  ])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const scrollRef = useRef(null)

  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight
    }
  }, [messages, open])

  async function askQuestion(questionText) {
    const q = (questionText || input).trim()
    if (!q || loading) return

    setMessages((prev) => [...prev, { id: `user-${Date.now()}-${prev.length}`, role: 'user', text: q }])
    setInput('')
    setLoading(true)

    try {
      const res = await apiRequest('/api/chatbot/query', {
        method: 'POST',
        body: { question: q },
      })
      setMessages((prev) => [
        ...prev,
        {
          id: `bot-${Date.now()}-${prev.length}`,
          role: 'assistant',
          text: res.answer,
          engine: res.engine,
          sqlIntent: res.sql_intent,
          highlights: res.highlights || [],
        },
      ])
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        {
          id: `err-${Date.now()}-${prev.length}`,
          role: 'assistant',
          text: `Maaf, terjadi kendala saat menganalisis data: ${err.message}`,
          engine: 'error',
          highlights: [],
        },
      ])
    } finally {
      setLoading(false)
    }
  }

  if (!open) return null

  return (
    <aside
      aria-label="Asisten Analitik AI ResponSIGAP"
      className="fixed bottom-5 right-5 z-50 w-[min(94vw,430px)] h-[min(82vh,620px)] bg-white rounded-2xl shadow-2xl border border-slate-200 flex flex-col overflow-hidden"
    >
      <div className="px-4 py-3.5 bg-slate-900 text-white flex items-center justify-between">
        <div className="flex items-center gap-2.5">
          <div className="w-8 h-8 rounded-lg bg-teal-500/20 border border-teal-400/40 flex items-center justify-center">
            <Bot className="w-4 h-4 text-teal-300" />
          </div>
          <div>
            <p className="text-sm font-bold leading-tight">Asisten Analitik AI</p>
            <p className="text-[11px] text-slate-300">Tanya ke Data Insiden Real-Time</p>
          </div>
        </div>
        <button
          type="button"
          onClick={onClose}
          aria-label="Tutup chatbot"
          className="p-1.5 rounded-lg text-slate-300 hover:bg-slate-800 hover:text-white cursor-pointer"
        >
          <X className="w-4 h-4" />
        </button>
      </div>

      <div ref={scrollRef} className="flex-1 overflow-y-auto p-4 space-y-3 bg-slate-50">
        {messages.map((m) => (
          <div key={m.id} className={`flex ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}>
            <div
              className={`max-w-[88%] rounded-2xl px-3.5 py-2.5 text-sm leading-relaxed ${
                m.role === 'user'
                  ? 'bg-slate-900 text-white rounded-br-sm'
                  : 'bg-white border border-slate-200 text-slate-800 rounded-bl-sm shadow-xs'
              }`}
            >
              <div className="whitespace-pre-line">{m.text.replace(/\*\*/g, '')}</div>
              {m.highlights?.length > 0 && (
                <div className="mt-2.5 pt-2 border-t border-slate-100 space-y-1.5">
                  {m.highlights.map((h) => (
                    <div key={`${m.id}-${h.label}-${h.value}`} className="flex items-center justify-between gap-2 text-xs bg-slate-50 px-2.5 py-1.5 rounded-lg">
                      <span className="font-semibold text-slate-800 truncate">{h.label}</span>
                      <span className="font-mono text-teal-800 font-semibold shrink-0">{h.value}</span>
                    </div>
                  ))}
                </div>
              )}
              {m.role === 'assistant' && m.engine && (
                <div className="mt-1.5 text-[10px] font-mono text-slate-600">
                  engine: {m.engine}
                  {m.sqlIntent ? ` · intent: ${m.sqlIntent}` : ''}
                </div>
              )}
            </div>
          </div>
        ))}
        {loading && (
          <div className="flex justify-start">
            <div className="bg-white border border-slate-200 rounded-2xl px-3.5 py-2 text-xs text-slate-500">
              Menjalankan agregasi data insiden...
            </div>
          </div>
        )}
      </div>

      <div className="px-3 py-2 border-t border-slate-200 bg-white">
        <div className="flex gap-1.5 overflow-x-auto pb-2">
          {DEFAULT_SUGGESTIONS.map((s) => (
            <button
              key={s}
              type="button"
              onClick={() => askQuestion(s)}
              className="shrink-0 inline-flex items-center gap-1 text-[11px] font-medium px-2.5 py-1 rounded-full bg-slate-100 hover:bg-teal-50 hover:text-teal-800 text-slate-700 border border-slate-200 transition-colors cursor-pointer"
            >
              <Sparkles className="w-3 h-3 text-teal-600" />
              {s.length > 34 ? `${s.slice(0, 34)}…` : s}
            </button>
          ))}
        </div>
        <form
          onSubmit={(e) => {
            e.preventDefault()
            askQuestion()
          }}
          className="flex items-center gap-2"
        >
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Contoh: Bandingkan laporan Garut dan Sukabumi..."
            aria-label="Pertanyaan untuk asisten analitik"
            className="flex-1 text-sm px-3 py-2 rounded-xl border border-slate-500 focus:border-teal-700"
          />
          <button
            type="submit"
            disabled={loading || !input.trim()}
            aria-label="Kirim pertanyaan"
            className="p-2.5 rounded-xl bg-teal-700 hover:bg-teal-800 disabled:opacity-50 text-white transition-colors cursor-pointer"
          >
            <Send className="w-4 h-4" />
          </button>
        </form>
      </div>
    </aside>
  )
}
