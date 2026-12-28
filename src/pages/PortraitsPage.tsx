import { album } from '../content/pages/portraits'
import { GalleryPage } from './GalleryPage'
import '../styles/portraits.css'

export function PortraitsPage() {
  return <GalleryPage pageKey="portraits" album={album} />
}
