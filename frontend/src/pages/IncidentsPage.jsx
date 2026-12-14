import { useEffect, useState } from 'react'
import { AlertTriangle, ChevronDown, ChevronUp, ClipboardPlus, Layers, MapPin } from 'lucide-react'
import { apiRequest } from '../api'
import ModalDialog from '../components/ModalDialog'

const SEV_BADGE = {
  Kritis: 'bg-red-100 text-red-800 border-red-200',
  Tinggi: 'bg-orange-100 text-orange-800 border-orange-200',
  Sedang: 'bg-blue-100 text-blue-800 border-blue-200',
  Rendah: 'bg-emerald-100 text-emerald-800 border-emerald-200',
}

export default function IncidentsPage() {
  const [incidents, setIncidents] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [statusFilter, setStatusFilter] = useState('Semua')
  const [escalatedOnly, setEscalatedOnly] = useState(false)
  const [expandedId, setExpandedId] = useState(null)

  // Modal penugasan tindakan lapangan
  const [actionTarget, setActionTarget] = useState(null)
  const [unit, setUnit] = useState('Tim Reaksi Cepat BPBD')
  const [desc, setDesc] = useState('')
  const [actionStatus, setActionStatus] = useState('Berjalan')
  const [msg, setMsg] = useState('')

  async function loadIncidents(signal) {
    setLoading(true)
    setError('')
    try {
      const params = new URLSearchParams()
      if (statusFilter !== 'Semua') params.set('status', statusFilter)
      if (escalatedOnly) params.set('escalated_only', 'true')
      const res = await apiRequest(`/api/incidents?${params.toString()}`, { signal })
      setIncidents(res)
    } catch (err) {
      if (err.name === 'AbortError') return
      setError(err.message || 'Gagal memuat klaster insiden.')
    } finally {
      if (!signal?.aborted) setLoading(false)
    }
  }

  useEffect(() => {
    const controller = new AbortController()
    loadIncidents(controller.signal)
    return () => controller.abort()
  }, [statusFilter, escalatedOnly])

  async function handleStatusChange(id, newStatus) {
    setError('')
    try {
      await apiRequest(`/api/incidents/${id}`, {
        method: 'PATCH',
        body: { status: newStatus },
      })
      loadIncidents()
    } catch (err) {
      setError(err.message || 'Gagal memperbarui status insiden.')
    }
  }

  async function submitAction(e) {
    e.preventDefault()
    if (!actionTarget) return
    setError('')
    try {
      await apiRequest('/api/actions', {
        method: 'POST',
        body: {
          incident_id: actionTarget.id,
          assigned_unit: unit,
          description: desc,
          status: actionStatus,
          message: msg,
        },
      })
      setActionTarget(null)
      setDesc('')
      setMsg('')
      loadIncidents()
    } catch (err) {
      setError(err.message || 'Gagal menyimpan penugasan tim.')
    }
  }

  return (
    <div className="space-y-5">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-extrabold text-slate-900 tracking-tight">Klaster Insiden Semantik</h1>
          <p className="text-sm text-slate-500">
            Laporan serupa secara makna dan lokasi otomatis digabungkan menjadi satu insiden teragregasi (<em>Incident Intelligence</em>).
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            aria-label="Filter status insiden"
            className="text-xs font-semibold px-3 py-2 rounded-xl bg-white border border-slate-200 text-slate-700"
          >
            <option value="Semua">Semua Status</option>
            <option value="Eskalasi">Eskalasi</option>
            <option value="Baru">Baru</option>
            <option value="Proses">Proses</option>
            <option value="Selesai">Selesai</option>
          </select>

          <label className="inline-flex items-center gap-2 text-xs font-semibold px-3 py-2 rounded-xl bg-white border border-slate-200 text-slate-700 cursor-pointer">
            <input
              type="checkbox"
              checked={escalatedOnly}
              onChange={(e) => setEscalatedOnly(e.target.checked)}
              className="rounded accent-red-600"
            />
            Hanya Eskalasi
          </label>
        </div>
      </div>

      {error && (
        <div role="alert" className="p-3.5 rounded-xl bg-red-50 border border-red-200 text-red-700 text-sm">
          {error}
        </div>
      )}

      {loading ? (
        <div className="text-sm text-slate-500">Memuat klaster insiden...</div>
      ) : incidents.length === 0 ? (
        <div className="p-8 bg-white rounded-2xl border border-slate-200 text-center text-sm text-slate-500">
          Tidak ada klaster insiden yang sesuai filter.
        </div>
      ) : (
        <div className="space-y-3">
          {incidents.map((inc) => {
            const isOpen = expandedId === inc.id
            return (
              <article key={inc.id} className="bg-white rounded-2xl border border-slate-200 shadow-2xs overflow-hidden">
                <div className="p-5 flex flex-col lg:flex-row lg:items-center justify-between gap-4">
                  <div className="space-y-1.5 min-w-0">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-mono text-xs font-bold text-slate-600 bg-slate-100 px-2 py-0.5 rounded-md">
                        {inc.code}
                      </span>
                      <span className={`text-xs font-semibold px-2.5 py-0.5 rounded-full border ${SEV_BADGE[inc.severity] || SEV_BADGE.Sedang}`}>
                        {inc.severity}
                      </span>
                      <span className="text-xs font-semibold px-2.5 py-0.5 rounded-full bg-teal-50 text-teal-800 border border-teal-200 inline-flex items-center gap-1">
                        <Layers className="w-3 h-3" /> {inc.report_count} laporan tergabung
                      </span>
                      {inc.is_escalated && (
                        <span className="text-xs font-bold px-2.5 py-0.5 rounded-full bg-red-600 text-white inline-flex items-center gap-1">
                          <AlertTriangle className="w-3 h-3" /> Eskalasi
                        </span>
                      )}
                    </div>
                    <h2 className="text-base font-bold text-slate-900">{inc.title}</h2>
                    <div className="flex flex-wrap items-center gap-3 text-xs text-slate-500">
                      <span className="inline-flex items-center gap-1">
                        <MapPin className="w-3.5 h-3.5 text-slate-400" /> {inc.area_name}
                      </span>
                      <span>Kategori: <strong className="text-slate-700">{inc.category}</strong></span>
                      <span>Tindakan tercatat: <strong className="text-slate-700">{inc.action_count}</strong></span>
                    </div>
                    {inc.escalation_reason && (
                      <p className="text-xs text-red-700 bg-red-50 border border-red-100 px-2.5 py-1 rounded-lg inline-block">
                        Alasan eskalasi: {inc.escalation_reason}
                      </p>
                    )}
                  </div>

                  <div className="flex flex-wrap items-center gap-2 shrink-0">
                    <select
                      value={inc.status}
                      onChange={(e) => handleStatusChange(inc.id, e.target.value)}
                      aria-label={`Ubah status ${inc.code}`}
                      className="text-xs font-semibold px-3 py-2 rounded-xl border border-slate-500 bg-slate-50 text-slate-800"
                    >
                      <option value="Baru">Baru</option>
                      <option value="Eskalasi">Eskalasi</option>
                      <option value="Proses">Proses</option>
                      <option value="Selesai">Selesai</option>
                    </select>

                    <button
                      type="button"
                      onClick={() => setActionTarget(inc)}
                      className="inline-flex items-center gap-1.5 px-3 py-2 rounded-xl bg-teal-700 hover:bg-teal-800 text-white text-xs font-semibold cursor-pointer"
                    >
                      <ClipboardPlus className="w-3.5 h-3.5" /> Tugaskan Tim
                    </button>

                    <button
                      type="button"
                      onClick={() => setExpandedId(isOpen ? null : inc.id)}
                      className="inline-flex items-center gap-1 px-3 py-2 rounded-xl border border-slate-200 hover:bg-slate-50 text-xs font-semibold text-slate-700 cursor-pointer"
                    >
                      {isOpen ? 'Tutup' : 'Detail'}
                      {isOpen ? <ChevronUp className="w-3.5 h-3.5" /> : <ChevronDown className="w-3.5 h-3.5" />}
                    </button>
                  </div>
                </div>

                {isOpen && (
                  <div className="border-t border-slate-100 bg-slate-50/70 p-5 grid grid-cols-1 lg:grid-cols-2 gap-4">
                    <div>
                      <h3 className="text-xs font-bold uppercase tracking-wider text-slate-500 mb-2.5">
                        Laporan Warga Tergabung ({inc.reports?.length || 0})
                      </h3>
                      <div className="space-y-2.5">
                        {(inc.reports || []).map((r) => (
                          <div key={r.id} className="bg-white rounded-xl p-3 border border-slate-200 text-xs space-y-1">
                            <div className="flex items-center justify-between">
                              <span className="font-mono font-bold text-slate-700">{r.code}</span>
                              <span className="text-slate-500">{r.source} · {r.sender_name}</span>
                            </div>
                            <p className="text-slate-800"><strong>What:</strong> {r.what}</p>
                            <p className="text-slate-600"><strong>Where:</strong> {r.where} · <strong>When:</strong> {r.when}</p>
                            {r.how && <p className="text-slate-600"><strong>How:</strong> {r.how}</p>}
                          </div>
                        ))}
                      </div>
                    </div>

                    <div>
                      <h3 className="text-xs font-bold uppercase tracking-wider text-slate-500 mb-2.5">
                        Riwayat Tindakan Lapangan ({inc.actions?.length || 0})
                      </h3>
                      {inc.actions?.length > 0 ? (
                        <div className="space-y-2.5">
                          {inc.actions.map((a) => (
                            <div key={a.id} className="bg-white rounded-xl p-3 border border-slate-200 text-xs space-y-1">
                              <div className="flex items-center justify-between">
                                <strong className="text-teal-800">{a.assigned_unit}</strong>
                                <span className="px-2 py-0.5 rounded-full bg-slate-100 font-semibold text-slate-700">{a.status}</span>
                              </div>
                              <p className="text-slate-800">{a.description}</p>
                              {a.message && <p className="text-slate-500 italic">Catatan: {a.message}</p>}
                            </div>
                          ))}
                        </div>
                      ) : (
                        <p className="text-xs text-slate-500 bg-white p-3 rounded-xl border border-dashed border-slate-300">
                          Belum ada tindakan lapangan yang ditugaskan untuk klaster ini.
                        </p>
                      )}
                    </div>
                  </div>
                )}
              </article>
            )
          })}
        </div>
      )}

      <ModalDialog
        open={Boolean(actionTarget)}
        title={actionTarget ? `Tugaskan Tindakan — ${actionTarget.code}` : 'Tugaskan Tindakan'}
        onClose={() => setActionTarget(null)}
      >
        <form onSubmit={submitAction} className="space-y-4">
          <div className="form-field">
            <label htmlFor="act-unit" className="block text-sm font-semibold text-slate-700 mb-1">Unit Lapangan</label>
            <input
              id="act-unit"
              type="text"
              required
              value={unit}
              onChange={(e) => setUnit(e.target.value)}
              className="w-full px-3 py-2 rounded-xl border border-slate-500 text-sm"
            />
            <div className="field-error">Error: Nama unit wajib diisi.</div>
          </div>

          <div className="form-field">
            <label htmlFor="act-desc" className="block text-sm font-semibold text-slate-700 mb-1">Instruksi / Deskripsi Tindakan</label>
            <textarea
              id="act-desc"
              required
              minLength={5}
              rows={3}
              value={desc}
              onChange={(e) => setDesc(e.target.value)}
              placeholder="Contoh: Kerahkan 1 unit mobil damkar dan tim medis ke lokasi..."
              className="w-full px-3 py-2 rounded-xl border border-slate-500 text-sm"
            />
            <div className="field-error">Error: Deskripsi minimal 5 karakter.</div>
          </div>

          <div>
            <label htmlFor="act-status" className="block text-sm font-semibold text-slate-700 mb-1">Status Tindakan</label>
            <select
              id="act-status"
              value={actionStatus}
              onChange={(e) => setActionStatus(e.target.value)}
              className="w-full px-3 py-2 rounded-xl border border-slate-500 text-sm"
            >
              <option value="Dijadwalkan">Dijadwalkan</option>
              <option value="Berjalan">Berjalan</option>
              <option value="Selesai">Selesai</option>
            </select>
          </div>

          <div>
            <label htmlFor="act-msg" className="block text-sm font-semibold text-slate-700 mb-1">Catatan Koordinasi</label>
            <input
              id="act-msg"
              type="text"
              value={msg}
              onChange={(e) => setMsg(e.target.value)}
              placeholder="Opsional"
              className="w-full px-3 py-2 rounded-xl border border-slate-500 text-sm"
            />
          </div>

          <div className="flex justify-end gap-2 pt-2">
            <button
              type="button"
              onClick={() => setActionTarget(null)}
              className="px-4 py-2 rounded-xl border border-slate-300 text-sm font-semibold text-slate-700 cursor-pointer"
            >
              Batal
            </button>
            <button
              type="submit"
              className="px-4 py-2 rounded-xl bg-teal-700 hover:bg-teal-800 text-white text-sm font-semibold cursor-pointer"
            >
              Simpan Penugasan
            </button>
          </div>
        </form>
      </ModalDialog>
    </div>
  )
}
