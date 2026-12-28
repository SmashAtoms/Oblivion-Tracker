import {test,expect} from 'vitest'
import {buildings} from '../src/BuildingIndex'
import {interiorPath} from '../src/InteriorPaths'
import {destinations,sites,siteList,routeAudit,routeSearch} from '../src/BuildingRoutes'
test('Classic destinations reconcile all worlds, guide aliases, and shared markers',()=>{
 const ids=new Set<string>()
 for(const world of ['Cyrodiil','Shivering Isles','The Fringe']){
  const rows=Object.keys(buildings.markers).filter(k=>buildings.markers[k][1]===world).map(id=>{
   const [name,,x,y]=buildings.markers[id];return {id,name,x,y}
  })
  const choices=destinations(world,rows,buildings.snapshot)
  expect(destinations(world,rows,'DEMO')).toEqual(rows)
  expect(routeAudit(world,choices)).toEqual({total:choices.length,duplicates:0,missing:[]})
  for(const r of choices){
    expect(Number.isFinite(r.x)&&Number.isFinite(r.y)).toBe(true)
    ids.add(r.id)
  }
  if(world==='Cyrodiil'){
    expect(choices.filter(r=>routeSearch(r,'rajahirrs house')).length).toBe(1)
    expect(choices.filter(r=>routeSearch(r,'mystic emporium')).length).toBe(1)
    expect(choices.filter(r=>r.name==='Five Riders Stables').length).toBe(1)
  }
 }
 for(const s of siteList)expect(ids.has(s.id)).toBe(true)
 for(const options of Object.values(buildings.guideLinks) as string[][])expect(options.length>0&&options.every(id=>ids.has(id))).toBe(true)
 expect(sites['place:imperialcity:mysticemporium'].zones).toHaveLength(3)
})
test('DEMO disconnected floors never connect by proximity',()=>{
 const n=[[0,0,0],[0,10,0],[10,10,0],[0,0,400]]
 expect(interiorPath(n,[[0,1],[1,2]],n[0],n[2])).toEqual(n.slice(0,3))
 expect(interiorPath(n,[[0,1],[1,2]],n[0],n[3])).toEqual([])
})

import {roomPoint} from '../src/InteriorPaths'
test('DEMO door and item XYZ map to the same axes as path and live positions',()=>{
 const raw=[-500,-113,216]
 expect(roomPoint(raw)).toEqual([-113,-500,216])
 expect(raw).toEqual([-500,-113,216])
 const nodes=[[-113,-500,216],[-500,-113,216],[0,0,0]]
 expect(interiorPath(nodes,[[0,2]],roomPoint(raw),roomPoint([0,0,0]))).toEqual([nodes[0],nodes[2]])
})
