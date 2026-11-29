import { useState } from 'react'
import { Coins, CheckCircle2, Lock } from 'lucide-react'
import { LEVEL_BADGE_COLORS, ACHIEVEMENT_CATEGORIES } from '@/lib/xpSystem'

function ProgressRing({ pct, size = 52, stroke = 4, color }) {
  const r = (size - stroke) / 2
  const circ = 2 * Math.PI * r
  const offset = circ - (pct / 100) * circ
  return (
    <svg width={size} height={size} style={{ transform: 'rotate(-90deg)', flexShrink: 0 }}>
      <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke="rgba(255,255,255,0.06)" strokeWidth={stroke} />
      <circle
        cx={size / 2} cy={size / 2} r={r}
        fill="none" stroke={color} strokeWidth={stroke}
        strokeDasharray={circ} strokeDashoffset={offset}
        strokeLinecap="round"
        style={{ transition: 'stroke-dashoffset 0.7s ease' }}
      />
    </svg>
  )
}

function LevelDot({ label, unlocked }) {
  const colors = LEVEL_BADGE_COLORS[label] ?? { bg: '#ffffff11', border: '#ffffff22', text: '#8b949e' }
  return (
    <div style={{
      fontSize: 10, fontWeight: 700, padding: '2px 8px', borderRadius: 12,
      background: unlocked ? colors.bg : 'rgba(255,255,255,0.04)',
      color: unlocked ? colors.text : '#484f58',
      border: `1px solid ${unlocked ? colors.border : 'rgba(255,255,255,0.08)'}`,
      display: 'flex', alignItems: 'center', gap: 4,
    }}>
      {unlocked ? '✓' : '·'} {label}
    </div>
  )
}

export default function AchievementCard({ achievement }) {
  const [expanded, setExpanded] = useState(false)
  const {
    name, icon, description, category,
    progress, current_level, current_level_label, next_level,
    levels, unlocked,
  } = achievement

  const cat = ACHIEVEMENT_CATEGORIES[category] ?? {}
  const ringPct = next_level
    ? Math.min(100, Math.round((progress / next_level.requirement) * 100))
    : (unlocked ? 100 : 0)
  const ringColor = unlocked ? (cat.color ?? '#e3b341') : '#484f58'

  const badgeColors = LEVEL_BADGE_COLORS[current_level_label] ?? {}

  return (
    <div
      onClick={() => setExpanded(e => !e)}
      style={{
        background: unlocked
          ? `linear-gradient(135deg, rgba(22,27,34,0.95), rgba(${cat.color ? cat.color.slice(1).match(/../g).map(h => parseInt(h,16)).join(',') : '88,166,255'},0.04))`
          : 'rgba(22,27,34,0.6)',
        border: `1px solid ${unlocked ? (cat.color ? cat.color + '33' : 'rgba(255,255,255,0.12)') : 'rgba(255,255,255,0.06)'}`,
        borderRadius: 14,
        padding: '14px 16px',
        cursor: 'pointer',
        transition: 'border-color 0.2s, box-shadow 0.2s',
        boxShadow: unlocked && expanded ? `0 0 24px ${cat.color ?? '#58a6ff'}18` : 'none',
      }}
    >
      <div style={{ display: 'flex', gap: 14, alignItems: 'center' }}>
        {/* Progress ring + icon */}
        <div style={{ position: 'relative', flexShrink: 0 }}>
          <ProgressRing pct={ringPct} color={ringColor} />
          <div style={{
            position: 'absolute', inset: 0, display: 'flex', alignItems: 'center', justifyContent: 'center',
            fontSize: 20, filter: unlocked ? 'none' : 'grayscale(100%)',
          }}>
            {unlocked ? icon : <Lock size={16} color="#484f58" />}
          </div>
        </div>

        {/* Info */}
        <div style={{ flex: 1, minWidth: 0 }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 6, marginBottom: 2 }}>
            <span style={{ fontWeight: 600, fontSize: 14, color: unlocked ? '#e8eaf0' : '#484f58' }}>{name}</span>
            {current_level_label && (
              <span style={{
                fontSize: 10, fontWeight: 700, padding: '1px 7px', borderRadius: 10,
                background: badgeColors.bg, color: badgeColors.text, border: `1px solid ${badgeColors.border}`,
              }}>{current_level_label}</span>
            )}
            {cat.label && (
              <span style={{ fontSize: 10, color: cat.color ?? '#8b949e', marginLeft: 'auto', whiteSpace: 'nowrap' }}>
                {cat.icon} {cat.label}
              </span>
            )}
          </div>
          <div style={{ fontSize: 12, color: '#8b949e', marginBottom: next_level ? 6 : 0 }}>{description}</div>

          {next_level && (
            <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 11, color: '#484f58' }}>
              <span>{progress} / {next_level.requirement} → {next_level.label}</span>
              <span style={{ display: 'flex', alignItems: 'center', gap: 3, color: '#e3b341' }}>
                <Coins size={10} /> +{next_level.coins} coinów
              </span>
            </div>
          )}

          {!next_level && unlocked && (
            <div style={{ display: 'flex', alignItems: 'center', gap: 4, fontSize: 11, color: '#e3b341' }}>
              <CheckCircle2 size={11} /> Osiągnięcie w pełni ukończone!
            </div>
          )}
        </div>
      </div>

      {/* Expanded: all level badges */}
      {expanded && levels && (
        <div style={{ marginTop: 14, paddingTop: 12, borderTop: '1px solid rgba(255,255,255,0.06)', display: 'flex', gap: 8, flexWrap: 'wrap' }}>
          <span style={{ fontSize: 11, color: '#484f58', alignSelf: 'center' }}>Poziomy:</span>
          {levels.map((lv) => (
            <LevelDot key={lv.label} label={lv.label} unlocked={lv.unlocked} />
          ))}
          <span style={{ marginLeft: 'auto', fontSize: 11, color: '#484f58', alignSelf: 'center' }}>
            {ringPct}% do następnego poziomu
          </span>
        </div>
      )}
    </div>
  )
}
