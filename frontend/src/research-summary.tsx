import { useQuery } from '@tanstack/react-query'
import { api, n, type Research } from './api'
import { Failure } from './feedback'
function useResearch(section:string) {return useQuery({queryKey:['research',section],queryFn:()=>api<Research>('/research/'+section)})}
export function StatCards(){const r=useResearch('overview');return <><Failure error={r.error}/>{r.data?.counts&&<div className="stat-grid">{[['Eligible images','eligible','Curated split'],['Held-out covers','test','Primary coverage'],['Exact recoveries','accepted','Accepted independent requests'],['Capacity rejections','rejected','Across all independent requests']].map(([label,key,source])=><article className="card stat" key={key}><p>{label}</p><strong>{n(r.data?.counts?.[key])}</strong><span>{source}</span></article>)}</div>}</>}
