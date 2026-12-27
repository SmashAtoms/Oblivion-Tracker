import {useState} from 'react'
import {Row} from './data'
import {Modal} from './Journal'
import {PlaceDetail} from './Cities'
import {spots} from './CitySpots'

export function roomFor(city:Row,plan:Row,num:number){
 return city.places.find((p:Row)=>p.href && (p.district||city.name)===plan.name && p.markers.includes(num))
}
export function CitySheet({city,data,initial,close}:{city:Row;data:Row;initial?:Row;close:()=>void}){
 const [place,setPlace]=useState(initial)
 const [index,choose]=useState(0)
 const [q,search]=useState('')
 const plan=city.maps[index],image=data.images[plan.image]
 const rows=city.places.filter((p:Row)=>p.href && (!index||p.district===plan.name) && p.name.toLowerCase().includes(q.toLowerCase().trim()))
 return <Modal key={place?.id||'list'} label={place?.name||city.name} close={close}>
  <div className="citySheet">
   {place ? <>
    <button className="soft" onClick={()=>setPlace(undefined)}>← {city.name} buildings</button>
    <PlaceDetail close={close} city={city} data={data} place={place}/>
   </> : <>
    <h2>{city.name}</h2>
    {city.maps.length>1 && <div className="line wrap">{city.maps.map((m:Row,i:number)=>
     <button key={m.name} className="soft" aria-pressed={i===index} onClick={()=>{choose(i);search('')}}>{i?m.name:'All districts'}</button>)}</div>}
    <div className="cityBrowser">
     <div className="cityPaper">
      <img src={'/atlas-almanac/'+image} alt={plan.name+' plan'}/>
      {(spots[image]||[]).map(([n,x,y],i)=>{
       const p=roomFor(city,plan,n)
       return p && <button key={i} className="doorSpot" style={{left:x*100+'%',top:y*100+'%'}} title={p.name} aria-label={n+'. '+p.name} onClick={()=>setPlace(p)}>{n}</button>
      })}
     </div>
     <div><input type="search" placeholder="Find a building…" aria-label="Find a building" value={q} onChange={e=>search(e.target.value)}/>
      <div className="cityLinks">{rows.map((p:Row)=><button key={p.href} onClick={()=>setPlace(p)}>
       <b>{p.markers.join(', ')||'›'}</b> {p.name}{!index&&p.district&&<small>{p.district}</small>}
      </button>)}
      {!rows.length && <p>No matching buildings in this area.</p>}</div>
     </div>
    </div>
   </>}
  </div>
 </Modal>
}
