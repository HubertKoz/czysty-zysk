import { useState, useEffect, useRef } from 'react'
import { MessageCircle, X, Bot, Send, Search } from 'lucide-react'
import { askRagAgent } from '../api/client.js'

const DARK   = '#0f1117'
const CARD   = 'rgba(22, 27, 34, 0.95)'
const BORDER = 'rgba(255, 255, 255, 0.08)'
const BLUE   = '#58a6ff'
const GREEN  = '#3fb950'
const YELLOW = '#e3b341'
const TEXT_LIGHT = '#e8eaf0'
const TEXT_MUTED = '#8b949e'

const glassStyle = (extra = {}) => ({
  background: CARD,
  border: `1px solid ${BORDER}`,
  borderRadius: 16,
  backdropFilter: 'blur(16px)',
  boxShadow: '0 8px 32px 0 rgba(0, 0, 0, 0.5)',
  ...extra,
})

const QUICK_QUESTIONS = [
  'Czym różni się PM2.5 od PM10?',
  'Program Czyste Powietrze 2026',
  'Inwersja termiczna w Nowym Sączu',
  'MPEC czy własny piec?',
]

function parseInlineMarkdown(text) {
  if (!text) return ''
  const regex = /(\*\*.*?\*\*|`.*?`|\[.*?\]\(.*?\))/g
  const parts = text.split(regex)
  return parts.map((part, index) => {
    if (part.startsWith('**') && part.endsWith('**'))
      return <strong key={index} style={{ fontWeight: 700, color: '#fff' }}>{part.slice(2, -2)}</strong>
    if (part.startsWith('`') && part.endsWith('`'))
      return (
        <code key={index} style={{ background: 'rgba(255,255,255,0.12)', padding: '2px 5px', borderRadius: 4, fontFamily: 'monospace', fontSize: '11px', color: '#ff7b72' }}>
          {part.slice(1, -1)}
        </code>
      )
    if (part.startsWith('[') && part.includes('](')) {
      const textMatch = part.match(/\[(.*?)\]/)
      const urlMatch  = part.match(/\((.*?)\)/)
      if (textMatch && urlMatch)
        return <a key={index} href={urlMatch[1]} target="_blank" rel="noopener noreferrer" style={{ color: BLUE, textDecoration: 'underline', fontWeight: 500 }}>{textMatch[1]}</a>
    }
    return part
  })
}

function renderTableBlock(tableLines, blockKey) {
  const rows = tableLines.map(line => line.split('|').slice(1, -1).map(c => c.trim()))
  const cleanRows = rows.filter(row => row.length > 0 && !row.every(cell => /^:?-+:?$/.test(cell)))
  if (cleanRows.length === 0) return null
  const [headerRow, ...bodyRows] = cleanRows
  return (
    <div key={blockKey} style={{ overflowX: 'auto', margin: '10px 0', borderRadius: 8, border: `1px solid ${BORDER}`, background: 'rgba(0,0,0,0.25)' }}>
      <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: 11, textAlign: 'left', minWidth: 280 }}>
        <thead>
          <tr style={{ background: 'rgba(255,255,255,0.06)', borderBottom: `1px solid ${BORDER}` }}>
            {headerRow.map((cell, idx) => <th key={idx} style={{ padding: '6px 8px', fontWeight: 600, color: '#fff' }}>{parseInlineMarkdown(cell)}</th>)}
          </tr>
        </thead>
        <tbody>
          {bodyRows.map((row, rowIdx) => (
            <tr key={rowIdx} style={{ borderBottom: rowIdx < bodyRows.length - 1 ? `1px solid rgba(255,255,255,0.04)` : 'none', background: rowIdx % 2 === 0 ? 'transparent' : 'rgba(255,255,255,0.02)' }}>
              {row.map((cell, cellIdx) => <td key={cellIdx} style={{ padding: '6px 8px', color: '#c9d1d9' }}>{parseInlineMarkdown(cell)}</td>)}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

function renderMarkdown(text) {
  if (!text) return null
  const lines = text.split('\n')
  const elements = []
  let i = 0
  while (i < lines.length) {
    const line = lines[i]
    if (line.trim().startsWith('|')) {
      const tableLines = []
      while (i < lines.length && lines[i].trim().startsWith('|')) { tableLines.push(lines[i].trim()); i++ }
      if (tableLines.length > 0) elements.push(renderTableBlock(tableLines, `table-${i}`))
      continue
    }
    if (line.startsWith('### ')) { elements.push(<h4 key={`h4-${i}`} style={{ margin: '12px 0 6px', fontSize: 13, fontWeight: 700, color: '#fff' }}>{parseInlineMarkdown(line.slice(4))}</h4>); i++; continue }
    if (line.startsWith('## '))  { elements.push(<h3 key={`h3-${i}`} style={{ margin: '16px 0 8px', fontSize: 14, fontWeight: 700, color: '#fff' }}>{parseInlineMarkdown(line.slice(3))}</h3>); i++; continue }
    if (line.startsWith('# '))   { elements.push(<h2 key={`h2-${i}`} style={{ margin: '18px 0 10px', fontSize: 16, fontWeight: 700, color: '#fff' }}>{parseInlineMarkdown(line.slice(2))}</h2>); i++; continue }
    if (line.trim().startsWith('* ') || line.trim().startsWith('- ')) {
      elements.push(<li key={`li-${i}`} style={{ marginLeft: 16, marginBottom: 4, listStyleType: 'disc', lineHeight: 1.4 }}>{parseInlineMarkdown(line.trim().slice(2))}</li>); i++; continue
    }
    if (line.trim() === '') { elements.push(<div key={`space-${i}`} style={{ height: 8 }} />); i++; continue }
    elements.push(<p key={`p-${i}`} style={{ margin: '0 0 6px', lineHeight: 1.5 }}>{parseInlineMarkdown(line)}</p>); i++
  }
  return elements
}

export default function EkoAsystentChat() {
  const [isOpen, setIsOpen] = useState(false)
  const [messages, setMessages] = useState([{
    id: 'welcome', sender: 'assistant',
    text: 'Cześć! Jestem Twoim wirtualnym Eko-Asystentem Czysty Zysk. Z chęcią odpowiem na Twoje pytania o stan powietrza, dotacje Czyste Powietrze, inwersję termiczną czy zdrowie. O co chciałbyś zapytać?',
    timestamp: new Date().toISOString(),
  }])
  const [inputValue, setInputValue] = useState('')
  const [isLoading, setIsLoading]   = useState(false)
  const [hasPulse, setHasPulse]     = useState(true)
  const messagesEndRef = useRef(null)

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, isOpen, isLoading])

  const handleOpenToggle = () => {
    setIsOpen(o => !o)
    if (hasPulse) setHasPulse(false)
  }

  const handleSend = async (textToSend) => {
    const queryText = textToSend || inputValue
    if (!queryText.trim() || isLoading) return
    const userMsg = { id: Math.random().toString(), sender: 'user', text: queryText, timestamp: new Date().toISOString() }
    setMessages(prev => [...prev, userMsg])
    setInputValue('')
    setIsLoading(true)
    try {
      const response = await askRagAgent(queryText)
      const data = response.data
      setMessages(prev => [...prev, {
        id: Math.random().toString(), sender: 'assistant',
        text: data.response || 'Niestety nie udało mi się wygenerować odpowiedzi.',
        sources: data.sources || [], retrievedBy: data.retrieved_by,
        timestamp: new Date().toISOString(),
      }])
    } catch {
      setMessages(prev => [...prev, {
        id: Math.random().toString(), sender: 'assistant',
        text: 'Przepraszam, wystąpił problem podczas pobierania odpowiedzi z serwera.',
        timestamp: new Date().toISOString(),
      }])
    } finally {
      setIsLoading(false)
    }
  }

  return (
    <div style={{ position: 'fixed', bottom: 76, right: 20, zIndex: 9999, fontFamily: "'Inter', system-ui, sans-serif" }}>
      {!isOpen && (
        <button
          onClick={handleOpenToggle}
          style={{
            width: 60, height: 60, borderRadius: '50%',
            background: `linear-gradient(135deg, ${BLUE}, #1a7fff)`,
            border: 'none', cursor: 'pointer',
            display: 'flex', alignItems: 'center', justifyContent: 'center',
            boxShadow: '0 4px 20px rgba(0,0,0,0.4)',
            transition: 'transform 0.3s cubic-bezier(0.175,0.885,0.32,1.275)',
            position: 'relative',
          }}
          onMouseEnter={e => { e.currentTarget.style.transform = 'scale(1.08)' }}
          onMouseLeave={e => { e.currentTarget.style.transform = 'scale(1)' }}
        >
          <MessageCircle size={26} color="#fff" />
          {hasPulse && (
            <span style={{
              position: 'absolute', top: -2, right: -2,
              width: 16, height: 16, borderRadius: '50%',
              background: GREEN, border: `2px solid ${DARK}`,
              boxShadow: `0 0 8px ${GREEN}`,
            }} />
          )}
        </button>
      )}

      {isOpen && (
        <div style={{
          ...glassStyle(),
          width: 380, maxWidth: '90vw', height: 520,
          display: 'flex', flexDirection: 'column', overflow: 'hidden',
        }}>
          <div style={{
            padding: '16px 20px', borderBottom: `1px solid ${BORDER}`,
            display: 'flex', alignItems: 'center', justifyContent: 'space-between',
            background: 'rgba(255,255,255,0.02)',
          }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
              <div style={{
                width: 36, height: 36, borderRadius: '50%',
                background: `linear-gradient(135deg, ${BLUE}22, ${GREEN}22)`,
                border: `1px solid ${BLUE}44`,
                display: 'flex', alignItems: 'center', justifyContent: 'center',
              }}>
                <Bot size={18} color={BLUE} />
              </div>
              <div>
                <div style={{ fontWeight: 600, fontSize: 14, color: TEXT_LIGHT }}>Eko-Asystent RAG</div>
                <div style={{ fontSize: 11, color: GREEN, display: 'flex', alignItems: 'center', gap: 4 }}>
                  <span style={{ width: 6, height: 6, borderRadius: '50%', background: GREEN, display: 'inline-block' }} />
                  Online
                </div>
              </div>
            </div>
            <button
              onClick={handleOpenToggle}
              style={{
                background: 'none', border: 'none', color: TEXT_MUTED, cursor: 'pointer',
                padding: 4, display: 'flex', borderRadius: '50%', transition: 'background 0.2s',
              }}
              onMouseEnter={e => { e.currentTarget.style.background = 'rgba(255,255,255,0.08)'; e.currentTarget.style.color = TEXT_LIGHT }}
              onMouseLeave={e => { e.currentTarget.style.background = 'none'; e.currentTarget.style.color = TEXT_MUTED }}
            >
              <X size={18} />
            </button>
          </div>

          <div style={{ flex: 1, overflowY: 'auto', padding: 20, display: 'flex', flexDirection: 'column', gap: 16 }}>
            {messages.map(msg => {
              const isAssistant = msg.sender === 'assistant'
              return (
                <div key={msg.id} style={{
                  display: 'flex', flexDirection: 'column',
                  alignItems: isAssistant ? 'flex-start' : 'flex-end',
                  maxWidth: '85%', alignSelf: isAssistant ? 'flex-start' : 'flex-end',
                }}>
                  <div style={{
                    padding: '12px 16px',
                    borderRadius: isAssistant ? '16px 16px 16px 4px' : '16px 16px 4px 16px',
                    background: isAssistant ? 'rgba(33,38,45,0.8)' : `linear-gradient(135deg, ${BLUE}dd, #1a7fffdd)`,
                    border: `1px solid ${isAssistant ? BORDER : 'transparent'}`,
                    color: TEXT_LIGHT, fontSize: 13, lineHeight: 1.5,
                  }}>
                    {isAssistant ? renderMarkdown(msg.text) : msg.text}
                  </div>

                  {isAssistant && msg.sources?.length > 0 && (
                    <div style={{ marginTop: 6, fontSize: 10, color: TEXT_MUTED, display: 'flex', flexWrap: 'wrap', gap: 4, alignItems: 'center' }}>
                      <span style={{ display: 'flex', alignItems: 'center', gap: 3, color: YELLOW }}>
                        <Search size={9} /> Źródła:
                      </span>
                      {msg.sources.map((src, i) => (
                        <span key={i} style={{ background: 'rgba(255,255,255,0.04)', border: `1px solid ${BORDER}`, padding: '2px 6px', borderRadius: 8, fontSize: 9 }}>
                          {src}
                        </span>
                      ))}
                    </div>
                  )}
                  {isAssistant && msg.retrievedBy && (
                    <div style={{ marginTop: 2, fontSize: 9, color: TEXT_MUTED, fontStyle: 'italic' }}>
                      Wyszukano po: {msg.retrievedBy === 'keywords' ? 'słowach kluczowych' : 'treści artykułu (fallback)'}
                    </div>
                  )}
                </div>
              )
            })}

            {isLoading && (
              <div style={{
                display: 'flex', gap: 8, alignSelf: 'flex-start', alignItems: 'center',
                padding: '12px 16px', borderRadius: '16px 16px 16px 4px',
                background: 'rgba(33,38,45,0.8)', border: `1px solid ${BORDER}`,
              }}>
                <span style={{ fontSize: 13, color: TEXT_MUTED }}>Generowanie odpowiedzi...</span>
                <div style={{ display: 'flex', gap: 3 }}>
                  {[0, 0.2, 0.4].map((delay, i) => (
                    <div key={i} style={{ width: 6, height: 6, borderRadius: '50%', background: BLUE, animation: `chatPulse 1s infinite alternate ${delay}s` }} />
                  ))}
                </div>
              </div>
            )}
            <div ref={messagesEndRef} />
          </div>

          {messages.length === 1 && !isLoading && (
            <div style={{ padding: '0 20px 10px', display: 'flex', flexDirection: 'column', gap: 6 }}>
              <div style={{ fontSize: 11, color: TEXT_MUTED, fontWeight: 500 }}>Szybkie pytania:</div>
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6 }}>
                {QUICK_QUESTIONS.map((q, i) => (
                  <button
                    key={i}
                    onClick={() => handleSend(q)}
                    style={{
                      background: 'rgba(255,255,255,0.03)', border: `1px solid ${BORDER}`,
                      color: BLUE, borderRadius: 12, padding: '6px 12px', fontSize: 11,
                      cursor: 'pointer', textAlign: 'left', transition: 'all 0.2s',
                    }}
                    onMouseEnter={e => { e.currentTarget.style.background = `${BLUE}11`; e.currentTarget.style.borderColor = `${BLUE}44` }}
                    onMouseLeave={e => { e.currentTarget.style.background = 'rgba(255,255,255,0.03)'; e.currentTarget.style.borderColor = BORDER }}
                  >
                    {q}
                  </button>
                ))}
              </div>
            </div>
          )}

          <div style={{ padding: '12px 16px', borderTop: `1px solid ${BORDER}`, display: 'flex', gap: 8, background: 'rgba(255,255,255,0.01)' }}>
            <input
              type="text"
              value={inputValue}
              onChange={e => setInputValue(e.target.value)}
              onKeyPress={e => e.key === 'Enter' && handleSend()}
              placeholder="Zadaj pytanie..."
              disabled={isLoading}
              style={{
                flex: 1, padding: '10px 14px', borderRadius: 10,
                background: 'rgba(0,0,0,0.2)', border: `1px solid ${BORDER}`,
                color: TEXT_LIGHT, fontSize: 13, outline: 'none', fontFamily: 'inherit',
              }}
            />
            <button
              onClick={() => handleSend()}
              disabled={isLoading || !inputValue.trim()}
              style={{
                width: 38, height: 38, borderRadius: 10,
                background: inputValue.trim() ? BLUE : 'rgba(255,255,255,0.05)',
                color: inputValue.trim() ? '#fff' : TEXT_MUTED,
                border: 'none', cursor: inputValue.trim() ? 'pointer' : 'default',
                display: 'flex', alignItems: 'center', justifyContent: 'center', transition: 'all 0.2s',
              }}
            >
              <Send size={16} />
            </button>
          </div>
        </div>
      )}

      <style>{`
        @keyframes chatPulse {
          from { transform: scale(0.8); opacity: 0.5; }
          to   { transform: scale(1.2); opacity: 1; }
        }
      `}</style>
    </div>
  )
}
