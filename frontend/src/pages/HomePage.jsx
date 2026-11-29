import { useState, useEffect, useRef, useCallback } from 'react'
import {
  MapContainer, TileLayer, Marker, CircleMarker, Popup, useMapEvents,
} from 'react-leaflet'
import L from 'leaflet'
import {
  LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ReferenceLine, ResponsiveContainer,
} from 'recharts'
import { MapPin, Thermometer, Wind, Droplets, BarChart2 } from 'lucide-react'
import { EnhanceLayer } from '../components/EnhanceLayer.jsx'
import AQIGauge from '../components/AQIGauge.jsx'
import { useAirQuality } from '../hooks/useAirQuality.js'
import { pm25Color, pm25Label, getSectionBg, pollutantColor } from '../lib/pm25.js'
import { getWeeklyComparison } from '../api/client.js'
import 'leaflet/dist/leaflet.css'

delete L.Icon.Default.prototype._getIconUrl
L.Icon.Default.mergeOptions({
  iconRetinaUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon-2x.png',
  iconUrl:       'https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon.png',
  shadowUrl:     'https://unpkg.com/leaflet@1.9.4/dist/images/marker-shadow.png',
})

const NS = [49.6247, 20.7122]
// WHO 24-h guidelines
const WHO_PM25 = 15
const WHO_PM10 = 45

function createSensorIcon(color, shape) {
  const isSquare = shape === 'square'
  const size = isSquare ? 16 : 10
  return L.divIcon({
    html: `<div style="
      width:${size}px; height:${size}px;
      background:${color};
      border:2px solid rgba(255,255,255,0.75);
      border-radius:${isSquare ? '3px' : '50%'};
      box-shadow:0 0 6px ${color}99;
    "></div>`,
    className: '',
    iconSize: [size, size],
    iconAnchor: [size / 2, size / 2],
    popupAnchor: [0, -size / 2],
  })
}

function SensorMarker({ sensor }) {
  const color = pm25Color(sensor.pm25)
  const isOfficial = sensor.source === 'gios' || sensor.source === 'aqicn'
  const icon = createSensorIcon(color, isOfficial ? 'square' : 'circle')
  const label = sensor.source === 'gios' ? 'GIOŚ'
    : sensor.source === 'aqicn' ? 'AQICN/WAQI'
    : 'Airly'

  return (
    <Marker position={[sensor.lat, sensor.lon]} icon={icon}>
      <Popup>
        <b style={{ fontSize: 13 }}>{sensor.name || sensor.address || 'Czujnik'}</b>
        <div style={{ color: '#888', fontSize: 11, marginBottom: 4 }}>{label}</div>
        <hr style={{ margin: '4px 0' }} />
        <div>PM2.5: <b style={{ color }}>{sensor.pm25 != null ? sensor.pm25.toFixed(1) + ' µg/m³' : '—'}</b></div>
        {sensor.pm10 != null && <div style={{ fontSize: 11 }}>PM10: {sensor.pm10.toFixed(1)} µg/m³</div>}
        <div style={{ color, fontSize: 11, marginTop: 2 }}>{pm25Label(sensor.pm25)}</div>
      </Popup>
    </Marker>
  )
}

function ClickHandler({ onPick }) {
  useMapEvents({ click: e => onPick([e.latlng.lat, e.latlng.lng]) })
  return null
}

function MapView({ sensors, picked, onPick }) {
  return (
    <MapContainer center={NS} zoom={13} scrollWheelZoom={false} style={{ height: '100%', width: '100%' }}>
      <TileLayer url="https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png" attribution="&copy; CARTO" />
      <ClickHandler onPick={onPick} />
      <EnhanceLayer />
      {sensors.map((s, i) => <SensorMarker key={`${s.source}_${s.id ?? i}`} sensor={s} />)}
      {picked && (
        <CircleMarker center={picked} radius={8}
          pathOptions={{ color: '#58a6ff', fillColor: '#58a6ff', fillOpacity: 0.8, weight: 3 }} />
      )}
    </MapContainer>
  )
}

// ── Papierosy ──────────────────────────────────────────────────────────────────
function CSSCigarette({ partial = 1.0 }) {
  return (
    <div style={{
      display: 'inline-flex', alignItems: 'center',
      height: '14px', margin: '4px 6px',
      opacity: partial, transform: 'scale(1.2)',
    }}>
      <div style={{ width: '12px', height: '8px', background: '#e08214', borderRadius: '2px 0 0 2px', border: '1px solid rgba(255,255,255,0.1)' }} />
      <div style={{ width: '32px', height: '8px', background: '#f8f9fa', border: '1px solid rgba(0,0,0,0.15)', borderLeft: 'none' }} />
      <div style={{ width: '3px', height: '8px', background: '#ff3f00', borderRadius: '0 2px 2px 0', boxShadow: '0 0 6px #ff3f00' }} />
    </div>
  )
}

function CSSCigarettePack() {
  return (
    <div style={{
      width: '75px', height: '110px',
      background: 'linear-gradient(135deg, #a71d2a 0%, #76141c 100%)',
      borderRadius: '8px', border: '2px solid rgba(255,255,255,0.2)',
      boxShadow: '0 8px 24px rgba(0,0,0,0.6), inset 0 2px 4px rgba(255,255,255,0.2)',
      position: 'relative', display: 'flex', flexDirection: 'column',
      justifyContent: 'space-between', padding: '8px', boxSizing: 'border-box', margin: '8px',
    }}>
      <div style={{ position: 'absolute', top: 0, left: 0, right: 0, height: '35%', background: 'linear-gradient(180deg, rgba(255,255,255,0.15) 0%, rgba(255,255,255,0) 100%)', borderRadius: '6px 6px 0 0', pointerEvents: 'none' }} />
      <div style={{ background: '#ffffff', color: '#000000', fontSize: '8px', fontWeight: 'bold', textAlign: 'center', padding: '2px 4px', borderRadius: '3px', lineHeight: 1.1, textTransform: 'uppercase' }}>SMOG</div>
      <div style={{ textAlign: 'center', fontSize: '11px', fontWeight: '900', letterSpacing: '1px', color: '#fff', textShadow: '0 2px 4px rgba(0,0,0,0.4)' }}>SMOG<br/>PACK</div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', fontSize: '7px', color: 'rgba(255,255,255,0.6)' }}>
        <span>20 szt.</span><span>PM2.5</span>
      </div>
    </div>
  )
}

function CigarettesWidget({ pm25 }) {
  if (pm25 == null) return null
  const daily = pm25 / 22
  const fullPacks = Math.floor(daily / 20)
  const remaining = daily % 20
  const fullCigarettes = Math.floor(remaining)
  const partial = remaining % 1

  return (
    <div style={{
      background: 'rgba(33, 38, 45, 0.4)', backdropFilter: 'blur(12px)',
      borderRadius: 16, padding: '16px 20px',
      border: '1px solid rgba(88, 166, 255, 0.2)',
      boxShadow: '0 8px 32px rgba(0, 0, 0, 0.4)',
      flex: 1, minWidth: '240px', maxWidth: '420px',
      display: 'flex', flexDirection: 'column', gap: '10px',
    }}>
      <div style={{ fontSize: 11, color: '#8b949e', fontWeight: 'bold' }}>
        🚬 Ekwiwalent Papierosowy (Berkeley Earth)
      </div>
      <div style={{
        display: 'flex', alignItems: 'center', justifyContent: 'center',
        flexWrap: 'wrap', gap: '8px', padding: '6px 0', minHeight: '90px',
      }}>
        {Array.from({ length: fullPacks }).map((_, i) => <CSSCigarettePack key={`pack_${i}`} />)}
        <div style={{ display: 'flex', flexWrap: 'wrap', justifyContent: 'center', maxWidth: '220px' }}>
          {Array.from({ length: fullCigarettes }).map((_, i) => <CSSCigarette key={`cig_${i}`} />)}
          {partial > 0.05 && <CSSCigarette partial={partial} />}
        </div>
        {daily === 0 && <div style={{ color: '#3fb950', fontSize: 13, fontWeight: 'bold' }}>Brak obciążenia papierosowego!</div>}
      </div>
      <div style={{ textAlign: 'center' }}>
        <div style={{ fontSize: '20px', fontWeight: '900', color: pm25Color(pm25), lineHeight: '1.2' }}>
          {daily.toFixed(1)} papierosa / dobę
        </div>
        <div style={{ fontSize: '10px', color: '#8b949e', marginTop: '4px' }}>
          Ekwiwalent toksyn wprowadzanych do płuc przy obecnym stężeniu PM2.5.
        </div>
      </div>
    </div>
  )
}

function CancerStatisticWidget() {
  return (
    <div style={{
      background: 'rgba(33, 38, 45, 0.4)', backdropFilter: 'blur(12px)',
      borderRadius: 16, padding: '16px 20px',
      border: '1px solid rgba(248, 81, 73, 0.25)',
      boxShadow: '0 8px 32px rgba(0, 0, 0, 0.4)',
      flex: 1, minWidth: '240px', maxWidth: '420px',
      display: 'flex', flexDirection: 'column', gap: '10px',
    }}>
      <div style={{ display: 'flex', alignItems: 'center', gap: '8px', fontSize: '11px', color: '#f85149', fontWeight: 'bold', textTransform: 'uppercase', letterSpacing: '1px' }}>
        ⚠️ Zagrożenie Życia i Zdrowia
      </div>
      <div>
        <div style={{ fontSize: '32px', fontWeight: '900', color: '#ff5c5c', lineHeight: '1', display: 'flex', alignItems: 'baseline', gap: '6px' }}>
          ~137 <span style={{ fontSize: '16px', fontWeight: 'normal', color: '#8b949e' }}>osób / dobę</span>
        </div>
        <div style={{ fontSize: '12px', color: '#c9d1d9', marginTop: '6px', fontWeight: '500' }}>
          umiera w Polsce z powodu chorób wywołanych smogiem.
        </div>
      </div>
      <hr style={{ border: 'none', borderTop: '1px solid rgba(48, 54, 61, 0.6)' }} />
      <div style={{ fontSize: '11px', color: '#8b949e', lineHeight: '1.4' }}>
        Rocznie ponad <b>50 000 przedwczesnych zgonów</b>. Nowotwory płuc, udary, POChP, zawały. Kotliny górskie jak sądecka — szczególnie narażone przez inwersję termiczną.
      </div>
    </div>
  )
}

// ── Wykres tygodniowy ──────────────────────────────────────────────────────────
const DAY_LABELS = ['Pon', 'Wt', 'Śr', 'Czw', 'Pt', 'Sob', 'Nie']

const POLLUTANT_CFG = {
  pm25: { key: 'pm25', label: 'PM2.5', whoNorm: WHO_PM25, whoLabel: 'WHO 15', color: '#58a6ff' },
  pm10: { key: 'pm10', label: 'PM10',  whoNorm: WHO_PM10, whoLabel: 'WHO 45', color: '#3fb950' },
}

function WeeklyComparisonChart() {
  const [yearOffset, setYearOffset] = useState(5)
  const [data, setData]             = useState(null)
  const [loading, setLoading]       = useState(false)
  const [pollutant, setPollutant]   = useState('pm25')

  const load = useCallback(async () => {
    setLoading(true)
    try {
      const res = await getWeeklyComparison({ year_offset: yearOffset })
      setData(res.data)
    } catch (e) {
      console.error('weekly-comparison error', e)
    } finally {
      setLoading(false)
    }
  }, [yearOffset])

  useEffect(() => { load() }, [load])

  const cfg = POLLUTANT_CFG[pollutant]

  const chartData = (() => {
    if (!data) return []
    const map = {}
    for (const p of data.current_week ?? []) {
      const h = p.hour_offset
      if (!map[h]) map[h] = { hour: h }
      const v = p[cfg.key]
      map[h].current = v != null ? Number(Number(v).toFixed(1)) : null
    }
    for (const p of data.historical_week ?? []) {
      const h = p.hour_offset
      if (!map[h]) map[h] = { hour: h }
      const v = p[cfg.key]
      map[h].historical = v != null ? Number(Number(v).toFixed(1)) : null
    }
    return Object.values(map).sort((a, b) => a.hour - b.hour)
  })()

  const tickFormatter = (h) => {
    const day = Math.floor(h / 24)
    if (h % 24 === 0) return DAY_LABELS[day % 7] ?? `D${day}`
    return ''
  }

  return (
    <div style={{
      background: 'rgba(33, 38, 45, 0.4)', backdropFilter: 'blur(12px)',
      borderRadius: 16, padding: '20px 24px',
      border: '1px solid rgba(88, 166, 255, 0.25)',
      boxShadow: '0 8px 32px rgba(0, 0, 0, 0.4)',
      width: '100%', display: 'flex', flexDirection: 'column', gap: '16px',
    }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 10 }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
          <span style={{ fontSize: 13, color: '#58a6ff', fontWeight: 'bold' }}>
            📊 {cfg.label} — ostatni tydzień vs {data?.historical_year ?? `${new Date().getFullYear() - yearOffset}`} r.
          </span>
          {/* Toggle PM2.5 / PM10 */}
          <div style={{ display: 'flex', borderRadius: 6, overflow: 'hidden', border: '1px solid #30363d' }}>
            {['pm25', 'pm10'].map(p => (
              <button key={p} onClick={() => setPollutant(p)} style={{
                padding: '3px 10px', fontSize: 11, fontWeight: 600, cursor: 'pointer', border: 'none',
                background: pollutant === p ? '#1f6feb' : 'rgba(13,17,23,0.88)',
                color: pollutant === p ? '#fff' : '#8b949e',
                transition: 'all 0.15s',
              }}>
                {p === 'pm25' ? 'PM2.5' : 'PM10'}
              </button>
            ))}
          </div>
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
          <span style={{ fontSize: 11, color: '#8b949e' }}>Lata wstecz:</span>
          <input
            type="range" min="1" max="20" value={yearOffset}
            onChange={(e) => setYearOffset(parseInt(e.target.value))}
            style={{ width: '100px', cursor: 'pointer' }}
          />
          <span style={{ fontSize: 12, fontWeight: 'bold', color: '#58a6ff', width: '40px' }}>{yearOffset} lat</span>
        </div>
      </div>

      {data?.historical_source === 'cams' && (
        <div style={{ fontSize: 10, color: '#8b949e', fontStyle: 'italic' }}>
          * dane historyczne: Open-Meteo CAMS reanalysis (rzeczywiste dane modelowe — brak lokalnych pomiarów GIOŚ dla tego okresu)
        </div>
      )}

      {loading && (
        <div style={{ textAlign: 'center', fontSize: 12, color: '#8b949e', padding: '30px' }}>
          Ładowanie danych… 🌀
        </div>
      )}

      {!loading && chartData.length > 0 && (
        <ResponsiveContainer width="100%" height={220}>
          <LineChart data={chartData} margin={{ top: 4, right: 8, left: 0, bottom: 0 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#30363d" />
            <XAxis dataKey="hour" tickFormatter={tickFormatter} tick={{ fill: '#8b949e', fontSize: 10 }} interval={5} />
            <YAxis tick={{ fill: '#8b949e', fontSize: 10 }} unit=" µg" width={45} />
            <Tooltip
              contentStyle={{ background: '#161b22', border: '1px solid #30363d', borderRadius: 8, fontSize: 11 }}
              labelFormatter={(h) => `Godzina ${h} (dzień ${Math.floor(h / 24) + 1})`}
              formatter={(v, name) => [v != null ? `${v} µg/m³` : 'brak', name === 'current' ? 'Ostatni tydzień' : `${data?.historical_year} r.`]}
            />
            <Legend
              formatter={(v) => v === 'current' ? 'Ostatni tydzień' : `${data?.historical_year ?? ''} r.`}
              wrapperStyle={{ fontSize: 11, color: '#8b949e' }}
            />
            <ReferenceLine y={cfg.whoNorm} stroke="#ff7e00" strokeDasharray="4 2" label={{ value: cfg.whoLabel, fill: '#ff7e00', fontSize: 9, position: 'right' }} />
            <Line type="monotone" dataKey="current"    stroke={cfg.color}  dot={false} strokeWidth={2} connectNulls />
            <Line type="monotone" dataKey="historical" stroke="#f0a030" dot={false} strokeWidth={2} strokeDasharray="5 3" connectNulls />
          </LineChart>
        </ResponsiveContainer>
      )}

      {!loading && chartData.length === 0 && (
        <div style={{ textAlign: 'center', fontSize: 12, color: '#8b949e', padding: '20px' }}>
          Brak danych pomiarowych dla wybranego okresu.
        </div>
      )}
    </div>
  )
}

// ── Skeleton placeholdery ─────────────────────────────────────────────────────
const skeletonBase = {
  background: 'linear-gradient(90deg, #21262d 25%, #2d333b 50%, #21262d 75%)',
  backgroundSize: '200% 100%',
  animation: 'skeleton-shimmer 1.5s infinite',
  borderRadius: 8,
}

const skeletonStyle = (w, h, extra = {}) => ({ ...skeletonBase, width: w, height: h, ...extra })

function SkeletonGauge() {
  return (
    <div style={{ textAlign: 'center', padding: 8 }}>
      <div style={skeletonStyle(140, 140, { borderRadius: '50%', margin: '0 auto' })} />
      <div style={{ ...skeletonStyle(80, 12, { borderRadius: 6 }), margin: '10px auto 4px' }} />
      <div style={{ ...skeletonStyle(60, 10, { borderRadius: 6 }), margin: '0 auto' }} />
    </div>
  )
}

function SkeletonSegment1() {
  return (
    <div style={{ maxWidth: 900, width: '100%', margin: '0 auto', display: 'flex', flexDirection: 'column', gap: 12 }}>
      <style>{`@keyframes skeleton-shimmer { 0%{background-position:200% 0} 100%{background-position:-200% 0} }`}</style>
      <div style={skeletonStyle(200, 18, { borderRadius: 6 })} />
      <div style={{ display: 'flex', gap: 12, justifyContent: 'center' }}>
        <SkeletonGauge />
        <SkeletonGauge />
      </div>
      <div style={{ display: 'flex', gap: 8 }}>
        <div style={skeletonStyle('50%', 52)} />
        <div style={skeletonStyle('50%', 52)} />
      </div>
      <div style={{ display: 'flex', gap: 12, flexWrap: 'wrap' }}>
        <div style={skeletonStyle('45%', 160, { minWidth: 240, flex: 1 })} />
        <div style={skeletonStyle('45%', 160, { minWidth: 240, flex: 1 })} />
      </div>
    </div>
  )
}

function SkeletonChart() {
  return (
    <div style={{ maxWidth: 900, width: '100%', margin: '0 auto', display: 'flex', flexDirection: 'column', gap: 16 }}>
      <div style={{ textAlign: 'center' }}>
        <div style={{ ...skeletonStyle(260, 22, { borderRadius: 6 }), margin: '0 auto 8px' }} />
        <div style={{ ...skeletonStyle(380, 13, { borderRadius: 6 }), margin: '0 auto' }} />
      </div>
      <div style={skeletonStyle('100%', 280)} />
    </div>
  )
}

// ── Legenda mapy ───────────────────────────────────────────────────────────────
function MapLegend() {
  const stops = [0, 0.25, 0.5, 0.75, 1].map(t => pollutantColor(t * 50, 'pm25')).join(', ')
  return (
    <div style={{
      position: 'absolute', bottom: 10, right: 10, zIndex: 1000,
      background: 'rgba(22,27,34,0.93)', borderRadius: 8, padding: '8px 10px',
      border: '1px solid #30363d', fontSize: 10, minWidth: 110,
    }}>
      <div style={{ color: '#8b949e', marginBottom: 5, fontWeight: 600, letterSpacing: 0.5 }}>PM2.5 µg/m³</div>
      <div style={{ height: 10, borderRadius: 4, background: `linear-gradient(to right, ${stops})`, marginBottom: 3 }} />
      <div style={{ display: 'flex', justifyContent: 'space-between', color: '#8b949e', marginBottom: 8 }}>
        <span>0</span><span>25</span><span>50+</span>
      </div>
      <div style={{ borderTop: '1px solid #30363d', paddingTop: 6, display: 'flex', flexDirection: 'column', gap: 3 }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 5 }}>
          <span style={{ width: 10, height: 10, borderRadius: 2, background: '#58a6ff', border: '1.5px solid rgba(255,255,255,0.5)', flexShrink: 0 }} />
          <span style={{ color: '#8b949e' }}>GIOŚ / AQICN</span>
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: 5 }}>
          <span style={{ width: 8, height: 8, borderRadius: '50%', background: '#58a6ff', border: '1.5px solid rgba(255,255,255,0.5)', flexShrink: 0 }} />
          <span style={{ color: '#8b949e' }}>Airly</span>
        </div>
      </div>
    </div>
  )
}

// ── Główna strona ──────────────────────────────────────────────────────────────
const WEATHER_METRICS = [
  { k: 'temperature', Icon: Thermometer, unit: '°C',  label: 'Temperatura' },
  { k: 'windspeed',   Icon: Wind,        unit: ' m/s', label: 'Wiatr'      },
  { k: 'humidity',    Icon: Droplets,    unit: '%',   label: 'Wilgotność'  },
  { k: 'pressure',    Icon: BarChart2,   unit: ' hPa', label: 'Ciśnienie'  },
]

function WeatherDetails({ weather }) {
  if (!weather?.length) return null
  const now = weather[0]
  return (
    <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap', justifyContent: 'center' }}>
      {WEATHER_METRICS.map(({ k, Icon, unit, label }) => (
        <div key={k} style={{
          background: 'rgba(33,38,45,0.4)', backdropFilter: 'blur(12px)',
          borderRadius: 10, padding: '8px 12px',
          border: '1px solid #30363d',
          fontSize: 12, flex: '1 1 70px', textAlign: 'center',
        }}>
          <Icon size={16} color="#8b949e" style={{ marginBottom: 4 }} />
          <div style={{ fontWeight: 700, color: '#e8eaf0' }}>
            {now[k] != null ? `${now[k]}${unit}` : '—'}
          </div>
          <div style={{ fontSize: 10, color: '#8b949e', marginTop: 2 }}>{label}</div>
        </div>
      ))}
    </div>
  )
}

export default function HomePage({ onPm25 }) {
  const { current, weather, sensors, loading } = useAirQuality(onPm25)

  const [picked, setPicked] = useState(null)
  const scrollContainerRef  = useRef(null)

  useEffect(() => {
    const origBodyOver = document.body.style.overflow
    const origHtmlOver = document.documentElement.style.overflow
    document.body.style.overflow = 'hidden'
    document.documentElement.style.overflow = 'hidden'
    return () => {
      document.body.style.overflow = origBodyOver
      document.documentElement.style.overflow = origHtmlOver
    }
  }, [])

  useEffect(() => {
    const handleKeyDown = (e) => {
      if (!scrollContainerRef.current) return
      if (['INPUT', 'TEXTAREA', 'SELECT'].includes(document.activeElement?.tagName) || document.activeElement?.isContentEditable) return
      if (e.key !== 'ArrowDown' && e.key !== 'ArrowUp') return
      e.preventDefault()
      const container = scrollContainerRef.current
      const currentIndex = Math.round(container.scrollTop / container.clientHeight)
      const nextIndex = e.key === 'ArrowDown'
        ? Math.min(currentIndex + 1, 2)
        : Math.max(currentIndex - 1, 0)
      container.scrollTo({ top: nextIndex * container.clientHeight, behavior: 'smooth' })
    }
    window.addEventListener('keydown', handleKeyDown)
    return () => window.removeEventListener('keydown', handleKeyDown)
  }, [])

  const pm25 = current?.pm25_display
  const pm10 = current?.pm10_display
  const cls  = current?.classification

  const scrollContainerStyle = {
    height: 'var(--content-height)',
    overflowY: 'scroll',
    scrollSnapType: 'y mandatory',
    scrollBehavior: 'smooth',
  }

  const segmentStyle = {
    height: 'var(--content-height)',
    scrollSnapAlign: 'start',
    scrollSnapStop: 'always',
    display: 'flex',
    flexDirection: 'column',
    justifyContent: 'flex-start',
    padding: '24px 20px',
    boxSizing: 'border-box',
    position: 'relative',
    overflowY: 'auto',
  }

  return (
    <div style={{ background: '#0f1117', minHeight: '100%' }}>
      <div style={scrollContainerStyle} ref={scrollContainerRef} className="no-scrollbar">

        {/* Segment 1: Live Monitor */}
        <section style={{ ...segmentStyle, background: loading ? '#0f1117' : getSectionBg(pm25), transition: 'background 1s ease', overflow: 'hidden' }}>
          {loading ? <SkeletonSegment1 /> : (
            <div style={{ maxWidth: 900, width: '100%', margin: '0 auto', display: 'flex', flexDirection: 'column', gap: 12 }}>

              <div style={{ display: 'flex', alignItems: 'center', gap: 4, fontSize: 12, color: '#8b949e' }}>
                <MapPin size={12} /> Nowy Sącz, Małopolska
                <span style={{ marginLeft: 8, fontSize: 16, fontWeight: 700, color: '#e8eaf0' }}>
                  {cls?.level ?? '—'}
                </span>
              </div>

              <div style={{ display: 'flex', gap: 12, justifyContent: 'center' }}>
                <AQIGauge value={pm25} label="PM2.5" type="pm25" norm={WHO_PM25} />
                <AQIGauge value={pm10} label="PM10"  type="pm10" norm={WHO_PM10} />
              </div>

              {/* Szczegóły pogody */}
              <WeatherDetails weather={weather} />

              {/* Papierosy + zgony */}
              <div style={{ display: 'flex', gap: 12, flexWrap: 'wrap', justifyContent: 'center' }}>
                <CigarettesWidget pm25={pm25} />
                <CancerStatisticWidget />
              </div>
            </div>
          )}
        </section>

        {/* Segment 2: Tygodniowe porównanie PM */}
        <section style={{ ...segmentStyle, background: 'linear-gradient(180deg, #161b22 0%, #0f1117 100%)' }}>
          {loading ? <SkeletonChart /> : (
            <div style={{ maxWidth: 900, width: '100%', margin: '0 auto', display: 'flex', flexDirection: 'column', gap: 20 }}>
              <div style={{ textAlign: 'center' }}>
                <h2 style={{ margin: '0 0 4px', fontSize: '20px', fontWeight: '800', color: '#e8eaf0' }}>
                  Trendy historyczne PM2.5
                </h2>
                <p style={{ margin: 0, fontSize: '12px', color: '#8b949e' }}>
                  Godzinowe pomiary ostatniego tygodnia porównane z tym samym okresem w przeszłości.
                </p>
              </div>
              <WeeklyComparisonChart />
            </div>
          )}
        </section>

        {/* Segment 3: Mapa czujników */}
        <section style={{ ...segmentStyle, padding: '24px 20px', overflow: 'hidden', background: '#0f1117' }}>
          <div style={{
            width: '94%', height: '84%', margin: '0 auto',
            position: 'relative', borderRadius: '16px',
            border: '1px solid #30363d', overflow: 'hidden',
            boxShadow: '0 8px 32px rgba(0,0,0,0.5)',
          }}>
            <MapView sensors={sensors} picked={picked} onPick={setPicked} />
            <MapLegend />
          </div>
          <div style={{ textAlign: 'center', fontSize: '11px', color: '#8b949e', marginTop: '8px', pointerEvents: 'none' }}>
            💡 Przesuń kursor poza obszar mapy lub użyj strzałek na klawiaturze, aby przewinąć stronę.
          </div>
        </section>
      </div>
    </div>
  )
}
