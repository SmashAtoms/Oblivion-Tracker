import React from 'react'
import {afterEach,beforeEach,expect,test,vi} from 'vitest'
import {act,cleanup,fireEvent,render,screen} from '@testing-library/react'
import {QueryClientProvider} from '@tanstack/react-query'
import L from 'leaflet'
import {Context,client} from '../src/data'
import {currentPlayer,matchingZone} from '../src/LiveCell'
import {floorPoints} from '../src/PlaceGuide'
import {LocationBanner} from '../src/LocationBanner'
import {MapPage} from '../src/MapPage'
import {readPlan,routeKey,PLAYER,PIN,routeTo,emptyPlan} from '../src/MapPlan'

const shrine={id:'demo-shrine',name:'DEMO Shrine',x:112000,y:138000,type:'locations',world:'Cyrodiil',category:'Daedric shrine',state:{}}
const cave={...shrine,id:'demo-cave',name:'DEMO Cave',x:26000,y:61000,category:'Cave'}
const pos=(x:number)=>({timestamp:Date.now()/1000,validation:{position_valid:true,context_valid:true,executable_verified:true,stale:false},player:{cell:'classic:oblivion.esm:000001',interior:false,worldspace:'Cyrodiil',position:{x,y:62500,z:0}},connection:{status:'connected'}})
let map:L.Map
const key=routeKey('DEMO','Cyrodiil')
const read=()=>readPlan(key,['Blue Road'])
function mount(focus=''){
  return render(<QueryClientProvider client={client}>
    <Context.Provider value={{cid:'DEMO',summary:{cleared:0},open:vi.fn()}}>
      <MapPage focus={focus}/>
    </Context.Provider>
  </QueryClientProvider>)
}
beforeEach(()=>{
  localStorage.clear()
  sessionStorage.clear()
  vi.stubGlobal('ResizeObserver',class{observe(){} disconnect(){}})
  vi.spyOn(HTMLElement.prototype,'clientWidth','get').mockReturnValue(900)
  vi.spyOn(HTMLElement.prototype,'clientHeight','get').mockReturnValue(580)
  vi.spyOn(HTMLCanvasElement.prototype,'getContext').mockImplementation(()=>new Proxy({},{get:()=>()=>{}}) as any)
  const create=L.map
  vi.spyOn(L,'map').mockImplementation((...args)=>map=create(...args))
  client.setQueryData(['reference/index'],{landmarks:[]})
  client.setQueryData(['maps/manifest'],{map_version:'DEMO',checksum:'0123456789'})
  client.setQueryData(['maps/Cyrodiil/markers?character_id=DEMO&status=all'],[shrine,cave])
  client.setQueryData(['locations/demo-shrine?character_id=DEMO'],shrine)
  client.setQueryData(['reference/roads'],{Cyrodiil:{nodes:[[62500,25000],[61000,26000],[138000,112000]],edges:[[0,1],[1,2]]}})
  client.setQueryData(['oate-position'],pos(25000))
  vi.stubGlobal('fetch',vi.fn(()=>new Promise(()=>{})))
})
afterEach(async()=>{await new Promise(requestAnimationFrame);cleanup();client.clear();vi.restoreAllMocks();vi.unstubAllGlobals()})
async function move(x:number){
  await act(async()=>{
    client.setQueryData(['oate-position'],pos(x))
    await new Promise(resolve=>setTimeout(resolve,15))
  })
}
test('DEMO following retains broad and close zoom during movement and layer switches',async()=>{
  mount()
  expect(map.getZoom()).toBe(L.Browser.any3d ? -5.25 : -5)
  fireEvent.click(screen.getByText('Region'))
  await move(28100)
  expect(map.getZoom()).toBe(-8)
  expect(map.project(map.getCenter()).distanceTo(map.project([62500,28100]))).toBeLessThan(1)
  fireEvent.click(screen.getByText('Layers'))
  fireEvent.change(screen.getByLabelText('Map layer'),{target:{value:'Terrain'}})
  fireEvent.click(screen.getByText('Close'))
  await move(29000)
  expect(map.getZoom()).toBe(-4)
  expect(map.project(map.getCenter()).distanceTo(map.project([62500,29000]))).toBeLessThan(1)
})
test('DEMO Show on map beats follow and a saved route, including a repeated request',async()=>{
  localStorage.setItem(key,JSON.stringify({road:'Blue Road',from:'',to:''}))
  mount(shrine.id)
  expect(map.getCenter().lng).toBe(shrine.x)
  expect(document.querySelector('.shrinePin img')?.getAttribute('src')).toContain('data:image/svg+xml')
  await move(30000)
  expect(map.getCenter().lng).toBe(shrine.x)
  fireEvent.click(screen.getByText('Follow player'))
  expect(map.getCenter().lng).toBe(30000)
  act(()=>{window.dispatchEvent(new CustomEvent('atlas:show-place',{detail:shrine.id}))})
  await move(34000)
  expect(map.getCenter().lng).toBe(shrine.x)
  expect(read().road).toBe('Blue Road')
})
test('DEMO click-to-route, live updates, remount, clear and character separation',async()=>{
  const view=mount()
  act(()=>{map.fire('click',{latlng:L.latLng(63000,27000)})})
  fireEvent.click(screen.getByText('Route here'))
  expect(read()).toMatchObject({from:PLAYER,to:PIN,toPin:[63000,27000]})
  expect([...document.querySelectorAll('.leaflet-tooltip')].map(el=>el.textContent)).not.toContain('Current player')
  fireEvent.click(screen.getByText('Region'))
  await move(25600)
  expect(map.getZoom()).toBe(-8)
  expect(map.getCenter().lng).toBe(25600)
  await new Promise(requestAnimationFrame)
  view.unmount()
  mount()
  fireEvent.click(screen.getByText('Route'))
  expect(screen.getByLabelText('Destination: Pin · 27000, 63000')).toBeTruthy()
  expect(map.getZoom()).toBe(-8)
  expect(readPlan(routeKey('DEMO2','Cyrodiil'),[])).toEqual(emptyPlan)
  expect(readPlan(routeKey('DEMO','Shivering Isles'),[])).toEqual(emptyPlan)
  fireEvent.click(screen.getByText('Clear route'))
  expect(localStorage.getItem(key)).toBeNull()
})
test('DEMO offline map picks both points and handles same road node',()=>{
  client.setQueryData(['oate-position'],{validation:{position_valid:false}})
  mount()
  fireEvent.click(screen.getByText('Route'))
  fireEvent.click(screen.getByText('Pick destination'))
  act(()=>{map.fire('click',{latlng:L.latLng(62502,25001)})})
  expect(read().from).toBe('')
  act(()=>{map.fire('click',{latlng:L.latLng(62501,25000)})})
  expect(read()).toMatchObject({from:PIN,to:PIN,fromPin:[62501,25000],toPin:[62502,25001]})
  fireEvent.click(screen.getByText('Route'))
  expect(screen.getByText('Fit route')).toBeTruthy()
  const lines:L.Polyline[]=[]
  map.eachLayer(layer=>{if(layer instanceof L.Polyline && layer.options.dashArray) lines.push(layer)})
  expect(lines).toHaveLength(1)
  expect(lines[0].getLatLngs()).toEqual([L.latLng(62501,25000), L.latLng(62502,25001)])
  expect(document.querySelector('.routePicking')).toBeNull()
})
test('DEMO corrupted route records are ignored',()=>{
  localStorage.setItem(key,'{')
  expect(read()).toEqual(emptyPlan)
  localStorage.setItem(key,JSON.stringify({from:'x',to:PIN,road:'Custom',toPin:['bad',0]}))
  expect(read()).toEqual(emptyPlan)
  expect(routeTo(emptyPlan,[3,4],false).from).toBe('')
})


test('DEMO fullscreen keeps the same filters, route, zoom and map instance',async()=>{
  mount()
  const instance=map
  fireEvent.click(screen.getByText('Daedric shrine'))
  fireEvent.click(screen.getByLabelText('Fullscreen map'))
  expect(document.querySelector('.worldView.enlarged')).toBeTruthy()
  expect(screen.getByText('Daedric shrine').closest('button')?.getAttribute('aria-pressed')).toBe('true')
  fireEvent.click(screen.getByText('Route'))
  expect(screen.queryByText('Black Road')).toBeNull()
  expect(screen.queryByLabelText('Plan a route')).toBeNull()
  expect(screen.getByLabelText('Start: Current player')).toBeTruthy()
  fireEvent.click(screen.getByLabelText('Destination: Choose a place'))
  fireEvent.change(screen.getByLabelText('Search route locations'),{target:{value:'cav'}})
  fireEvent.click(screen.getByText('DEMO Cave'))
  expect(read()).toMatchObject({from:PLAYER,to:cave.id})
  fireEvent.click(screen.getByText('Layers'))
  fireEvent.click(screen.getByLabelText('Coordinate grid'))
  fireEvent.change(screen.getByLabelText('Map layer'),{target:{value:'Terrain'}})
  fireEvent.click(screen.getByLabelText('Road network'))
  fireEvent.click(screen.getByText('Region'))
  await move(26300)
  expect(map.getZoom()).toBe(-8)
  expect(map.project(map.getCenter()).distanceTo(map.project([62500,26300]))).toBeLessThan(1)
  fireEvent.click(screen.getByText('Categories'))
  fireEvent.click(screen.getByText('Reset filters'))
  fireEvent.change(screen.getByLabelText('Find a location'),{target:{value:'shrine'}})
  fireEvent.click(screen.getByTitle('Show DEMO Shrine on map'))
  expect(map.project(map.getCenter()).distanceTo(map.project([shrine.y,shrine.x]))).toBeLessThan(1)
  fireEvent.click(screen.getByLabelText('Exit fullscreen'))
  expect(map).toBe(instance)
  fireEvent.click(screen.getByText('Route'))
  expect(screen.getByLabelText('Destination: DEMO Cave')).toBeTruthy()
  fireEvent.click(screen.getByText('Swap endpoints'))
  expect(read()).toMatchObject({from:cave.id,to:PLAYER})
})
test('DEMO fullscreen picks markers and arbitrary points with the panel folded away',()=>{
  mount()
  fireEvent.click(screen.getByLabelText('Fullscreen map'))
  fireEvent.click(screen.getByText('Route'))
  fireEvent.click(screen.getByLabelText('Pick destination on map'))
  expect(document.querySelector('#atlas-drawer')?.hasAttribute('hidden')).toBe(true)
  fireEvent.click(document.querySelector('.pin[title="DEMO Cave"]')!)
  expect(read()).toMatchObject({from:PLAYER,to:cave.id})
  fireEvent.click(screen.getByText('Route'))
  fireEvent.click(screen.getByLabelText('Pick start on map'))
  act(()=>{map.fire('click',{latlng:L.latLng(62000,25050)})})
  expect(read()).toMatchObject({from:PIN,fromPin:[62000,25050],to:cave.id})
  fireEvent.click(screen.getByText('Route'))
  fireEvent.click(screen.getByText('Fit route'))
  expect(screen.getByLabelText('Exit fullscreen')).toBeTruthy()
  expect(document.querySelector('.routePicking')).toBeNull()
})
test('DEMO world switching in fullscreen restores the saved plan',()=>{
  localStorage.setItem(key,JSON.stringify({road:'Custom',from:PLAYER,to:cave.id}))
  mount()
  fireEvent.click(screen.getByLabelText('Fullscreen map'))
  fireEvent.click(screen.getByText('Layers'))
  fireEvent.change(screen.getByLabelText('World'),{target:{value:'The Fringe'}})
  expect(screen.getByText('Route')).toBeTruthy()
  expect(screen.getByText('The Fringe has no mapped road network.')).toBeTruthy()
  fireEvent.change(screen.getByLabelText('World'),{target:{value:'Cyrodiil'}})
  fireEvent.click(screen.getByText('Route'))
  expect(screen.getByLabelText('Destination: DEMO Cave')).toBeTruthy()
  expect(screen.getByLabelText('Exit fullscreen')).toBeTruthy()
})


test('DEMO banner opens a route to a filtered-out target and fits exactly once',async()=>{
  function Host(){
    const [trip,request]=React.useState<any>(null)
    const [banner,show]=React.useState(true)
    return <Context.Provider value={{cid:'DEMO',summary:{cleared:0},open:vi.fn(),
      trip,startTrip:request,finishTrip:()=>request(null),manifest:{snapshot_id:'DEMO'}}}>
      {banner && <LocationBanner r={shrine} close={()=>show(false)}/>}
      <MapPage focus=""/>
    </Context.Provider>
  }
  client.setQueryData(['location-photo-catalog'],{snapshot:'ANOTHER-CATALOG',entries:{[shrine.id]:{...shrine,photo:'DEMO.jpg',review:[],image:{sha256:'a'.repeat(64)}}}})
  render(<QueryClientProvider client={client}><Host/></QueryClientProvider>)
  expect(screen.getByAltText(shrine.name).getAttribute('src')).toContain('a'.repeat(64))
  fireEvent.click(screen.getByText('Cave'))
  const fit=vi.spyOn(map,'fitBounds')
  fireEvent.click(document.querySelector('.locationActions button')!)
  expect(read()).toMatchObject({from:PLAYER,to:shrine.id})
  expect(screen.getByLabelText('Destination: DEMO Shrine')).toBeTruthy()
  await move(25700)
  expect(fit).toHaveBeenCalledTimes(1)
  expect(screen.getByText('Follow player')).toBeTruthy()
})
test('DEMO cell identity and checksums gate the player icon even at identical coordinates',()=>{
  const p={...pos(0).player,interior:true,cell:'DEMO-CELL',worldspace:null}
  const sample={...pos(0),player:p}
  const zone={id:p.cell,nodes:[[0,0],[10,60]],points:[{x:20,y:5,z:800}],edges:[[0,1]]}
  const detail={mapHash:'map',zoneHashes:{[p.cell]:'v1'},zones:[zone]}
  expect(currentPlayer(sample)).toBe(p)
  expect(currentPlayer({...sample,snapshot_age:3})).toBeNull()
  expect(currentPlayer({...sample,validation:{...sample.validation,context_valid:false}})).toBeNull()
  expect(matchingZone(p,detail,detail)).toBe(zone)
  expect(matchingZone({...p,cell:'DEMO-OTHER'},detail,detail)).toBeNull()
  expect(matchingZone(p,{...detail,zoneHashes:{[p.cell]:'v2'}},detail)).toBeNull()
  const {marks,project}=floorPoints(zone,zone.points,false,false)
  expect(project([5,20])).toEqual([marks[0].x,marks[0].y])
  expect(project([0,0])).not.toEqual([345,315])
})
test('DEMO moving indoors hides the external arrow, shows a checked zone, then restores the world',async()=>{
  const cell='classic:oblivion.esm:033C7D'
  const zone={id:cell,name:'DEMO Cave',nodes:[[0,0],[100,100]],points:[],edges:[[0,1]]}
  const entry={name:'DEMO Cave',mapHash:'map',zoneHashes:{[cell]:'z'}}
  const id='guide-demo'
  client.setQueryData(['location-photos','DEMO'],{entries:{[id]:entry}})
  client.setQueryData(['reference/places/'+id],{...entry,zones:[zone]})
  render(<QueryClientProvider client={client}>
    <Context.Provider value={{cid:'DEMO',summary:{cleared:0},open:vi.fn(),manifest:{snapshot_id:'DEMO'}}}>
      <MapPage focus=""/>
    </Context.Provider>
  </QueryClientProvider>)
  expect(document.querySelector('.oatePlayerIcon')).toBeTruthy()
  await act(async()=>{
    client.setQueryData(['oate-position'],{...pos(50),player:{interior:true,cell,position:{x:50,y:50,z:4}}})
    await new Promise(resolve=>setTimeout(resolve,18))
  })
  expect(document.querySelector('.oatePlayerIcon')).toBeNull()
  expect(screen.getByLabelText('Live interior position')).toBeTruthy()
  await move(28000)
  expect(screen.queryByLabelText('Live interior position')).toBeNull()
  expect(document.querySelector('.oatePlayerIcon')).toBeTruthy()
})

test('DEMO Detailed city plans expose linked buildings and respect the overlay toggle',()=>{
 const image='b6b05f40a2f68aa61c1f1788b34bdefce5c7ec5ea9a5dd423e005f4ae7909f16.jpg'
 const city={name:'Chorrol',maps:[{name:'Chorrol',image:'plan'}],places:[{id:'place:chorrol:fireandsteel',name:'DEMO Guild',markers:[3],href:'#cities/Chorrol/demo'}]}
 client.setQueryData(['reference/almanac','DEMO'],{cities:[city],images:{plan:image}})
 render(<QueryClientProvider client={client}><Context.Provider value={{cid:'DEMO',manifest:{snapshot_id:'DEMO'},summary:{cleared:0},open:vi.fn()}}><MapPage focus=""/></Context.Provider></QueryClientProvider>)
 act(()=>{map.setView([92030,-64640],-4,{animate:false})})
 expect(document.querySelector('.cityPlanOverlay')).toBeNull()
 let door:L.LatLng|undefined
 map.eachLayer(layer=>{if(layer instanceof L.Marker && layer.getElement()?.classList.contains('cityDoor')) door=layer.getLatLng()})
 expect(door).toEqual(L.latLng(94744,-64025))
 expect(document.querySelector('.cityDoor')?.getAttribute('aria-label')).toBe('DEMO Guild')
 fireEvent.click(screen.getByText('Layers'))
 fireEvent.click(screen.getByLabelText('Building entrances at close zoom'))
 expect(document.querySelector('.cityDoor')).toBeNull()
})

test('DEMO Five Riders has one stable pin across zoom changes and retains its door when pins are hidden',()=>{
 const name='Five Riders Stables'
 const city={name:'Leyawiin',places:[{id:'place:leyawiin:fiveridersstables',name,href:'#cities/Leyawiin/demo'}]}
 client.setQueryData(['reference/almanac','DEMO'],{cities:[city]})
 client.setQueryData(['reference/index'],{landmarks:[{...cave,id:'LeyawiinStablesMapMarker',type:'context',name,category:'Waypoint',x:83071,y:-138429}]})
 render(<QueryClientProvider client={client}><Context.Provider value={{cid:'DEMO',manifest:{snapshot_id:'DEMO'},summary:{cleared:0},open:vi.fn()}}><MapPage focus=""/></Context.Provider></QueryClientProvider>)
 for(const zoom of [-4,-3,-2]){
   act(()=>{map.setView([-138429,84171],zoom,{animate:false})})
   expect(document.querySelectorAll('.pin[title="Five Riders Stables"] img[src^="data:image/svg"]')).toHaveLength(1)
   expect(document.querySelector('.cityDoor')).toBeNull()
 }
 fireEvent.click(screen.getByText('Layers'))
 fireEvent.click(screen.getByLabelText('Location pins'))
 expect(document.querySelector('.cityDoor')?.getAttribute('aria-label')).toBe(name)
 fireEvent.click(screen.getByLabelText('Location pins'))
 expect(document.querySelector('.cityDoor')).toBeNull()
})

import {buildings as checkedAtlas} from '../src/BuildingIndex'
test('DEMO full-screen route search and building focus use exact door positions',()=>{
 const place='place:imperialcity:mysticemporium'
 const data=checkedAtlas.places[place]
 render(<QueryClientProvider client={client}><Context.Provider value={{cid:'DEMO',manifest:{snapshot_id:checkedAtlas.snapshot},summary:{cleared:0},open:vi.fn()}}><MapPage focus={place}/></Context.Provider></QueryClientProvider>)
 expect(map.getCenter().distanceTo(L.latLng(data.y,data.x))).toBeLessThan(1)
 fireEvent.click(screen.getByLabelText('Fullscreen map'))
 fireEvent.click(screen.getByText('Route'))
 fireEvent.click(screen.getByLabelText('Destination: Choose a place'))
 fireEvent.change(screen.getByLabelText('Search route locations'),{target:{value:'rajahirrs house'}})
 fireEvent.click(screen.getByText("Ra'Jahirr's House"))
 expect(read().to).toBe('place:leyawiin:rajahirrshouse')
})
