import { Link } from 'react-router-dom'
import { worksContent } from '../content/pages/works'
import { WORKS_IMAGE } from '../content/loading-plan'
import { prefetchRoute } from '../app/prefetch'
import { LogoSpacer } from '../components/LogoSpacer'
import { StructuredImage } from '../components/StructuredImage'
import { usePageMeta } from '../hooks/usePageMeta'
import '../styles/works-images.css'

export function WorksPage() {
  usePageMeta('works')

  return (
    <div className="react-route native-react-page works-route">
      <main className="page-main js-main">
        <LogoSpacer />
        <h1 className="works-page-title">Works</h1>

        <div className="sections-container -small-pad-before -small-pad-after -full-width -visible">
          <div className="sections-container-inner"><div className="section-container">
            <div className="listing js-listing" data-format="portrait" data-hover="underline">
              {worksContent.cards.map((card, index) => {
                const warm = () => prefetchRoute(card.to, 5)
                const demand = () => prefetchRoute(card.to, 0)
                return (
                  <div className="listing-item js-listing-item" key={card.to}>
                    <Link className="listing-link" to={card.to} onPointerEnter={warm} onFocus={warm} onPointerDown={demand}>
                      <StructuredImage image={card.image} {...WORKS_IMAGE} loading="eager"
                        fetchPriority={index === 0 ? 'high' : 'auto'} />
                      <div className="listing-caption"><div className="listing-title"><span>{card.title}</span></div></div>
                    </Link>
                  </div>
                )
              })}
            </div>
          </div></div>
        </div>

        <div className="sections-container -small-pad-before -small-pad-after -listing-postfix -medium-width -visible">
          <div className="sections-container-inner"><div className="section-container text-section wysiwyg">
            <blockquote>{worksContent.quote.map((line) => <p style={{ textAlign: 'right' }} key={line}>{line}</p>)}</blockquote>
          </div></div>
        </div>
      </main>
    </div>
  )
}
