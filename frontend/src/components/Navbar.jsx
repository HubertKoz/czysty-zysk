import { NavLink } from 'react-router-dom'
import { Globe, BookOpen, User, Wind } from 'lucide-react'

const NAV_ITEMS = [
  { to: '/',       Icon: Globe,     label: 'Strona Główna' },
  { to: '/wiedza', Icon: BookOpen,  label: 'Baza Wiedzy'   },
  { to: '/profil', Icon: User,      label: 'Mój Profil'    },
]

const glass = {
  background: 'rgba(15,17,23,0.82)',
  backdropFilter: 'blur(16px)',
  WebkitBackdropFilter: 'blur(16px)',
  borderBottom: '1px solid rgba(255,255,255,0.07)',
}

const glassBottom = {
  background: 'rgba(15,17,23,0.92)',
  backdropFilter: 'blur(16px)',
  WebkitBackdropFilter: 'blur(16px)',
  borderTop: '1px solid rgba(255,255,255,0.07)',
}

function pm25ToColor(pm25) {
  if (pm25 == null) return '#484f58'
  if (pm25 < 12)   return '#00e400'
  if (pm25 < 35)   return '#ddcc00'
  if (pm25 < 55)   return '#ff7e00'
  return '#ff3030'
}

export default function Navbar({ pm25 = null }) {
  const aqiColor = pm25ToColor(pm25)

  return (
    <>
      <nav style={{
        ...glass,
        position: 'fixed', top: 0, left: 0, right: 0, zIndex: 9000,
        height: 56, display: 'flex', alignItems: 'center',
        padding: '0 24px', gap: 0,
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginRight: 32 }}>
          <Wind size={22} color="#58a6ff" />
          <span style={{ fontWeight: 700, fontSize: 16, color: '#e8eaf0', letterSpacing: '0.03em' }}>
            Czysty<span style={{ color: '#58a6ff' }}>Zysk</span>
          </span>
        </div>

        <div className="desktop-nav-links" style={{ display: 'flex', gap: 4, flex: 1 }}>
          {NAV_ITEMS.map(({ to, Icon, label }) => (
            <NavLink
              key={to}
              to={to}
              end={to === '/'}
              style={({ isActive }) => ({
                display: 'flex', alignItems: 'center', gap: 6,
                padding: '6px 16px', borderRadius: 8, textDecoration: 'none',
                fontSize: 14, fontWeight: isActive ? 600 : 400,
                color: isActive ? '#58a6ff' : '#8b949e',
                background: isActive ? 'rgba(88,166,255,0.10)' : 'transparent',
                transition: 'all 0.2s',
              })}
            >
              <Icon size={16} />
              <span className="nav-label">{label}</span>
            </NavLink>
          ))}
        </div>

        {pm25 != null && (
          <div style={{
            display: 'flex', alignItems: 'center', gap: 8,
            padding: '4px 14px', borderRadius: 20,
            border: `1px solid ${aqiColor}44`,
            background: `${aqiColor}11`,
          }}>
            <span style={{
              width: 8, height: 8, borderRadius: '50%', background: aqiColor,
              boxShadow: `0 0 6px ${aqiColor}`, animation: 'pulse 2s infinite',
              display: 'inline-block',
            }} />
            <span style={{ fontSize: 13, color: aqiColor, fontWeight: 600 }}>
              PM2.5: {pm25} µg/m³
            </span>
          </div>
        )}
      </nav>

      <nav style={{
        ...glassBottom,
        position: 'fixed', bottom: 0, left: 0, right: 0, zIndex: 9000,
        height: 60, display: 'flex', alignItems: 'stretch', padding: '0 8px',
      }} className="mobile-nav">
        {NAV_ITEMS.map(({ to, Icon, label }) => (
          <NavLink
            key={to}
            to={to}
            end={to === '/'}
            style={({ isActive }) => ({
              flex: 1, display: 'flex', flexDirection: 'column',
              alignItems: 'center', justifyContent: 'center',
              gap: 3, textDecoration: 'none',
              color: isActive ? '#58a6ff' : '#484f58',
              fontSize: 10, fontWeight: isActive ? 600 : 400,
            })}
          >
            <Icon size={22} />
            <span>{label.split(' ')[0]}</span>
          </NavLink>
        ))}
      </nav>

      <style>{`
        @keyframes pulse {
          0%, 100% { opacity: 1; }
          50% { opacity: 0.5; }
        }
        @media (min-width: 768px) {
          .mobile-nav { display: none !important; }
          .nav-label { display: inline; }
        }
        @media (max-width: 767px) {
          .nav-label { display: none; }
          .desktop-nav-links { display: none !important; }
        }
      `}</style>
    </>
  )
}
