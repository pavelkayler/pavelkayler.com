import { album } from '../content/pages/projects'
import { GalleryPage } from './GalleryPage'
import '../styles/projects.css'

export function ProjectsPage() {
  return <GalleryPage pageKey="projects" album={album} />
}
