import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { api, type Research } from './api'
import { ChartView } from './charts'
import { Failure } from './feedback'
import { StatCards } from './research-summary'

function useResearch(section:string) {return useQuery({queryKey:['research',section],queryFn:()=>api<Research>('/research/'+section)})}
const descriptions:Record<string,[string,string,string]>={
  overview:['Research overview','Verified counts and recovery denominators.','overview'],
  dataset:['Dataset & EDA','Approved aggregates from the frozen split and training-only EDA.','dataset'],
  training:['Training analytics','Day 2 learning curves and fixed-validation pixel-prediction results.','training'],
  evaluation:['Independent testing','Full primary evaluation on 1,789 covers and secondary comparisons on 36 matched covers.','evaluation'],
  capacity:['Capacity & image quality','Measured distortion and file overhead for accepted requests.','comparison'],
}
export default function Dashboard({page}:{page:string}){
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
