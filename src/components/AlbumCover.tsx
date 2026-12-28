import { useEffect, useRef, useState, useSyncExternalStore } from 'react'
import type { AlbumCover as AlbumCoverData } from '../content/types'
import { useCoverPlayback } from '../hooks/useCoverPlayback'
import { resolveAsset, subscribeViewport, viewportSnapshot } from '../app/imageResources'
import { getInitialPhase, subscribeInitialPhase } from '../app/siteLoading'
import { LogoSpacer } from './LogoSpacer'

type IdleWindow = Window & typeof globalThis & {
  requestIdleCallback?: (callback: () => void, options?: { timeout: number }) => number
  cancelIdleCallback?: (id: number) => void
}

export function AlbumCover({ cover }: { cover: AlbumCoverData }) {
  const hostRef = useRef<HTMLDivElement>(null)
  const videoRef = useRef<HTMLVideoElement>(null)
  const [near, setNear] = useState(false)
  const [videoArmed, setVideoArmed] = useState(false)
  const { paused, onClick } = useCoverPlayback()
  const phase = useSyncExternalStore(subscribeInitialPhase, getInitialPhase)
  useSyncExternalStore(subscribeViewport, viewportSnapshot)
  const mobileVideo = document.documentElement.dataset.mobileVideo
  const useMobile = mobileVideo && cover.videoSrc?.endsWith('/' + mobileVideo)
    && window.matchMedia('(max-width: 768px)').matches
  const source = useMobile ? cover.videoSrc.replace('/video/', '/video/mobile/') : cover.videoSrc

  useEffect(() => {
    if (!hostRef.current) return
    if (!('IntersectionObserver' in window)) { setNear(true); return }
    // Cancel pending playback when a quick scroll takes the cover off screen.
    const observer = new IntersectionObserver(([entry]) => setNear(entry.isIntersecting))
    observer.observe(hostRef.current)
    return () => observer.disconnect()
  }, [])

  useEffect(() => {
    setVideoArmed(false)
    if (!near || phase === 'loading' || paused || !cover.videoSrc) return

    const idleWindow = window as IdleWindow
    let idleId: number | undefined
    // Keep network/video decode away from route commit and the first below-fold
    // gallery batches. The poster fully covers this short stabilization interval.
    const timer = window.setTimeout(() => {
      const arm = () => setVideoArmed(true)
      if (idleWindow.requestIdleCallback) idleId = idleWindow.requestIdleCallback(arm, { timeout: 900 })
      else arm()
    }, 1200)

    return () => {
      window.clearTimeout(timer)
      if (idleId !== undefined) idleWindow.cancelIdleCallback?.(idleId)
    }
  }, [near, phase, paused, cover.videoSrc])

  const enabled = videoArmed && near && phase !== 'loading' && !paused
  useEffect(() => {
    const video = videoRef.current
    if (!video) return
    if (!enabled) { video.pause(); return }
    void video.play().catch(() => undefined)
  }, [enabled, source])

  return (
    <div className="cover -bottom js-cover" onClick={onClick}>
      {cover.videoSrc && <div ref={hostRef} className="background-video cover-video -overlay" data-video-state={enabled ? 'playing' : 'poster'}>
        <video ref={videoRef} muted loop playsInline autoPlay={enabled} preload="none"
          src={enabled ? resolveAsset(source) : undefined}
          poster={cover.poster ? resolveAsset(cover.poster) : undefined} />
      </div>}
      <div className="cover-wrapper js-cover-wrapper">
        <LogoSpacer coverSize="small" />
        <div className="cover-content"><h1 className="cover-header -small">{cover.title}</h1></div>
        <div className="cover-aside" />
      </div>
    </div>
  )
}
