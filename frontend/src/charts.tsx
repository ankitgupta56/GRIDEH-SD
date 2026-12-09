import { useRef, useState } from 'react'
import { Bar, BarChart, CartesianGrid, Cell, Legend, Line, LineChart, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { Download, ImageDown, Maximize2 } from 'lucide-react'
import { download, n, safeCsv, type Chart } from './api'

const colors=['#18b4a6','#65a9ff','#ffc15a','#a992fa','#e87f9f','#7394a6']
const region:Record<string,string>={LIA:'#24b77b',MIA:'#efaa3f',HIA:'#e96274'}

async function exportChartPng(source: SVGSVGElement, chart: Chart) {
  const {width, height} = source.getBoundingClientRect()
  const svg = source.cloneNode(true) as SVGSVGElement
  const theme = getComputedStyle(source)
  for (const node of [svg, ...svg.querySelectorAll('[fill], [stroke]')]) {
    for (const attribute of ['fill', 'stroke']) {
      const variable = node.getAttribute(attribute)?.match(/^var\((--[\w-]+)\)$/)?.[1]
      if (variable) node.setAttribute(attribute, theme.getPropertyValue(variable).trim())
    }
  }
  svg.setAttribute('width', String(width))
  svg.setAttribute('height', String(height))
  const xml = new XMLSerializer().serializeToString(svg)
  const url = URL.createObjectURL(new Blob([xml], {type:'image/svg+xml;charset=utf-8'}))
  try {
    const image = new Image()
    image.src = url
    await image.decode()
    const canvas = document.createElement('canvas')
    canvas.width = Math.ceil(width * 2)
    canvas.height = Math.ceil((height + 48) * 2)
    const context = canvas.getContext('2d')
    if (!context) throw new Error('Canvas is unavailable')
    context.scale(2, 2)
    context.fillStyle = theme.getPropertyValue('--surface').trim()
    context.fillRect(0, 0, width, height + 48)
    context.drawImage(image, 0, 48, width, height)
    context.fillStyle = theme.getPropertyValue('--text').trim()
    context.font = 'bold 15px sans-serif'
    context.fillText(chart.title, 12, 22, width - 24)
    context.font = '11px sans-serif'
    context.fillText(chart.unit, 12, 39, width - 24)
    const link = document.createElement('a')
    link.download = chart.id + '.png'
    link.href = canvas.toDataURL('image/png')
    link.click()
  } finally {
    URL.revokeObjectURL(url)
  }
}

export function ChartView({chart}:{chart:Chart}) {
  const card=useRef<HTMLElement>(null)
  const [hidden,setHidden]=useState<string[]>([])
  const [exportError,setExportError]=useState(false)
  const visible=chart.series.filter(s=>!hidden.includes(s))
  const ink={fill:'var(--muted)',fontSize:11}
  const legend=<Legend onClick={(entry)=>{const key=String(entry.dataKey);setHidden(p=>p.includes(key)?p.filter(x=>x!==key):[...p,key])}}/>
  const grid=<CartesianGrid stroke="var(--line)" vertical={false}/>
  const axes=<><XAxis dataKey="name" tick={ink} tickLine={false} interval="preserveStartEnd"/><YAxis tick={ink} tickLine={false} width={55}/><Tooltip formatter={(value)=>[n(value), chart.unit]} contentStyle={{background:'var(--surface)',borderColor:'var(--line)',color:'var(--text)'}}/></>
  return <article className="card chart-card" ref={card}>
    <div className="card-heading"><div><h3>{chart.title}</h3><p>{chart.scope}</p></div><div className="icon-group">
      <button className="icon" aria-label="Download chart CSV" onClick={()=>download(chart.id+'.csv',safeCsv(chart.rows,['name',...chart.series]),'text/csv')}><Download size={17}/></button>
      <button className="icon" aria-label="Download chart PNG" onClick={()=>{
        const svg=card.current?.querySelector<SVGSVGElement>('.chart-box svg.recharts-surface')
        setExportError(!svg)
        if(svg) void exportChartPng(svg,chart).catch(()=>setExportError(true))
      }}><ImageDown size={17}/></button>
      <button className="icon" aria-label="Toggle chart fullscreen" onClick={()=>{if(document.fullscreenElement) void document.exitFullscreen(); else void card.current?.requestFullscreen()}}><Maximize2 size={17}/></button>
    </div></div>
    {exportError && <p role="alert">The chart could not be exported. Try again after it renders.</p>}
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
