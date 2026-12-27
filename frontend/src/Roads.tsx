import {routeAudit,routeSearch} from './BuildingRoutes'
import {buildings} from './BuildingIndex'
import { useEffect, useState, useMemo, useRef } from 'react'
import L from 'leaflet'
import { query, Row, api } from './data'
import { ArrowUpDown, ChevronLeft, LocateFixed, MapPin, Search } from 'lucide-react'
import { emptyPlan, PIN, PLAYER, readPlan, routeKey, routeTo, setStop, validPoint, type Plan, type Point, type PickSide } from './MapPlan'
type Graph = { nodes: Point[]; edges: [number, number][] }
const distance = (a: Point, b: Point) => Math.hypot(a[0] - b[0], a[1] - b[1])
// The game has several isolated road fragments. Snap routes to the largest connected network.
export function network({ nodes, edges }: Graph) {
  if (!nodes.length || !edges.length) return () => []
  const adjacent: number[][] = nodes.map(() => [])
  for (const [a, b] of edges) {
    adjacent[a].push(b)
    adjacent[b].push(a)
  }
  const unseen = new Set(nodes.map((_, i) => i))
  let main: number[] = []
  for (const start of unseen) {
    const component = [start]
    unseen.delete(start)
    for (const a of component)
      for (const b of adjacent[a]) if (unseen.delete(b)) component.push(b)
    if (component.length > main.length) main = component
  }
  const closest = (p: Point) =>
    main.length ? main.reduce((a, b) =>
      distance(p, nodes[a]) < distance(p, nodes[b]) ? a : b,
    ) : -1
  function leg(start: Point, end: Point) {
    const a = closest(start),
      b = closest(end)
    if (a < 0 || b < 0) return []
    const todo = new Set([a]),
      prev: number[] = [],
      cost = nodes.map(() => Infinity)
    cost[a] = 0
    while (todo.size) {
      let u = -1
      for (const v of todo) if (u < 0 || cost[v] < cost[u]) u = v
      if (u === b) break
      todo.delete(u)
      for (const v of adjacent[u]) {
        const d = cost[u] + distance(nodes[u], nodes[v])
        if (d < cost[v]) {
          cost[v] = d
          prev[v] = u
          todo.add(v)
        }
      }
    }
    if (!Number.isFinite(cost[b])) return []
    const path = [nodes[b]]
    for (let i = b; i !== a; i = prev[i]) {
      if (prev[i] === undefined) return []
      path.push(nodes[prev[i]])
    }
    return path.reverse()
  }
  return (stops: Point[]) =>
    stops.slice(1).flatMap((target, i) => leg(stops[i], target))
}
// Waypoints constrain the intended corridor. All connecting segments use game ROAD edges.
const routes: Record<string, [string, Point[]]> = {
  'Black Road': [
    'Imperial City → Chorrol',
    [
      [60900, -5300],
      [92030, -64640],
    ],
  ],
  'Blue Road': [
    'Imperial City → Cheydinhal',
    [
      [80000, 65000],
      [91989, 114751],
    ],
  ],
  'Gold Road': [
    'Imperial City → Skingrad → Kvatch → Anvil',
    [
      [60900, -5300],
      [3150, -71907],
      [-19000, -144000],
      [-28046, -189809],
    ],
  ],
  'Green Road': [
    'Imperial City → Bravil → Leyawiin',
    [
      [20600, 46500],
      [-31943, 66239],
      [-139374, 85246],
    ],
  ],
  'Orange Road': [
    'Chorrol → Bruma',
    [
      [92030, -64640],
      [146673, 27685],
    ],
  ],
  'Red Ring Road': [
    'Around Lake Rumare',
    [
      [60900, -5300],
      [97000, 26000],
      [79000, 65000],
      [20600, 46500],
      [33300, -11000],
      [60900, -5300],
    ],
  ],
  'Silver Road': [
    'Imperial City → Bruma',
    [
      [97000, 30000],
      [146673, 27685],
    ],
  ],
  'Yellow Road': [
    'East bank → Leyawiin',
    [
      [52000, 67500],
      [28000, 92000],
      [-39000, 130000],
      [-100000, 117000],
      [-139000, 103000],
    ],
  ],
}
export function terrain(m: L.Map, world: string, failed: () => void) {
  const cyro = world === 'Cyrodiil'
  const steps = cyro ? [-64, -32, 0, 32] : [-32, 0]
  let active = true
  const tiles = new Map<string, L.ImageOverlay>()
  const draw = () => {
    const bounds = m.getBounds().pad(0.25)
    const needed = new Set<string>()
    for (const x of steps)
      for (const y of steps) {
        const tileBounds = L.latLngBounds(
          [y * 4096, x * 4096],
          [(y + 32) * 4096, (x + 32) * 4096],
        )
        const key = `${x}/${y}`
        if (!bounds.intersects(tileBounds)) continue
        needed.add(key)
        if (tiles.has(key)) continue
        const overlay = L.imageOverlay(
          api + 'art/terrain/' + (cyro ? '60' : '40728') + '/' + x + '/' + y,
          tileBounds,
          { interactive: false, className: 'landscapeTile', alt: 'Game terrain', pane: 'terrainPane' },
        )
          .on('error', () => { if (active) failed() })
          .addTo(m)
        tiles.set(key, overlay)
      }
    for (const [key, overlay] of tiles) if (!needed.has(key)) {
      m.removeLayer(overlay)
      tiles.delete(key)
    }
  }
  draw()
  m.on('moveend zoomend', draw)
  return () => {
    active = false
    m.off('moveend zoomend', draw)
    for (const overlay of tiles.values()) m.removeLayer(overlay)
    tiles.clear()
  }
}
export function RoadControls({
  map,world,rows,mode,visible,player,cid,origin,checked,pauseFollow,panel,dismiss,onRouteChange,request,onConsumed,
}: {
  origin?:string
  checked?:boolean
  map:L.Map
  world:string
  rows:Row[]
  mode:string
  visible:boolean
  request:Row|null
  onConsumed:()=>void
  panel:string|null
  dismiss:()=>void
  onRouteChange:(value:boolean)=>void
  player?:Point|null
  cid:string
  pauseFollow:()=>void
}) {
  const { data,error }=query('reference/roads')
  const key=routeKey(cid,world)
  const [plan,setPlan]=useState<Plan>(()=>readPlan(key,world==='Cyrodiil'?Object.keys(routes):[]))
  const {road,from,to,fromPin,toPin}=plan
  const [pick,choose]=useState<PickSide|null>(null)
  const [storageError,warn]=useState(false)
  const graph: Graph | undefined = data?.[world]
  const router=useMemo(()=>graph && network(graph),[graph])
  const options=useMemo(()=>[...rows].sort((a,b)=>a.name.localeCompare(b.name)),[rows])
  const audit=useMemo(()=>checked?routeAudit(world,rows):null,[world,rows,checked])
  const fitNext=useRef(false)
  const fitRequest=useRef("")
  const direct=world==='The Fringe'
  function save(next:Plan,fit=false) {
    fitRequest.current=""
    fitNext.current=fit
    setPlan(next)
    try {
      if(next.road) localStorage.setItem(key,JSON.stringify(next))
      else localStorage.removeItem(key)
      warn(false)
    } catch { warn(true) }
  }
  useEffect(()=>{
    if(!request) return
    const row=rows.find(r=>r.id===request.id)
    if(!row || !validPoint([row.y,row.x])) return
    choose(null)
    edit(null)
    map.closePopup()
    map.setView([row.y,row.x],-5,{animate:false})
    const start=player || world==='Cyrodiil'? PLAYER : (from && from!==PLAYER && from!==request.id?from:'')
    save({road:'Custom',from:start,fromPin:start===PIN?fromPin:undefined,to:request.id},true)
    // A pending redraw of the previous plan must not consume the new route's fit.
    fitNext.current=false
    fitRequest.current=request.id
    onConsumed()
  },[request,rows])
  function resolve(value:string,pin?:Point):Point|undefined {
    if(value===PLAYER) return player || undefined
    if(value===PIN) return pin
    const row=options.find(r=>r.id===value)
    if(row && validPoint([row.y,row.x])) return [row.y,row.x]
  }
  function name(value:string) {
    if(value===PLAYER) return 'Current player'
    return options.find(r=>r.id===value)?.name
  }
  const source=resolve(from,fromPin),dest=resolve(to,toPin)
  const custom=road==='Custom'
  const liveRoute=custom && (from===PLAYER || to===PLAYER)
  const geometry=useMemo(()=>{
    if(!road) return
    const stops=custom ? (source && dest ? [source,dest]:[]) : routes[road][1]
    const path=direct && stops.length ? [stops[0]] : router && stops.length ? router(stops) : []
    const endpoints=custom ? [source,dest] : path.length ? [path[0],path[path.length-1]] : []
    return {path,endpoints}
  },[road,router,source?.[0],source?.[1],dest?.[0],dest?.[1]])
  function fitRoute(){
    if(!geometry) return
    const points=[...(custom && geometry.path.length===1 ? [] : geometry.path),...geometry.endpoints.filter(validPoint)]
    if(points.length<2) return
    pauseFollow()
    map.fitBounds(L.latLngBounds(points),{padding:[42,42],maxZoom:-4.5,animate:false})
  }
  function choosePoint(side:PickSide){
    map.closePopup()
    dismiss()
    pauseFollow()
    choose(side)
  }
  function place(side:PickSide,value:string,p?:Point){
    const next=setStop(custom?plan:emptyPlan,side,value,p)
    if(side==='to' && !next.from && player && value!==PLAYER) next.from=PLAYER
    save(next,!!(next.from && next.to) && next.from!==PLAYER && next.to!==PLAYER)
    choose(!next.from ? 'from' : !next.to ? 'to' : null)
  }
  function target(p:Point){
    const next=routeTo(plan,p,!!player)
    save(next,!!next.from && next.from!==PLAYER)
    if (!next.from) pauseFollow()
    choose(next.from ? null : 'from')
  }
  const action=useRef({place,target,pauseFollow})
  action.current={place,target,pauseFollow}
  useEffect(()=>{
    const root=map.getContainer()
    root.classList.toggle('routePicking',!!pick)
    const controls=L.DomUtil.create('div','atlasPicking')
    if(pick){
      controls.textContent=pick==='from'?'Select a start point':'Select a destination'
      const cancel=L.DomUtil.create('button','',controls)
      cancel.textContent='Cancel'
      cancel.onclick=()=>choose(null)
      L.DomEvent.disableClickPropagation(controls)
      root.append(controls)
    }
    const escape=(e:KeyboardEvent)=>{ if(e.key==='Escape') choose(null) }
    const click=(e:L.LeafletEvent)=>{
      const {latlng,placeId}=e as L.LeafletMouseEvent & {placeId?:string}
      const p:Point=[latlng.lat,latlng.lng]
      if(!validPoint(p))return
      if(pick){ action.current.place(pick,placeId||PIN,p); return }
      const box=L.DomUtil.create('div','routeMenu')
      const button=(text:string,run:()=>void)=>{
        const b=L.DomUtil.create('button','',box)
        b.textContent=text
        b.onclick=()=>{ map.closePopup(); run() }
      }
      button('Route here',()=>action.current.target(p))
      button('Start here',()=>action.current.place('from',PIN,p))
      L.popup({className:'atlasRoutePopup',autoPan:false,closeButton:false})
        .setLatLng(latlng).setContent(box).openOn(map)
    }
    map.on('click atlas:routepoint',click)
    window.addEventListener('keydown',escape)
    return ()=>{
      map.off('click atlas:routepoint',click)
      window.removeEventListener('keydown',escape)
      controls.remove()
      root.classList.remove('routePicking')
    }
  },[map,pick])
  useEffect(() => {
    const m = map
    if (!m || !graph || !visible || mode === 'Detailed') return
    const group = L.layerGroup().addTo(m)
    const geometry = graph.edges.map(([a, b]) => [
      graph.nodes[a],
      graph.nodes[b],
    ])
    const ink = mode === 'Terrain'
    L.polyline(geometry, {
      interactive: false,
      pane: 'roadsPane',
      color: ink ? '#311a0d' : '#fff2c8',
      weight: 4,
      opacity: 0.68,
    }).addTo(group)
    L.polyline(geometry, {
      interactive: false,
      pane: 'roadsPane',
      color: ink ? '#f4d498' : '#7a3a1c',
      weight: 1.65,
      opacity: 0.91,
    }).addTo(group)
    return () => {
      group.remove()
    }
  }, [mode, graph, visible, map])
  // The active route has only a few paths. Its own SVG renderer can be
  // removed immediately during world changes, even mid-pan or zoom.
  const renderer=useMemo(()=>new L.SVG({pane:'activeRoutesPane'}),[map])
  useEffect(()=>{
    if(!geometry) return
    const {path,endpoints}=geometry
    const group=L.layerGroup().addTo(map)
    if(path.length>1){
      for(const [color,weight] of [['#391810',7],['#ffb338',4]] as const)
        L.polyline(path,{color,weight,interactive:false,renderer,pane:'activeRoutesPane',className:'travelLine'}).addTo(group)
    }
    endpoints.forEach((p,i)=>{
      if(!p || (i && road==='Red Ring Road'))return
      // Two nearby points can snap to one node. No road is traversed in that case.
      if(custom && path.length && (path.length>1 || !i)){
        const join=path.length===1 ? endpoints[1]! : i ? path[path.length-1] : path[0]
        L.polyline([p,join],{
          color:'#fff6ce',weight:3,dashArray:'6 5',interactive:false,renderer,pane:'activeRoutesPane',
        }).addTo(group)
      }
      const title=document.createElement('span')
      title.textContent=custom ? (name(i?to:from) || (i?'Destination':'Start')) :
        road==='Red Ring Road'?road:routes[road][0].split(' → ').at(i?-1:0)!
      const endpoint=L.circleMarker(p,{color:'#341604',fillColor:i?'#ffbf55':'#a4e2b4',fillOpacity:1,
        radius:8,weight:2,interactive:false,renderer,pane:'activeRoutesPane'})
        .addTo(group)
      if(!custom || (i?to:from)!==PLAYER) endpoint.bindTooltip(title,{permanent:true,pane:'labelsPane',direction:i?'bottom':'top',offset:[0,i?15:-15]})
    })
    if((fitNext.current || (fitRequest.current && fitRequest.current===to)) && path.length){
      fitRequest.current=""
      fitNext.current=false
      fitRoute()
    }
    return ()=>{group.remove()}
  },[map,geometry,plan,renderer])
  const [editing,edit]=useState<PickSide|null>(null)
  const [term,search]=useState('')
  useEffect(()=>{onRouteChange(!!road)},[road,onRouteChange])
  useEffect(()=>{
    if(panel) choose(null)
    if(panel!=='Route') edit(null)
  },[panel])
  function startSearch(side:PickSide) {
    edit(side)
    search('')
    choose(null)
  }
  function selectStop(side:PickSide,value:string) {
    const next=setStop(custom?plan:emptyPlan,side,value)
    if(side==='to' && !next.from && player && value!==PLAYER) next.from=PLAYER
    edit(null)
    choose(null)
    save(next,!!(next.from && next.to) && next.from!==PLAYER && next.to!==PLAYER)
  }
  function swapStops() {
    const swapped=setStop(setStop(emptyPlan,'from',to,toPin),'to',from,fromPin)
    save(swapped)
  }
  if(panel!=='Route') return null
  const matches=options.filter(r=>routeSearch(r,term))
  const stop=options.find(r=>r.id===to)
  const warning=storageError ? <small role="alert">Route could not be saved in this browser.</small> :
    error ? <small role="alert">{error.message}</small> : !graph && !direct ? <small>Reading roads…</small> : null
  if(editing) return (
    <div className="atlasPlanner">
      <div className="atlasSection">
        <button className="link" onClick={()=>edit(null)}><ChevronLeft size={16}/> Back</button>
        {editing==='from'?'Start':'Destination'}
      </div>
      <div className="searchbox">
        <Search size={17}/>
        <input autoFocus type="search" aria-label="Search route locations" value={term}
          placeholder="Search names or categories…"
          onChange={e=>search(e.target.value)}
          onKeyDown={e=>{
            if(e.key==='Escape'){e.preventDefault();edit(null)}
            if(e.key==='Enter' && matches.length===1) selectStop(editing,matches[0].id)
          }}/>
      </div>
      {player && <button className="atlasSecondary" onClick={()=>selectStop(editing,PLAYER)}>
        <LocateFixed size={17}/> Current player
      </button>}
      <div className="atlasMatches">
        {matches.length===0 && <small>No matching places.</small>}
        {matches.map(r=><button key={r.id} onClick={()=>selectStop(editing,r.id)}>
          <span>{r.name}</span><small>{r.category}</small>
        </button>)}
      </div>
      {warning}
    </div>
  )
  return (
    <div className="atlasPlanner">
      {origin&&liveRoute&&<small>Outdoor route starts at the entrance to {origin}.</small>}
      {custom&&stop?.href&&<a className="link" href={stop.href}>{stop.approach?'Approach via '+stop.approach:stop.gate?'District gate':stop.pair?'Entrance':'World pin'} · {stop.name} ↗</a>}
      {road && !custom && <small>Saved route · {road}. Choose a new point to replace it.</small>}
      <div className="atlasStops">
        {(['from','to'] as const).map(side=>{
          const start=side==='from'
          const pin=start?fromPin:toPin
          const point=plan[side] || (start && player && !road ? PLAYER : '')
          const label=start?'Start':'Destination'
          const pickLabel=start?'Pick start on map':'Pick destination on map'
          const value=point===PIN && pin ? 'Pin · '+Math.round(pin[1])+', '+Math.round(pin[0]) :
            name(point) || (point?'Location unavailable':'Choose a place')
          return <div key={side} className="atlasStop">
            <button className="atlasStopName" aria-label={label+': '+value}
              onClick={()=>startSearch(side)} title={value}>
              <span className="atlasLetter">{start?'A':'B'}</span>
              <span><small>{label}</small><strong>{value}</strong></span>
              <Search size={16}/>
            </button>
            <button className="atlasPin" aria-label={pickLabel} title={pickLabel}
              onClick={()=>choosePoint(side)}><MapPin size={18}/>Map</button>
          </div>
        })}
      </div>
      {custom && from && to && <button className="link atlasSwap" onClick={swapStops}>
        <ArrowUpDown size={16}/> Swap endpoints
      </button>}
      {geometry?.path.length ? <button className="atlasPrimary" onClick={()=>{fitRoute();dismiss()}}>
        <LocateFixed size={17}/> Fit route
      </button> : <button className="atlasPrimary" onClick={()=>choosePoint(to && !from?'from':'to')}>
        <MapPin size={17}/> {to && !from?'Pick start':'Pick destination'}
      </button>}
      <small>{liveRoute && !player?'Waiting for a live outdoor position. Select Start to choose a different point.':
        from && to && geometry && !geometry.path.length && graph ? 'No connected road found. Choose another point.' :
        direct ? 'The Fringe has no road graph. Choose both points for a dashed direction line.' :
        custom && geometry?.path.length===1 ? 'Dashed line · direct off-road gap. Terrain may block passage.' :
        geometry?.path.length ? 'Gold follows roads. Dashed lines show off-road gaps.' :
        'Search for a place or select Map to pick a pin or any point.'}</small>
      {audit&&<details className="checks"><summary>{world} · {audit.total-audit.missing.length} / {audit.total} destinations</summary>
        <small>{audit.duplicates} duplicate IDs · {audit.missing.length} to review. Shared pins count once. Switch regions for other worlds.</small>
        {!!audit.missing.length&&<small>{audit.missing.join(', ')}</small>}
        <small style={{overflowWrap:'anywhere'}}>Route index SHA-256 {buildings.checksum}</small>
        <small>{buildings.guideOnly.length} guide entries linked by name. Approach points are marked in search.</small>
      </details>}
      {road && <button className="link atlasClear" onClick={()=>{choose(null); save(emptyPlan)}}>Clear route</button>}
      {warning}
    </div>
  )
}
