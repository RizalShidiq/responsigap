import { useEffect, useState } from 'react'
import { Pencil, Plus, Trash2 } from 'lucide-react'
import { apiRequest } from '../api'
import { useAuth } from '../context/AuthContext'
import ModalDialog from '../components/ModalDialog'

const EMPTY_FORM = {
  nama: '',
  level: 'Staf',
  email: '',
  telepon: '',
  username: '',
  password: '',
  alamat: '',
  status: 'Aktif',
}

export default function TeamPage() {
  const { user } = useAuth()
  const isAdmin = user?.role === 'Admin'
  const [tab, setTab] = useState('users')
  const [users, setUsers] = useState([])
  const [relawan, setRelawan] = useState([])
  const [error, setError] = useState('')
  const [modalOpen, setModalOpen] = useState(false)
  const [editingId, setEditingId] = useState(null)
  const [form, setForm] = useState(EMPTY_FORM)

  async function loadAll(signal) {
    setError('')
    try {
      const [u, r] = await Promise.all([
        apiRequest('/api/users', { signal }),
        apiRequest('/api/relawan', { signal }),
      ])
      setUsers(u)
      setRelawan(r)
    } catch (err) {
      if (err.name === 'AbortError') return
      setError(err.message || 'Gagal memuat data tim & relawan.')
    }
  }

  useEffect(() => {
    const controller = new AbortController()
    loadAll(controller.signal)
    return () => controller.abort()
  }, [])

  function openCreateModal() {
    setEditingId(null)
    setForm(EMPTY_FORM)
    setModalOpen(true)
  }

  function openEditModal(item) {
    setEditingId(item.id)
    setForm({
      nama: item.nama || '',
      level: item.level || 'Staf',
      email: item.email || '',
      telepon: item.telepon || '',
      username: item.username || '',
      password: '',
      alamat: item.alamat || '',
      status: item.status || 'Aktif',
    })
    setModalOpen(true)
  }

  function closeModal() {
    setModalOpen(false)
    setEditingId(null)
    setForm(EMPTY_FORM)
  }

  async function handleSave(e) {
    e.preventDefault()
    setError('')
    try {
      const payload =
        tab === 'users'
          ? {
              nama: form.nama,
              level: form.level,
              email: form.email,
              telepon: form.telepon,
              username: form.username,
              status: form.status,
              ...(form.password ? { password: form.password } : {}),
            }
          : {
              nama: form.nama,
              alamat: form.alamat,
              email: form.email,
              telepon: form.telepon,
              username: form.username,
              status: form.status,
              ...(form.password ? { password: form.password } : {}),
            }

      if (editingId) {
        await apiRequest(`/api/${tab}/${editingId}`, { method: 'PUT', body: payload })
      } else {
        await apiRequest(`/api/${tab}`, { method: 'POST', body: payload })
      }
      closeModal()
      loadAll()
    } catch (err) {
      setError(err.message || 'Gagal menyimpan data.')
    }
  }

  async function handleDelete(type, id) {
    if (!window.confirm('Yakin menghapus data ini?')) return
    setError('')
    try {
      await apiRequest(`/api/${type}/${id}`, { method: 'DELETE' })
      loadAll()
    } catch (err) {
      setError(err.message || 'Gagal menghapus data.')
    }
  }

  return (
    <div className="space-y-5">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-extrabold text-slate-900 tracking-tight">Manajemen User & Relawan</h1>
          <p className="text-sm text-slate-500">Pengelolaan akun operator Command Center, pimpinan, dan relawan lapangan.</p>
        </div>

        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => setTab('users')}
            className={`px-3.5 py-2 rounded-xl text-xs font-semibold cursor-pointer ${tab === 'users' ? 'bg-slate-900 text-white' : 'bg-white border border-slate-200 text-slate-700'}`}
          >
            Operator & Pimpinan ({users.length})
          </button>
          <button
            type="button"
            onClick={() => setTab('relawan')}
            className={`px-3.5 py-2 rounded-xl text-xs font-semibold cursor-pointer ${tab === 'relawan' ? 'bg-slate-900 text-white' : 'bg-white border border-slate-200 text-slate-700'}`}
          >
            Relawan ({relawan.length})
          </button>
          {isAdmin && (
            <button
              type="button"
              onClick={openCreateModal}
              className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-teal-700 hover:bg-teal-800 text-white text-xs font-semibold cursor-pointer"
            >
              <Plus className="w-4 h-4" /> Tambah
            </button>
          )}
        </div>
      </div>

      {error && (
        <div role="alert" className="p-3.5 rounded-xl bg-red-50 border border-red-200 text-red-700 text-sm">
          {error}
        </div>
      )}

      <div className="bg-white rounded-2xl border border-slate-200 shadow-2xs p-2">
        <div tabIndex={0} role="region" aria-labelledby="team-table-caption" className="table-wrapper">
          <table className="responsive-table text-left text-xs">
            <caption id="team-table-caption" className="sr-only">Daftar pengguna dan relawan</caption>
            <thead className="bg-slate-900 text-white">
              <tr>
                <th className="py-3 px-3">ID</th>
                <th className="py-3 px-3">Nama</th>
                <th className="py-3 px-3">{tab === 'users' ? 'Peran' : 'Alamat'}</th>
                <th className="py-3 px-3">Kontak & Username</th>
                <th className="py-3 px-3">Status</th>
                {isAdmin && <th className="py-3 px-3 text-right">Aksi</th>}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {(tab === 'users' ? users : relawan).map((item) => (
                <tr key={item.id} className="hover:bg-slate-50">
                  <th scope="row" className="py-3 px-3 font-mono font-bold text-slate-700">{item.id}</th>
                  <td data-label="Nama" className="py-3 px-3 font-semibold text-slate-900">{item.nama}</td>
                  <td data-label={tab === 'users' ? 'Peran' : 'Alamat'} className="py-3 px-3 text-slate-600 max-w-xs">
                    {tab === 'users' ? item.level : item.alamat}
                  </td>
                  <td data-label="Kontak" className="py-3 px-3">
                    <div>{item.email} · {item.telepon}</div>
                    <div className="font-mono text-[11px] text-slate-500">@{item.username}</div>
                  </td>
                  <td data-label="Status" className="py-3 px-3">
                    <span
                      className={`px-2 py-0.5 rounded-full font-semibold text-[11px] ${
                        item.status === 'Aktif' ? 'bg-emerald-100 text-emerald-800' : 'bg-slate-200 text-slate-700'
                      }`}
                    >
                      {item.status}
                    </span>
                  </td>
                  {isAdmin && (
                    <td data-label="Aksi" className="py-3 px-3 text-right whitespace-nowrap space-x-1">
                      <button
                        type="button"
                        onClick={() => openEditModal(item)}
                        aria-label={`Edit ${item.nama}`}
                        className="p-1.5 rounded-lg border border-slate-200 text-slate-700 hover:bg-slate-100 cursor-pointer inline-flex align-middle"
                      >
                        <Pencil className="w-3.5 h-3.5" />
                      </button>
                      <button
                        type="button"
                        onClick={() => handleDelete(tab, item.id)}
                        aria-label={`Hapus ${item.nama}`}
                        className="p-1.5 rounded-lg border border-red-200 text-red-600 hover:bg-red-50 cursor-pointer inline-flex align-middle"
                      >
                        <Trash2 className="w-3.5 h-3.5" />
                      </button>
                    </td>
                  )}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      <ModalDialog
        open={modalOpen}
        title={
          editingId
            ? tab === 'users'
              ? `Edit Operator / Pimpinan (${editingId})`
              : `Edit Relawan Lapangan (${editingId})`
            : tab === 'users'
              ? 'Tambah Akun Operator / Pimpinan'
              : 'Tambah Relawan Lapangan'
        }
        onClose={closeModal}
      >
        <form onSubmit={handleSave} className="space-y-3">
          <div className="form-field">
            <label htmlFor="tm-nama" className="block text-xs font-semibold text-slate-700 mb-1">Nama Lengkap</label>
            <input id="tm-nama" type="text" required minLength={2} value={form.nama} onChange={(e) => setForm({ ...form, nama: e.target.value })} className="w-full px-3 py-2 rounded-xl border border-slate-500 text-sm" />
            <div className="field-error">Error: Nama minimal 2 karakter.</div>
          </div>

          {tab === 'users' ? (
            <div>
              <label htmlFor="tm-level" className="block text-xs font-semibold text-slate-700 mb-1">Peran</label>
              <select id="tm-level" value={form.level} onChange={(e) => setForm({ ...form, level: e.target.value })} className="w-full px-3 py-2 rounded-xl border border-slate-500 text-sm">
                <option value="Admin">Admin</option>
                <option value="Staf">Staf</option>
                <option value="Pimpinan">Pimpinan</option>
              </select>
            </div>
          ) : (
            <div>
              <label htmlFor="tm-alamat" className="block text-xs font-semibold text-slate-700 mb-1">Alamat Domisili</label>
              <input id="tm-alamat" type="text" value={form.alamat} onChange={(e) => setForm({ ...form, alamat: e.target.value })} className="w-full px-3 py-2 rounded-xl border border-slate-500 text-sm" />
            </div>
          )}

          {editingId && (
            <div>
              <label htmlFor="tm-status" className="block text-xs font-semibold text-slate-700 mb-1">Status Akun</label>
              <select id="tm-status" value={form.status} onChange={(e) => setForm({ ...form, status: e.target.value })} className="w-full px-3 py-2 rounded-xl border border-slate-500 text-sm">
                <option value="Aktif">Aktif</option>
                <option value="Nonaktif">Nonaktif</option>
              </select>
            </div>
          )}

          <div className="grid grid-cols-2 gap-3">
            <div className="form-field">
              <label htmlFor="tm-email" className="block text-xs font-semibold text-slate-700 mb-1">Email</label>
              <input id="tm-email" type="email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} className="w-full px-3 py-2 rounded-xl border border-slate-500 text-sm" />
              <div className="field-error">Error: Format email tidak valid.</div>
            </div>
            <div>
              <label htmlFor="tm-telp" className="block text-xs font-semibold text-slate-700 mb-1">Telepon</label>
              <input id="tm-telp" type="text" value={form.telepon} onChange={(e) => setForm({ ...form, telepon: e.target.value })} className="w-full px-3 py-2 rounded-xl border border-slate-500 text-sm" />
            </div>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div className="form-field">
              <label htmlFor="tm-user" className="block text-xs font-semibold text-slate-700 mb-1">Username</label>
              <input id="tm-user" type="text" required minLength={2} value={form.username} onChange={(e) => setForm({ ...form, username: e.target.value })} className="w-full px-3 py-2 rounded-xl border border-slate-500 text-sm" />
              <div className="field-error">Error: Username wajib diisi.</div>
            </div>
            <div className="form-field">
              <label htmlFor="tm-pass" className="block text-xs font-semibold text-slate-700 mb-1">
                {editingId ? 'Password Baru (Opsional)' : 'Password'}
              </label>
              <input
                id="tm-pass"
                type="password"
                required={!editingId}
                minLength={editingId && !form.password ? undefined : 4}
                value={form.password}
                onChange={(e) => setForm({ ...form, password: e.target.value })}
                placeholder={editingId ? 'Kosongkan jika tidak diubah' : ''}
                className="w-full px-3 py-2 rounded-xl border border-slate-500 text-sm"
              />
              <div className="field-error">Error: Password minimal 4 karakter.</div>
            </div>
          </div>

          <div className="flex justify-end gap-2 pt-2">
            <button type="button" onClick={closeModal} className="px-4 py-2 rounded-xl border border-slate-300 text-sm font-semibold cursor-pointer">Batal</button>
            <button type="submit" className="px-4 py-2 rounded-xl bg-teal-700 hover:bg-teal-800 text-white text-sm font-semibold cursor-pointer">
              {editingId ? 'Simpan Perubahan' : 'Simpan'}
            </button>
          </div>
        </form>
      </ModalDialog>
    </div>
  )
}
