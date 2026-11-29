import { useEffect } from 'react'
import { useAirQualityContext } from '../context/AirQualityContext.jsx'

export function useAirQuality(onPm25) {
  const context = useAirQualityContext()

  useEffect(() => {
    if (onPm25 && context.current?.pm25_display != null) {
      onPm25(context.current.pm25_display)
    }
  }, [context.current, onPm25])

  return context
}
