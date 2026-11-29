// Maxima skali: PM2.5 = 50 µg/m³, PM10 = 100 µg/m³
export const PM25_MAX = 50
export const PM10_MAX = 100

// Punkty kolorów [t, r, g, b] gdzie t ∈ [0, 1]
const COLOR_STOPS = [
  [0.00,   0, 220,  90],
  [0.25, 160, 215,   0],
  [0.50, 220, 175,   0],
  [0.70, 255, 100,   0],
  [0.90, 240,  20,  20],
  [1.00, 143,  63, 151],
]

// Liniowa interpolacja RGB między stopniami
export function interpolateRGB(t) {
  t = Math.max(0, Math.min(1, t))
  for (let i = 1; i < COLOR_STOPS.length; i++) {
    const [t0, r0, g0, b0] = COLOR_STOPS[i - 1]
    const [t1, r1, g1, b1] = COLOR_STOPS[i]
    if (t <= t1) {
      const f = (t - t0) / (t1 - t0)
      return [
        Math.round(r0 + f * (r1 - r0)),
        Math.round(g0 + f * (g1 - g0)),
        Math.round(b0 + f * (b1 - b0)),
      ]
    }
  }
  return [143, 63, 151]
}

export function pollutantColor(value, type = 'pm25') {
  if (value == null) return '#555'
  const max = type === 'pm10' ? PM10_MAX : PM25_MAX
  const [r, g, b] = interpolateRGB(value / max)
  return `rgb(${r},${g},${b})`
}

export function pollutantRGBA(value, type = 'pm25', alpha = 0.65) {
  if (value == null) return [50, 50, 50, 0.1]
  const max = type === 'pm10' ? PM10_MAX : PM25_MAX
  const [r, g, b] = interpolateRGB(value / max)
  return [r, g, b, alpha]
}

// Wsteczna zgodność — wszystkie istniejące wywołania pm25Color() działają bez zmian
export const pm25Color = (v) => pollutantColor(v, 'pm25')

export function pm25Label(v) {
  if (v == null) return 'Brak danych'
  if (v < 12)  return 'Bardzo dobra'
  if (v < 35)  return 'Dobra'
  if (v < 55)  return 'Umiarkowana'
  if (v < 150) return 'Zła'
  return 'Bardzo zła'
}

export function getSectionBg(pm25) {
  if (pm25 == null) return 'linear-gradient(180deg, #0f1117 0%, #161b22 100%)'
  const [r, g, b] = interpolateRGB(pm25 / PM25_MAX)
  const dr = Math.max(8,  Math.round(r * 0.11))
  const dg = Math.max(8,  Math.round(g * 0.11))
  const db = Math.max(12, Math.round(b * 0.11))
  return `linear-gradient(180deg, rgb(${dr},${dg},${db}) 0%, #0f1117 100%)`
}
