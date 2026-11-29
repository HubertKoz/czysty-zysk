/**
 * XP Level System — obliczanie poziomu, tytułu i progresu na podstawie coinów/EXP.
 */

export const XP_LEVELS = [
  { level: 1,  title: 'Eko-Nowicjusz',   minXp: 0,     color: '#8b949e', glow: '#8b949e' },
  { level: 2,  title: 'Zielony Uczeń',   minXp: 200,   color: '#3fb950', glow: '#3fb950' },
  { level: 3,  title: 'Obserwator',      minXp: 500,   color: '#58a6ff', glow: '#58a6ff' },
  { level: 4,  title: 'Eko-Aktywista',   minXp: 1000,  color: '#a371f7', glow: '#a371f7' },
  { level: 5,  title: 'Strażnik Czystego Powietrza', minXp: 2000, color: '#e3b341', glow: '#e3b341' },
  { level: 6,  title: 'Eko-Strażnik',    minXp: 3500,  color: '#f78166', glow: '#f78166' },
  { level: 7,  title: 'Mistrz Ekologii', minXp: 6000,  color: '#ff7b54', glow: '#ff7b54' },
  { level: 8,  title: 'Eko-Legenda',     minXp: 10000, color: '#ffd700', glow: '#ffd700' },
]

export function getXpLevel(xp) {
  let current = XP_LEVELS[0]
  let next = XP_LEVELS[1]

  for (let i = XP_LEVELS.length - 1; i >= 0; i--) {
    if (xp >= XP_LEVELS[i].minXp) {
      current = XP_LEVELS[i]
      next = XP_LEVELS[i + 1] || null
      break
    }
  }

  const progressPct = next
    ? Math.round(((xp - current.minXp) / (next.minXp - current.minXp)) * 100)
    : 100

  return {
    level: current.level,
    title: current.title,
    color: current.color,
    glow: current.glow,
    currentXp: xp,
    levelStartXp: current.minXp,
    nextXp: next?.minXp ?? null,
    xpToNext: next ? next.minXp - xp : 0,
    progressPct: Math.min(100, Math.max(0, progressPct)),
    isMax: !next,
  }
}

export const ACHIEVEMENT_CATEGORIES = {
  transport:   { label: 'Transport',    icon: '🚌', color: '#58a6ff' },
  community:   { label: 'Społeczność',  icon: '💚', color: '#3fb950' },
  knowledge:   { label: 'Wiedza',       icon: '🧠', color: '#a371f7' },
  heating:     { label: 'Ogrzewanie',   icon: '🔥', color: '#f78166' },
  monitoring:  { label: 'Monitoring',   icon: '📊', color: '#e3b341' },
  social:      { label: 'Społeczne',    icon: '🌍', color: '#79c0ff' },
}

export const LEVEL_BADGE_COLORS = {
  'Brązowy': { bg: '#cd7f3222', border: '#cd7f3266', text: '#cd7f32' },
  'Srebrny': { bg: '#c0c0c022', border: '#c0c0c066', text: '#c0c0c0' },
  'Złoty':   { bg: '#ffd70022', border: '#ffd70066', text: '#ffd700' },
}
