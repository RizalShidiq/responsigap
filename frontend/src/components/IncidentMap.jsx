import { useEffect, useRef } from 'react'
import L from 'leaflet'

const SEVERITY_COLORS = {
  Kritis: '#dc2626',
  Tinggi: '#ea580c',
  Sedang: '#2563eb',
  Rendah: '#10b981',
}

export default function IncidentMap({ points = [], onSelectIncident }) {
  const containerRef = useRef(null)
  const mapRef = useRef(null)
  const layerRef = useRef(null)

  useEffect(() => {
    if (!containerRef.current || mapRef.current) return

    const map = L.map(containerRef.current, {
      center: [-6.85, 107.6],
      zoom: 8,
      scrollWheelZoom: true,
    })

    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
      attribution: '&copy; OpenStreetMap contributors',
      maxZoom: 18,
    }).addTo(map)

    layerRef.current = L.layerGroup().addTo(map)
    mapRef.current = map

    return () => {
      map.remove()
      mapRef.current = null
      layerRef.current = null
    }
  }, [])

  useEffect(() => {
    const map = mapRef.current
    const layer = layerRef.current
    if (!map || !layer) return

    layer.clearLayers()
    const coords = []

    points.forEach((pt) => {
      if (pt.latitude == null || pt.longitude == null) return
      const color = SEVERITY_COLORS[pt.severity] || '#2563eb'
      const radius = Math.min(24, 9 + (pt.report_count || 1) * 3)

      const marker = L.circleMarker([pt.latitude, pt.longitude], {
        radius,
        fillColor: color,
        color: '#ffffff',
        weight: 2,
        opacity: 1,
        fillOpacity: pt.status === 'Selesai' ? 0.45 : 0.85,
      })

      const popupHtml = `
        <div style="min-width:210px;font-family:Inter,sans-serif">
          <div style="display:flex;align-items:center;justify-content:space-between;gap:8px;margin-bottom:4px">
            <span style="font-family:JetBrains Mono,monospace;font-size:11px;font-weight:700;color:#334155">${pt.code}</span>
            <span style="font-size:11px;font-weight:600;padding:2px 8px;border-radius:999px;background:${color}22;color:${color}">${pt.severity}</span>
          </div>
          <div style="font-weight:700;font-size:13px;color:#0f172a;margin-bottom:4px">${pt.title}</div>
          <div style="font-size:12px;color:#475569;margin-bottom:6px">
            <strong>Kategori:</strong> ${pt.category}<br/>
            <strong>Area:</strong> ${pt.area_name}<br/>
            <strong>Volume:</strong> ${pt.report_count} laporan tergabung<br/>
            <strong>Status:</strong> ${pt.status}
          </div>
        </div>
      `
      marker.bindPopup(popupHtml)
      if (onSelectIncident) {
        marker.on('click', () => onSelectIncident(pt))
      }
      marker.addTo(layer)
      coords.push([pt.latitude, pt.longitude])
    })

    if (coords.length > 0) {
      map.fitBounds(L.latLngBounds(coords), { padding: [36, 36], maxZoom: 11 })
    }
  }, [points, onSelectIncident])

  return (
    <div className="relative rounded-xl overflow-hidden border border-slate-200 bg-slate-100">
      <div ref={containerRef} className="w-full h-[380px]" />
      <div className="absolute bottom-3 left-3 z-[400] bg-white/95 backdrop-blur px-3 py-2 rounded-lg shadow border border-slate-200 flex flex-wrap gap-3 text-xs font-medium text-slate-700">
        <span className="inline-flex items-center gap-1.5">
          <span className="w-2.5 h-2.5 rounded-full bg-red-600" /> Kritis
        </span>
        <span className="inline-flex items-center gap-1.5">
          <span className="w-2.5 h-2.5 rounded-full bg-orange-600" /> Tinggi
        </span>
        <span className="inline-flex items-center gap-1.5">
          <span className="w-2.5 h-2.5 rounded-full bg-blue-600" /> Sedang
        </span>
        <span className="inline-flex items-center gap-1.5">
          <span className="w-2.5 h-2.5 rounded-full bg-emerald-500" /> Rendah
        </span>
      </div>
    </div>
  )
}
