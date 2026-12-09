import { useEffect, useState } from 'react'
import { Plus, Trash2 } from 'lucide-react'
import { apiRequest } from '../api'
import { useAuth } from '../context/AuthContext'
import ModalDialog from '../components/ModalDialog'

export default function TeamPage() {
  const { user } = useAuth()
  const isAdmin = user?.role === 'Admin'
  const [tab, setTab] = useState('users')
  const [users, setUsers] = useState([])
  const [relawan, setRelawan] = useState([])
  const [modalOpen, setModalOpen] = useState(false)
  const [form, setForm] = useState({ nama: '', level: 'Staf', email: '', telepon: '', username: '', password: '', alamat: '' })

  async function loadAll() {
    const [u, r] = await Promise.all([apiRequest('/api/users'), apiRequest('/api/relawan')])
    setUsers(u)
    setRelawan(r)
  }

  useEffect(() => {
    loadAll()
  }, [])

  async function handleAdd(e) {
    e.preventDefault()
    if (tab === 'users') {
      await apiRequest('/api/users', { method: 'POST', body: form })
    } else {
      await apiRequest('/api/relawan', { method: 'POST', body: form })
    }
    setModalOpen(false)
    setForm({ nama: '', level: 'Staf', email: '', telepon: '', username: '', password: '', alamat: '' })
    loadAll()
  }

  async function handleDelete(type, id) {
    if (!window.confirm('Yakin menghapus data ini?')) return
    await apiRequest(`/api/${type}/${id}`, { method: 'DELETE' })
    loadAll()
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
              onClick={() => setModalOpen(true)}
              className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-teal-600 hover:bg-teal-700 text-white text-xs font-semibold cursor-pointer"
            >
              <Plus className="w-4 h-4" /> Tambah
            </button>
          )}
        </div>
      </div>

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
                    <span className="px-2 py-0.5 rounded-full bg-emerald-100 text-emerald-800 font-semibold text-[11px]">
                      {item.status}
                    </span>
                  </td>
                  {isAdmin && (
                    <td data-label="Aksi" className="py-3 px-3 text-right">
                      <button
                        type="button"
                        onClick={() => handleDelete(tab, item.id)}
                        aria-label={`Hapus ${item.nama}`}
                        className="p-1.5 rounded-lg border border-red-200 text-red-600 hover:bg-red-50 cursor-pointer"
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
        title={tab === 'users' ? 'Tambah Akun Operator / Pimpinan' : 'Tambah Relawan Lapangan'}
        onClose={() => setModalOpen(false)}
      >
        <form onSubmit={handleAdd} className="space-y-3">
          <div className="form-field">
            <label htmlFor="tm-nama" className="block text-xs font-semibold text-slate-700 mb-1">Nama Lengkap</label>
            <input id="tm-nama" type="text" required minLength={2} value={form.nama} onChange={(e) => setForm({ ...form, nama: e.target.value })} className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm" />
            <div className="field-error">Error: Nama minimal 2 karakter.</div>
          </div>

          {tab === 'users' ? (
            <div>
              <label htmlFor="tm-level" className="block text-xs font-semibold text-slate-700 mb-1">Peran</label>
              <select id="tm-level" value={form.level} onChange={(e) => setForm({ ...form, level: e.target.value })} className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm">
                <option value="Admin">Admin</option>
                <option value="Staf">Staf</option>
                <option value="Pimpinan">Pimpinan</option>
              </select>
            </div>
          ) : (
            <div>
              <label htmlFor="tm-alamat" className="block text-xs font-semibold text-slate-700 mb-1">Alamat Domisili</label>
              <input id="tm-alamat" type="text" value={form.alamat} onChange={(e) => setForm({ ...form, alamat: e.target.value })} className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm" />
            </div>
          )}

          <div className="grid grid-cols-2 gap-3">
            <div className="form-field">
              <label htmlFor="tm-email" className="block text-xs font-semibold text-slate-700 mb-1">Email</label>
              <input id="tm-email" type="email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm" />
              <div className="field-error">Error: Format email tidak valid.</div>
            </div>
            <div>
              <label htmlFor="tm-telp" className="block text-xs font-semibold text-slate-700 mb-1">Telepon</label>
              <input id="tm-telp" type="text" value={form.telepon} onChange={(e) => setForm({ ...form, telepon: e.target.value })} className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm" />
            </div>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div className="form-field">
              <label htmlFor="tm-user" className="block text-xs font-semibold text-slate-700 mb-1">Username</label>
              <input id="tm-user" type="text" required minLength={2} value={form.username} onChange={(e) => setForm({ ...form, username: e.target.value })} className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm" />
              <div className="field-error">Error: Username wajib diisi.</div>
            </div>
            <div className="form-field">
              <label htmlFor="tm-pass" className="block text-xs font-semibold text-slate-700 mb-1">Password</label>
              <input id="tm-pass" type="password" required minLength={4} value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm" />
              <div className="field-error">Error: Password minimal 4 karakter.</div>
            </div>
          </div>

          <div className="flex justify-end gap-2 pt-2">
            <button type="button" onClick={() => setModalOpen(false)} className="px-4 py-2 rounded-xl border border-slate-300 text-sm font-semibold cursor-pointer">Batal</button>
            <button type="submit" className="px-4 py-2 rounded-xl bg-teal-600 text-white text-sm font-semibold cursor-pointer">Simpan</button>
          </div>
        </form>
      </ModalDialog>
    </div>
  )
}
