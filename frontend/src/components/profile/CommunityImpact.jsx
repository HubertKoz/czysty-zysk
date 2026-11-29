import { Flame, Bus, Globe, TreeDeciduous, Coins } from 'lucide-react'
import { Card } from '@/components/ui/card'
import { Separator } from '@/components/ui/separator'

const BORDER = 'rgba(255,255,255,0.08)'
const DARK   = '#0f1117'

export default function CommunityImpact({ stats }) {
  const items = [
    { Icon: Flame,         label: 'Wymieniono pieców',   value: stats.furnaces_replaced,                        unit: 'szt.'    },
    { Icon: Bus,           label: 'Kursów MPK',           value: stats.mpk_trips.toLocaleString('pl-PL'),        unit: 'łącznie' },
    { Icon: Globe,         label: 'CO₂ zaoszczędzono',   value: `${(stats.co2_kg_saved / 1000).toFixed(1)} t`,  unit: ''        },
    { Icon: TreeDeciduous, label: 'Równowartość drzew',  value: stats.trees_equivalent,                         unit: 'drzew'   },
  ]

  return (
    <Card className="overflow-hidden">
      <div style={{ padding: '14px 18px', borderBottom: `1px solid ${BORDER}`, display: 'flex', alignItems: 'center', gap: 8, fontWeight: 600, fontSize: 14, color: '#e8eaf0' }}>
        <Globe size={16} color="#58a6ff" />
        Wpływ Społeczności Nowego Sącza
      </div>
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 1, background: BORDER }}>
        {items.map(({ Icon, label, value, unit }) => (
          <div key={label} style={{ padding: '18px 16px', background: DARK, textAlign: 'center' }}>
            <Icon size={28} color="#3fb950" style={{ margin: '0 auto 6px' }} />
            <div style={{ fontSize: 22, fontWeight: 700, color: '#3fb950' }}>{value}</div>
            {unit && <div style={{ fontSize: 11, color: '#8b949e' }}>{unit}</div>}
            <div style={{ fontSize: 12, color: '#484f58', marginTop: 2 }}>{label}</div>
          </div>
        ))}
      </div>
      <div style={{ padding: '12px 16px', borderTop: `1px solid ${BORDER}`, textAlign: 'center' }}>
        <span style={{ fontSize: 12, color: '#8b949e' }}>Łączna pula społeczności: </span>
        <span style={{ display: 'inline-flex', alignItems: 'center', gap: 4, fontSize: 13, fontWeight: 700, color: '#e3b341' }}>
          <Coins size={14} /> {stats.total_coins?.toLocaleString('pl-PL')}
        </span>
      </div>
    </Card>
  )
}
