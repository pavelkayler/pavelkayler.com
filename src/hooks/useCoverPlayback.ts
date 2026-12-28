import { useState } from 'react'
import { usePrefersReducedMotion } from './usePrefersReducedMotion'

// Keep the cover still on metered/very slow connections until a tap.
// A tap never overrides the user's reduced-motion preference.
export function useCoverPlayback() {
  const reduced = usePrefersReducedMotion()
  const [waiting, setWaiting] = useState(() => {
    const connection = (navigator as Navigator & {
      connection?: { saveData?: boolean; effectiveType?: string }
    }).connection
    return !!connection?.saveData || /(^|-)2g$/.test(connection?.effectiveType || '')
  })
  return {
    paused: reduced || waiting,
    onClick: waiting && !reduced ? () => setWaiting(false) : undefined,
  }
}
