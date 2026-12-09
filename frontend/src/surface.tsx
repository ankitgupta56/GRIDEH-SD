import { useEffect, useRef, useState } from 'react'

export default function Surface({values,stride}:{values:number[][];stride:number}) {
  const host=useRef<HTMLDivElement>(null)
  const [error,setError]=useState(false)
  const [flat,setFlat]=useState(false)
  useEffect(()=>{
    const target=host.current
    let active=true
    let dispose:(()=>void)|undefined
    setError(false)
    if(target) void import('plotly.js-dist-min').then(async ({default:plotly})=>{
      if(!active)return
      dispose=()=>plotly.purge(target)
      const webgl=Boolean(document.createElement('canvas').getContext('webgl2'))
      const layout={
        autosize:true,height:360,margin:{l:5,r:5,t:15,b:5},paper_bgcolor:'#111c2b',font:{color:'#dce9f6'},
        scene:{xaxis:{title:{text:'Sample column'}},yaxis:{title:{text:'Sample row'}},zaxis:{title:{text:'Intensity'},range:[0,255]}},
      }
      const options={responsive:true,displaylogo:false}
      if(webgl){
        try{
          await plotly.newPlot(target,[{z:values,type:'surface',colorscale:'Viridis',showscale:true}],layout,options)
          return
        }catch{plotly.purge(target)}
      }
      if(!active)return
      setFlat(true)
      await plotly.newPlot(target,[{z:values,type:'heatmap',colorscale:'Viridis',zmin:0,zmax:255}],layout,options)
    }).catch(()=>{if(active)setError(true)})
    return ()=>{active=false;dispose?.()}
  },[values])
  return <section className="card"><h3>{flat?'Stego intensity heatmap':'Stego intensity surface'}</h3><p>Visualization samples every {stride} pixel(s). The downloadable PNG is unchanged.</p>{error&&<p role="alert">The browser could not render the intensity chart.</p>}<div ref={host} style={{minHeight:360}} role="img" aria-label="Bounded stego intensity preview"/></section>
}
