import { homeContent } from './pages/home'
import { worksContent } from './pages/works'
import { contactsContent } from './pages/contacts'
import { album as portraits } from './pages/portraits'
import { album as projects } from './pages/projects'
import { album as brands } from './pages/brands'
import { siteLogo } from './site'
import type { ImageSpec } from '../app/imageResources'

// Use the same candidate for intent prefetch, startup and the rendered image.
// The HTML preloads in copy-react-assets.mjs cover the common 640px case.
export const WORKS_IMAGE = {
  sizes: '(max-width: 539px) 100vw, (max-width: 768px) 50vw, 33vw',
  maxDpr: 1,
}
export const CONTACT_IMAGE = { sizes: '(max-width: 768px) 100vw, 320px', maxDpr: 1 }
// Allow for column gutters. Target 320px for the ~337px desktop tiles so
// a 2x display can use 640px previews instead of jumping to 1280px.
export const GALLERY_IMAGE_SIZES = '(max-width: 768px) 46vw, (max-width: 1024px) 31vw, 320px'
export const GALLERY_MAX_DPR = 2
export const RELATED_IMAGE_SIZES = '(max-width: 768px) 100vw, 50vw'
export const albums = { '/portraits': portraits, '/projects': projects, '/brands': brands }
export const allRoutes = ['/', '/works', '/contacts', ...Object.keys(albums)]
export const normalizeRoute = (path: string) => path.split(/[?#]/, 1)[0].replace(/\/+$/, '') || '/'
export const logoSpec: ImageSpec = { src: siteLogo.src }

export function screenPlan(path: string): ImageSpec[] {
  path = normalizeRoute(path)
  if (path === '/') return [logoSpec, { ...homeContent.cover.slides[0], sizes: '100vw' }]
  if (path === '/works') return worksContent.cards.map(card => ({ ...card.image, ...WORKS_IMAGE }))
  if (path === '/contacts') return [{ ...contactsContent.image, ...CONTACT_IMAGE }]
  const album = albums[path as keyof typeof albums]
  if (!album) return []

  // Covered albums show only the cover in the initial viewport. Do not spend the
  // click/entry window decoding gallery photos that are still below the fold.
  if (album.cover?.poster) return [{ src: album.cover.poster }]

  // Uncovered albums (Brands) start directly with the gallery, so prime its first row.
  return album.photos.slice(0, 3).map(photo => ({
    ...photo.image, sizes: GALLERY_IMAGE_SIZES, maxDpr: GALLERY_MAX_DPR,
  }))
}
export function startupPlan(path: string): ImageSpec[] {
  // On narrow screens the cards stack. The final DOM check also decodes any
  // other visible cards without waiting for the ones below the fold.
  const images = screenPlan(path)
  return path === '/works' && window.matchMedia('(max-width: 768px)').matches
    ? images.slice(0, 1) : images
}
