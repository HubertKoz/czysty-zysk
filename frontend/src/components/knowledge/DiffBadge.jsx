import { Badge } from '@/components/ui/badge'
import { cn } from '@/lib/utils'

const DIFF_STYLES = {
  łatwy:  { color: '#3fb950', bg: '#3fb95022', border: '#3fb95044', label: 'Łatwy'  },
  sredni: { color: '#e3b341', bg: '#e3b34122', border: '#e3b34144', label: 'Średni' },
  trudny: { color: '#f85149', bg: '#f8514922', border: '#f8514944', label: 'Trudny' },
}

export default function DiffBadge({ difficulty }) {
  const s = DIFF_STYLES[difficulty]
  if (!s) return <Badge variant="outline">{difficulty}</Badge>
  return (
    <span style={{
      fontSize: 11, fontWeight: 600, padding: '2px 8px', borderRadius: 10,
      background: s.bg, color: s.color, border: `1px solid ${s.border}`,
    }}>
      {s.label}
    </span>
  )
}
