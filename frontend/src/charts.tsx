import { useRef, useState } from 'react'
import { Bar, BarChart, CartesianGrid, Cell, Legend, Line, LineChart, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { Download, Maximize2 } from 'lucide-react'
import { download, n, safeCsv, type Chart } from './api'

const colors=['#18b4a6','#65a9ff','#ffc15a','#a992fa','#e87f9f','#7394a6']
const region:Record<string,string>={LIA:'#24b77b',MIA:'#efaa3f',HIA:'#e96274'}
export function ChartView({chart}:{chart:Chart}) {
  const card=useRef<HTMLElement>(null)
  const [hidden,setHidden]=useState<string[]>([])
  const visible=chart.series.filter(s=>!hidden.includes(s))
  const ink={fill:'var(--muted)',fontSize:11}
  const legend=<Legend onClick={(entry)=>{const key=String(entry.dataKey);setHidden(p=>p.includes(key)?p.filter(x=>x!==key):[...p,key])}}/>
  const grid=<CartesianGrid stroke="var(--line)" vertical={false}/>
  const axes=<><XAxis dataKey="name" tick={ink} tickLine={false} interval="preserveStartEnd"/><YAxis tick={ink} tickLine={false} width={55}/><Tooltip formatter={(value)=>[n(value), chart.unit]} contentStyle={{background:'var(--surface)',borderColor:'var(--line)',color:'var(--text)'}}/></>
  return <article className="card chart-card" ref={card}>
    <div className="card-heading"><div><h3>{chart.title}</h3><p>{chart.scope}</p></div><div className="icon-group">
      <button className="icon" aria-label="Download chart CSV" onClick={()=>download(chart.id+'.csv',safeCsv(chart.rows,['name',...chart.series]),'text/csv')}><Download size={17}/></button>
      <button className="icon" aria-label="Toggle chart fullscreen" onClick={()=>{if(document.fullscreenElement) void document.exitFullscreen(); else void card.current?.requestFullscreen()}}><Maximize2 size={17}/></button>
    </div></div>
    <div className="chart-box" role="img" aria-label={chart.title+', '+chart.unit}>
      <ResponsiveContainer width="100%" height="100%">
      {chart.chart==='donut'? <PieChart><Pie data={chart.rows} dataKey={chart.series[0]} nameKey="name" innerRadius="54%" outerRadius="78%">{chart.rows.map((row,i)=><Cell key={String(row.name)} fill={region[String(row.name)]??colors[i%colors.length]}/>)}</Pie><Tooltip/><Legend/></PieChart>:
       chart.chart==='line'? <LineChart data={chart.rows}>{grid}{axes}{chart.series.length>1&&legend}{chart.series.map((s,i)=><Line key={s} dataKey={s} stroke={colors[i%colors.length]} dot={false} strokeWidth={2} hide={!visible.includes(s)}/>)}</LineChart>:
       <BarChart data={chart.rows}>{grid}{axes}{chart.series.length>1&&legend}{chart.series.map((s,i)=><Bar key={s} dataKey={s} fill={region[s]??colors[i%colors.length]} stackId={chart.chart==='stack'?'stack':undefined} hide={!visible.includes(s)} radius={[4,4,0,0]}/>)}</BarChart>}
      </ResponsiveContainer>
    </div>
    <details><summary>Data table and source</summary><p>{chart.source} · {chart.unit}</p>
    <div className="table-scroll"><table><thead><tr><th>Group</th>{chart.series.map(s=><th key={s}>{s}</th>)}</tr></thead><tbody>{chart.rows.map((r,i)=><tr key={i}><th>{r.name}</th>{chart.series.map(s=><td key={s}>{n(r[s],8)}</td>)}</tr>)}</tbody></table></div></details>
  </article>
}

export function Histogram({original,stego}:{original:number[];stego:number[]}) {
  return <ChartView chart={{id:'upload-histogram',title:'Intensity histogram',scope:'Full-resolution pixels',source:'Current operation',
    rows:original.map((value,i)=>({name:i,original:value,stego:stego[i]})),series:['original','stego'],unit:'pixels',chart:'line'}}/>
}
