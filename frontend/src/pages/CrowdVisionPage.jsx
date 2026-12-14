import { useEffect, useState } from 'react'
import { Camera, Download, EyeOff, ShieldCheck, Upload } from 'lucide-react'
import { apiRequest } from '../api'

export default function CrowdVisionPage() {
  const [file, setFile] = useState(null)
  const [blurFaces, setBlurFaces] = useState(true)
  const [incidentId, setIncidentId] = useState('')
  const [incidents, setIncidents] = useState([])
  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState(null)
  const [history, setHistory] = useState([])
  const [error, setError] = useState('')

  async function loadData(signal) {
    try {
      const [hist, incs] = await Promise.all([
        apiRequest('/api/cv/history', { signal }),
        apiRequest('/api/incidents', { signal }),
      ])
      setHistory(hist)
      setIncidents(incs)
    } catch (err) {
      if (err.name === 'AbortError') return
      setError(err.message || 'Gagal memuat riwayat analisis CV.')
    }
  }

  useEffect(() => {
    const controller = new AbortController()
    loadData(controller.signal)
    return () => controller.abort()
  }, [])

  async function handleAnalyze(e) {
    e.preventDefault()
    if (!file) return
    setLoading(true)
    setError('')
    try {
      const formData = new FormData()
      formData.append('file', file)
      formData.append('blur_faces', String(blurFaces))
      if (incidentId) formData.append('incident_id', incidentId)

      const res = await apiRequest('/api/cv/analyze-image', {
        method: 'POST',
        body: formData,
      })
      setResult(res)
      loadData()
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-extrabold text-slate-900 tracking-tight">
          Privacy-by-Design Auto-Blur & Crowd Analytics
        </h1>
        <p className="text-sm text-slate-500">
          Deteksi kerumunan anonim (<code className="font-mono">Person 1..N</code>) dengan auto-blur wajah otomatis — <strong>bukan face recognition</strong>, demi privasi warga pelapor.
        </p>
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
        <section className="bg-white rounded-2xl border border-slate-200 p-5 shadow-2xs space-y-4">
          <h2 className="text-base font-bold text-slate-900 inline-flex items-center gap-2">
            <Camera className="w-4 h-4 text-teal-600" />
            Unggah Foto Laporan Lapangan
          </h2>

          {error && <div className="p-3 rounded-xl bg-red-50 border border-red-200 text-xs text-red-700">{error}</div>}

          <form onSubmit={handleAnalyze} className="space-y-4">
            <div className="form-field">
              <label htmlFor="cv-file" className="block text-xs font-semibold text-slate-700 mb-1">
                Pilih Gambar (JPG, PNG, WEBP)
              </label>
              <input
                id="cv-file"
                type="file"
                accept="image/jpeg,image/png,image/webp,image/bmp"
                required
                onChange={(e) => setFile(e.target.files?.[0] || null)}
                className="block w-full text-xs text-slate-600 file:mr-3 file:py-2 file:px-3 file:rounded-xl file:border-0 file:text-xs file:font-semibold file:bg-slate-100 file:text-slate-700 hover:file:bg-slate-200"
              />
            </div>

            <div>
              <label htmlFor="cv-inc" className="block text-xs font-semibold text-slate-700 mb-1">
                Tautkan ke Klaster Insiden (Opsional)
              </label>
              <select
                id="cv-inc"
                value={incidentId}
                onChange={(e) => setIncidentId(e.target.value)}
                className="w-full px-3 py-2 rounded-xl border border-slate-500 text-xs"
              >
                <option value="">-- Tanpa tautan insiden --</option>
                {incidents.map((inc) => (
                  <option key={inc.id} value={inc.id}>
                    {inc.code} — {inc.title}
                  </option>
                ))}
              </select>
            </div>

            <label className="flex items-center gap-2.5 p-3 rounded-xl bg-teal-50/70 border border-teal-200 text-xs font-semibold text-teal-900 cursor-pointer">
              <input
                type="checkbox"
                checked={blurFaces}
                onChange={(e) => setBlurFaces(e.target.checked)}
                className="accent-teal-600"
              />
              <EyeOff className="w-4 h-4 text-teal-700 shrink-0" />
              Aktifkan Auto-Blur Wajah (Privacy by Design)
            </label>

            <button
              type="submit"
              disabled={!file || loading}
              className="w-full inline-flex items-center justify-center gap-2 px-4 py-2.5 rounded-xl bg-teal-700 hover:bg-teal-800 disabled:opacity-50 text-white text-sm font-semibold cursor-pointer"
            >
              <Upload className="w-4 h-4" />
              {loading ? 'Memproses Computer Vision...' : 'Analisis & Proteksi Privasi'}
            </button>
          </form>

          <div className="p-3 rounded-xl bg-slate-50 border border-slate-200 text-[11px] text-slate-600 flex items-start gap-2">
            <ShieldCheck className="w-4 h-4 text-teal-600 shrink-0 mt-0.5" />
            <span>
              Guardrail Privasi: Tidak ada pencocokan identitas biometrik. Hanya parameter numerik anonim (jumlah orang, pose kepala, warna pakaian) yang diekspor ke CSV.
            </span>
          </div>
        </section>

        <section className="xl:col-span-2 bg-white rounded-2xl border border-slate-200 p-5 shadow-2xs space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-base font-bold text-slate-900">Hasil Overlay & Ekstraksi Anonim</h2>
            {result && (
              <div className="flex items-center gap-2">
                <a
                  href={result.csv_url}
                  download
                  className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-slate-900 text-white text-xs font-semibold"
                >
                  <Download className="w-3.5 h-3.5" /> Unduh CSV
                </a>
                <a
                  href={result.processed_url}
                  download
                  className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-slate-300 text-slate-700 text-xs font-semibold"
                >
                  <Download className="w-3.5 h-3.5" /> Unduh Gambar
                </a>
              </div>
            )}
          </div>

          {!result ? (
            <div className="h-72 rounded-xl border border-dashed border-slate-300 flex items-center justify-center text-xs text-slate-500 text-center p-6">
              Unggah gambar crowd atau foto kejadian warga untuk melihat hasil deteksi anonim + Gaussian blur wajah secara instan.
            </div>
          ) : (
            <div className="space-y-4">
              <div className="grid grid-cols-3 gap-3 text-center">
                <div className="p-3 rounded-xl bg-slate-50 border border-slate-200">
                  <div className="text-xl font-extrabold text-slate-900">{result.persons_detected}</div>
                  <div className="text-[11px] text-slate-500">Orang Terdeteksi</div>
                </div>
                <div className="p-3 rounded-xl bg-teal-50 border border-teal-200">
                  <div className="text-xl font-extrabold text-teal-700">{result.faces_blurred}</div>
                  <div className="text-[11px] text-teal-800">Wajah Di-blur</div>
                </div>
                <div className="p-3 rounded-xl bg-slate-50 border border-slate-200">
                  <div className="text-xl font-extrabold text-slate-900">{result.processing_ms} ms</div>
                  <div className="text-[11px] text-slate-500">Waktu Proses</div>
                </div>
              </div>

              <div className="rounded-xl overflow-hidden border border-slate-200 bg-slate-950 flex justify-center">
                <img
                  src={result.processed_url}
                  alt="Hasil deteksi kerumunan anonim dengan blur wajah"
                  className="max-h-96 object-contain"
                />
              </div>

              {result.summary?.length > 0 && (
                <div tabIndex={0} role="region" aria-labelledby="cv-table-caption" className="table-wrapper">
                  <table className="responsive-table text-left text-xs">
                    <caption id="cv-table-caption" className="sr-only">Ringkasan atribut anonim hasil analisis gambar</caption>
                    <thead className="bg-slate-900 text-white">
                      <tr>
                        <th className="py-2 px-3">Person ID</th>
                        <th className="py-2 px-3">Wajah</th>
                        <th className="py-2 px-3">Bentuk Wajah</th>
                        <th className="py-2 px-3">Pose Kepala</th>
                        <th className="py-2 px-3">Warna Pakaian</th>
                        <th className="py-2 px-3">Privasi Blur</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100">
                      {result.summary.map((row) => (
                        <tr key={row.Person_ID}>
                          <th scope="row" className="py-2 px-3 font-mono font-bold text-slate-800">{row.Person_ID}</th>
                          <td data-label="Wajah" className="py-2 px-3">{row.Face_Detected}</td>
                          <td data-label="Bentuk Wajah" className="py-2 px-3">{row.Face_Shape}</td>
                          <td data-label="Pose Kepala" className="py-2 px-3">{row.Head_Pose_Estimate}</td>
                          <td data-label="Warna Pakaian" className="py-2 px-3">{row.Shirt_Color}</td>
                          <td data-label="Privasi Blur" className="py-2 px-3 font-semibold text-teal-700">{row.Privacy_Blurred}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          )}
        </section>
      </div>

      {history.length > 0 && (
        <section className="bg-white rounded-2xl border border-slate-200 p-5 shadow-2xs">
          <h2 className="text-base font-bold text-slate-900 mb-3">Riwayat Analisis Media ({history.length})</h2>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            {history.map((item) => (
              <button
                key={item.id}
                type="button"
                onClick={() => setResult(item)}
                className="text-left rounded-xl border border-slate-200 overflow-hidden hover:border-teal-500 transition-colors cursor-pointer bg-slate-50"
              >
                <img src={item.processed_url} alt={item.original_filename} className="w-full h-32 object-cover" />
                <div className="p-2.5 text-xs">
                  <p className="font-bold text-slate-800 truncate">{item.original_filename}</p>
                  <p className="text-[11px] text-slate-500 mt-0.5">
                    {item.persons_detected} orang · {item.faces_blurred} blur · {item.processing_ms} ms
                  </p>
                </div>
              </button>
            ))}
          </div>
        </section>
      )}
    </div>
  )
}
