import { useEffect, useState } from 'react'
import { Plus, Search, ShieldAlert, Trash2 } from 'lucide-react'
import { apiRequest } from '../api'
import { useAuth } from '../context/AuthContext'
import ModalDialog from '../components/ModalDialog'

const EMPTY_FORM = { what: '', where: '', when: '', who: '', why: '', how: '' }

export default function ReportsPage() {
  const { user } = useAuth()
  const [reports, setReports] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [search, setSearch] = useState('')
  const [hoaxFilter, setHoaxFilter] = useState('all')
  const [modalOpen, setModalOpen] = useState(false)
  const [form, setForm] = useState(EMPTY_FORM)

  async function loadReports(signal) {
    setLoading(true)
    setError('')
    try {
      const params = new URLSearchParams({ hoax_filter: hoaxFilter })
      if (search.trim()) params.set('search', search.trim())
      const res = await apiRequest(`/api/reports?${params.toString()}`, { signal })
      setReports(res)
    } catch (err) {
      if (err.name === 'AbortError') return
      setError(err.message || 'Gagal memuat daftar laporan.')
    } finally {
      if (!signal?.aborted) setLoading(false)
    }
  }

  useEffect(() => {
    const controller = new AbortController()
    loadReports(controller.signal)
    return () => controller.abort()
  }, [hoaxFilter])

  async function handleCreate(e) {
    e.preventDefault()
    setError('')
    try {
      await apiRequest('/api/reports', { method: 'POST', body: form })
      setForm(EMPTY_FORM)
      setModalOpen(false)
      loadReports()
    } catch (err) {
      setError(err.message || 'Gagal menyimpan laporan.')
    }
  }

  async function toggleHoax(rep) {
    setError('')
    try {
      await apiRequest(`/api/reports/${rep.id}`, {
        method: 'PUT',
        body: { is_hoax: !rep.is_hoax },
      })
      loadReports()
    } catch (err) {
      setError(err.message || 'Gagal memperbarui status verifikasi hoax.')
    }
  }

  async function handleDelete(id) {
    if (!window.confirm('Yakin ingin menghapus laporan ini?')) return
    setError('')
    try {
      await apiRequest(`/api/reports/${id}`, { method: 'DELETE' })
      loadReports()
    } catch (err) {
      setError(err.message || 'Gagal menghapus laporan.')
    }
  }

  return (
    <div className="space-y-5">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-extrabold text-slate-900 tracking-tight">Data Laporan 5W+1H</h1>
          <p className="text-sm text-slate-500">
            Seluruh laporan hasil ekstraksi WhatsApp maupun input relawan, lengkap dengan status klaster & audit hoax.
          </p>
        </div>
        <button
          type="button"
          onClick={() => setModalOpen(true)}
          className="inline-flex items-center gap-1.5 px-4 py-2.5 rounded-xl bg-teal-700 hover:bg-teal-800 text-white text-xs font-semibold cursor-pointer self-start"
        >
          <Plus className="w-4 h-4" /> Buat Laporan 5W+1H
        </button>
      </div>

      {error && (
        <div role="alert" className="p-3.5 rounded-xl bg-red-50 border border-red-200 text-red-700 text-sm">
          {error}
        </div>
      )}

      <div className="bg-white rounded-2xl border border-slate-200 p-4 flex flex-col sm:flex-row gap-3 items-stretch sm:items-center justify-between">
        <form
          onSubmit={(e) => {
            e.preventDefault()
            loadReports()
          }}
          className="flex items-center gap-2 flex-1 max-w-md"
        >
          <div className="relative flex-1">
            <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
            <input
              type="search"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Cari kejadian, lokasi, kode..."
              aria-label="Cari laporan"
              className="w-full pl-9 pr-3 py-2 text-sm rounded-xl border border-slate-500 focus:border-teal-700"
            />
          </div>
          <button
            type="submit"
            className="px-3.5 py-2 rounded-xl bg-slate-900 text-white text-xs font-semibold cursor-pointer"
          >
            Cari
          </button>
        </form>

        <div className="flex items-center gap-1.5">
          {[
            { id: 'all', label: 'Semua' },
            { id: 'valid', label: 'Valid' },
            { id: 'hoax', label: 'Terfilter Hoax' },
          ].map((tab) => (
            <button
              key={tab.id}
              type="button"
              onClick={() => setHoaxFilter(tab.id)}
              className={`px-3 py-1.5 rounded-lg text-xs font-semibold cursor-pointer transition-colors ${
                hoaxFilter === tab.id
                  ? 'bg-teal-700 text-white'
                  : 'bg-slate-100 text-slate-700 hover:bg-slate-200'
              }`}
            >
              {tab.label}
            </button>
          ))}
        </div>
      </div>

      <div className="bg-white rounded-2xl border border-slate-200 shadow-2xs p-2">
        <div tabIndex={0} role="region" aria-labelledby="reports-table-caption" className="table-wrapper">
          <table className="responsive-table text-left text-xs">
            <caption id="reports-table-caption" className="sr-only">
              Daftar laporan warga terstruktur 5W+1H
            </caption>
            <thead className="bg-slate-900 text-slate-100">
              <tr>
                <th className="py-3 px-3 font-semibold">Kode & Sumber</th>
                <th className="py-3 px-3 font-semibold">Ringkasan 5W+1H</th>
                <th className="py-3 px-3 font-semibold">Kategori & Klaster</th>
                <th className="py-3 px-3 font-semibold">Urgensi / Hoax</th>
                <th className="py-3 px-3 font-semibold">Status</th>
                {user?.role !== 'Relawan' && <th className="py-3 px-3 font-semibold text-right">Aksi</th>}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {loading ? (
                <tr>
                  <td colSpan={6} className="p-6 text-center text-slate-500">Memuat data laporan...</td>
                </tr>
              ) : reports.length === 0 ? (
                <tr>
                  <td colSpan={6} className="p-6 text-center text-slate-500">Belum ada laporan.</td>
                </tr>
              ) : (
                reports.map((r) => (
                  <tr key={r.id} className="hover:bg-slate-50/80">
                    <th scope="row" className="py-3 px-3 align-top font-normal">
                      <div className="font-mono font-bold text-slate-900">{r.code}</div>
                      <div className="text-[11px] text-slate-500">{r.source} · {r.sender_name}</div>
                      <div className="text-[11px] text-slate-600">
                        {r.reported_at ? new Date(r.reported_at).toLocaleString('id-ID') : '-'}
                      </div>
                    </th>
                    <td data-label="Ringkasan 5W+1H" className="py-3 px-3 align-top max-w-md space-y-0.5">
                      <div><strong className="text-slate-700">What:</strong> {r.what}</div>
                      <div><strong className="text-slate-700">Where:</strong> {r.where} ({r.area_name})</div>
                      <div><strong className="text-slate-700">When:</strong> {r.when} · <strong className="text-slate-700">Who:</strong> {r.who || '-'}</div>
                      {r.why && <div><strong className="text-slate-700">Why:</strong> {r.why}</div>}
                      {r.how && <div className="text-slate-600"><strong className="text-slate-700">How:</strong> {r.how}</div>}
                    </td>
                    <td data-label="Kategori & Klaster" className="py-3 px-3 align-top">
                      <span className="inline-block px-2 py-0.5 rounded-md bg-slate-100 font-semibold text-slate-800">
                        {r.category}
                      </span>
                      {r.cluster_code && (
                        <div className="mt-1 font-mono text-[11px] text-teal-700 font-semibold">
                          → {r.cluster_code}
                        </div>
                      )}
                    </td>
                    <td data-label="Urgensi / Hoax" className="py-3 px-3 align-top">
                      {r.is_hoax ? (
                        <div className="text-amber-800 bg-amber-50 border border-amber-200 rounded-lg p-2">
                          <div className="font-bold inline-flex items-center gap-1">
                            <ShieldAlert className="w-3.5 h-3.5" /> Terindikasi Hoax ({r.hoax_score})
                          </div>
                          <div className="text-[11px] mt-0.5">{r.hoax_reason}</div>
                        </div>
                      ) : (
                        <div>
                          <span className="font-semibold text-slate-800">{r.urgency_level}</span>
                          <span className="text-slate-600"> ({r.urgency_score})</span>
                          <div className="text-[11px] text-slate-500">Sentimen: {r.sentiment}</div>
                        </div>
                      )}
                    </td>
                    <td data-label="Status" className="py-3 px-3 align-top">
                      <span
                        className={`px-2.5 py-1 rounded-full font-semibold text-[11px] ${
                          r.status === 'Selesai'
                            ? 'bg-emerald-100 text-emerald-800'
                            : r.is_hoax
                              ? 'bg-amber-100 text-amber-800'
                              : 'bg-sky-100 text-sky-800'
                        }`}
                      >
                        {r.status}
                      </span>
                    </td>
                    {user?.role !== 'Relawan' && (
                      <td data-label="Aksi" className="py-3 px-3 align-top text-right whitespace-nowrap space-x-1">
                        <button
                          type="button"
                          onClick={() => toggleHoax(r)}
                          className="px-2 py-1 rounded-lg border border-slate-200 hover:bg-amber-50 text-[11px] font-semibold text-slate-700 cursor-pointer"
                        >
                          {r.is_hoax ? 'Validasi' : 'Tandai Hoax'}
                        </button>
                        {user?.role === 'Admin' && (
                          <button
                            type="button"
                            onClick={() => handleDelete(r.id)}
                            aria-label={`Hapus ${r.code}`}
                            className="p-1.5 rounded-lg border border-red-200 text-red-600 hover:bg-red-50 cursor-pointer inline-flex align-middle"
                          >
                            <Trash2 className="w-3.5 h-3.5" />
                          </button>
                        )}
                      </td>
                    )}
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      <ModalDialog open={modalOpen} title="Buat Laporan Baru (5W+1H)" onClose={() => setModalOpen(false)}>
        <form onSubmit={handleCreate} className="space-y-3.5">
          {[
            { key: 'what', label: 'What (Apa yang terjadi?)', required: true, ph: 'Contoh: Pohon tumbang menutupi jalan' },
            { key: 'where', label: 'Where (Di mana lokasinya?)', required: true, ph: 'Contoh: Jl. Sudirman Jakarta Pusat' },
            { key: 'when', label: 'When (Kapan kejadiannya?)', required: true, ph: 'Contoh: Tadi pagi sekitar pukul 07.30 WIB' },
            { key: 'who', label: 'Who (Siapa terdampak?)', required: false, ph: 'Contoh: Pengguna jalan & warga sekitar' },
            { key: 'why', label: 'Why (Penyebab?)', required: false, ph: 'Contoh: Hujan deras dan angin kencang' },
            { key: 'how', label: 'How (Kondisi terkini?)', required: false, ph: 'Contoh: Arus lalu lintas macet total' },
          ].map((f) => (
            <div key={f.key} className="form-field">
              <label htmlFor={`rep-${f.key}`} className="block text-sm font-semibold text-slate-700 mb-1">
                {f.label}
              </label>
              <input
                id={`rep-${f.key}`}
                type="text"
                required={f.required}
                minLength={f.required ? 3 : undefined}
                value={form[f.key]}
                onChange={(e) => setForm({ ...form, [f.key]: e.target.value })}
                placeholder={f.ph}
                className="w-full px-3 py-2 rounded-xl border border-slate-500 text-sm"
              />
              {f.required && <div className="field-error">Error: Kolom ini wajib diisi minimal 3 karakter.</div>}
            </div>
          ))}
          <div className="flex justify-end gap-2 pt-2">
            <button
              type="button"
              onClick={() => setModalOpen(false)}
              className="px-4 py-2 rounded-xl border border-slate-300 text-sm font-semibold text-slate-700 cursor-pointer"
            >
              Batal
            </button>
            <button
              type="submit"
              className="px-4 py-2 rounded-xl bg-teal-700 hover:bg-teal-800 text-white text-sm font-semibold cursor-pointer"
            >
              Proses & Simpan Laporan
            </button>
          </div>
        </form>
      </ModalDialog>
    </div>
  )
}
