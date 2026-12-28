import {useState,useMemo,useEffect,useRef} from 'react'
import {useQuery} from '@tanstack/react-query'
import {Map as MapIcon,PackageOpen,Route} from 'lucide-react'
import {Row,useAtlas} from './data'
import {buildings} from './BuildingIndex'
import {usePosition,currentPlayer} from './LiveCell'
import {interiorPath,roomPoint} from './InteriorPaths'
import './interior.css'

async function readRooms(){
 // A previously missing package may have left a cached 404 at this exact URL.
 const r=await fetch('/assets/rooms-'+buildings.file+'.json',{cache:'reload'})
 if(!r.ok)throw Error('Room index unavailable')
 const bytes=await r.arrayBuffer()
 if(globalThis.crypto?.subtle){
   const sum=await crypto.subtle.digest('SHA-256',bytes)
   if(Array.from(new Uint8Array(sum),x=>x.toString(16).padStart(2,'0')).join('')!==buildings.file)throw Error('Room index checksum mismatch')
 }
 return JSON.parse(new TextDecoder().decode(bytes))
}
export function Interior({site,live}:{site:Row;live?:Row}){
 const {data,error}=useQuery<Row>({queryKey:['rooms',buildings.file],queryFn:readRooms,staleTime:Infinity})
 const position=usePosition(!live)
 const player=live||(!position.isError&&currentPlayer(position.data))
 const active=player?.interior && site.zones.includes(player.cell)?player.cell:null
 const [choice,select]=useState<string>('')
 const cell=live?live.cell:choice||active||site.cell||site.zones[0]
 const room=data?.[cell]
 if(error)return <p role="alert">{error.message}</p>
 if(!room)return <p>Reading interior map…</p>
 if(room.hash!==buildings.cells[cell])return <p>Map changed. Check the room index.</p>
 return <section className="homeRooms">
   {!live && site.zones.length>1 && <div className="line wrap">{site.zones.map((c:string)=>
    <button key={c} className="soft" aria-pressed={c===cell} onClick={()=>select(c)}>{data?.[c]?.name}{c===active?' · Live':''}</button>)}</div>}
   <Room key={cell} cell={cell} room={room} site={site} player={active===cell?player:null}/>
 </section>
}
function Room({cell,room,site,player}:{cell:string;room:Row;site:Row;player:Row|null}){
 const {cid}=useAtlas()
 const key='atlas:indoor:'+JSON.stringify([cid,site.id,cell,room.hash])
 const [goal,set]=useState(()=>{try{return localStorage.getItem(key)||''}catch{return ''}})
 const [search,filter]=useState('')
 const [zoom,scale]=useState(1)
 const [follow,setFollow]=useState(true)
 const canvas=useRef<HTMLDivElement>(null)
 const points:Row[]=useMemo(()=>room.points.map((p:Row)=>({...p,pos:roomPoint(p.pos)})),[room])
 const doors:Row[]=points.filter((p:Row)=>p.door)
 const entry=doors.find(p=>p.id===site.pair?.[1])||doors.find(p=>p.label==='Exit')||doors[0]
 const [startFrom,start]=useState('')
 const origin=doors.find(p=>p.id===startFrom)||entry
 const source=player&&!startFrom?[player.position.y,player.position.x,player.position.z]:origin?.pos
 const target=points.find((p:Row)=>p.id===goal)
 const items=useMemo(()=>{
   const all:Row[]=points.flatMap((p:Row)=>(p.loot||[]).map(([id,name,value,count]:[string,string,number,number])=>({id,name,value,count,p})))
   return all.sort((a,b)=>Number(site.mentions?.includes(b.name)||0)-Number(site.mentions?.includes(a.name)||0)||b.value-a.value||a.name.localeCompare(b.name))
 },[points,site])
 const pick=(id:string)=>{set(id);try{if(id)localStorage.setItem(key,id);else localStorage.removeItem(key)}catch{}}
 const route=source&&target?interiorPath(room.nodes,room.edges,source,target.pos):[]
 const bounds=[...room.nodes,...points.map(p=>p.pos)]
 const range=(i:number)=>bounds.map(p=>p[i])
 const x=Math.min(...range(1))-125,y=Math.min(...range(0))-125
 const w=Math.max(...range(1))-x+125,h=Math.max(...range(0))-y+125
 const size=Math.max(w,h)/55
 const viewX=x-size*2,viewY=-y-h-size*2,viewW=w+size*4,viewH=h+size*4
 const xy=(a:number[])=>a[1]+','+(-a[0])
 const selected=target?.label||target?.loot?.map((v:Row)=>v[1]).join(', ')
 const matches=items.filter(i=>i.name.toLowerCase().includes(search.toLowerCase()))
 useEffect(()=>{
  const frame=canvas.current,svg=frame?.querySelector('svg')
  if(!follow||!player||startFrom||!source||!frame||!svg)return
  const rect=svg.getBoundingClientRect()
  if(!rect.width||!rect.height)return
  frame.scrollLeft=Math.max(0,(source[1]-viewX)*rect.width/viewW-frame.clientWidth/2)
  frame.scrollTop=Math.max(0,(-source[0]-viewY)*rect.height/viewH-frame.clientHeight/2)
 },[follow,player?.position?.x,player?.position?.y,startFrom,zoom,viewX,viewY,viewW,viewH])
 return <>
 <h2><MapIcon size={20}/>{room.name}</h2>
 <div className="roomColumns">
 <div>
 <div className="line split wrap">
 <label>From <select value={startFrom} onChange={e=>start(e.target.value)}>
 <option value="">{player?'Live position':origin===entry?'Entrance':'Default entrance'}</option>
 {doors.map((p,i)=><option key={p.id} value={p.id}>{i+1}. {p.label||'Door'}</option>)}
 </select></label>
 {player&&!startFrom&&<button className="soft" aria-pressed={follow} onClick={()=>setFollow(!follow)}>{follow?'Following position':'Follow position'}</button>}
 <div className="line"><button className="soft" aria-label="Zoom out" onClick={()=>scale(Math.max(1,zoom-.5))}>−</button>{zoom*100}%<button className="soft" aria-label="Zoom in" onClick={()=>scale(Math.min(4,zoom+.5))}>+</button></div></div>
 {!!bounds.length && <div className="roomCanvas" ref={canvas}><svg style={{width:zoom*100+'%'}} viewBox={[viewX,viewY,viewW,viewH].join(' ')} aria-label={room.name+' navigation grid'}>
 {['#926e44','#f9e5b6'].map((color,i)=><path key={color} d={room.edges.map(([a,b]:number[])=>'M'+xy(room.nodes[a])+'L'+xy(room.nodes[b])).join(' ')} stroke={color} strokeWidth={size*(i?1.3:1.6)} strokeLinecap="round" fill="none"/>)}
 {target&&route.length>0&&<>
 <path d={'M'+xy(source)+'L'+xy(route[0])+'M'+xy(route.at(-1)!)+'L'+xy(target.pos)} stroke="#94321a" strokeWidth={size*.35} strokeDasharray={size*.6}/>
 <polyline points={route.map(xy).join(' ')} fill="none" stroke="#94321a" strokeWidth={size*.4}/></>}
 {doors.map((p,i)=><g key={p.id} transform={'translate('+xy(p.pos)+')'} onClick={()=>pick(p.id)} style={{cursor:'pointer'}}><title>{p.label}</title><circle r={size*1.45} fill={origin===p&&(!player||startFrom)?"#137153":"#205575"} stroke="#fff5dc" strokeWidth={size*.14}/><text fill="white" fontSize={size*1.8} textAnchor="middle" dy=".35em">{i+1}</text></g>)}
 {source&&player&&!startFrom&&<circle className="roomPlayerMarker" cx={source[1]} cy={-source[0]} r={size*.95} fill="#bf391f" pointerEvents="none" stroke="white" strokeWidth={size*.2}><title>Live player position</title></circle>}
 {target&&<circle cx={target.pos[1]} cy={-target.pos[0]} r={size*1.67} fill="none" pointerEvents="none" stroke="#9e280b" strokeWidth={size*.42}/>}
 </svg></div>}
 <small>Game navigation paths · Dashed ends are estimates. Floors can overlap. {player&&!startFrom?'Red marks your position.':'Green marks the starting door.'}</small>
 {target&&<p><strong>{selected}</strong> · {route.length?'Route shown':'No connected path'} <button className="link" onClick={()=>pick('')}>Clear route</button></p>}
 </div>
 <div className="roomKey" role="region" aria-label="Interior map key"><h3>Map key</h3>{doors.map((p,i)=><button className="roomDoor" data-start={origin===p&&(!player||!!startFrom)} key={p.id} onClick={()=>pick(p.id)} aria-pressed={goal===p.id}><b>{i+1}</b>{p.label||'Door'} <Route size={16}/></button>)}
 <h3><PackageOpen size={18}/> Items &amp; containers</h3>
 <small>Classic placements and fixed contents. Ownership, quests and your save can change availability.</small>
 <input type="search" aria-label="Search room items" placeholder="Find an item…" value={search} onChange={e=>filter(e.target.value)}/>
 <div className="roomStock">{matches.map(({id,name,count,value,p},i)=><div key={i}><div><a className="link" href={'#items/'+encodeURIComponent(id)}>{name}{count>1?' × '+count:''}</a><small>{p.container?'In container':'Placed'} · {value} gold each{site.mentions?.includes(name)?' · UESP mention':''}</small></div><button className="soft" aria-label={'Route to '+name} aria-pressed={goal===p.id} onClick={()=>pick(p.id)}><Route size={17}/></button></div>)}
 {!matches.length&&<small>{items.length?'No matching items.':'No fixed items indexed.'}</small>}</div></div>
 </div></>
}
