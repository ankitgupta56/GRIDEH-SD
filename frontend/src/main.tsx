import { useEffect, useState } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter, Link, NavLink, Route, Routes, useLocation } from 'react-router-dom'
import { QueryClient, QueryClientProvider, useQuery } from '@tanstack/react-query'
import { Activity, ArrowDownToLine, BarChart3, BookOpen, BrainCircuit, ChevronRight, Database, FlaskConical, Home, Image, Layers, LayoutDashboard, Menu, Moon, ScanLine, Settings, Sun, Type, X, FileText } from 'lucide-react'
import { api, n, type Capabilities, type Model, type Research } from './api'
import { ChartView } from './charts'
import { Extraction, Failure, Regions, Studio } from './studio'
import './style.css'

const nav=[
  {name:'Workspace', items:[['/', 'Home',Home],['/overview','Research overview',LayoutDashboard]]},
  {name:'Embedding tools',items:[['/text','Text-in-Image',Type],['/image','Image-in-Image',Image],['/report','Synthetic reports',FileText],['/extract','Extraction & recovery',ArrowDownToLine],['/regions','Region analyzer',ScanLine]]},
  {name:'Research',items:[['/models','Model architecture',BrainCircuit],['/dataset','Dataset & EDA',Database],['/training','Training analytics',Activity],['/evaluation','Independent testing',FlaskConical],['/capacity','Capacity & quality',BarChart3],['/gallery','Figure gallery',Layers]]},
  {name:'Reference',items:[['/methods','Methodology',BookOpen],['/settings','Settings',Settings]]},
] as const
const qc=new QueryClient({defaultOptions:{queries:{retry:false,staleTime:60000}}})

function useResearch(section:string) {return useQuery({queryKey:['research',section],queryFn:()=>api<Research>('/research/'+section)})}
const workflow=[
  ['Mask','Lock even checkerboard positions as the decoder’s reference.'],
  ['Predict','Estimate odd pixels using the selected reference-only predictor.'],
  ['Classify','Assign computational interest regions from invariant reference features.'],
  ['Check capacity','Count safe, policy-eligible slots and measure recovery metadata.'],
  ['Embed','Expand signed prediction errors and preserve the recovery chunk in PNG.'],
  ['Recover','Recover typed bytes and verify the cover and payload against embedded checksums.'],
]
function Workflow(){const [step,setStep]=useState(0);return <section className="card workflow"><div className="card-heading"><div><span className="eyebrow">Protocol workflow</span><h2>How exact recovery works</h2></div><BrainCircuit className="teal"/></div><div className="steps">{workflow.map(([label],i)=><button key={label} className={step===i?'selected':''} onClick={()=>setStep(i)} aria-pressed={step===i}>{label}</button>)}</div><p aria-live="polite">{workflow[step][1]}</p></section>}
function StatCards(){const r=useResearch('overview');return <><Failure error={r.error}/>{r.data?.counts&&<div className="stat-grid">{[['Eligible images','eligible','Curated split'],['Held-out covers','test','Primary coverage'],['Exact recoveries','accepted','Accepted independent requests'],['Capacity rejections','rejected','Across all independent requests']].map(([label,key,source])=><article className="card stat" key={key}><p>{label}</p><strong>{n(r.data?.counts?.[key])}</strong><span>{source}</span></article>)}</div>}</>}
function HomePage(){return <><div className="hero"><div><div className="eyebrow"><span className="status-dot"/> Research workspace</div><h1>Hide a payload.<br/><em>Recover every pixel.</em></h1><p>Reversible data hiding for grayscale images with fixed-reference prediction and capacity-aware embedding.</p><div className="toolbar"><Link className="button primary" to="/text">Open text studio</Link><Link className="button" to="/overview">Explore research</Link></div></div><figure><img src="/api/v1/demo/samples/rings" alt="Procedural grayscale ring phantom"/><figcaption><span className="status-dot"/> Synthetic ring phantom</figcaption></figure></div><StatCards/><Workflow/><div className="studio-grid"><article className="card"><h2>Research architecture</h2><p>Dual-Branch CNN combines local and contextual features. The local CNN recorded lower validation MAE.</p><Link to="/models">Compare predictors</Link></article><article className="card"><h2>Frozen operating policy</h2><p>Classical median, uniform thresholds 1 / 1, HIA protected. Independent recovery is measured among accepted requests.</p><Link to="/evaluation">See held-out evaluation</Link></article></div></>}
const descriptions:Record<string,[string,string,string]>={
  overview:['Research overview','Verified counts and recovery denominators.','overview'],
  dataset:['Dataset & EDA','Approved aggregates from the frozen split and training-only EDA.','dataset'],
  training:['Training analytics','Day 2 learning curves and fixed-validation pixel-prediction results.','training'],
  evaluation:['Independent testing','Full primary evaluation on 1,789 covers and secondary comparisons on 36 matched covers.','evaluation'],
  capacity:['Capacity & image quality','Measured distortion and file overhead for accepted requests.','comparison'],
}
function Dashboard({page}:{page:string}){
  const [title,description,section]=descriptions[page]
  const r=useResearch(section)
  const [search,setSearch]=useState('')
  const [limit,setLimit]=useState(6)
  const filtered=r.data?.charts.filter(c=>(c.title+' '+c.scope).toLowerCase().includes(search.toLowerCase()))??[]
  return <><header className="page-title"><span className="eyebrow">Verified research</span><h1>{title}</h1><p>{description}</p></header>
    {page==='overview'&&<StatCards/>}
    <Failure error={r.error}/>{r.isPending&&<div className="skeleton" role="status">Loading measured aggregates…</div>}
    <label className="search-label">Find a metric<input placeholder="Search charts" value={search} onChange={e=>{setLimit(6);setSearch(e.target.value)}}/></label>
    <div className="chart-grid">{filtered.slice(0,limit).map(c=><ChartView key={c.id} chart={c}/>)}</div>
    {!r.isPending&&filtered.length===0&&<p className="notice">{r.data?.message??'No verified chart matches this filter.'}</p>}
    {filtered.length>limit&&<button onClick={()=>setLimit(limit+6)}>Show more charts ({filtered.length-limit})</button>}</>
}
function Models(){const m=useQuery({queryKey:['models'],queryFn:()=>api<Model[]>('/models')});const [branch,setBranch]=useState('Fusion');const r=useResearch('training');const notes:Record<string,string>={'Input':'Masked uint8 intensity scaled by 255 plus a binary reference channel.','Local branch':'Two 3×3 convolutions; 5×5 receptive field.','Context branch':'Dilations 2 and 3; 11×11 receptive field.','Fusion':'Concatenate branch features, apply pointwise fusion, and predict a residual around cardinal-neighbor mean.','Rounding':'Clip to [0,1], scale to 255, and round half up.'};return <><header className="page-title"><span className="eyebrow">Pixel predictors</span><h1>Model architecture</h1><p>Dual-Branch CNN is the main research architecture. Classical median is the frozen operating default.</p></header>
  <section className="card workflow"><h2>Dual-Branch CNN · 3,385 parameters</h2><div className="steps">{Object.keys(notes).map(k=><button className={k===branch?'selected':''} onClick={()=>setBranch(k)} key={k}>{k}</button>)}</div><p>{notes[branch]}</p></section>
  <Failure error={m.error}/><section className="card"><div className="table-scroll"><table><thead><tr><th>Predictor</th><th>Role</th><th>Device</th><th>Availability</th></tr></thead><tbody>{m.data?.map(model=><tr key={model.id}><th>{model.name}</th><td>{model.role}</td><td>{model.device}</td><td>{model.status.replaceAll('_',' ')}</td></tr>)}</tbody></table></div></section><div className="chart-grid">{r.data?.charts.filter(c=>['predictor-mae','predictor-rmse','gpu-latency'].includes(c.id)).map(c=><ChartView key={c.id} chart={c}/>)}</div></>}
function Gallery(){
  const [day,setDay]=useState('all');const [search,setSearch]=useState('')
  const sections=[['dataset','Day 2'],['training','Day 2'],['day3','Day 3'],['evaluation','Day 4'],['comparison','Day 4']]
  const q=useQuery({queryKey:['gallery-aggregates'],queryFn:()=>Promise.all(sections.map(([section])=>api<Research>('/research/'+section)))})
  const all=q.data?.flatMap((item,index)=>item.charts.map(chart=>({chart,day:sections[index][1],category:sections[index][0]})))??[]
  const [category,setCategory]=useState('all');const [selected,setSelected]=useState('')
  const visible=all.filter(row=>(day==='all'||row.day===day)&&(category==='all'||row.category===category)&&row.chart.title.toLowerCase().includes(search.toLowerCase()))
  const chart=visible.find(r=>r.chart.id===selected)?.chart
  return <><header className="page-title"><span className="eyebrow">Research figures</span><h1>Figure gallery</h1><p>Reviewed aggregate datasets rendered as interactive figures. Private galleries are excluded.</p></header>
  <div className="filters"><label>Day<select value={day} onChange={e=>setDay(e.target.value)}>{['all','Day 2','Day 3','Day 4'].map(d=><option key={d}>{d}</option>)}</select></label><label>Category<select value={category} onChange={e=>setCategory(e.target.value)}>{['all',...sections.map(([section])=>section)].map(d=><option key={d}>{d}</option>)}</select></label><label>Search<input value={search} onChange={e=>setSearch(e.target.value)}/></label></div>
  <Failure error={q.error}/>{chart&&<ChartView chart={chart}/>}
  <div className="gallery-list">{visible.map(({chart,day,category})=><button key={chart.id} className="card" onClick={()=>setSelected(chart.id)}><BarChart3 size={19}/><b>{chart.title}</b><span>{day} · {category}</span></button>)}</div></>
}
function Methodology(){return <><header className="page-title"><span className="eyebrow">Protocol reference</span><h1>Research methodology</h1><p>Reference invariance, signed expansion and checked PNG recovery.</p></header><Workflow/><section className="card"><h2>Interpretation and limitations</h2><p>Recovery is conditional on acceptance. PNG metadata must be preserved and installed assets must match. Checksums detect inconsistency and do not authenticate senders.</p><p>LIA/MIA/HIA are computational categories. Dataset provenance and patient-level independence are unverified.</p><a href="https://github.com/ankitgupta56/GRIDEH-SD" target="_blank" rel="noreferrer">Read project documentation</a></section></>}
function AppSettings(){const {data,error}=useQuery({queryKey:['capability'],queryFn:()=>api<Capabilities>('/capabilities')});return <><header className="page-title"><span className="eyebrow">Application settings</span><h1>Application information</h1></header><Failure error={error}/>{data&&<section className="card"><h2>{data.mode==='local'?'Local research mode':'Synthetic public-demo profile'}</h2><p>Native PNG maximum side: {data.max_side} pixels. Session artifact expiry: {data.expires_seconds} seconds.</p><p>{data.uploads?'Local uploads are enabled on this loopback instance.':'Arbitrary uploads and external extraction are disabled.'}</p><p>Gemini: {data.gemini?'configured; explicit consent required':'unavailable; offline templates available'}</p><a href="http://127.0.0.1:8000/docs">Local API documentation</a></section>}</>}
function App(){
  const location=useLocation()
  const [theme,setTheme]=useState(()=>localStorage.getItem('grideh-theme')==='light'?'light':'dark')
  const [open,setOpen]=useState(false)
  const [compact,setCompact]=useState(false)
  const mode=useQuery({queryKey:['capability'],queryFn:()=>api<Capabilities>('/capabilities')})
  useEffect(()=>{document.documentElement.dataset.theme=theme;localStorage.setItem('grideh-theme',theme)},[theme])
  const current=nav.flatMap(g=>g.items.map(i=>({path:i[0],label:i[1]}))).find(i=>i.path===location.pathname)
  return <div className={'shell '+(compact?'compact':'')}><a className="skip" href="#content">Skip to content</a>
  {open&&<button className="shade" aria-label="Close navigation" onClick={()=>setOpen(false)}/>}
  <aside className={'sidebar '+(open?'open':'')}><Link to="/" className="brand" onClick={()=>setOpen(false)}><span className="logo"><ScanLine size={22}/></span><span><strong>GRIDEH-SD</strong><small>Research Studio</small></span></Link>
    <nav aria-label="Main navigation">{nav.map(group=><div className="nav-group" key={group.name}><p>{group.name}</p>{group.items.map(([path,label,Icon])=><NavLink end to={path} key={path} title={label} onClick={()=>setOpen(false)}><Icon size={17}/><span>{label}</span></NavLink>)}</div>)}</nav>
    <div className="sidebar-footer"><span className="status-dot"/><span>{mode.data?.mode==='demo'?'Synthetic demo':'Local research'} · GRDH v1</span></div></aside>
  <div className="workspace"><header className="topbar"><button className="icon mobile-menu" aria-label="Open navigation" onClick={()=>setOpen(v=>!v)}>{open?<X size={20}/>:<Menu size={20}/>}</button><button className="icon desktop-menu" aria-label="Toggle sidebar" onClick={()=>setCompact(v=>!v)}><Menu size={18}/></button>
  <div className="crumb"><Link to="/">Workspace</Link><ChevronRight size={14}/><b>{current?.label??'Page'}</b></div>
  <div className="top-actions"><span className="mode"><span className="status-dot"/>{mode.data?.mode==='demo'?'Synthetic demo':mode.data?.mode==='local'?'Local research':'Service pending'}</span><button className="icon" aria-label="Toggle color theme" onClick={()=>setTheme(theme==='dark'?'light':'dark')}>{theme==='dark'?<Sun size={18}/>:<Moon size={18}/>}</button></div></header>
  <main id="content"><Routes>
    <Route path="/" element={<HomePage/>}/>{Object.keys(descriptions).map(key=><Route key={key} path={'/'+key} element={<Dashboard key={key} page={key}/>}/>)}
    <Route path="/text" element={<Studio key="text" kind="text"/>}/><Route path="/image" element={<Studio key="image" kind="image"/>}/><Route path="/report" element={<Studio key="report" kind="report"/>}/>
    <Route path="/extract" element={<Extraction/>}/><Route path="/regions" element={<Regions/>}/><Route path="/models" element={<Models/>}/><Route path="/gallery" element={<Gallery/>}/><Route path="/methods" element={<Methodology/>}/><Route path="/settings" element={<AppSettings/>}/>
    <Route path="*" element={<section className="card"><h1>Page unavailable</h1><Link to="/">Return home</Link></section>}/>
  </Routes></main></div></div>
}
createRoot(document.getElementById('root')!).render(<QueryClientProvider client={qc}><BrowserRouter><App/></BrowserRouter></QueryClientProvider>)
