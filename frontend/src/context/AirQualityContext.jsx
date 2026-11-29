import { createContext, useContext, useState, useEffect, useCallback } from 'react'
import {
  getCurrentLoc,
  getLocForecast,
  getMapSensors,
} from '../api/client.js'

const AirQualityContext = createContext(null)
const NS = [49.6247, 20.7122]

export function AirQualityProvider({ children }) {
  const [current, setCurrent]     = useState(null)
  const [weather, setWeather]     = useState(null)
  const [sensors, setSensors]     = useState([])
  const [loading, setLoading]     = useState(true)

  const loadAll = useCallback(async (onPm25) => {
    setLoading(true)
    const loc = { lat: NS[0], lon: NS[1] }
    try {
      const results = await Promise.allSettled([
        getCurrentLoc(loc),
        getMapSensors({ lat: NS[0], lon: NS[1], radius_km: 15 }),
        getLocForecast({ lat: NS[0], lon: NS[1], horizon: 1, include_ai: false }),
      ])

      const [currRes, sensRes, foreRes] = results

      if (currRes.status === 'fulfilled') {
        setCurrent(currRes.value.data)
        onPm25?.(currRes.value.data?.pm25_display)
      }
      if (sensRes.status === 'fulfilled') {
        setSensors(sensRes.value.data)
      }
      if (foreRes.status === 'fulfilled') {
        setWeather(foreRes.value.data?.weather ?? null)
      }
    } catch (e) {
      console.error('Air quality load error', e)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    loadAll()
  }, [loadAll])

  const value = {
    current,
    weather,
    sensors,
    loading,
    reload: loadAll,
  }

  return (
    <AirQualityContext.Provider value={value}>
      {children}
    </AirQualityContext.Provider>
  )
}

export function useAirQualityContext() {
  const context = useContext(AirQualityContext)
  if (!context) {
    throw new Error('useAirQualityContext must be used within an AirQualityProvider')
  }
  return context;
}
