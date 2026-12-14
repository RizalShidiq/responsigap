import { useEffect, useState } from 'react'
import { CheckCircle2, ClipboardList, Trash2 } from 'lucide-react'
import { apiRequest } from '../api'
import { useAuth } from '../context/AuthContext'

export default function ActionsPage() {
  const { user } = useAuth()
  const [actions, setActions] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  async function loadActions(signal) {
    setLoading(true)
    setError('')
    try {
      const res = await apiRequest('/api/actions', { signal })
      setActions(res)
    } catch (err) {
      if (err.name === 'AbortError') return
      setError(err.message || 'Gagal memuat daftar tindakan.')
    } finally {
      if (!signal?.aborted) setLoading(false)
    }
  }

  useEffect(() => {
    const controller = new AbortController()
    loadActions(controller.signal)
    return () => controller.abort()
  }, [])

  async function updateStatus(id, status) {
    setError('')
    try {
      await apiRequest(`/api/actions/${id}`, { method: 'PUT', body: { status } })
      loadActions()
    } catch (err) {
      setError(err.message || 'Gagal memperbarui status tindakan.')
    }
  }

  async function deleteAction(id) {
    if (!window.confirm('Hapus catatan tindakan ini?')) return
    setError('')
    try {
      await apiRequest(`/api/actions/${id}`, { method: 'DELETE' })
      loadActions()
    } catch (err) {
      setError(err.message || 'Gagal menghapus tindakan.')
    }
  }

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-2xl font-extrabold text-slate-900 tracking-tight">Tindakan Lapangan</h1>
        <p className="text-sm text-slate-500">
          Pelacakan eksekusi unit lapangan yang terhubung langsung dengan klaster insiden dan sinkronisasi status penyelesaian.
        </p>
      </div>

      {error && (
        <div role="alert" className="p-3.5 rounded-xl bg-red-50 border border-red-200 text-red-700 text-sm">
          {error}
        </div>
      )}

      <div className="bg-white rounded-2xl border border-slate-200 shadow-2xs p-2">
        <div tabIndex={0} role="region" aria-labelledby="actions-table-caption" className="table-wrapper">
          <table className="responsive-table text-left text-xs">
            <caption id="actions-table-caption" className="sr-only">Daftar tindakan lapangan</caption>
            <thead className="bg-slate-900 text-white">
              <tr>
                <th className="py-3 px-3">Klaster Insiden</th>
                <th className="py-3 px-3">Unit & Deskripsi</th>
                <th className="py-3 px-3">Operator</th>
                <th className="py-3 px-3">Status</th>
                <th className="py-3 px-3 text-right">Aksi</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {loading ? (
                <tr><td colSpan={5} className="p-6 text-center text-slate-500">Memuat tindakan...</td></tr>
              ) : actions.length === 0 ? (
                <tr><td colSpan={5} className="p-6 text-center text-slate-500">Belum ada tindakan tercatat.</td></tr>
              ) : (
                actions.map((a) => (
                  <tr key={a.id} className="hover:bg-slate-50">
                    <th scope="row" className="py-3 px-3 font-normal align-top">
                      <div className="font-mono font-bold text-teal-700">{a.incident_code || '-'}</div>
                      <div className="text-slate-700 font-semibold max-w-xs">{a.incident_title || 'Umum'}</div>
                    </th>
                    <td data-label="Unit & Deskripsi" className="py-3 px-3 align-top max-w-md">
                      <div className="font-bold text-slate-900 inline-flex items-center gap-1">
                        <ClipboardList className="w-3.5 h-3.5 text-teal-600" /> {a.assigned_unit}
                      </div>
                      <p className="text-slate-700 mt-0.5">{a.description}</p>
                      {a.message && <p className="text-slate-500 italic mt-0.5">Catatan: {a.message}</p>}
                    </td>
                    <td data-label="Operator" className="py-3 px-3 align-top">
                      <div className="font-semibold text-slate-800">{a.user_name}</div>
                      <div className="text-[11px] text-slate-600">
                        {a.action_time ? new Date(a.action_time).toLocaleString('id-ID') : '-'}
                      </div>
                    </td>
                    <td data-label="Status" className="py-3 px-3 align-top">
                      <select
                        value={a.status}
                        onChange={(e) => updateStatus(a.id, e.target.value)}
                        aria-label={`Ubah status tindakan ${a.id}`}
                        className="px-2.5 py-1 rounded-lg border border-slate-500 text-xs font-semibold bg-white"
                      >
                        <option value="Dijadwalkan">Dijadwalkan</option>
                        <option value="Berjalan">Berjalan</option>
                        <option value="Selesai">Selesai</option>
                      </select>
                    </td>
                    <td data-label="Aksi" className="py-3 px-3 align-top text-right whitespace-nowrap">
                      {a.status !== 'Selesai' && (
                        <button
                          type="button"
                          onClick={() => updateStatus(a.id, 'Selesai')}
                          className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-emerald-700 hover:bg-emerald-800 text-white text-[11px] font-semibold mr-1 cursor-pointer"
                        >
                          <CheckCircle2 className="w-3 h-3" /> Selesaikan
                        </button>
                      )}
                      {user?.role === 'Admin' && (
                        <button
                          type="button"
                          onClick={() => deleteAction(a.id)}
                          aria-label={`Hapus tindakan ${a.id}`}
                          className="p-1.5 rounded-lg border border-red-200 text-red-600 hover:bg-red-50 cursor-pointer inline-flex align-middle"
                        >
                          <Trash2 className="w-3.5 h-3.5" />
                        </button>
                      )}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}
