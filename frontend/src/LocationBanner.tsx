import { useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import { MapPin, Route, Mountain, Map as MapIcon } from 'lucide-react'
import { Row, useAtlas, api } from './data'
import { shrineSymbol } from './MapPlan'
import './locationBanner.css'

async function loadLocationIndex(){
  const res=await fetch('/location-art/index.json',{cache:'no-store'})
  if(!res.ok) throw Error('Photo catalog unavailable')
  return res.json()
}
function usePhotoCatalog(){
  return useQuery<Row>({queryKey:['location-photo-catalog'],staleTime:60000,retry:false,queryFn:loadLocationIndex})
}
export function useLocations(){
  const {manifest}=useAtlas()
  return useQuery<Row>({
    queryKey:['location-photos',manifest?.snapshot_id], enabled:!!manifest?.snapshot_id,
    staleTime:15000, retry:false,
    queryFn:async()=>{
      const index=await loadLocationIndex()
      if(index.snapshot!==manifest.snapshot_id) throw Error('Photo catalog belongs to another game catalog')
      return index
    }
  })
}
const filePage=(name:string)=>'https://en.uesp.net/wiki/File:'+encodeURIComponent(name.replaceAll(' ','_'))
export function LocationBanner({r,close}:{r:Row;close:()=>void}){
  const {startTrip}=useAtlas()
  const info=usePhotoCatalog().data?.entries?.[r.id]
  const [failed,setFailed]=useState('')
  const image=info?.image?.sha256
  const hasImage=info?.name===r.name && info?.world===r.world && !info?.review?.length && /^[a-f0-9]{64}$/.test(image||'') && image!==failed
  const tracked=['Cyrodiil','Shivering Isles','The Fringe'].includes(r.world) && !r.id.startsWith('guide-')
  return <div className={'locationBanner'+(hasImage?' hasPhoto':'')}>
    {hasImage && <>
      <img key={image} className="locationPhoto" src={'/location-art/'+image+'.jpg'} alt={r.name}
        onError={()=>setFailed(image)}/>
      <a className="locationCredit" title={info.photo} href={filePage(info.photo)} target="_blank" rel="noreferrer">UESP ↗</a>
    </>}
    <div className="locationHeading">
      <div className="bannerKind">
        {tracked && r.category ? <img alt="" src={r.category==='Daedric shrine'?shrineSymbol:api+'art/symbol/'+encodeURIComponent(r.category)}/> : <Mountain size={22}/>}
        {r.category || info?.category || 'Location'}<i/>
      </div>
      <h2>{r.name}</h2>
      {tracked && <div className="locationActions">
        <button onClick={()=>{close();startTrip(r)}}><Route size={21}/>Route</button>
        <a href={'#locations/'+encodeURIComponent(r.id)} onClick={()=>{
          close()
          window.dispatchEvent(new CustomEvent('atlas:show-place',{detail:r.id}))
        }}><MapPin size={19}/>Show on map</a>
      </div>}
      <div className="locationWorld"><MapIcon size={16}/>{tracked?r.world:'Guide entry · No world pin'}</div>
    </div>
  </div>
}
export function LocationChecks({r,mapHash,loot}:{r:Row;mapHash:string;loot?:Row}){
  const index=useLocations()
  const entry=index.data?.entries?.[r.id]
  if(!entry) return <p>{index.isLoading?'Reading location checks…':'Location checks unavailable for this catalog.'}</p>
  return <div className="locationChecks">
    <a className="link" target="_blank" rel="noreferrer"
      href={'https://en.uesp.net/w/index.php?oldid='+entry.rev}>{entry.title} · UESP revision {entry.rev} ↗</a>
    <p>{mapHash===entry.mapHash?'Local map checksum matches the location index.':'Map changed · Review required.'}</p>
    <div className="hashLine">Location SHA-256 <code>{entry.recordHash}</code></div>
    <div className="hashLine">UESP revision SHA-256 <code>{entry.wikiHash}</code></div>
    {entry.lootHash && <>
      <div className="hashLine">Room loot SHA-256 <code>{entry.lootHash}</code></div>
      <p>{loot && loot.checksum!==index.data?.lootChecksum?'Loot catalog changed · Review required':
        entry.lootRooms.length ? entry.lootRooms.length+(entry.lootRooms.length===1?' room':' rooms')+' with recorded loot':'No room loot recorded'}</p>
    </>}
    {entry.photo && <a className="link" target="_blank" rel="noreferrer" href={filePage(entry.photo)}>{entry.photo} ↗</a>}
    {entry.imageRevision && <a className="link" href={'https://en.uesp.net/w/index.php?oldid='+entry.imageRevision} target="_blank" rel="noreferrer">Image reference · UESP revision {entry.imageRevision} ↗</a>}
    {entry.image ? <>
      <p>{entry.image.source} · {entry.image.size.join(' × ')}{entry.image.uespSha1?' · UESP file hash matched':''}</p>
      <div className="hashLine">Photo SHA-256 <code>{entry.image.sha256}</code></div>
    </> : <p>{entry.photo?'Photo pending':'No dedicated photo matched'}</p>}
    {entry.review.map((reason:string)=><p key={reason}>Review · {reason}</p>)}
  </div>
}
export function LocationCoverage(){
  const {data}=useLocations()
  if(!data) return null
  const n=data.counts
  return <details className="checks">
    <summary>Location audit · {n.entries} entries · {n.images} photos · {n.entries-n.images} without photos</summary>
    <p>{n.pins} map pins · {n.context} additional waypoints · {n.zones} unique interior zones · {n.articles} UESP articles</p>
    {data.lootCounts && <p>Loot by room · {data.lootCounts.places} locations · {data.lootCounts.rooms} rooms · {data.lootCounts.containers} containers · {data.lootCounts.pools} loot pools · {data.lootCounts.items} items</p>}
    <p>{data.revisionSource} · Classic images only. A matching checksum records file integrity. Shared or uncertain images are held for review.</p>
    <div className="hashLine">Index SHA-256 <code>{data.checksum}</code></div>
    <a href="/location-art/index.json" download="atlas-location-audit.json" className="link">Download location and photo checksums</a>
    <div className="photoExceptions">
      {Object.entries<Row>(data.entries).filter(([,v])=>!v.image || v.review.length).map(([k,v])=>
        <p key={k}>{v.name} · {v.review.join(' · ') || 'Photo pending'}</p>)}
    </div>
  </details>
}
