import { Check, Clock, Coins } from 'lucide-react'
import { Card, CardContent } from '@/components/ui/card'
import { cn } from '@/lib/utils'
import DiffBadge from './DiffBadge.jsx'

export default function ArticleCard({ article, completed, onClick }) {
  return (
    <Card
      onClick={onClick}
      className="cursor-pointer relative overflow-hidden transition-all hover:-translate-y-0.5 hover:border-primary/30 bg-card"
    >
      {completed && (
        <div style={{
          position: 'absolute', top: 12, right: 12,
          width: 22, height: 22, borderRadius: '50%',
          background: '#3fb95022', border: '1px solid #3fb950',
          display: 'flex', alignItems: 'center', justifyContent: 'center',
        }}>
          <Check size={12} color="#3fb950" />
        </div>
      )}
      <CardContent className="p-5">
        <div style={{ display: 'flex', gap: 8, alignItems: 'center', marginBottom: 8 }}>
          <DiffBadge difficulty={article.difficulty} />
          <span style={{ display: 'flex', alignItems: 'center', gap: 3, fontSize: 11, color: '#484f58' }}>
            <Clock size={11} /> {article.read_time} min
          </span>
          <span style={{ display: 'flex', alignItems: 'center', gap: 3, fontSize: 11, color: '#e3b341' }}>
            <Coins size={11} /> {article.coins}
          </span>
        </div>
        <div style={{ fontWeight: 600, fontSize: 15, color: '#e8eaf0', marginBottom: 6 }}>
          {article.title}
        </div>
        <div style={{ fontSize: 13, color: '#8b949e', lineHeight: 1.5 }}>
          {article.summary}
        </div>
      </CardContent>
    </Card>
  )
}
