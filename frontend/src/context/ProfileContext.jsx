import { createContext, useContext, useState, useEffect, useCallback } from 'react'
import { SESSION_ID } from '../App.jsx'
import {
  getProfile,
  updateProfile,
  getLeaderboard,
  getCommunityStats,
} from '../api/client.js'

const ProfileContext = createContext(null)

export function ProfileProvider({ children }) {
  const [profile, setProfile]             = useState(null)
  const [leaderboard, setLeaderboard]     = useState(null)
  const [communityStats, setCommunityStats] = useState(null)
  const [loading, setLoading]             = useState(true)

  const load = useCallback(async () => {
    try {
      const [prof, lb, cs] = await Promise.all([
        getProfile(SESSION_ID),
        getLeaderboard(SESSION_ID),
        getCommunityStats(),
      ])
      setProfile(prof.data)
      setLeaderboard(lb.data)
      setCommunityStats(cs.data)
    } catch (e) {
      console.error('Profile load error', e)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    load()
  }, [load])

  const saveProfile = async (name, district) => {
    await updateProfile(SESSION_ID, { name, district })
    await load()
  }

  const value = {
    profile,
    leaderboard,
    communityStats,
    loading,
    saveProfile,
    reload: load,
  }

  return (
    <ProfileContext.Provider value={value}>
      {children}
    </ProfileContext.Provider>
  )
}

export function useProfileContext() {
  const context = useContext(ProfileContext)
  if (!context) {
    throw new Error('useProfileContext must be used within a ProfileProvider')
  }
  return context;
}
