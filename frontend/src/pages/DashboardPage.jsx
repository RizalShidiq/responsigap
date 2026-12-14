import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  AlertTriangle,
  ArrowRight,
  CheckCircle2,
  FileWarning,
  Layers,
  MapPin,
  RefreshCw,
  ShieldAlert,
  TrendingDown,
} from 'lucide-react'
import { apiRequest } from '../api'
import IncidentMap from '../components/IncidentMap'
import { CategoryRankingChart, TrendChart } from '../components/AnalyticsCharts'

export default function DashboardPage() {
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  async function loadOverview(signal) {
    const requestSignal = signal instanceof AbortSignal ? signal : undefined
    setLoading(true)
    setError('')
    try {
      const res = await apiRequest('/api/dashboard/overview', { signal: requestSignal })
      setData(res)
    } catch (err) {
      if (err.name === 'AbortError') return
      setError(err.message)
    } finally {
      if (!requestSignal?.aborted) setLoading(false)
    }
  }

  useEffect(() => {
    const controller = new AbortController()
    loadOverview(controller.signal)
    return () => controller.abort()
  }, [])

  if (loading && !data) {
    return <div className="p-8 text-sm text-slate-500">Memuat intelijen dasbor...</div>
  }

  if (error) {
    return <div className="p-6 rounded-xl bg-red-50 border border-red-200 text-red-700 text-sm">{error}</div>
  }

  const kpis = data?.kpis || {}

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-extrabold text-slate-900 tracking-tight">Dasbor Intelijen Real-Time</h1>
          <p className="text-sm text-slate-500">
            Ringkasan klaster insiden semantik, sebaran geografis, eskalasi darurat, dan filter hoax.
          </p>
        </div>
        <button
          type="button"
          onClick={() => loadOverview()}
          className="inline-flex items-center gap-2 px-3.5 py-2 rounded-xl bg-white border border-slate-200 hover:bg-slate-50 text-xs font-semibold text-slate-700 shadow-2xs cursor-pointer self-start"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
          Segarkan Data
        </button>
      </div>

      {/* KPI Strip */}
      <section className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-5 gap-4">
        <div className="bg-white rounded-2xl p-4 border border-slate-200 shadow-2xs">
          <div className="flex items-center justify-between text-slate-500 text-xs font-semibold">
            <span>Total Laporan Masuk</span>
            <FileWarning className="w-4 h-4 text-sky-600" />
          </div>
          <div className="mt-2 text-3xl font-extrabold text-slate-900">{kpis.total_reports ?? 0}</div>
          <p className="text-xs text-slate-500 mt-1">{kpis.valid_reports ?? 0} valid · {kpis.total_actions ?? 0} tindakan</p>
        </div>

        <div className="bg-white rounded-2xl p-4 border border-slate-200 shadow-2xs">
          <div className="flex items-center justify-between text-slate-500 text-xs font-semibold">
            <span>Klaster Insiden Aktif</span>
            <Layers className="w-4 h-4 text-teal-600" />
          </div>
          <div className="mt-2 text-3xl font-extrabold text-teal-700">{kpis.active_incidents ?? 0}</div>
          <p className="text-xs text-slate-500 mt-1">Dari total {kpis.total_incidents ?? 0} klaster ({kpis.resolved_incidents ?? 0} selesai)</p>
        </div>

        <div className="bg-white rounded-2xl p-4 border border-slate-200 shadow-2xs">
          <div className="flex items-center justify-between text-slate-500 text-xs font-semibold">
            <span>Reduksi Kebisingan</span>
            <TrendingDown className="w-4 h-4 text-emerald-600" />
          </div>
          <div className="mt-2 text-3xl font-extrabold text-emerald-700">{kpis.redundancy_reduction_pct ?? 0}%</div>
          <p className="text-xs text-slate-500 mt-1">Efisiensi deduplikasi semantik</p>
        </div>

        <div className="bg-white rounded-2xl p-4 border border-red-200 bg-red-50/30 shadow-2xs">
          <div className="flex items-center justify-between text-red-700 text-xs font-semibold">
            <span>Eskalasi Kritis</span>
            <AlertTriangle className="w-4 h-4 text-red-600" />
          </div>
          <div className="mt-2 text-3xl font-extrabold text-red-600">{kpis.escalated_incidents ?? 0}</div>
          <p className="text-xs text-red-700/80 mt-1">Butuh koordinasi segera</p>
        </div>

        <div className="bg-white rounded-2xl p-4 border border-amber-200 bg-amber-50/30 shadow-2xs">
          <div className="flex items-center justify-between text-amber-800 text-xs font-semibold">
            <span>Terfilter Hoax</span>
            <ShieldAlert className="w-4 h-4 text-amber-600" />
          </div>
          <div className="mt-2 text-3xl font-extrabold text-amber-700">{kpis.hoax_filtered ?? 0}</div>
          <p className="text-xs text-amber-800/80 mt-1">Otomatis dipisahkan dari klaster</p>
        </div>
      </section>

      {/* Smart Escalation Banner */}
      {data?.escalation_alerts?.length > 0 && (
        <section className="bg-red-950 text-white rounded-2xl p-4 border border-red-800 shadow-sm">
          <div className="flex items-center justify-between gap-2 mb-3">
            <div className="flex items-center gap-2 text-sm font-bold text-red-200">
              <AlertTriangle className="w-4 h-4 text-red-400" />
              Notifikasi Cerdas — Insiden Eskalasi Aktif
            </div>
            <Link to="/incidents" className="text-xs font-semibold text-red-200 hover:text-white inline-flex items-center gap-1">
              Kelola Klaster <ArrowRight className="w-3.5 h-3.5" />
            </Link>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-2.5">
            {data.escalation_alerts.slice(0, 3).map((alert) => (
              <div key={alert.id} className="bg-red-900/50 border border-red-800/80 rounded-xl p-3">
                <div className="flex items-center justify-between gap-2">
                  <span className="font-mono text-[11px] font-bold text-red-200">{alert.code}</span>
                  <span className="text-[11px] font-semibold px-2 py-0.5 rounded-full bg-red-600 text-white">
                    {alert.report_count} laporan
                  </span>
                </div>
                <p className="text-xs font-bold text-white mt-1 line-clamp-1">{alert.title}</p>
                <p className="text-[11px] text-red-200/90 mt-1 line-clamp-2">{alert.reason}</p>
              </div>
            ))}
          </div>
        </section>
      )}

      {/* Map + Area Leaderboard */}
      <section className="grid grid-cols-1 xl:grid-cols-3 gap-6">
        <div className="xl:col-span-2 bg-white rounded-2xl border border-slate-200 p-5 shadow-2xs">
          <div className="flex items-center justify-between mb-3">
            <div>
              <h2 className="text-base font-bold text-slate-900">Peta Sebaran Insiden Real-Time</h2>
              <p className="text-xs text-slate-500">Ukuran lingkaran mencerminkan jumlah laporan warga yang tergabung dalam klaster.</p>
            </div>
            <span className="text-xs font-mono text-slate-500">{data?.map_points?.length || 0} titik aktif</span>
          </div>
          <IncidentMap points={data?.map_points || []} />
        </div>

        <div className="bg-white rounded-2xl border border-slate-200 p-5 shadow-2xs flex flex-col">
          <h2 className="text-base font-bold text-slate-900 mb-1">Papan Peringkat Hotspot Wilayah</h2>
          <p className="text-xs text-slate-500 mb-4">Area dengan konsentrasi laporan valid tertinggi.</p>
          <div className="space-y-3 flex-1">
            {(data?.area_ranking || []).map((item, idx) => {
              const maxVal = data.area_ranking[0]?.count || 1
              const pct = Math.round((item.count / maxVal) * 100)
              return (
                <div key={item.area}>
                  <div className="flex items-center justify-between text-xs mb-1">
                    <span className="font-semibold text-slate-800 inline-flex items-center gap-1.5 truncate">
                      <MapPin className="w-3.5 h-3.5 text-teal-600 shrink-0" />
                      {idx + 1}. {item.area}
                    </span>
                    <span className="font-mono font-bold text-slate-700 shrink-0">{item.count}</span>
                  </div>
                  <div className="w-full h-2 rounded-full bg-slate-100 overflow-hidden">
                    <div className="h-full rounded-full bg-teal-600" style={{ width: `${pct}%` }} />
                  </div>
                </div>
              )
            })}
          </div>
          <div className="mt-4 pt-3 border-t border-slate-100 flex items-center justify-between text-xs text-slate-500">
            <span className="inline-flex items-center gap-1">
              <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600" />
              Sentimen: {(data?.sentiment_breakdown || []).map((s) => `${s.sentiment} (${s.count})`).join(' · ')}
            </span>
          </div>
        </div>
      </section>

      {/* Trend & Category Charts */}
      <section className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white rounded-2xl border border-slate-200 p-5 shadow-2xs">
          <h2 className="text-base font-bold text-slate-900 mb-1">Tren Laporan Masuk per Tanggal</h2>
          <p className="text-xs text-slate-500 mb-4">Perbandingan volume laporan valid terhadap laporan terfilter hoax.</p>
          <TrendChart data={data?.trend_series || []} />
        </div>

        <div className="bg-white rounded-2xl border border-slate-200 p-5 shadow-2xs">
          <h2 className="text-base font-bold text-slate-900 mb-1">Distribusi Topik / Kategori Insiden</h2>
          <p className="text-xs text-slate-500 mb-4">Klasifikasi otomatis dari mesin NLP 5W+1H.</p>
          <CategoryRankingChart data={data?.category_ranking || []} />
        </div>
      </section>
    </div>
  )
}
