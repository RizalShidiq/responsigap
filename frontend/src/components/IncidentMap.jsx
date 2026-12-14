import { useEffect, useRef } from 'react'
import L from 'leaflet'

const SEVERITY_COLORS = {
  Kritis: '#dc2626',
  Tinggi: '#ea580c',
  Sedang: '#2563eb',
  Rendah: '#10b981',
}

function buildPopupElement(pt, color) {
  const root = document.createElement('div')
  root.style.minWidth = '210px'
  root.style.fontFamily = 'Inter, sans-serif'

  const header = document.createElement('div')
  header.style.display = 'flex'
  header.style.alignItems = 'center'
  header.style.justifyContent = 'space-between'
  header.style.gap = '8px'
  header.style.marginBottom = '4px'

  const codeEl = document.createElement('span')
  codeEl.style.fontFamily = 'JetBrains Mono, monospace'
  codeEl.style.fontSize = '11px'
  codeEl.style.fontWeight = '700'
  codeEl.style.color = '#334155'
  codeEl.textContent = pt.code || ''

  const sevEl = document.createElement('span')
  sevEl.style.fontSize = '11px'
  sevEl.style.fontWeight = '600'
  sevEl.style.padding = '2px 8px'
  sevEl.style.borderRadius = '999px'
  sevEl.style.background = `${color}22`
  sevEl.style.color = color
  sevEl.textContent = pt.severity || ''

  header.append(codeEl, sevEl)

  const titleEl = document.createElement('div')
  titleEl.style.fontWeight = '700'
  titleEl.style.fontSize = '13px'
  titleEl.style.color = '#0f172a'
  titleEl.style.marginBottom = '4px'
  titleEl.textContent = pt.title || ''

  const metaEl = document.createElement('div')
  metaEl.style.fontSize = '12px'
  metaEl.style.color = '#475569'
  metaEl.style.marginBottom = '6px'

  const rows = [
    ['Kategori:', pt.category || '-'],
    ['Area:', pt.area_name || '-'],
    ['Volume:', `${pt.report_count ?? 0} laporan tergabung`],
    ['Status:', pt.status || '-'],
  ]
  rows.forEach(([label, val], idx) => {
    const strong = document.createElement('strong')
    strong.textContent = `${label} `
    metaEl.append(strong, document.createTextNode(String(val)))
    if (idx < rows.length - 1) metaEl.append(document.createElement('br'))
  })

  root.append(header, titleEl, metaEl)
  return root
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

      marker.bindPopup(buildPopupElement(pt, color))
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
