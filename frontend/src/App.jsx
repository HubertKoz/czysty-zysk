/**
 * App.jsx — SPA z 3 panelami wg struktura_stron.md
 * Panel I: Strona Główna (Dashboard + Mapa + Sidebar)
 * Panel II: Baza Wiedzy (artykuły + quiz)
 * Panel III: Profil Eko-Mieszkańca (gamifikacja)
 */
import { useState } from 'react'
import { BrowserRouter, Routes, Route } from 'react-router-dom'
import Navbar        from './components/Navbar.jsx'
import EkoAsystentChat from './components/EkoAsystentChat.jsx'
import HomePage      from './pages/HomePage.jsx'
import KnowledgePage from './pages/KnowledgePage.jsx'
import ProfilePage   from './pages/ProfilePage.jsx'
import { ProfileProvider } from './context/ProfileContext.jsx'
import { AirQualityProvider } from './context/AirQualityContext.jsx'
import { KnowledgeProvider } from './context/KnowledgeContext.jsx'

// ID sesji (localStorage) — zastępuje auth dla hackathonu
function getSessionId() {
  let id = localStorage.getItem('smogatlas_session')
  if (!id) {
    id = 'user_' + Math.random().toString(36).slice(2, 10)
    localStorage.setItem('smogatlas_session', id)
  }
  return id
}

export const SESSION_ID = getSessionId()

export default function App() {
  const [pm25, setPm25] = useState(null)

  return (
    <BrowserRouter>
      <ProfileProvider>
        <AirQualityProvider>
          <KnowledgeProvider>
            <div style={{
              background: '#0f1117',
              minHeight: '100vh',
              color: '#e8eaf0',
              fontFamily: "'Inter', system-ui, sans-serif",
            }}>
              <Navbar pm25={pm25} />
              <div className="main-content-wrapper">
                <Routes>
                  <Route path="/"       element={<HomePage onPm25={setPm25} />} />
                  <Route path="/wiedza" element={<KnowledgePage />} />
                  <Route path="/profil" element={<ProfilePage />} />
                  {/* Zachowaj stare trasy dla kompatybilności */}
                  <Route path="/location" element={<HomePage onPm25={setPm25} />} />
                  <Route path="/whatif"   element={<HomePage onPm25={setPm25} />} />
                </Routes>
              </div>
              <EkoAsystentChat />
            </div>
          </KnowledgeProvider>
        </AirQualityProvider>
      </ProfileProvider>
    </BrowserRouter>
  )
}
