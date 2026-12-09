import { lazy, Suspense, useState, useRef } from 'react'
import { useQuery } from '@tanstack/react-query'
import { api } from './api'
import './gallery.css'
const InteractiveGallery = lazy(() => import('./interactive-gallery').then(module => ({default:module.InteractiveGallery})))

type Figure = {
  id: string; title: string; description: string; observation: string; metric: string;
  day: string; category: string; source: string; privacy: string; available: boolean; download: boolean
}

const figureUrl = (id: string) => '/api/v1/research/figure/' + encodeURIComponent(id)
const pageSize = 12

export default function Gallery() {
  const [tab, setTab] = useState<'history' | 'interactive'>('history')
  return <>
    <header className="page-title"><h1>Figure gallery</h1></header>
    <div className="filters">
      <button aria-pressed={tab === 'history'} onClick={() => setTab('history')}>Historical experiment figures</button>
      <button aria-pressed={tab === 'interactive'} onClick={() => setTab('interactive')}>Interactive research visualizations</button>
    </div>
    {tab === 'history' ? <HistoricalGallery/> : <Suspense fallback={<p role="status">Loading interactive figures…</p>}><InteractiveGallery/></Suspense>}
  </>
}

function HistoricalGallery() {
  const {data = [], isPending, error} = useQuery({
    queryKey: ['historical-figures'], queryFn: () => api<Figure[]>('/research/figures'),
  })
  const [day, setDay] = useState('')
  const [category, setCategory] = useState('')
  const [search, setSearch] = useState('')
  const [page, setPage] = useState(0)
  const [selectedId, setSelectedId] = useState('')
  const [failedImages, setFailedImages] = useState<string[]>([])
  const viewer = useRef<HTMLElement>(null)
  const categories = [...new Set(data.map(figure => figure.category))].sort()
  const days = [...new Set(data.map(figure => figure.day))].sort()
  const filtered = data.filter(figure =>
    (!day || figure.day === day) && (!category || figure.category === category) &&
    (figure.title + ' ' + figure.id).toLowerCase().includes(search.trim().toLowerCase()),
  )
  const index = filtered.findIndex(figure => figure.id === selectedId)
  const selected = filtered[index]
  function select(figure: Figure) {
    setSelectedId(figure.id)
    requestAnimationFrame(() => viewer.current?.focus())
  }
  function markFailed(id: string) {
    setFailedImages(previous => previous.includes(id) ? previous : [...previous, id])
  }
  return <section aria-label="Historical experiment figures">
    <div className="filters">
      <label>Figure day<select value={day} onChange={event => {setDay(event.target.value); setPage(0)}}>
        <option value="">All days</option>{days.map(value => <option key={value}>{value}</option>)}
      </select></label>
      <label>Figure category<select value={category} onChange={event => {setCategory(event.target.value); setPage(0)}}>
        <option value="">All categories</option>{categories.map(value => <option key={value}>{value}</option>)}
      </select></label>
      <label>Search historical figures<input value={search} onChange={event => {setSearch(event.target.value); setPage(0)}}/></label>
    </div>
    {category === 'Computational regions' && <div className="card region-legend">
      <p><b className="low-interest">LOI / LIA</b> Low Interest Area</p>
      <p><b className="medium-interest">MOI / MIA</b> Medium Interest Area</p>
      <p><b className="high-interest">HOI / HIA</b> High Interest Area</p>
      <p>These computational categories describe reference-derived image structure. They have no validated role in tumour segmentation.</p>
    </div>}
    {error && <p role="alert">{error.message}</p>}
    {isPending && <p role="status">Loading historical figures…</p>}
    {selected && <article className="card historical-viewer" ref={viewer} tabIndex={-1} aria-label="Historical figure viewer">
      <h2>{selected.title}</h2>
      <p>{selected.id} · {selected.day} · {selected.category} · {selected.privacy}</p>
      {selected.available && !failedImages.includes(selected.id)
        ? <img src={figureUrl(selected.id)} alt={selected.title} onError={() => markFailed(selected.id)}/>
        : <p role="status">Figure file unavailable in this installation.</p>}
      <p>{selected.description}</p><p>{selected.observation}</p>
      <dl><dt>Metric definition</dt><dd>{selected.metric}</dd><dt>Source experiment</dt><dd>{selected.source}</dd></dl>
      <div className="filters">
        <button disabled={index === 0} onClick={() => select(filtered[index - 1])}>Previous figure</button>
        <button disabled={index + 1 === filtered.length} onClick={() => select(filtered[index + 1])}>Next figure</button>
        <button onClick={() => void (document.fullscreenElement ? document.exitFullscreen() : viewer.current?.requestFullscreen())}>Toggle figure fullscreen</button>
        {selected.available && !failedImages.includes(selected.id) && selected.download && <a href={figureUrl(selected.id) + '?download=true'} download>Download figure PNG</a>}
      </div>
    </article>}
    {!isPending && <p role="status">{filtered.length} matching figures</p>}
    <div className="historical-grid">
      {filtered.slice(page * pageSize, (page + 1) * pageSize).map(figure => <button
        className="card historical-thumbnail" key={figure.id} onClick={() => select(figure)}
      >
        {figure.available && !failedImages.includes(figure.id)
          ? <img src={figureUrl(figure.id) + '?thumbnail=true'} width={360} height={220} loading="lazy" alt="" onError={() => markFailed(figure.id)}/>
          : <span className="thumbnail-unavailable">Preview unavailable</span>}
        <strong>{figure.title}</strong><small>{figure.id} · {figure.day}</small>
      </button>)}
    </div>
    {filtered.length > pageSize && <div className="filters">
      <button disabled={page === 0} onClick={() => setPage(page - 1)}>Previous page</button>
      <span>Page {page + 1} of {Math.ceil(filtered.length / pageSize)}</span>
      <button disabled={(page + 1) * pageSize >= filtered.length} onClick={() => setPage(page + 1)}>Next page</button>
    </div>}
  </section>
}
