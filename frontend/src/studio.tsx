import { Failure } from './feedback'
import { lazy, Suspense, useEffect, useState, type ChangeEvent } from 'react'
import { useMutation, useQuery } from '@tanstack/react-query'
import { Check, Download, ScanLine, UploadCloud } from 'lucide-react'
import { Link } from 'react-router-dom'
import { api, defaultCoverSample, defaults, download, geminiStatus, json, n, post, utf8Size, type Capabilities, type Model, type Options, type Result, type Sample } from './api'
import { ChartView, Histogram } from './charts'
const Surface = lazy(()=>import('./surface'))

function useFileUrl(file?:File) {
  const [url,setUrl]=useState('')
  useEffect(()=>{if(!file){setUrl('');return}const next=URL.createObjectURL(file);setUrl(next);return ()=>URL.revokeObjectURL(next)},[file])
  return url
}

function FileInput({label,file,onChange}:{label:string;file?:File;onChange:(file?:File)=>void}) {
  return <label className="upload" onDragOver={e=>e.preventDefault()} onDrop={e=>{e.preventDefault();onChange(e.dataTransfer.files[0])}}>
    <UploadCloud size={20}/><span>{file?.name??label}</span><input aria-label={label} type="file" accept="image/png,.png" onChange={(e:ChangeEvent<HTMLInputElement>)=>onChange(e.target.files?.[0])}/>
    {file&&<button type="button" className="quiet" onClick={e=>{e.preventDefault();onChange(undefined)}}>Clear</button>}
  </label>
}
function useInputs() {
  const capability=useQuery({queryKey:['capability'],queryFn:()=>api<Capabilities>('/capabilities')})
  const models=useQuery({queryKey:['models'],queryFn:()=>api<Model[]>('/models')})
  const samples=useQuery({queryKey:['samples'],queryFn:()=>api<Sample[]>('/demo/samples')})
  const [cover,setCover]=useState<File>()
  const [sample,setSample]=useState(defaultCoverSample)
  const [options,setOptions]=useState<Options>(defaults)
  const local=useFileUrl(cover)
  const data={cover,sample,options:JSON.stringify(options)}
  const coverInfo=useQuery({queryKey:['inspect-cover',cover,sample],queryFn:()=>post<Record<string,unknown>>('/images/inspect',data),enabled:capability.isSuccess})
  return {capability,models,samples,cover,setCover,sample,setSample,options,setOptions,data,coverInfo,
    preview:local||samples.data?.find(s=>s.id===sample)?.image}
}
function Cover({state}:{state:ReturnType<typeof useInputs>}) {
  return <section className="card"><div className="card-heading"><h2>Cover image</h2><ScanLine size={18}/></div>
    {state.capability.data?.uploads&&<FileInput label="Upload grayscale cover PNG" file={state.cover} onChange={state.setCover}/>}
    <label>Synthetic sample<select value={state.sample} onChange={e=>{state.setCover(undefined);state.setSample(e.target.value)}}>
      {state.samples.data?.map(s=><option value={s.id} key={s.id}>{s.title}</option>)}
    </select></label>
    <Failure error={state.coverInfo.error}/>
    {state.preview&&<img className="cover-preview" src={state.preview} alt="Selected cover"/>}
    {state.coverInfo.data&&<p className="muted">{n(state.coverInfo.data.width)} × {n(state.coverInfo.data.height)} · {n(state.coverInfo.data.dtype)} · {n(state.coverInfo.data.file_bytes)} bytes</p>}
  </section>
}
function Settings({state}:{state:ReturnType<typeof useInputs>}) {
  const {options:o,setOptions}=state
  const update=(value:Partial<Options>)=>setOptions({...o,...value})
  return <section className="card options"><h2>Embedding policy</h2><div className="fields">
    <label>Predictor<select value={o.predictor} onChange={e=>update({predictor:e.target.value})}>{state.models.data?.map(m=><option key={m.id} value={m.id} disabled={!m.available}>{m.name}{!m.available?' · unavailable':''}</option>)}</select></label>
    <label>Policy<select value={o.policy} onChange={e=>update({policy:e.target.value})}><option value="uniform">Uniform</option><option value="region">Region-aware</option><option value="class">Class-aware</option></select></label>
    <label>Supplied label<select value={o.label} onChange={e=>update({label:e.target.value})}>{['unknown','Glioma','Meningioma','Pituitary tumor'].map(label=><option key={label}>{label}</option>)}</select></label>
    <label>Base threshold <b>{o.threshold}</b><input type="range" min="0" max="8" value={o.threshold} onChange={e=>update({threshold:Number(e.target.value)})}/></label>
  </div><div className="checks">
    <label><input type="checkbox" checked={o.compress} onChange={e=>update({compress:e.target.checked})}/> Lossless compression</label>
    <label><input type="checkbox" checked={!o.allow_hia} onChange={e=>update({allow_hia:!e.target.checked})}/> Protect HIA</label>
  </div></section>
}
function ResultCard({result}:{result:Result}) {
  const [split,setSplit]=useState(50)
  const [zoom,setZoom]=useState(1)
  const [point,setPoint]=useState('')
  const [view,setView]=useState('difference')
  const [surface,setSurface]=useState(false)
  if(!result.success) return <div className="notice error" role="alert">Capacity rejected. Required {n(result.required_bytes)} bytes; available pixel budget {n(result.available_pixel_bytes)} bytes. {result.error_code==='METADATA_LIMIT'?'The recovery map exceeds its limit.':'Choose a smaller payload or another allowed policy.'}</div>
  const links=result.artifacts
  return <section className="card result-panel">
    <div className="card-heading"><div><h2>{result.exact?'Exact round trip verified':'Payload fits'}</h2><p>{n(result.required_bytes)} bytes required · {n(result.available_pixel_bytes)} pixel-slot bytes available</p></div><Check className="teal"/></div>
    <progress aria-label="Capacity utilization" value={result.required_bytes} max={Math.max(1,result.available_pixel_bytes??1)}/>
    {links?.stego&&<>
      <div className="metrics">{[['PSNR',result.psnr],['SSIM',result.ssim],['MSE',result.mse],['User BPP',result.user_bpp],['Embedded BPP',result.embedded_bpp],['Metadata bytes',result.metadata_png_bytes],['Embed seconds',result.embed_seconds],['Extract seconds',result.extract_seconds]].map(([label,value])=><div key={String(label)}><span>{String(label)}</span><b>{n(value,6)}</b></div>)}</div>
      <div className="toolbar"><a className="button primary" href={links.stego} download="grideh-stego.png"><Download size={16}/> Stego PNG</a>
      <Link className="button" to={'/extract?artifact='+encodeURIComponent(result.stego_id??'')}>Extract and verify</Link>
      <button onClick={()=>download('operation-summary.json',JSON.stringify(Object.fromEntries(Object.entries(result).filter(([key,value])=>!['stego_id','predictor_identity'].includes(key)&&['number','boolean','string'].includes(typeof value))),null,2))}>Save summary</button></div>
      <div className="visual-controls"><label>Before / after<input type="range" value={split} onChange={e=>setSplit(Number(e.target.value))}/></label><label>Zoom<input type="range" min="1" max="2.5" step=".25" value={zoom} onChange={e=>setZoom(Number(e.target.value))}/></label></div>
      <div className="compare-grid"><div className="compare" onPointerMove={e=>{const box=e.currentTarget.getBoundingClientRect();const p=result.preview;if(!p)return;const y=Math.floor((e.clientY-box.top)/box.height*p.original.length);const x=Math.floor((e.clientX-box.left)/box.width*p.original[0].length);if(p.original[y]?.[x]!==undefined)setPoint('Sample '+x*p.stride+', '+y*p.stride+' · '+p.original[y][x]+' → '+p.stego[y][x])}}>
      <img alt="Original cover" src={links.original} style={{transform:'scale('+zoom+')'}}/><img alt="Stego cover" src={links.stego} style={{clipPath:'inset(0 0 0 '+split+'%)',transform:'scale('+zoom+')'}}/></div>
      <div><label>Derived preview<select value={view} onChange={e=>setView(e.target.value)}><option value="difference">Absolute difference ×16</option><option value="signed">Signed difference ×16</option><option value="modified">Modified pixels</option><option value="reference">Reference mask</option><option value="protected_hia">HIA mask</option></select></label><img className="analysis-preview" src={links[view]} alt={view+' visualization'}/></div></div>
      {point&&zoom===1&&<p className="muted">{point} · bounded preview</p>}
      {result.preview&&<div className="stack"><button aria-expanded={surface} onClick={()=>setSurface(v=>!v)}>{surface?'Hide 3D preview':'Show 3D preview'}</button>{surface&&<Suspense fallback={<p role="status">Loading interactive surface…</p>}><Surface values={result.preview.stego} stride={result.preview.stride}/></Suspense>}</div>}
      {result.histogram&&<Histogram {...result.histogram}/>}
      {result.prediction_error&&<ChartView chart={{id:'upload-error',title:'Prediction error histogram',scope:'Current cover, eligible parity interior',source:'Current operation',rows:result.prediction_error.map((count,i)=>({name:i-255,count})),series:['count'],unit:'pixels',chart:'line'}}/>}
    </>}
  </section>
}
type Draft = {report_id:string; report:Record<string,string>; fallback?:boolean; fit?:{
  fits:boolean; required_bytes:number; available_bytes:number; findings_utf8_bytes:number; shortened:boolean
}}

export function Studio({kind}:{kind:'text'|'image'|'report'}) {
  const state=useInputs()
  const [text,setText]=useState('Reversible research demo · नमस्ते')
  const [secret,setSecret]=useState<File>()
  const [secretSample,setSecretSample]=useState('glyph')
  const preview=useFileUrl(secret)
  const [scenario,setScenario]=useState('uniform')
  const [length,setLength]=useState(3)
  const [provider,setProvider]=useState('offline')
  const [consent,setConsent]=useState(false)
  const [approval,setApproval]=useState('')
  const [draft,setDraft]=useState<Draft>()
  const [findings,setFindings]=useState('')
  const coverage={sample:state.sample,options:state.options}
  function applyDraft(value:Draft) {
    setDraft(value)
    setFindings(value.report.findings)
    setApproval('')
  }
  const generation=useMutation({mutationFn:()=>json<Draft>('/reports/generate',
    {scenario,length,provider,label:state.options.label,consent,...coverage}),
    onMutate:()=>{setApproval('');setDraft(undefined)},onSuccess:value=>{
      applyDraft(value)
      if(provider==='gemini') void state.capability.refetch()
    }})
  const edit=useMutation({mutationFn:()=>json<Draft>('/reports/edit',
    {report_id:draft?.report_id,findings,...coverage}),onSuccess:applyDraft})
  const review=useMutation({mutationFn:()=>json<{approval_id:string}>('/reports/approve',{report_id:draft?.report_id,confirmed:true}),onSuccess:data=>setApproval(data.approval_id)})
  const work=useMutation({mutationFn:(stage:'capacity'|'embed')=>post<Result>('/'+stage+'/'+kind,{...state.data,text:kind==='text'?text:undefined,secret,secret_sample:secretSample,approval_id:approval||undefined})})
  const secretInfo=useQuery({queryKey:['secret',secret,secretSample],queryFn:()=>post<Record<string,unknown>>('/images/inspect',{role:'secret',secret,secret_sample:secretSample}),enabled:kind==='image'})
  const title={text:'Text-in-Image',image:'Image-in-Image',report:'Synthetic Report'}[kind]
  return <><header className="page-title"><span className="eyebrow">Embedding studio</span><h1>{title}</h1><p>Verified reversible embedding with the selected fixed-reference predictor.</p></header>
    <Failure error={state.capability.error}/><div className="studio-grid"><Cover state={state}/><section className="card payload">
    <h2>{kind==='report'?'Fictional report':kind==='image'?'Secret image':'Text payload'}</h2>
    {kind==='text'&&<><label>Message<textarea value={text} onChange={e=>setText(e.target.value)} rows={7}/></label><p className="muted">{Array.from(text).length} Unicode code points · {utf8Size(text)} UTF-8 bytes</p></>}
    {kind==='image'&&<>
      {state.capability.data?.uploads&&<FileInput label="Upload secret PNG" file={secret} onChange={setSecret}/>}
      <label>Synthetic secret<select value={secretSample} onChange={e=>{setSecret(undefined);setSecretSample(e.target.value)}}><option value="glyph">Grayscale glyph</option><option value="color">RGB glyph</option></select></label>
      <img className="secret-preview" src={preview||'/api/v1/demo/secrets/'+secretSample} alt="Selected secret image"/>
      {secretInfo.data&&<p>{n(secretInfo.data.width)} × {n(secretInfo.data.height)} · {n(secretInfo.data.mode)} · {n(secretInfo.data.raw_bytes)} raw bytes</p>}<Failure error={secretInfo.error}/>
      <p className="muted">The original secret is never resized. A same-size secret can exceed capacity.</p>
    </>}
    {kind==='report'&&<>
      <p className="notice">SYNTHETIC AI-GENERATED REPORT — FOR RESEARCH DEMONSTRATION ONLY — NOT FOR CLINICAL USE.</p>
      <p role="status">{geminiStatus(state.capability.data)}</p>
      <div className="fields"><label>Scenario<select value={scenario} onChange={e=>setScenario(e.target.value)}>{['uniform','banded','speckled'].map(s=><option key={s}>{s}</option>)}</select></label>
      <label>Sentences<input type="number" min="1" max="24" value={length} onChange={e=>setLength(Number(e.target.value))}/></label>
      <label>Provider<select value={provider} onChange={e=>setProvider(e.target.value)}><option value="offline">Offline fictional template</option><option value="gemini" disabled={!state.capability.data?.gemini}>Gemini</option></select></label></div>
      {provider==='gemini'&&<label><input type="checkbox" checked={consent} onChange={e=>setConsent(e.target.checked)}/> Consent to send fictional scenario fields only</label>}
      <button onClick={()=>generation.mutate()} disabled={generation.isPending || (provider==='gemini'&&!consent)}>Generate report</button>
      <Failure error={generation.error||edit.error||review.error}/>
      {draft&&<><div className="report"><p>{draft.report.method} · {draft.report.report_id}</p><p>{draft.report.impression}</p></div>
      {draft.fallback&&<p role="status">Gemini could not generate this report. An offline template was used.</p>}
      <label>Fictional findings<textarea value={findings} maxLength={1000} onChange={event=>{setFindings(event.target.value);setApproval('')}}/></label>
      <p>{utf8Size(findings)} UTF-8 bytes in findings</p>
      {draft.fit&&<p>{draft.fit.required_bytes} of {draft.fit.available_bytes} payload bytes on the checked cover.
        {draft.fit.shortened&&' The draft was shortened to fit.'}</p>}
      {findings!==draft.report.findings&&<button onClick={()=>edit.mutate()} disabled={edit.isPending||!findings.trim()}>Save fictional edits</button>}
      <button onClick={()=>review.mutate()} disabled={review.isPending||!!approval||findings!==draft.report.findings}>{approval?'Report approved':'I reviewed and approve this report'}</button></>}
    </>}</section></div>
    <Settings state={state}/>
    <div className="toolbar"><button onClick={()=>work.mutate('capacity')} disabled={work.isPending||(kind==='report'&&(!approval||findings!==draft?.report.findings))}>Check capacity</button>
    <button className="primary" onClick={()=>work.mutate('embed')} disabled={work.isPending||(kind==='report'&&(!approval||findings!==draft?.report.findings))}>Embed and verify</button>
    {work.isPending&&<span role="status">Processing and checking recovery…</span>}</div>
    <Failure error={work.error}/>{work.data&&<ResultCard result={work.data}/>}</>
}

export function Extraction() {
  const capability=useQuery({queryKey:['capability'],queryFn:()=>api<Capabilities>('/capabilities')})
  const artifact=new URL(window.location.href).searchParams.get('artifact')??undefined
  const [stego,setStego]=useState<File>()
  const [cover,setCover]=useState<File>()
  const [secret,setSecret]=useState<File>()
  const [expected,setExpected]=useState('')
  const [compareText,setCompareText]=useState(false)
  const preview=useFileUrl(stego)
  const work=useMutation({mutationFn:()=>post<Result>('/extract',{stego,artifact,cover,secret,text:compareText?expected:undefined})})
  const a=work.data?.artifacts
  return <><header className="page-title"><span className="eyebrow">Recovery studio</span><h1>Extraction & recovery</h1><p>Use an untouched GRDH PNG and the installed compatible assets.</p></header>
  <section className="card stack">{capability.data?.uploads?<><FileInput label="Upload stego PNG" file={stego} onChange={setStego}/><details><summary>Compare with originals</summary><FileInput label="Upload original cover" file={cover} onChange={setCover}/><FileInput label="Upload original secret" file={secret} onChange={setSecret}/><label><input type="checkbox" checked={compareText} onChange={e=>setCompareText(e.target.checked)}/> Compare text</label>{compareText&&<textarea aria-label="Original text" value={expected} onChange={e=>setExpected(e.target.value)}/>}</details></>:<p>Synthetic demo extraction is available for PNGs created in this session.</p>}
  <button className="primary" disabled={work.isPending||(!stego&&!artifact)} onClick={()=>work.mutate()}>Extract and recover</button>
  <Failure error={work.error}/>{work.isPending&&<p role="status">Verifying metadata and recovery…</p>}</section>
  {work.data&&<section className="card stack"><h2>Recovery verified</h2><p>Embedded checksums are consistent. This does not authenticate the sender.</p>
    {(work.data.independent_cover_match!=null||work.data.independent_payload_match!=null)&&<p>Independent cover match: {n(work.data.independent_cover_match)} · payload match: {n(work.data.independent_payload_match)}</p>}
    <div className="compare-grid">{(preview||artifact)&&<figure><img className="analysis-preview" src={preview||'/api/v1/artifacts/'+artifact} alt="Stego cover"/><figcaption>Stego cover</figcaption></figure>}
    <figure><img className="analysis-preview" alt="Recovered cover" src={a?.recovered_cover}/><figcaption>Recovered cover</figcaption></figure></div>
    <div className="toolbar"><a className="button" download href={a?.recovered_cover}>Download recovered cover</a><a className="button" download href={a?.payload}>Download payload</a></div>
    {work.data.text!==undefined&&<pre data-testid="recovered-text">{work.data.text}</pre>}
    {work.data.kind==='image'&&<img className="secret-preview" alt="Recovered secret" src={a?.payload}/>}
    {work.data.report&&<pre>{JSON.stringify(work.data.report,null,2)}</pre>}
  </section>}</>
}

export function Regions() {
  const state=useInputs()
  const [opacity,setOpacity]=useState(70)
  const [layer,setLayer]=useState('overlay')
  const [grid,setGrid]=useState(false)
  const [block,setBlock]=useState<number>()
  const work=useMutation({mutationFn:()=>post<Result>('/regions/analyze',state.data),onMutate:()=>setBlock(undefined)})
  const result=work.data;const a=result?.artifacts;const b=result?.blocks
  return <><header className="page-title"><span className="eyebrow">Spatial analysis</span><h1>Region analyzer</h1><p>LIA, MIA and HIA are computational embedding-interest regions.</p></header>
    <div className="studio-grid"><Cover state={state}/><div><Settings state={state}/><button className="primary" onClick={()=>work.mutate()} disabled={work.isPending}>Analyze regions</button><Failure error={work.error}/></div></div>
    {result?.regions&&<div className="studio-grid"><section className="card"><h2>Region map · {result.side}×{result.side} blocks</h2>
    <div className="visual-controls"><label>Overlay opacity<input type="range" value={opacity} onChange={e=>setOpacity(Number(e.target.value))}/></label><label>Region layer<select value={layer} onChange={e=>setLayer(e.target.value)}>{['overlay','LIA','MIA','HIA'].map(s=><option key={s}>{s}</option>)}</select></label><label><input type="checkbox" checked={grid} onChange={e=>setGrid(e.target.checked)}/> Block grid</label></div>
    <div className="overlay" onPointerMove={e=>{if(!b||!result.shape||!result.side)return;const rect=e.currentTarget.getBoundingClientRect();const x=Math.floor((e.clientX-rect.left)/rect.width*result.shape[1]/result.side);const y=Math.floor((e.clientY-rect.top)/rect.height*result.shape[0]/result.side);setBlock(y*b.cols+x)}}>
      <img alt="Original analysis cover" src={a?.original}/><img alt="Computed region map" src={a?.[layer]} style={{opacity:opacity/100}}/>
      {grid&&b&&<span className="block-grid" style={{backgroundSize:100/b.cols+'% '+100/b.rows+'%'}}/>}
    </div>{block!==undefined&&b?.features[block]&&<p>Block {block+1} · deviation, contrast and occupancy: {b.features[block].map(v=>n(v)).join(' / ')}</p>}</section>
    <ChartView chart={{id:'region-cover',title:'Computed region distribution',scope:'Current cover only',source:'Reference-only classifier',rows:result.regions.map(r=>({name:r.region,pixels:r.pixels})),series:['pixels'],chart:'donut',unit:'pixels'}}/>
    <section className="card wide"><div className="table-scroll"><table><thead><tr>{['Region','Pixels','Candidates','Safe bits','Prediction MAE','Protected'].map(s=><th key={s}>{s}</th>)}</tr></thead><tbody>{result.regions.map(r=><tr key={r.region}><th>{r.region}</th><td>{n(r.pixels)}</td><td>{n(r.candidates)}</td><td>{n(r.safe_bits)}</td><td>{n(r.mae)}</td><td>{r.protected?'Yes':'No'}</td></tr>)}</tbody></table></div></section></div>}
  </>
}
