import { Coins } from 'lucide-react'
import { Progress } from '@/components/ui/progress'
import { Sprout, Leaf, TreeDeciduous, TreePine } from 'lucide-react'

export const TREE_STAGES = [
  { Icon: Sprout,        label: 'Kiełek',      min: 0     },
  { Icon: Leaf,          label: 'Sadzonka',    min: 500   },
  { Icon: Leaf,          label: 'Drzewko',     min: 1000  },
  { Icon: TreePine,      label: 'Sosna',       min: 1500  },
  { Icon: TreeDeciduous, label: 'Dąb',         min: 3000  },
  { Icon: TreeDeciduous, label: 'Palma',       min: 6000  },
  { Icon: TreePine,      label: 'Gigant',      min: 9000  },
  { Icon: TreeDeciduous, label: 'Eko-Legenda', min: 12000 },
]

export default function EkoGarden({ stage, coins, rank }) {
  const current  = TREE_STAGES[Math.min(stage, 7)]
  const next     = TREE_STAGES[Math.min(stage + 1, 7)]
  const nextMin  = next?.min ?? 99999
  const prevMin  = current?.min ?? 0
  const pct      = stage >= 7 ? 100 : Math.round(((coins - prevMin) / (nextMin - prevMin)) * 100)
  const TreeIcon = current.Icon

  return (
    <div style={{
      background: 'linear-gradient(160deg, rgba(16,24,16,0.95), rgba(22,27,34,0.95))',
      border: '1px solid rgba(255,255,255,0.08)', borderRadius: 12,
      padding: '24px 20px', textAlign: 'center',
    }}>
      <div style={{ marginBottom: 8, display: 'flex', justifyContent: 'center' }}>
        <TreeIcon size={72} color="#3fb950" style={{ filter: 'drop-shadow(0 0 12px rgba(63,185,80,0.3))' }} />
      </div>
      <div style={{ fontSize: 16, fontWeight: 700, color: '#3fb950', marginBottom: 2 }}>
        {current.label}
      </div>
      <div style={{ fontSize: 12, color: '#484f58', marginBottom: 16 }}>{rank}</div>

      <div style={{
        display: 'inline-flex', gap: 6, alignItems: 'center',
        padding: '6px 16px', borderRadius: 20,
        background: '#e3b34115', border: '1px solid #e3b34133', marginBottom: 16,
      }}>
        <Coins size={18} color="#e3b341" />
        <span style={{ fontSize: 20, fontWeight: 700, color: '#e3b341' }}>{coins.toLocaleString('pl-PL')}</span>
        <span style={{ fontSize: 12, color: '#8b949e' }}>Eko-Coinów</span>
      </div>

      {stage < 7 && (
        <div style={{ marginTop: 4 }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 11, color: '#484f58', marginBottom: 4 }}>
            <span>Do: {next.label}</span>
            <span>{pct}%</span>
          </div>
          <Progress value={Math.max(0, pct)} className="h-1.5" />
          <div style={{ fontSize: 11, color: '#484f58', marginTop: 4, textAlign: 'right' }}>
            {nextMin.toLocaleString('pl-PL')} monet potrzeba
          </div>
        </div>
      )}
    </div>
  )
}
