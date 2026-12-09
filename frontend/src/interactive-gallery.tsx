import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { BarChart3 } from 'lucide-react'
import { api, type Research } from './api'
import { ChartView } from './charts'
import { Failure } from './feedback'

export function InteractiveGallery(){
  const [day,setDay]=useState('all');const [search,setSearch]=useState('')
  const sections=[['overview','Day 4'],['dataset','Day 2'],['training','Day 2'],['day3','Day 3'],['evaluation','Day 4'],['comparison','Day 4']]
  const q=useQuery({queryKey:['gallery-aggregates'],queryFn:()=>Promise.all(sections.map(([section])=>api<Research>('/research/'+section)))})
  const all=q.data?.flatMap((item,index)=>item.charts.map(chart=>({chart,day:sections[index][1],category:sections[index][0]})))??[]
  const [category,setCategory]=useState('all');const [selected,setSelected]=useState('')
  const visible=all.filter(row=>(day==='all'||row.day===day)&&(category==='all'||row.category===category)&&(row.chart.title+' '+row.chart.id).toLowerCase().includes(search.toLowerCase()))
  const chart=visible.find(r=>r.chart.id===selected)?.chart
  return <><div className="filters"><label>Day<select value={day} onChange={e=>setDay(e.target.value)}>{['all','Day 2','Day 3','Day 4'].map(d=><option key={d}>{d}</option>)}</select></label><label>Category<select value={category} onChange={e=>setCategory(e.target.value)}>{['all',...sections.map(([section])=>section)].map(d=><option key={d}>{d}</option>)}</select></label><label>Search<input value={search} onChange={e=>setSearch(e.target.value)}/></label></div>
  <Failure error={q.error}/>{chart&&<ChartView chart={chart}/>}
  <div className="gallery-list">{visible.map(({chart,day,category})=><button key={chart.id} className="card" onClick={()=>setSelected(chart.id)}><BarChart3 size={19}/><b>{chart.title}</b><span>{day} · {category}</span></button>)}</div></>
}
