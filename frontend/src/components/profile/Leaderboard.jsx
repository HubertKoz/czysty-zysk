import { Trophy, Medal, Coins } from 'lucide-react'
import { Card } from '@/components/ui/card'
import { Separator } from '@/components/ui/separator'

const BORDER = 'rgba(255,255,255,0.08)'
const BLUE   = '#58a6ff'
const YELLOW = '#e3b341'

const MEDAL_COLORS = ['#ffd700', '#c0c0c0', '#cd7f32']

function RankIcon({ index }) {
  if (index < 3) return <Medal size={18} color={MEDAL_COLORS[index]} />
  return <span style={{ fontSize: 13, color: '#484f58', width: 18, textAlign: 'center' }}>#{index + 1}</span>
}

export default function Leaderboard({ global: board, player }) {
  return (
    <Card className="overflow-hidden">
      <div style={{ padding: '14px 18px', borderBottom: `1px solid ${BORDER}`, display: 'flex', alignItems: 'center', gap: 8, fontWeight: 600, fontSize: 14, color: '#e8eaf0' }}>
        <Trophy size={16} color={YELLOW} />
        Ranking Lokalny
      </div>

      {player.rank > 10 && (
        <div style={{
          margin: 12, padding: '10px 14px', borderRadius: 8,
          background: `${BLUE}12`, border: `1px solid ${BLUE}33`,
          display: 'flex', justifyContent: 'space-between', alignItems: 'center',
        }}>
          <span style={{ fontSize: 13, color: BLUE }}>Twoja pozycja: #{player.rank}</span>
          <span style={{ display: 'flex', alignItems: 'center', gap: 4, fontSize: 13, color: YELLOW, fontWeight: 600 }}>
            <Coins size={14} /> {player.coins.toLocaleString('pl-PL')}
          </span>
        </div>
      )}

      <div>
        {board.map((entry, i) => {
          const isMe = entry.name === player.name && entry.coins === player.coins
          return (
            <div key={i}>
              <div style={{
                display: 'flex', alignItems: 'center', gap: 12, padding: '10px 18px',
                background: isMe ? `${BLUE}0a` : 'transparent',
              }}>
                <RankIcon index={i} />
                <div style={{ flex: 1, minWidth: 0 }}>
                  <div style={{ fontSize: 13, fontWeight: isMe ? 600 : 400, color: isMe ? BLUE : '#e8eaf0', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                    {entry.name} {isMe && '(Ty)'}
                  </div>
                  <div style={{ fontSize: 11, color: '#484f58' }}>{entry.district}</div>
                </div>
                <span style={{ display: 'flex', alignItems: 'center', gap: 4, fontSize: 13, color: YELLOW, fontWeight: 600, whiteSpace: 'nowrap' }}>
                  <Coins size={12} /> {entry.coins.toLocaleString('pl-PL')}
                </span>
              </div>
              {i < board.length - 1 && <Separator />}
            </div>
          )
        })}
      </div>
    </Card>
  )
}
