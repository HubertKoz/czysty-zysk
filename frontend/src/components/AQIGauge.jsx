import { pollutantColor, PM25_MAX, PM10_MAX } from '../lib/pm25.js'

export default function AQIGauge({ value, label = 'PM2.5', type = 'pm25', unit = 'µg/m³', norm = null }) {
  const defaultMax = type === 'pm10' ? PM10_MAX : PM25_MAX
  const displayNorm = norm ?? defaultMax
  const color = pollutantColor(value, type)
  const pct   = value == null ? 0 : Math.min(value / displayNorm, 1)

  const r    = 54
  const circ = 2 * Math.PI * r

  return (
    <div style={{ textAlign: 'center', padding: 8 }}>
      <svg width={140} height={140} viewBox="0 0 140 140">
        <circle cx={70} cy={70} r={r} fill="none" stroke="#21262d" strokeWidth={12} />
        <circle
          cx={70} cy={70} r={r} fill="none"
          stroke={color} strokeWidth={12}
          strokeDasharray={circ}
          strokeDashoffset={circ * (1 - pct)}
          strokeLinecap="round"
          transform="rotate(-90 70 70)"
          style={{ transition: 'stroke-dashoffset .5s ease, stroke .5s ease' }}
        />
        <text x={70} y={65} textAnchor="middle" fill="#e8eaf0" fontSize={24} fontWeight="700">
          {value != null ? Number(value).toFixed(1) : '—'}
        </text>
        <text x={70} y={82} textAnchor="middle" fill="#8b949e" fontSize={11}>
          {unit}
        </text>
      </svg>
      <div style={{ fontWeight: 600, color, marginTop: 4 }}>
        {value != null ? `${Math.round(value / displayNorm * 100)}% normy WHO` : 'Brak danych'}
      </div>
      <div style={{ fontSize: 11, color: '#8b949e' }}>{label} · próg {displayNorm} µg/m³</div>
    </div>
  )
}
