import {buildings as buildingIndex} from './BuildingIndex'
import {destinations,sites,siteForCell} from './BuildingRoutes'
import {Interior} from './Interior'
import {sharedIds,markerIcon} from './SharedMarkers'
import { shrineSymbol, usePreference, validPoint } from './MapPlan'
import './mapNavigation.css'
import {CitySheet} from './CityPlans'
import {cityDoors} from './CityDoors'
import {cities} from './Almanac'
import {useAlmanac} from './Almanac'
import { RoadControls, terrain } from './Roads'
import { uespDetailLayer } from './UespTiles'
import { playerMotion, type PlayerMotion } from './PlayerHeading'
import { installMapPanes } from './MapLayers'
import { Directory, LiveInterior } from './PlaceGuide'
import { useState, useEffect, useRef, useMemo } from 'react'
import { currentPlayer, usePosition } from './LiveCell'
import { Search, LocateFixed, Route, Layers, Expand, Shrink, LockKeyhole, UnlockKeyhole, X } from 'lucide-react'
import L from 'leaflet'
import { useAtlas, query, api, Row, param } from './data'
import { Chips, Result } from './Journal'

type Panel='Categories'|'Route'|'Layers'
const entrances=Object.values(cityDoors)
const areas = ['Cyrodiil', 'Shivering Isles', 'The Fringe']
const symbol = (s: string) => s === 'Daedric shrine' ? shrineSymbol : api + 'art/symbol/' + encodeURIComponent(s)
function projection(world: string) {
  const unit = 4096
  // TES4 worldspace MNAM extents and the usable portion of the square texture.
  const [west, north, east, south] =
    world === areas[0]
      ? [-59, 48, 59, 48 - (1673 * 105) / 1830]
      : [-32, 34, 32, -29]
  return L.latLngBounds(
    [south * unit, west * unit],
    [north * unit, east * unit],
  )
}
function extent(rows: Row[]) {
  return L.latLngBounds(rows.map((r) => [r.y, r.x] as L.LatLngTuple))
}
function gridOverlay(m: L.Map) {
  const group = L.layerGroup().addTo(m)
  const draw = () => {
    group.clearLayers()
    const bounds = m.getBounds()
    const zoom = m.getZoom()
    const minor = zoom >= -6 ? 4096 : zoom >= -8 ? 8192 : 16384
    const major = minor * 5
    const west = Math.floor(bounds.getWest() / minor) * minor
    const east = Math.ceil(bounds.getEast() / minor) * minor
    const south = Math.floor(bounds.getSouth() / minor) * minor
    const north = Math.ceil(bounds.getNorth() / minor) * minor
    for (let x = west; x <= east; x += minor)
      L.polyline(
        [[south, x], [north, x]],
        { color: '#e3ad42', weight: x % major === 0 ? 1.25 : 0.6, opacity: x % major === 0 ? 0.52 : 0.22, interactive: false, pane: 'explorationPane' },
      ).addTo(group)
    for (let y = south; y <= north; y += minor)
      L.polyline(
        [[y, west], [y, east]],
        { color: '#e3ad42', weight: y % major === 0 ? 1.25 : 0.6, opacity: y % major === 0 ? 0.52 : 0.22, interactive: false, pane: 'explorationPane' },
      ).addTo(group)
    for (let x = Math.ceil(west / major) * major; x <= east; x += major)
      for (let y = Math.ceil(south / major) * major; y <= north; y += major)
        L.marker([y, x], {
          interactive: false,
          pane: 'labelsPane',
          icon: L.divIcon({ className: 'mapGridLabel', html: `${Math.round(x / 4096)}, ${Math.round(y / 4096)}`, iconSize: undefined }),
        }).addTo(group)
  }
  draw()
  m.on('zoomend moveend', draw)
  return () => {
    m.off('zoomend moveend', draw)
    group.remove()
  }
}
export function MapPage({
  focus,
  guideId,
}: {
  focus: string
  guideId?: string
}) {
  const { cid } = useAtlas()
  return <CharacterMap key={cid} focus={focus} guideId={guideId} />
}
function CharacterMap({focus,guideId}:{focus:string;guideId?:string}) {
  const { cid, open, summary, trip, finishTrip, manifest } = useAtlas()
  const snapshot=manifest?.snapshot_id
  const checked=snapshot===buildingIndex.snapshot
  const site=checked?sites[focus]:undefined
  const [destination,setDestination]=useState<Row|null>(null)
  const prefix = 'atlas:map:v2:' + cid + ':'
  const [storedFollow, saveFollow] = usePreference<boolean>(prefix+'follow',true)
  const [followLive, setFollow] = useState(!focus && storedFollow)
  function lockLive(value:boolean) {
    setFollow(value)
    saveFollow(value)
  }
  const pauseFollow = () => lockLive(false)
  useEffect(()=>{ if (focus) pauseFollow() },[focus])
  const fresh = useRef(true)
  const [world, select] = useState<string>(
    focus ? site?.world||areas[0] : sessionStorage.getItem(prefix+'world') || areas[0],
  )
  const [citySheet,showCity]=useState<{city:Row;place?:Row}|null>(null)

  const [category, setCategory] = useState(''),
    [status, setStatus] = useState('all')
  const [search, find] = useState(''),
    [list, view] = useState(false),
    [hide, hidePins] = useState(false),
    [wide, expand] = useState(false),
    [showGrid, setShowGrid] = usePreference<boolean>(prefix+'grid',false),
    [showCityPlans, setShowCityPlans] = useState(true),
    [showRoads,setShowRoads]=useState(true),
    [hasRoute,setHasRoute]=useState(false),
    [panel,setPanel]=useState<Panel|null>(()=>!focus && window.innerWidth>960?'Categories':null)
  const panelTrigger=useRef<HTMLButtonElement|null>(null)
  const [zoomLevel,setZoomLevel]=useState<number>()
  const [directory, browse] = useState(guideId !== undefined)
  useEffect(() => {
    if (guideId?.startsWith('classic:'))
      open({ id: guideId, type: 'locations' })
  }, [guideId])
  const {data:book}=useAlmanac(world===areas[0])
  const buildings=useMemo(()=>{
    const index=new Map<string,{city:Row,place:Row}>()
    for(const city of book?.cities||[]) for(const place of city.places||[]){
      if(place.href && cityDoors[place.id]?.[0]===city.name) index.set(place.id,{city,place})
    }
    return index
  },[book])
  const [cyroLayer,setCyroLayer]=usePreference<string>(prefix+'layer','Detailed',['Detailed','Terrain','Parchment'])
  const [isleLayer,setIsleLayer]=usePreference<string>(prefix+'isles','Terrain',['Terrain','Parchment'])
  const [mode,setMode]=world===areas[0] ? [cyroLayer,setCyroLayer] as const : [isleLayer,setIsleLayer] as const
  useEffect(()=>{ sessionStorage.setItem(prefix+'world',world) },[world])
  useEffect(()=>{fail(false)},[world,mode])
  const [ready, setReady] = useState<{ world: string; instance: L.Map } | null>(
    null,
  )
  const [failed, fail] = useState(false)
  const viewRef = useRef<HTMLDivElement>(null),
    mapRef = useRef<HTMLDivElement>(null),
    map = useRef<L.Map | null>(null),
    terrainCleanup = useRef<(() => void) | null>(null),
    liveMarker = useRef<L.Marker | null>(null),
    motion = useRef<PlayerMotion | null>(null)
  const selected = useRef(focus)
  const ref = query('reference/index').data
  const mapMeta = query('maps/manifest').data
  const positionQuery=usePosition(!list && !directory)
  const live=positionQuery.isError?null:positionQuery.data
  const player=currentPlayer(live)
  const inside=player?.interior===true
  useEffect(()=>{
    if(followLive && player?.worldspace && !inside && areas.includes(player.worldspace) && !selected.current && !trip && !destination){
      select(player.worldspace)
    }
  },[followLive,player?.worldspace,inside,world])
  const { data, error } = query(
    'maps/' +
      encodeURIComponent(world) +
      '/markers?' +
      param({ character_id: cid, status }),
  )
  const livePoint =
    player && player.interior===false && player.worldspace===world && validPoint([live?.player?.position?.y,live?.player?.position?.x])
      ? ([live.player.position.y, live.player.position.x] as [number, number])
      : null
  const target = query(
    'locations/' + focus + '?character_id=' + cid,
    !!focus && !focus.startsWith('place:') && !!ref && !ref.landmarks.some((x: Row) => x.id === focus),
  ).data
  useEffect(() => {
    if (target?.world && !trip && !destination) select(target.world)
  }, [target])
  const unfiltered = query('maps/'+encodeURIComponent(world)+'/markers?'+param({character_id:cid,status:'all'}), !directory)
  const routeRows = useMemo(()=>destinations(world,[...(unfiltered.data||[]),...(world===areas[0] ? ref?.landmarks||[] : [])],snapshot),[unfiltered.data,ref,world,snapshot])
  const indoors=checked && inside ?siteForCell(player.cell):undefined
  useEffect(()=>{
    if(!site||!selected.current||trip||destination)return
    if(world!==site.world){select(site.world);return}
    if(ready?.world!==world)return
    selected.current=''
    fresh.current=false
    ready.instance.setView([site.y,site.x],-3,{animate:false})
    ready.instance.openPopup(Object.assign(document.createElement('span'),{textContent:site.name}),[site.y,site.x],{autoPan:false})
  },[ready,site,world,trip,destination])
  useEffect(()=>{
    // A second click on the same hash does not fire hashchange.
    const refocus=(event:Event)=>{
      if ((event as CustomEvent).detail!==focus || !focus) return
      pauseFollow()
      find(''); setCategory(''); setStatus('all'); hidePins(false); view(false); browse(false)
      const place=site||routeRows.find(r=>r.id===focus)
      setPanel(null)
      selected.current=focus
      if(site) select(site.world)
      else if(target?.world) select(target.world)
      else if(ref?.landmarks?.some((r:Row)=>r.id===focus)) select(areas[0])
      if(place && map.current && (!site||world===site.world)) {
        map.current.setView([place.y,place.x],site?-3:-5,{animate:false})
        selected.current=''
      }
    }
    window.addEventListener('atlas:show-place',refocus)
    return ()=>window.removeEventListener('atlas:show-place',refocus)
  },[focus,routeRows,target,ref,site,world])
  useEffect(()=>{
    if(!trip) return
    pauseFollow()
    selected.current=''
    select(trip.world)
    view(false)
    browse(false)
    resetFilters()
    setPanel('Route')
    setDestination(trip)
    finishTrip()
  },[trip])
  const all = useMemo(() => {
    const context =
      world === areas[0] && status === 'all' ? ref?.landmarks || [] : []
    return [...(data || []), ...context].filter((r) =>
      (r.name + ' ' + r.category + ' ' + (r.editor || ''))
        .toLowerCase()
        .includes(search.trim().toLowerCase()),
    )
  }, [ref, data, world, status, search])
  const types = Array.from(new Set<string>(all.map((r) => r.category))).sort()
  const rows: Row[] = useMemo(
    () => (category ? all.filter((r) => r.category === category) : all),
    [category, all],
  )
  function zoomTo(zoom:number) {
    const m=map.current
    if (!m) return
    fresh.current=false
    m.setView(followLive && livePoint ? livePoint : m.getCenter(),zoom,{animate:false})
  }
  const fit = () => {
    pauseFollow()
    const m = map.current
    if (!m) return
    m.fitBounds(rows.length ? extent(rows) : projection(world), {
      padding: [30, 30],
      maxZoom: -5,
    })
  }
  useEffect(() => {
    if (list || directory || !mapRef.current) return
    fail(false)
    const bounds = projection(world)
    const m = L.map(mapRef.current, {
      crs: L.CRS.Simple,
      preferCanvas: true,
      zoomAnimation: false,
      fadeAnimation: false,
      markerZoomAnimation: false,
      wheelDebounceTime: 40,
      scrollWheelZoom: followLive ? 'center' : true,
      doubleClickZoom: followLive ? 'center' : true,
      touchZoom: followLive ? 'center' : true,
      minZoom: -12,
      maxZoom: 3.5,
      zoomSnap: 0.125,
      zoomDelta: 0.75,
      attributionControl: false,
      maxBounds: bounds.pad(0.18),
    })
    map.current = m
    installMapPanes(m)
    L.imageOverlay(api + 'art/world/' + encodeURIComponent(world), bounds, {
      alt: world + ' world map',
      interactive: false,
      pane: 'baseMapPane',
    })
      .on('error', () => fail(true))
      .addTo(m)
    if (world===areas[0]) m.setView([63425,24706],-7.75)
    else m.fitBounds(bounds)
    fresh.current=true
    const cameraKey = prefix+'camera:'+world
    const savedCamera = sessionStorage.getItem(cameraKey)
    if (savedCamera) {
      try {
        const saved = JSON.parse(savedCamera)
        if (Number.isFinite(saved?.x) && Number.isFinite(saved?.y) && Number.isFinite(saved?.zoom))
          {m.setView([saved.y, saved.x], saved.zoom); fresh.current=false}
      } catch { /* Ignore an invalid local preference. */ }
    }
    const persistCamera = () => {
      fresh.current=false
      const center = m.getCenter()
      sessionStorage.setItem(cameraKey, JSON.stringify({ x: center.lng, y: center.lat, zoom: m.getZoom() }))
    }
    m.on('moveend', persistCamera)
    m.on('dragstart', pauseFollow)
    const trackZoom=()=>setZoomLevel(m.getZoom())
    trackZoom()
    m.on('zoomend',trackZoom)
    setReady({ world, instance: m })
    const resize = new ResizeObserver(() => {
      if (map.current === m) m.invalidateSize()
    })
    resize.observe(mapRef.current)
    return () => {
      resize.disconnect()
      terrainCleanup.current?.()
      terrainCleanup.current = null
      m.off('moveend', persistCamera)
      setReady(null)
      map.current = null
      // remove() stops motion internally. stop() would first reset the view
      // and queue another canvas redraw while the old world is being removed.
      m.remove()
    }
  }, [world, list, directory])
  useEffect(()=>{
    if (!ready) return
    const opts=ready.instance.options
    const center=followLive && livePoint ? 'center' : true
    opts.scrollWheelZoom=center
    opts.doubleClickZoom=center
    opts.touchZoom=center
  },[ready,followLive,!!livePoint])
  useEffect(() => {
    const m = ready?.instance
    if (!m || ready.world !== 'Cyrodiil' || mode !== 'Detailed' || list || directory) return
    return uespDetailLayer(m, () => fail(true))
  }, [ready, mode, list, directory])
  useEffect(() => {
    if (!ready?.instance || !showGrid || list || directory) return
    return gridOverlay(ready.instance)
  }, [ready, showGrid, list, directory])
  useEffect(() => {
    const m = ready?.instance
    if (!m || ready.world !== world || world !== areas[0] || list || directory || !showCityPlans || !book) return
    // Paper plan labels are local to each illustration. Only game doors belong on the world map.
    const group=L.layerGroup().addTo(m)
    const pins=new Map<string,L.Marker>()
    const represented=new Set(hide || !data ? [] : rows.map(r=>sharedIds[r.id]).filter(Boolean))
    const doors=book.cities.flatMap((city:Row)=>city.places.flatMap((place:Row)=>{
      const door=cityDoors[place.id]
      if(represented.has(place.id) || !door || !place.href || door[0]!==city.name) return []
      return [{city,place,pos:L.latLng(door[2],door[1])}]
    }))
    const icon=L.divIcon({className:'cityDoor',iconSize:[22,22],html:
      '<svg viewBox="0 0 20 22" aria-hidden="true"><path d="M2 20V10a8 8 0 0 1 16 0v10Z" fill="#321b0c" stroke="#ffe2a3" stroke-width="1.6"/><path d="M6 19v-9a4 4 0 0 1 8 0v9" fill="#a56732" stroke="#f8cf85"/><circle cx="12" cy="14" r="1.3" fill="#fff4c0"/></svg>'})
    const draw=()=>{
      const visible=new Set<string>(),points:L.Point[]=[]
      const bounds=m.getBounds().pad(.1)
      if(m.getZoom()>=-5) for(const {city,place,pos} of doors){
        if(!bounds.contains(pos)) continue
        const point=m.project(pos)
        if(points.some(p=>p.distanceTo(point)<22)) continue
        points.push(point)
        visible.add(place.id)
        if(pins.has(place.id)) continue
        const name=document.createElement('span')
        name.textContent=place.name
        const pin=L.marker(pos,{icon,pane:'selectionPane',keyboard:true,bubblingMouseEvents:false})
          .bindTooltip(name,{direction:'top',offset:[0,-9],pane:'popupsPane'})
          .on('click',()=>{
            if(m.getContainer().classList.contains('routePicking')){
              const row=checked?sites[place.id]:undefined
              m.fire('atlas:routepoint',{latlng:pos,placeId:row?.id})
            }else showCity({city,place})
          }).addTo(group)
        pin.getElement()?.setAttribute('aria-label',place.name)
        pins.set(place.id,pin)
      }
      for(const [id,pin] of pins) if(!visible.has(id)){group.removeLayer(pin);pins.delete(id)}
    }
    draw()
    m.on('zoomend moveend', draw)
    return () => {
      m.off('zoomend moveend', draw)
      group.remove()
    }
  }, [ready, world, list, directory, showCityPlans, mode, book, hide, data, rows, checked])
  useEffect(() => {
    const m = map.current
    if (!m || world === areas[2]) return
    terrainCleanup.current?.()
    terrainCleanup.current = null
    if (mode === 'Terrain') {
      terrainCleanup.current = terrain(m, world, () => fail(true))
    }
  }, [mode, world, ready])
  useEffect(() => {
    const m = map.current
    if (!m || !data || !rows.length || hide || list || directory) return
    const chosen = rows.find((x) => x.id === selected.current)
    if (chosen) {
      pauseFollow()
      m.setView([chosen.y, chosen.x], -5, {animate:false})
      selected.current = ''
    }
    const group = L.layerGroup().addTo(m)
    const liveMarkers = new Map<string, { marker: L.Marker; signature: string }>()
    function draw() {
      const view = m!.getBounds().pad(0.2)
      const bins = new Map<string, Row[]>()
      for (const r of rows) {
        if (!view.contains([r.y, r.x])) continue
        const p = m!.project([r.y, r.x])
        const size = m!.getZoom() < -8 ? 60 : 42
        const key =
          m!.getZoom() >= -3 || r.id === focus
            ? r.id
            : Math.floor(p.x / size) + ',' + Math.floor(p.y / size)
        bins.set(key, [...(bins.get(key) || []), r])
      }
      // Merge adjacent bins whose visible circles would obscure one another.
      const merged: { rows: Row[]; point: L.Point }[] = []
      for (const groupRows of bins.values()) {
        const center = m!.project(extent(groupRows).getCenter())
        const hit =
          m!.getZoom() < -3 &&
          merged.find(
            (b) =>
              b.rows[0].id !== focus &&
              groupRows[0].id !== focus &&
              b.point.distanceTo(center) < 34,
          )
        if (hit) {
          hit.rows.push(...groupRows)
          hit.point = m!.project(extent(hit.rows).getCenter())
        } else merged.push({ rows: groupRows, point: center })
      }
      const needed = new Set<string>()
      for (const { rows: places } of merged) {
        const r = places[0],
          n = places.length
        const pos = extent(places).getCenter()
        const key = places.map((place) => place.id).sort().join('|')
        needed.add(key)
        const nearDoors=showCityPlans && world===areas[0] && m!.getZoom()>=-5 && entrances.some(([,x,y])=>Math.abs(x-pos.lng)<2400 && Math.abs(y-pos.lat)<2400)
        const signature = `${key}:${nearDoors}:${m!.getZoom() > -6}:${r.id === focus}`
        const prior = liveMarkers.get(key)
        if (prior && prior.signature === signature) {
          prior.marker.setLatLng(pos)
          continue
        }
        prior?.marker.remove()
        const title = n > 1 ? n + ' locations' : r.name
        const picture = document.createElement('img')
        picture.alt = ''
        picture.src = markerIcon(r.id) ?? symbol(r.category)
        const marker = L.marker(pos, {
          title,
          alt: title,
          icon: L.divIcon({
            className:
              'pin ' +
              (n > 1 ? 'cluster ' : 'single ') +
              (n === 1 && r.category === 'Daedric shrine' ? 'shrinePin ' : '') +
              (r.type === 'context' && n === 1 ? 'waypoint ' : '') +
              (places.every((x) => x.state.done) ? 'visited ' : '') +
              (r.id === focus ? 'selectedPlace' : ''),
            iconSize: n > 1 ? [32, 32] : [26, 26],
            html: n > 1 ? String(n) : picture,
          }),
          pane: n > 1 ? 'clustersPane' : 'locationMarkersPane',
        }).addTo(group)
        marker.on('click', () => {
          if (n > 1) {
            pauseFollow()
            m!.setView(pos, m!.getZoom() + 1.5)
          } else if (m!.getContainer().classList.contains('routePicking')) {
            m!.fire('atlas:routepoint',{latlng:pos,placeId:r.id})
          }
          else if (r.type === 'context') {
            const building=buildings.get(sharedIds[r.id])
            if(building) return showCity(building)
            const box = document.createElement('div')
            box.textContent = r.name + ' · Reference waypoint'
            marker.bindPopup(box).openPopup()
          } else open(r)
        })
        const label = document.createElement('span')
        label.textContent =
          n > 1
            ? places
                .slice(0, 5)
                .map((x) => x.name)
                .join(' · ') + (n > 5 ? ' …' : '')
            : r.name
        marker.bindTooltip(label, {
          permanent:
            n === 1 &&
            (!nearDoors && m!.getZoom() > -6 || r.id === focus || rows.length === 1),
          direction: 'bottom',
          offset: [0, 13],
        })
        liveMarkers.set(key, { marker, signature })
      }
      for (const [key, entry] of liveMarkers) {
        if (!needed.has(key)) {
          entry.marker.remove()
          liveMarkers.delete(key)
        }
      }
    }
    draw()
    m.on('zoomend moveend', draw)
    return () => {
      m.off('zoomend moveend', draw)
      for (const entry of liveMarkers.values()) entry.marker.remove()
      liveMarkers.clear()
      group.remove()
    }
  }, [rows, hide, data, list, world, directory, mode, showCityPlans, buildings])
  useEffect(() => {
    const m = map.current
    const point = live?.player?.position
    if (!m || ready?.instance!==m || !livePoint || !point) {
      liveMarker.current?.remove()
      liveMarker.current = null
      motion.current = null
      return
    }
    motion.current = playerMotion(motion.current, point)
    const bearing = motion.current.bearing
    const marker =
      liveMarker.current ||
      L.marker([point.y, point.x], {
        icon: L.divIcon({
          className: 'oatePlayerIcon',
          iconSize: [58, 58],
          iconAnchor: [29, 29],
          popupAnchor: [0, -25],
          html: `<span class="oatePlayerCompass" aria-hidden="true">
            <svg class="oatePlayerNeedle" viewBox="0 0 64 64" aria-hidden="true">
              <path d="M32 4 52 53 32 42 12 53Z" fill="#8b2c1e" stroke="#f7d27d" stroke-width="3" stroke-linejoin="round"/>
              <path d="M32 10 32 39 18 47Z" fill="#ffe5a0"/>
              <path d="M32 42 46 49" stroke="#4b1b14" stroke-width="3"/>
            </svg>
          </span>`,
        }),
        alt: 'Live player direction',
        pane: 'playerPane',
        zIndexOffset: 1000,
      }).addTo(m)
    liveMarker.current = marker
    marker.setLatLng([point.y, point.x])
    const needle = marker.getElement()?.querySelector<HTMLElement>('.oatePlayerNeedle')
    if (needle) {
      needle.style.transform = `rotate(${bearing ?? 0}deg)`
      needle.classList.toggle('headingUnknown', bearing === null)
    }
    if (followLive && !selected.current) {
      const zoom=fresh.current ? -5.25 : m.getZoom()
      fresh.current=false
      if(zoom!==m.getZoom() || m.project(m.getCenter()).distanceTo(m.project(livePoint))>0.75)
        m.setView(livePoint,zoom,{animate:false})
    }
    marker.unbindPopup().bindPopup(
      `<strong>Live player</strong><br>X ${point.x.toFixed(2)} · Y ${point.y.toFixed(2)} · Z ${point.z.toFixed(2)}<br>${
        bearing === null ? 'Direction appears after you move.' : `Travel direction ${Math.round(bearing)}° from north.`
      }<br>${
        live.validation?.context_valid === true
          ? 'World context verified.'
          : 'Read externally; world context is not yet verified.'
      }`,
    )
  }, [live, world, list, directory, ready, followLive])
  useEffect(() => {
    return () => {
      liveMarker.current?.remove()
      liveMarker.current = null
      motion.current = null
    }
  }, [world, list, directory, ready])
  useEffect(() => {
    const key = (e: KeyboardEvent) => {
      if (e.key!=='Escape' || e.defaultPrevented || document.querySelector('dialog[open]')) return
      if (map.current?.getContainer().classList.contains('routePicking')) return
      if (panel && !list) closePanel()
      else if (!document.fullscreenElement) expand(false)
    }
    const syncFullscreen = () => {
      if (!document.fullscreenElement) expand(false)
    }
    window.addEventListener('keydown', key)
    document.addEventListener('fullscreenchange', syncFullscreen)
    return () => {
      window.removeEventListener('keydown', key)
      document.removeEventListener('fullscreenchange', syncFullscreen)
    }
  }, [panel,list])
  async function toggleFullscreen() {
    const next = !wide
    expand(next)
    if (next && viewRef.current?.requestFullscreen) {
      try { await viewRef.current.requestFullscreen() } catch { /* CSS fullscreen remains available. */ }
    } else if (!next && document.fullscreenElement) {
      try { await document.exitFullscreen() } catch { /* already exited */ }
    }
  }
  function changeWorld(next:string) {
    if (next===world) {browse(false);return}
    pauseFollow()
    select(next)
    setDestination(null)
    browse(false)
    setHasRoute(false)
    resetFilters()
    selected.current=''
  }
  function resetFilters() {
    find('')
    setCategory('')
    setStatus('all')
    hidePins(false)
  }
  function showPanel(next:Panel) {
    map.current?.closePopup()
    setPanel(panel===next ? null : next)
  }
  function closePanel() {
    setPanel(null)
    panelTrigger.current?.focus({preventScroll:true})
  }
  function centerPlace(r:Row) {
    selected.current=''
    pauseFollow()
    hidePins(false)
    map.current?.setView([r.y,r.x],-5,{animate:false})
    closePanel()
  }
  const currentPanel=list ? 'Categories' : panel
  const filtered=!!(category || search || status!=='all')
  const results=error?.message || (!data ? 'Opening map…' : rows.length ? rows.length+' results' : 'No matches')
  const tools=[
    {label:'Categories',icon:Search,active:filtered},
    {label:'Route',icon:Route,active:hasRoute},
    {label:'Layers',icon:Layers,active:false},
  ] as const
  const filters=<div className="atlasFilters">
    <div className="searchbox">
      <Search />
      <input type="search" aria-label="Find a location" placeholder="Find a location…"
        value={search} onChange={e=>{find(e.target.value);setCategory('')}} />
    </div>
    <select aria-label="Discovery status" value={status}
      onChange={e=>{setStatus(e.target.value);setCategory('')}}>
      <option value="all">All locations</option>
      <option value="remaining">Undiscovered</option>
      <option value="completed">Discovered</option>
      <option value="cleared">Cleared</option>
      <option value="favorite">Favorites</option>
    </select>
    <div className="atlasSection">
      <span>{results}</span>
      <button className="link" onClick={resetFilters}>Reset filters</button>
    </div>
    {!list && search.trim() && rows.length>0 && (
      <div className="atlasMatches" aria-label="Matching locations">
        {rows.map(r=><button key={r.id} onClick={()=>centerPlace(r)} title={'Show '+r.name+' on map'}>
          <img alt="" src={markerIcon(r.id) ?? symbol(r.category)} /><span>{r.name}</span><LocateFixed size={16}/>
        </button>)}
      </div>
    )}
    <div className="placeTypes">
      {['', ...types].map(t=>(
        <button key={t} aria-pressed={t===category}
          onClick={()=>{setCategory(t===category?'':t);hidePins(false)}}>
          {t ? <img alt="" src={symbol(t)}/> : <Layers size={21}/>}
          <span>{t || 'Show all'}</span>
          <b>{t ? all.filter(x=>x.category===t).length : all.length}</b>
        </button>
      ))}
    </div>
    {!list && <button className="atlasPrimary" onClick={()=>{fit();closePanel()}} disabled={!rows.length}>
      <LocateFixed size={17}/> Fit results on map
    </button>}
  </div>
  return (
    <div ref={viewRef} className={'worldView ' + (wide ? 'enlarged' : '')}>
      {citySheet && book && <CitySheet city={citySheet.city} initial={citySheet.place} data={book} close={()=>showCity(null)}/>}
      <div className="pagehead">
        <h1>World map</h1>
        <Chips options={areas} active={world} set={changeWorld}/>
        <Chips options={['Map','List','Guide']}
          active={directory ? 'Guide' : list ? 'List' : 'Map'}
          set={v=>{view(v==='List');browse(v==='Guide');hidePins(false)}}/>
      </div>
      {directory ? (
        <Directory guideId={guideId} />
      ) : (
        <div className={'mapDesk atlasDesk'+(list?' atlasListMode':'')}>
          {!list && <div className="atlasBar" role="group" aria-label="Map navigation">
            <div className="atlasTabs">
              {tools.map(({label,icon:Icon,active})=>(
                <button key={label} aria-expanded={panel===label} aria-controls="atlas-drawer"
                  onClick={e=>{panelTrigger.current=e.currentTarget;showPanel(label)}}>
                  <Icon size={18}/>{label}{active && <i aria-label={label==='Route'?'Route saved':'Filters active'}/>}
                </button>
              ))}
            </div>
            {inside && !followLive && <button onClick={()=>{setPanel(null);lockLive(true)}}>Live interior</button>}
            {!inside && !livePoint && player?.worldspace && <button onClick={()=>lockLive(true)}>Follow in {player.worldspace}</button>}
            {live?.validation?.position_valid && !player && <span className="atlasCount">Waiting for cell identity</span>}
            <span className="atlasCount" title={results}>{category || world} · {results}</span>
            {live?.connection?.status==='connected' && livePoint && (
              <span className="livePosition" title={live.connection?.transport==='paired-http'?'Paired mirror':'Local reader'}>
                Live · X {live.player.position.x.toFixed(1)} · Y {live.player.position.y.toFixed(1)} · Z {live.player.position.z.toFixed(1)}
              </span>
            )}
            <div className="atlasActions">
              {(livePoint || inside) && (
                <button aria-pressed={followLive} title={followLive?'Pause following':'Follow player'}
                  aria-label={followLive?'Following player':'Follow player'} onClick={()=>{if(inside && !followLive) setPanel(null); lockLive(!followLive)}}>
                  {followLive ? <LockKeyhole size={17}/> : <UnlockKeyhole size={17}/>}
                  <span>{followLive?'Following player':'Follow player'}</span>
                </button>
              )}
              <button onClick={fit} aria-label="Fit markers" title="Fit markers">
                <LocateFixed size={18}/><span>Fit markers</span>
              </button>
              <button onClick={toggleFullscreen} aria-label={wide?'Exit fullscreen':'Fullscreen map'}
                title={wide?'Exit fullscreen':'Fullscreen map'}>
                {wide ? <Shrink size={19}/> : <Expand size={19}/>}
              </button>
            </div>
          </div>}
          <div className="atlasWorkspace">
            <div id="atlas-drawer" className="atlasDrawer" role="region"
              aria-label={currentPanel || 'Map tools'} hidden={!currentPanel}>
              <div className="atlasDrawerHead">
                <h3>{currentPanel==='Route'?'Plan route':currentPanel}</h3>
                {!list && <button className="icon" aria-label="Close map tools" onClick={closePanel}><X size={19}/></button>}
              </div>
              {currentPanel==='Categories' && filters}
              {currentPanel==='Layers' && <div className="atlasLayers">
                <label>World
                  <select aria-label="World" value={world} onChange={e=>changeWorld(e.target.value)}>
                    {areas.map(area=><option key={area}>{area}</option>)}
                  </select>
                </label>
                {world!==areas[2] && <label>Map layer
                  <select aria-label="Map layer" value={mode} onChange={e=>setMode(e.target.value)}>
                    {world===areas[0] && <option value="Detailed">Detailed · UESP</option>}
                    <option>Terrain</option><option>Parchment</option>
                  </select>
                </label>}
                <div className="atlasSection">Overlays</div>
                <label className="tick"><input type="checkbox" checked={!hide} onChange={()=>hidePins(!hide)}/>Location pins</label>
                <label className="tick"><input type="checkbox" checked={showGrid} onChange={()=>setShowGrid(!showGrid)}/>Coordinate grid</label>
                {world!==areas[2] && mode!=='Detailed' && <>
                  <label className="tick"><input type="checkbox" checked={showRoads} onChange={()=>setShowRoads(!showRoads)}/>Road network</label>
                </>}
                {world===areas[0] && <>
                  <label className="tick">
                    <input type="checkbox" checked={showCityPlans} onChange={()=>setShowCityPlans(!showCityPlans)}/>Building entrances at close zoom
                  </label>
                  {book && <select aria-label="Open city plan" value="" onChange={e=>{
                    const city=book.cities.find((c:Row)=>c.name===e.target.value)
                    if(city) showCity({city})
                  }}><option value="">Open city plan...</option>{cities.filter(n=>n!=='New Sheoth').map(n=><option key={n}>{n}</option>)}</select>}
                </>}
                {world===areas[2] && <small>The Fringe has no mapped road network.</small>}
              </div>}
              {/* Keep the road graph, live updates and map clicks active with the drawer closed. */}
              {ready?.world===world && !list && (
                <RoadControls key={cid+':'+world} cid={cid} pauseFollow={pauseFollow}
                  map={ready.instance} world={world} rows={routeRows} mode={mode} player={livePoint || (indoors?.world===world?[indoors.y,indoors.x]:null)} origin={indoors?.world===world?indoors.name:undefined} checked={checked}
                  visible={showRoads} panel={panel} dismiss={closePanel}
                  request={destination?.world===world ? destination : null}
                  onConsumed={()=>setDestination(null)}
                  onRouteChange={setHasRoute} />
              )}
            </div>
            <div className="mapBoard">
              {list ? (
                <div className="card list">
                  {rows.map((r) =>
                    r.type === 'context' ? (
                      <a
                        key={r.id}
                        className="related"
                        href={'#locations/' + r.id}
                        onClick={() => {
                          selected.current = r.id
                          view(false)
                        }}
                      >
                        {r.name} · Reference waypoint
                      </a>
                    ) : (
                      <Result key={r.id} r={r} />
                    ),
                  )}
                </div>
              ) : (
                <div className="mapwrap">
                  <div className="map" ref={mapRef} />
                  {inside && followLive && (indoors?<div className="liveInterior expedition">
                    <div className="line split wrap"><a className="link" href={indoors.href}>{indoors.name}</a>
                    <button className="soft" onClick={pauseFollow}>View world map</button></div>
                    <Interior key={player.cell} site={indoors} live={player}/>
                  </div>:<LiveInterior player={player} leave={pauseFollow}/>)}
                  <div className="atlasZoom" role="group" aria-label="Map zoom presets">
                    {([['Region',-8],['Local',-5.5],['Close',-4]] as const).map(([label,z])=>
                      <button key={label} aria-pressed={zoomLevel===z} onClick={()=>zoomTo(z)}>{label}</button>)}
                  </div>
                  <span className="north">↑ N</span>
                  {world === 'Cyrodiil' && mode === 'Detailed' && (
                    <a className="mapSource" href="https://gamemap.uesp.net/ob/?world=oblivion" target="_blank" rel="noreferrer">
                      Detailed imagery © UESP ↗
                    </a>
                  )}
                </div>
              )}
            </div>
          </div>
          {failed && !list && <p className="atlasLoadError" role="status">Part of the map could not load. Try another layer.</p>}
          <small className="legend">
              Green marks discovered places. Blue waypoints are for reference.{' '}
              {summary.cleared} cleared.{' '}
              {world === 'Cyrodiil' && (
                <a
                  className="link"
                  target="_blank"
                  rel="noreferrer"
                  href={mode === 'Detailed' ? 'https://gamemap.uesp.net/ob/?world=oblivion' : 'https://en.uesp.net/wiki/Oblivion:Roads'}
                >
                  {mode === 'Detailed' ? 'Map imagery: UESP ↗' : 'UESP roads ↗'}
                </a>
              )}
              {mapMeta && (
                <> · Map {mapMeta.map_version} · SHA-256 {mapMeta.checksum.slice(0, 12)}…</>
              )}
          </small>
        </div>
      )}
    </div>
  )
}
