import { useEffect, useRef, useState } from 'react'
import { useMap, CircleMarker, Popup } from 'react-leaflet'
import L from 'leaflet'
import { getEnhancedMap } from '../api/client.js'
import { interpolateRGB, pollutantColor, PM25_MAX, PM10_MAX } from '../lib/pm25.js'

function renderGridToCanvas(grid, type, showConf) {
  const data = grid[type]
  const conf = grid.confidence
  if (!data?.length) return null

  const max   = type === 'pm10' ? PM10_MAX : PM25_MAX
  const rows  = data.length
  const cols  = data[0].length
  const canvas = document.createElement('canvas')
  canvas.width  = cols
  canvas.height = rows
  const ctx = canvas.getContext('2d')

  for (let row = 0; row < rows; row++) {
    for (let col = 0; col < cols; col++) {
      const val = data[row][col]
      const c   = conf[row][col]
      const y   = rows - 1 - row  // Leaflet Y=0 → top, siatka lat_min → bottom
      const [r, g, b] = interpolateRGB(val / max)
      const a = (showConf ? 0.65 * (0.3 + 0.7 * c) : 0.65)
      ctx.fillStyle = `rgba(${r},${g},${b},${a})`
      ctx.fillRect(col, y, 1, 1)
    }
  }
  return canvas
}

// ─── Główny komponent warstwy ──────────────────────────────────────────────────

export function EnhanceLayer() {
  const map = useMap()
  const overlayRef  = useRef(null)
  const [gridData, setGridData]   = useState(null)
  const [pollutant, setPollutant] = useState('pm25')

  useEffect(() => {
    getEnhancedMap({ rows: 40, cols: 50, pollutant: 'both' })
      .then(res => setGridData(res.data))
      .catch(e => console.error('EnhanceLayer: błąd pobierania', e))
  }, [])

  // Przerysuj overlay gdy zmieniają się dane lub wybrany pyłek — bez nowego API call
  useEffect(() => {
    if (!gridData || !map) return

    const canvas = renderGridToCanvas(gridData, pollutant, true)
    if (!canvas) return

    const { bbox } = gridData
    const bounds = L.latLngBounds([bbox.lat_min, bbox.lon_min], [bbox.lat_max, bbox.lon_max])

    if (overlayRef.current) map.removeLayer(overlayRef.current)
    const overlay = L.imageOverlay(canvas.toDataURL('image/png'), bounds, { opacity: 0.72, zIndex: 300 })
    overlay.addTo(map)
    overlayRef.current = overlay

    return () => { if (overlayRef.current) map.removeLayer(overlayRef.current) }
  }, [gridData, pollutant, map])

  if (!gridData) return null

  return (
    <>
      {/* Toggle PM2.5 / PM10 */}
      <div style={{
        position: 'absolute', top: 10, left: 50, zIndex: 1001,
        display: 'flex', borderRadius: 8, overflow: 'hidden',
        border: '1px solid #30363d', boxShadow: '0 2px 8px rgba(0,0,0,0.5)',
      }}>
        {['pm25', 'pm10'].map(p => (
          <button
            key={p}
            onClick={() => setPollutant(p)}
            style={{
              padding: '5px 12px', fontSize: 11, fontWeight: 600, cursor: 'pointer',
              background: pollutant === p ? '#1f6feb' : 'rgba(13,17,23,0.88)',
              color: pollutant === p ? '#fff' : '#8b949e',
              border: 'none', letterSpacing: 0.5,
              transition: 'all 0.15s',
            }}
          >
            {p === 'pm25' ? 'PM2.5' : 'PM10'}
          </button>
        ))}
      </div>

      {/* Markery stacji pomiarowych GIOŚ */}
      {gridData.stations?.map((s, i) => (
        <CircleMarker
          key={`es-${i}`}
          center={[s.lat, s.lon]}
          radius={7}
          pathOptions={{
            color: '#fff',
            fillColor: pollutantColor(s[pollutant], pollutant),
            fillOpacity: 1,
            weight: 2.5,
          }}
        >
          <Popup>
            <div style={{ minWidth: 160 }}>
              <b style={{ fontSize: 13 }}>{s.name}</b>
              <div style={{ color: '#555', fontSize: 11, marginBottom: 4 }}>Stacja GIOŚ · {s.source}</div>
              <div>PM2.5: <b style={{ color: pollutantColor(s.pm25, 'pm25') }}>
                {s.pm25 != null ? `${Number(s.pm25).toFixed(1)} µg/m³` : 'brak'}
              </b></div>
              <div>PM10: <b style={{ color: pollutantColor(s.pm10, 'pm10') }}>
                {s.pm10 != null ? `${Number(s.pm10).toFixed(1)} µg/m³` : 'brak'}
              </b></div>
            </div>
          </Popup>
        </CircleMarker>
      ))}
    </>
  )
}
