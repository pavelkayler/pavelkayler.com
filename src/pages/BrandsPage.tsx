import { album } from '../content/pages/brands'
import { GalleryPage } from './GalleryPage'
import '../styles/brands.css'

export function BrandsPage() {
  return <GalleryPage pageKey="brands" album={album} />
}
