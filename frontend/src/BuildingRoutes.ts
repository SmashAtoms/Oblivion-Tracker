import {buildings} from './BuildingIndex'
import type {Row} from './data'

export const sites:Record<string,Row>=buildings.places
export const siteList=Object.entries(sites).map(([key,p])=>({...p,key} as Row))
export const extraSites:Row[]=Object.values(buildings.extras)
const routeList=[...siteList,...extraSites]
const aliases=new Map<string,string[]>()
for(const [name,ids] of Object.entries(buildings.guideLinks) as [string,string[]][]){
 for(const id of ids)aliases.set(id,[...(aliases.get(id)||[]),name])
}
export const siteForCell=(cell:string)=>siteList.find(p=>p.cell===cell) || siteList.find(p=>p.zones.includes(cell) && p.pair)
export function destinations(world:string,rows:Row[],snapshot?:string){
  if(snapshot!==buildings.snapshot) return rows
  const index=new Map(rows.map(r=>[r.id,r]))
  for(const site of routeList){
    if(site.world!==world)continue
    index.set(site.id,{...site,category:[site.approach?'Approach via '+site.approach:site.gate?'Gate':site.category,site.district,site.city].filter(Boolean).join(' · ')})
  }
  return Array.from(index.values())
}
export function routeAudit(world:string,rows:Row[]){
  const expected=new Set(Object.keys(buildings.markers).filter(k=>buildings.markers[k][1]===world))
  const available=new Map(rows.map(r=>[r.id,r]))
  const local=routeList.filter(s=>s.world===world)
  for(const p of local) expected.add(p.id)
  const missing=[...expected].filter(id=>{
    const r=available.get(id)
    const source=local.find(s=>s.id===id)
    const [name,,x,y]=source?[source.name,world,source.x,source.y]:buildings.markers[id]
    return !r || r.name!==name || Math.abs(r.x-x)>1 || Math.abs(r.y-y)>1
  })
  return {total:expected.size,missing,duplicates:rows.length-available.size}
}
export function routeSearch(r:Row,term:string){
  const clean=(s:string)=>s.toLowerCase().replace(/[^a-z0-9]/g,'')
  return clean([r.name,r.category,r.approach,...(aliases.get(r.id)||[]),buildings.markers[r.id]?.[0]].join(' ')).includes(clean(term))
}
