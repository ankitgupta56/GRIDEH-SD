import { lazy, Suspense, useEffect, useState } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter, Link, NavLink, Route, Routes, useLocation } from 'react-router-dom'
import { QueryClient, QueryClientProvider, useQuery } from '@tanstack/react-query'
import { Activity, ArrowDownToLine, BarChart3, BookOpen, BrainCircuit, ChevronRight, Database, FlaskConical, Home, Image, Layers, LayoutDashboard, Menu, Moon, ScanLine, Settings, Sun, Type, X, FileText } from 'lucide-react'
import { api, defaultCoverSample, geminiStatus, type Capabilities, type Model, type Research } from './api'
import { Failure } from './feedback'
import { StatCards } from './research-summary'

const ChartView = lazy(() => import('./charts').then(module => ({default:module.ChartView})))
const Studio = lazy(() => import('./studio').then(module => ({default:module.Studio})))
const Extraction = lazy(() => import('./studio').then(module => ({default:module.Extraction})))
const Regions = lazy(() => import('./studio').then(module => ({default:module.Regions})))
const Dashboard = lazy(() => import('./dashboard'))
const Gallery = lazy(() => import('./gallery'))
const Admin = lazy(() => import('./admin'))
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

function HomePage(){return <><div className="hero"><div><div className="eyebrow"><span className="status-dot"/> Research workspace</div><h1>Hide a payload.<br/><em>Recover every pixel.</em></h1><p>Reversible data hiding for grayscale images with fixed-reference prediction and capacity-aware embedding.</p><div className="toolbar"><Link className="button primary" to="/text">Open text studio</Link><Link className="button" to="/overview">Explore research</Link></div></div><figure><img src={'/api/v1/demo/samples/'+defaultCoverSample} alt="Synthetic axial brain MRI phantom"/><figcaption><span className="status-dot"/> Synthetic brain MRI</figcaption></figure></div><StatCards/><Workflow/><div className="studio-grid"><article className="card"><h2>Research architecture</h2><p>Dual-Branch CNN combines local and contextual features. The local CNN recorded lower validation MAE.</p><Link to="/models">Compare predictors</Link></article><article className="card"><h2>Frozen operating policy</h2><p>Classical median, uniform thresholds 1 / 1, HIA protected. Independent recovery is measured among accepted requests.</p><Link to="/evaluation">See held-out evaluation</Link></article></div></>}
function Models(){const m=useQuery({queryKey:['models'],queryFn:()=>api<Model[]>('/models')});const [branch,setBranch]=useState('Fusion');const r=useResearch('training');const notes:Record<string,string>={'Input':'Masked uint8 intensity scaled by 255 plus a binary reference channel.','Local branch':'Two 3×3 convolutions; 5×5 receptive field.','Context branch':'Dilations 2 and 3; 11×11 receptive field.','Fusion':'Concatenate branch features, apply pointwise fusion, and predict a residual around cardinal-neighbor mean.','Rounding':'Clip to [0,1], scale to 255, and round half up.'};return <><header className="page-title"><span className="eyebrow">Pixel predictors</span><h1>Model architecture</h1><p>Dual-Branch CNN is the main research architecture. Classical median is the frozen operating default.</p></header>
  <section className="card workflow"><h2>Dual-Branch CNN · 3,385 parameters</h2><div className="steps">{Object.keys(notes).map(k=><button className={k===branch?'selected':''} onClick={()=>setBranch(k)} key={k}>{k}</button>)}</div><p>{notes[branch]}</p></section>
  <Failure error={m.error}/><section className="card"><div className="table-scroll"><table><thead><tr><th>Predictor</th><th>Role</th><th>Device</th><th>Availability</th></tr></thead><tbody>{m.data?.map(model=><tr key={model.id}><th>{model.name}</th><td>{model.role}</td><td>{model.device}</td><td>{model.status.replaceAll('_',' ')}</td></tr>)}</tbody></table></div></section><div className="chart-grid">{r.data?.charts.filter(c=>['predictor-mae','predictor-rmse','gpu-latency'].includes(c.id)).map(c=><ChartView key={c.id} chart={c}/>)}</div></>}
function Methodology(){return <><header className="page-title"><span className="eyebrow">Protocol reference</span><h1>Research methodology</h1><p>Reference invariance, signed expansion and checked PNG recovery.</p></header><Workflow/><section className="card"><h2>Interpretation and limitations</h2><p>Recovery is conditional on acceptance. PNG metadata must be preserved and installed assets must match. Checksums detect inconsistency and do not authenticate senders.</p><p>LIA/MIA/HIA are computational categories. Dataset provenance and patient-level independence are unverified.</p><a href="https://github.com/ankitgupta56/GRIDEH-SD" target="_blank" rel="noreferrer">Read project documentation</a></section></>}
function AppSettings(){const {data,error}=useQuery({queryKey:['capability'],queryFn:()=>api<Capabilities>('/capabilities')});return <><header className="page-title"><span className="eyebrow">Application settings</span><h1>Application information</h1></header><Failure error={error}/>{data&&<section className="card"><h2>{data.mode==='local'?'Local research mode':'Synthetic public-demo profile'}</h2><p>Native PNG maximum side: {data.max_side} pixels. Session artifact expiry: {data.expires_seconds} seconds.</p><p>{data.uploads?'Local uploads are enabled on this loopback instance.':'Arbitrary uploads and external extraction are disabled.'}</p><p>{geminiStatus(data)}</p>{data.mode==='local'&&<a href="http://127.0.0.1:8000/docs">Local API documentation</a>}{data.admin_configured&&<Link to="/admin">Gemini administration</Link>}</section>}</>}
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
  <main id="content"><Suspense fallback={<p role="status">Loading page?</p>}><Routes>
    <Route path="/" element={<HomePage/>}/>{['overview','dataset','training','evaluation','capacity'].map(key=><Route key={key} path={'/'+key} element={<Dashboard key={key} page={key}/>}/>)}
    <Route path="/text" element={<Studio key="text" kind="text"/>}/><Route path="/image" element={<Studio key="image" kind="image"/>}/><Route path="/report" element={<Studio key="report" kind="report"/>}/>
    <Route path="/extract" element={<Extraction/>}/><Route path="/regions" element={<Regions/>}/><Route path="/models" element={<Models/>}/><Route path="/gallery" element={<Gallery/>}/><Route path="/methods" element={<Methodology/>}/><Route path="/settings" element={<AppSettings/>}/><Route path="/admin" element={<Admin/>}/>
    <Route path="*" element={<section className="card"><h1>Page unavailable</h1><Link to="/">Return home</Link></section>}/>
  </Routes></Suspense></main></div></div>
}
createRoot(document.getElementById('root')!).render(<QueryClientProvider client={qc}><BrowserRouter><App/></BrowserRouter></QueryClientProvider>)
