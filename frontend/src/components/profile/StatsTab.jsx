import { Bus, BookOpen, Flame, Users, Zap, Leaf, Calendar, TrendingUp } from 'lucide-react'

const STAT_CARDS = [
  {
    id: 'mpk',
    Icon: Bus,
    label: 'Kursów MPK',
    key: 'mpk_trips',
    unit: 'przejazdów',
    color: '#58a6ff',
    desc: 'Każdy przejazd MPK to ~0.5kg CO₂ mniej w atmosferze',
    emoji: '🚌',
  },
  {
    id: 'articles',
    Icon: BookOpen,
    label: 'Artykuły',
    key: 'articles_read',
    unit: 'przeczytanych',
    color: '#a371f7',
    desc: 'Wiedza to pierwszy krok do zmiany nawyków',
    emoji: '📚',
  },
  {
    id: 'furnaces',
    Icon: Flame,
    label: 'Wymiana pieców',
    key: 'furnaces_replaced',
    unit: 'szt.',
    color: '#f78166',
    desc: 'Jeden piec to 2-5 ton emisji PM2.5 rocznie mniej!',
    emoji: '🔥',
  },
  {
    id: 'actions',
    Icon: Users,
    label: 'Akcje ekologiczne',
    key: 'actions_joined',
    unit: 'uczestnictw',
    color: '#3fb950',
    desc: 'Sprzątanie i akcje wspólnotowe budują zieloną społeczność',
    emoji: '🌿',
  },
  {
    id: 'streak',
    Icon: Zap,
    label: 'Seria dni',
    key: 'login_streak',
    unit: 'dni z rzędu',
    color: '#e3b341',
    desc: 'Codzienna aktywność przynosi dodatkowe bonusy XP!',
    emoji: '⚡',
  },
  {
    id: 'co2',
    Icon: Leaf,
    label: 'CO₂ zaoszczędzone',
    key: 'co2_saved_kg',
    unit: 'kg CO₂',
    color: '#56d364',
    format: (v) => `${v} kg`,
    desc: 'Twój łączny wkład w redukcję emisji gazów cieplarnianych',
    emoji: '🌱',
  },
]

function StatCard({ stat, value }) {
  const { Icon, label, unit, color, desc, emoji, format } = stat
  const display = format ? format(value) : value

  return (
    <div style={{
      background: 'rgba(22,27,34,0.95)',
      border: `1px solid ${color}22`,
      borderRadius: 14,
      padding: '16px 18px',
      display: 'flex',
      flexDirection: 'column',
      gap: 10,
      transition: 'border-color 0.2s',
    }}>
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
        <div style={{
          width: 36, height: 36, borderRadius: 10,
          background: `${color}18`, border: `1px solid ${color}33`,
          display: 'flex', alignItems: 'center', justifyContent: 'center',
        }}>
          <Icon size={18} color={color} />
        </div>
        <span style={{ fontSize: 22 }}>{emoji}</span>
      </div>

      <div>
        <div style={{ fontSize: 28, fontWeight: 800, color, lineHeight: 1.1 }}>{display}</div>
        <div style={{ fontSize: 11, color: '#8b949e', marginTop: 2 }}>{unit}</div>
      </div>

      <div>
        <div style={{ fontSize: 13, fontWeight: 600, color: '#c9d1d9', marginBottom: 2 }}>{label}</div>
        <div style={{ fontSize: 11, color: '#484f58', lineHeight: 1.4 }}>{desc}</div>
      </div>
    </div>
  )
}

function ActivityChart({ transactions }) {
  if (!transactions?.length) return null

  // Agreguj coiny na dzień (ostatnie 7 dni)
  const days = {}
  const now = new Date()
  for (let i = 6; i >= 0; i--) {
    const d = new Date(now)
    d.setDate(d.getDate() - i)
    const key = d.toISOString().slice(0, 10)
    days[key] = 0
  }
  transactions.forEach(tx => {
    const key = tx.timestamp.slice(0, 10)
    if (key in days) days[key] += tx.coins
  })

  const entries = Object.entries(days)
  const max = Math.max(...entries.map(([, v]) => v), 1)
  const dayLabels = ['Pn', 'Wt', 'Śr', 'Cz', 'Pt', 'Sb', 'Nd']

  return (
    <div style={{
      background: 'rgba(22,27,34,0.95)',
      border: '1px solid rgba(255,255,255,0.08)',
      borderRadius: 14,
      padding: '16px 18px',
    }}>
      <div style={{ fontSize: 13, fontWeight: 600, color: '#e8eaf0', marginBottom: 16, display: 'flex', alignItems: 'center', gap: 6 }}>
        <TrendingUp size={14} color="#58a6ff" />
        Aktywność — ostatnie 7 dni
      </div>
      <div style={{ display: 'flex', gap: 6, alignItems: 'flex-end', height: 80 }}>
        {entries.map(([date, val], i) => {
          const pct = max > 0 ? (val / max) * 100 : 0
          const today = date === now.toISOString().slice(0, 10)
          return (
            <div key={date} style={{ flex: 1, display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 4 }}>
              <div style={{ fontSize: 9, color: '#484f58' }}>{val > 0 ? `+${val}` : ''}</div>
              <div style={{
                width: '100%', borderRadius: 4,
                background: today ? '#58a6ff' : (val > 0 ? '#3fb95066' : '#21262d'),
                height: `${Math.max(4, pct)}%`,
                minHeight: 4,
                transition: 'height 0.5s ease',
              }} />
              <div style={{ fontSize: 9, color: today ? '#58a6ff' : '#484f58' }}>
                {dayLabels[new Date(date).getDay() === 0 ? 6 : new Date(date).getDay() - 1]}
              </div>
            </div>
          )
        })}
      </div>
    </div>
  )
}

export default function StatsTab({ stats, transactions, joinedDate }) {
  const daysActive = stats?.days_since_join ?? 0

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
      {/* Info: czas w aplikacji */}
      <div style={{
        background: 'linear-gradient(135deg, rgba(88,166,255,0.08), rgba(63,185,80,0.05))',
        border: '1px solid rgba(88,166,255,0.18)',
        borderRadius: 14,
        padding: '16px 20px',
        display: 'flex', gap: 20, alignItems: 'center', flexWrap: 'wrap',
      }}>
        <Calendar size={28} color="#58a6ff" style={{ flexShrink: 0 }} />
        <div>
          <div style={{ fontSize: 14, fontWeight: 700, color: '#e8eaf0' }}>
            Członek od {daysActive} dni
          </div>
          <div style={{ fontSize: 12, color: '#8b949e', marginTop: 2 }}>
            Dołączyłeś: {joinedDate ? new Date(joinedDate).toLocaleDateString('pl-PL', { day: '2-digit', month: 'long', year: 'numeric' }) : '—'}
          </div>
        </div>
        <div style={{ marginLeft: 'auto', textAlign: 'right' }}>
          <div style={{ fontSize: 22, fontWeight: 800, color: '#e3b341' }}>⚡ {stats?.login_streak ?? 0}</div>
          <div style={{ fontSize: 11, color: '#8b949e' }}>dni z rzędu</div>
        </div>
      </div>

      {/* Wykres aktywności */}
      <ActivityChart transactions={transactions} />

      {/* Siatka statystyk */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(160px, 1fr))', gap: 12 }}>
        {STAT_CARDS.map(stat => (
          <StatCard key={stat.id} stat={stat} value={stats?.[stat.key] ?? 0} />
        ))}
      </div>
    </div>
  )
}
