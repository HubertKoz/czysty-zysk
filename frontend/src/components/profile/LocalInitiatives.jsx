import { useState } from 'react'
import { ThumbsUp, ThumbsDown, Plus, MapPin, Calendar, Clock, X } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Card, CardContent } from '@/components/ui/card'
import { Separator } from '@/components/ui/separator'

const STATUS_META = {
  proponowane: { label: 'Proponowane', bg: '#21262d', color: '#8b949e', border: '#30363d' },
  planowane:   { label: 'Planowane',   bg: '#2d2a1a', color: '#e3b341', border: '#e3b34133' },
  potwierdzone:{ label: 'Potwierdzone',bg: '#122d1a', color: '#3fb950', border: '#3fb95033' },
}

const INITIAL_INITIATIVES = [
  {
    id: 1,
    title: 'Wymiana pieca u starszej sąsiadki – zbiórka na wkład własny',
    description: 'Pani Zofia z Przetakówki chce wymienić kopciuch, ale nie ma środków na wkład własny do dotacji. Zbieramy 2 000 zł od mieszkańców dzielnicy.',
    status: 'potwierdzone',
    date: '2026-06-15',
    time: '12:00',
    address: 'ul. Przetakówka 12, Nowy Sącz',
    up: 47,
    down: 3,
  },
  {
    id: 2,
    title: 'Wspólne sadzenie drzew wzdłuż Dunajca',
    description: 'Chcemy zasadzić 50 lip i klonów na skarpie Dunajca między mostami. Potrzebujemy wolontariuszy i narzędzi.',
    status: 'planowane',
    date: '2026-06-22',
    time: '09:00',
    address: 'Bulwary nad Dunajcem, przy moście kolejowym',
    up: 31,
    down: 1,
  },
  {
    id: 3,
    title: 'Bezpłatny pomiar PM2.5 dla mieszkańców Nawojowskiej',
    description: 'Propozycja ustawienia mobilnego czujnika na Nawojowskiej na tydzień i udostępnienie wyników wszystkim mieszkańcom.',
    status: 'planowane',
    date: '2026-07-01',
    time: null,
    address: 'ul. Nawojowska, okolice szkoły',
    up: 19,
    down: 4,
  },
  {
    id: 4,
    title: 'Petycja do miasta o dotacje na rowery elektryczne',
    description: 'Zebranie podpisów pod petycją do Urzędu Miasta o program dofinansowania rowerów elektrycznych jako alternatywy dla samochodu w dojazdach do centrum.',
    status: 'proponowane',
    date: null,
    time: null,
    address: null,
    up: 88,
    down: 12,
  },
  {
    id: 5,
    title: 'Warsztaty ekologiczne w szkole nr 3',
    description: 'Zaproszenie eksperta z AGH do przeprowadzenia warsztatów o smogu i zdrowiu dla uczniów klas 4–8.',
    status: 'proponowane',
    date: null,
    time: null,
    address: null,
    up: 24,
    down: 2,
  },
  {
    id: 6,
    title: 'Punkt naprawy rowerów przy MZGK',
    description: 'Otwarcie punktu darmowej naprawy rowerów prowadzonego przez wolontariuszy przy siedzibie MZGK — by więcej osób mogło jeździć rowerem zamiast autem.',
    status: 'proponowane',
    date: null,
    time: null,
    address: null,
    up: 14,
    down: 5,
  },
]

function StatusBadge({ status }) {
  const m = STATUS_META[status] || STATUS_META.proponowane
  return (
    <span style={{
      fontSize: 10, fontWeight: 600, padding: '2px 8px', borderRadius: 20,
      background: m.bg, color: m.color, border: `1px solid ${m.border}`,
      textTransform: 'uppercase', letterSpacing: '0.5px',
    }}>
      {m.label}
    </span>
  )
}

function InitiativeCard({ item, onVote }) {
  return (
    <Card style={{ marginBottom: 0 }}>
      <CardContent className="p-4" style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
        <div style={{ display: 'flex', alignItems: 'flex-start', gap: 10, justifyContent: 'space-between' }}>
          <div style={{ flex: 1, minWidth: 0 }}>
            <div style={{ fontSize: 14, fontWeight: 600, color: '#e8eaf0', marginBottom: 4 }}>
              {item.title}
            </div>
            <StatusBadge status={item.status} />
          </div>
        </div>

        <div style={{ fontSize: 12, color: '#8b949e', lineHeight: 1.5 }}>
          {item.description}
        </div>

        {(item.date || item.address) && (
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: 12, fontSize: 11, color: '#58a6ff' }}>
            {item.date && (
              <span style={{ display: 'flex', alignItems: 'center', gap: 4 }}>
                <Calendar size={11} />
                {new Date(item.date).toLocaleDateString('pl-PL', { day: '2-digit', month: 'long', year: 'numeric' })}
                {item.time && (
                  <span style={{ display: 'flex', alignItems: 'center', gap: 3, marginLeft: 6 }}>
                    <Clock size={11} /> {item.time}
                  </span>
                )}
              </span>
            )}
            {item.address && (
              <span style={{ display: 'flex', alignItems: 'center', gap: 4, color: '#8b949e' }}>
                <MapPin size={11} /> {item.address}
              </span>
            )}
          </div>
        )}

        <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginTop: 2 }}>
          <button
            onClick={() => onVote(item.id, 'up')}
            style={{
              display: 'flex', alignItems: 'center', gap: 5,
              background: item.voted === 'up' ? '#1a3a1a' : '#21262d',
              border: `1px solid ${item.voted === 'up' ? '#3fb950' : '#30363d'}`,
              borderRadius: 8, padding: '5px 12px', cursor: 'pointer',
              color: item.voted === 'up' ? '#3fb950' : '#8b949e', fontSize: 12, fontWeight: 600,
              transition: 'all 0.15s',
            }}
          >
            <ThumbsUp size={13} /> {item.up}
          </button>
          <button
            onClick={() => onVote(item.id, 'down')}
            style={{
              display: 'flex', alignItems: 'center', gap: 5,
              background: item.voted === 'down' ? '#3a1a1a' : '#21262d',
              border: `1px solid ${item.voted === 'down' ? '#f85149' : '#30363d'}`,
              borderRadius: 8, padding: '5px 12px', cursor: 'pointer',
              color: item.voted === 'down' ? '#f85149' : '#8b949e', fontSize: 12, fontWeight: 600,
              transition: 'all 0.15s',
            }}
          >
            <ThumbsDown size={13} /> {item.down}
          </button>
        </div>
      </CardContent>
    </Card>
  )
}

function SubmitForm({ onClose, onSubmit }) {
  const [title, setTitle]   = useState('')
  const [desc, setDesc]     = useState('')
  const [addr, setAddr]     = useState('')

  return (
    <Card style={{ border: '1px solid #58a6ff44', background: '#0d1117' }}>
      <CardContent className="p-4" style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <div style={{ fontSize: 14, fontWeight: 600, color: '#e8eaf0' }}>Zgłoś pomysł</div>
          <button onClick={onClose} style={{ background: 'none', border: 'none', cursor: 'pointer', color: '#8b949e', padding: 4 }}>
            <X size={16} />
          </button>
        </div>

        <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
          <input
            value={title}
            onChange={e => setTitle(e.target.value)}
            placeholder="Tytuł inicjatywy *"
            maxLength={100}
            style={{
              background: '#161b22', border: '1px solid #30363d', borderRadius: 8,
              padding: '8px 12px', color: '#e8eaf0', fontSize: 13, outline: 'none',
              width: '100%', boxSizing: 'border-box',
            }}
          />
          <textarea
            value={desc}
            onChange={e => setDesc(e.target.value)}
            placeholder="Opis — co chcesz osiągnąć, kogo zaangażować, jakie zasoby są potrzebne *"
            rows={3}
            maxLength={500}
            style={{
              background: '#161b22', border: '1px solid #30363d', borderRadius: 8,
              padding: '8px 12px', color: '#e8eaf0', fontSize: 13, outline: 'none',
              width: '100%', boxSizing: 'border-box', resize: 'vertical', fontFamily: 'inherit',
            }}
          />
          <input
            value={addr}
            onChange={e => setAddr(e.target.value)}
            placeholder="Lokalizacja (opcjonalnie)"
            maxLength={150}
            style={{
              background: '#161b22', border: '1px solid #30363d', borderRadius: 8,
              padding: '8px 12px', color: '#e8eaf0', fontSize: 13, outline: 'none',
              width: '100%', boxSizing: 'border-box',
            }}
          />
        </div>

        <div style={{ display: 'flex', justifyContent: 'flex-end', gap: 8 }}>
          <Button variant="ghost" size="sm" onClick={onClose}>Anuluj</Button>
          <Button
            size="sm"
            disabled={!title.trim() || !desc.trim()}
            onClick={() => onSubmit({ title: title.trim(), desc: desc.trim(), addr: addr.trim() })}
          >
            Zgłoś
          </Button>
        </div>
      </CardContent>
    </Card>
  )
}

export default function LocalInitiatives() {
  const [items, setItems]         = useState(INITIAL_INITIATIVES)
  const [showForm, setShowForm]   = useState(false)
  const [filter, setFilter]       = useState('all')

  const handleVote = (id, dir) => {
    setItems(prev => prev.map(item => {
      if (item.id !== id) return item
      if (item.voted === dir) {
        return { ...item, voted: null, [dir]: item[dir] - 1 }
      }
      const undoOld = item.voted ? { [item.voted]: item[item.voted] - 1 } : {}
      return { ...item, voted: dir, ...undoOld, [dir]: item[dir] + 1 }
    }))
  }

  const handleSubmit = ({ title, desc, addr }) => {
    const newItem = {
      id: Date.now(),
      title,
      description: desc,
      status: 'proponowane',
      date: null, time: null,
      address: addr || null,
      up: 1, down: 0, voted: 'up',
    }
    setItems(prev => [newItem, ...prev])
    setShowForm(false)
  }

  const FILTERS = [
    { key: 'all',         label: 'Wszystkie' },
    { key: 'proponowane', label: 'Proponowane' },
    { key: 'planowane',   label: 'Planowane' },
    { key: 'potwierdzone',label: 'Potwierdzone' },
  ]

  const visible = filter === 'all' ? items : items.filter(i => i.status === filter)

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 8 }}>
        <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
          {FILTERS.map(f => (
            <button
              key={f.key}
              onClick={() => setFilter(f.key)}
              style={{
                padding: '4px 12px', borderRadius: 20, fontSize: 11, fontWeight: 600,
                cursor: 'pointer', border: 'none', transition: 'all 0.15s',
                background: filter === f.key ? '#58a6ff' : '#21262d',
                color:      filter === f.key ? '#fff'    : '#8b949e',
              }}
            >
              {f.label}
            </button>
          ))}
        </div>
        <Button size="sm" className="gap-1.5" onClick={() => setShowForm(v => !v)}>
          <Plus size={13} /> Zgłoś pomysł
        </Button>
      </div>

      {showForm && (
        <SubmitForm onClose={() => setShowForm(false)} onSubmit={handleSubmit} />
      )}

      <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
        {visible.length === 0 && (
          <div style={{ textAlign: 'center', padding: '40px 0', color: '#484f58', fontSize: 13 }}>
            Brak inicjatyw w tej kategorii.
          </div>
        )}
        {visible.map((item, i) => (
          <div key={item.id}>
            <InitiativeCard item={item} onVote={handleVote} />
          </div>
        ))}
      </div>
    </div>
  )
}
