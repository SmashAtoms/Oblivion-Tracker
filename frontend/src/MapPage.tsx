import { RoadControls, terrain } from './Roads'
import { uespDetailLayer } from './UespTiles'
import { playerMotion, type PlayerMotion } from './PlayerHeading'
import { installMapPanes } from './MapLayers'
import { Directory } from './PlaceGuide'
import { useState, useEffect, useRef, useMemo } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Search, LocateFixed, Eye, EyeOff, Expand, Shrink, LockKeyhole, UnlockKeyhole, SlidersHorizontal } from 'lucide-react'
import L from 'leaflet'
import { useAtlas, query, api, Row, param } from './data'
import { Chips, Result } from './Journal'

const areas = ['Cyrodiil', 'Shivering Isles', 'The Fringe']
const symbol = (s: string) => api + 'art/symbol/' + encodeURIComponent(s)
// Local, editorial city plans. These are our bundled almanac images, positioned
// in the same world coordinate system as the map markers. They intentionally
// appear only at close zoom so the regional map stays fast and readable.
const cityPlans = [
  { name: 'Imperial City', image: '5d380c7b8c5738d3cb23776276abbf3d8b4519df83b46893147e9fdca58dfa28.png', x: 24705.65, y: 63425.30, width: 30000, aspect: 1458 / 1167 },
  { name: 'Skingrad', image: '5ef728c9469cfae18acfc6ffb1ea4c8d669d5b2a5d9162a33103edc3dff051f3.jpg', x: -71907.47, y: 3150.90, width: 17000, aspect: 1804 / 1518 },
  { name: 'Chorrol', image: 'b6b05f40a2f68aa61c1f1788b34bdefce5c7ec5ea9a5dd423e005f4ae7909f16.jpg', x: -64640.68, y: 92030.66, width: 20000, aspect: 1280 / 2000 },
  { name: 'Bravil', image: '2b331f0ea574a3fbaf61ebfea57a782dfd46ffc003dc10480c2574325542be68.jpg', x: 66239.26, y: -31943.38, width: 17000, aspect: 1 },
  { name: 'Anvil', image: '36a656701ec835d555ecf541532351249f014bad6e9c62419a4be930791f42c1.jpg', x: -189809.27, y: -28046.87, width: 18000, aspect: 1 },
  { name: 'Kvatch', image: '9ccbdcace8eac930b504c1332030f11218c0b650e8105d9c96e1ad4af7c6799c.jpg', x: -146937.61, y: -27082.47, width: 18000, aspect: 1 },
  { name: 'Leyawiin', image: 'afff203cce143085b6a80a4177a7a52d239feab8006afb7595333449fad5a3d8.jpg', x: 85246.16, y: -139374.70, width: 18000, aspect: 1 },
  { name: 'Cheydinhal', image: '7ea9a577ad4ff9dbb5846a3d3ceca833096c9a71a14f816585166b0332bcaa2a.jpg', x: 114751.51, y: 91989.45, width: 18000, aspect: 1 },
  { name: 'Bruma', image: 'f139948cdb65c267c3f483b2782134b48c842b9bbc81d0b3a3bd1b51f37420a6.jpg', x: 27685.68, y: 146673.25, width: 18000, aspect: 1 },
]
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
  const { cid, open, summary } = useAtlas()
  const [world, select] = useState(
    focus ? areas[0] : sessionStorage.getItem('world') || areas[0],
  )
  const [category, setCategory] = useState(''),
    [status, setStatus] = useState('all')
  const [search, find] = useState(''),
    [list, view] = useState(false),
    [hide, hidePins] = useState(false),
    [wide, expand] = useState(false),
    [showGrid, setShowGrid] = useState(true),
    [showCityPlans, setShowCityPlans] = useState(true),
    [filtersOpen, setFiltersOpen] = useState(true),
    [followLive, lockLive] = useState(true)
  const [directory, browse] = useState(guideId !== undefined)
  useEffect(() => {
    if (guideId?.startsWith('classic:'))
      open({ id: guideId, type: 'locations' })
  }, [guideId])
  const [mode, setMode] = useState('Detailed')
  useEffect(() => {
    if (world !== 'Cyrodiil' && mode === 'Detailed') setMode('Terrain')
  }, [world, mode])
  const [resetCount, resetRoutes] = useState(0)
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
  const live = useQuery({
    queryKey: ['oate-position'],
    queryFn: () => fetch('/api/v1/oate/position').then((r) => r.json()),
    enabled: !list && !directory,
    refetchInterval: 500,
    retry: false,
  }).data
  const { data, error } = query(
    'maps/' +
      encodeURIComponent(world) +
      '/markers?' +
      param({ character_id: cid, status }),
  )
  const livePoint =
    live?.validation?.position_valid === true && live?.player?.position
      ? ([live.player.position.y, live.player.position.x] as [number, number])
      : null
  const target = query(
    'locations/' + focus + '?character_id=' + cid,
    !!focus && !!ref && !ref.landmarks.some((x: Row) => x.id === focus),
  ).data
  useEffect(() => {
    if (target?.world) select(target.world)
  }, [target])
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
  const fit = () => {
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
    m.fitBounds(bounds)
    const cameraKey = `map-camera:${world}`
    const savedCamera = sessionStorage.getItem(cameraKey)
    if (savedCamera) {
      try {
        const saved = JSON.parse(savedCamera)
        if (Number.isFinite(saved?.x) && Number.isFinite(saved?.y) && Number.isFinite(saved?.zoom))
          m.setView([saved.y, saved.x], saved.zoom)
      } catch { /* Ignore an invalid local preference. */ }
    }
    const persistCamera = () => {
      const center = m.getCenter()
      sessionStorage.setItem(cameraKey, JSON.stringify({ x: center.lng, y: center.lat, zoom: m.getZoom() }))
    }
    m.on('moveend', persistCamera)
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
      m.stop()
      m.remove()
    }
  }, [world, list, directory])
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
    if (!m || world !== areas[0] || list || directory || !showCityPlans || mode === 'Detailed') return
    const group = L.layerGroup().addTo(m)
    const draw = () => {
      group.clearLayers()
      // At regional zoom, keep the terrain and pins unobstructed. Plans become
      // useful once a city is close enough to inspect its walls and districts.
      if (m.getZoom() < -6.5) return
      for (const plan of cityPlans) {
        const height = plan.width * plan.aspect
        const bounds = L.latLngBounds(
          [plan.y - height / 2, plan.x - plan.width / 2],
          [plan.y + height / 2, plan.x + plan.width / 2],
        )
        if (!m.getBounds().intersects(bounds)) continue
        L.imageOverlay('/atlas-almanac/' + plan.image, bounds, {
          className: 'cityPlanOverlay',
          opacity: 0.84,
          interactive: false,
          pane: 'geographyPane',
          alt: plan.name + ' city plan',
        }).addTo(group)
        L.marker([plan.y + height / 2, plan.x], {
          interactive: false,
          pane: 'labelsPane',
          icon: L.divIcon({
            className: 'cityPlanLabel',
            html: `<span>${plan.name}</span>`,
            iconSize: undefined,
          }),
        }).addTo(group)
      }
    }
    draw()
    m.on('zoomend moveend', draw)
    return () => {
      m.off('zoomend moveend', draw)
      group.remove()
    }
  }, [ready, world, list, directory, showCityPlans, mode])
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
    if (!m || !data || !rows.length || hide) return
    const chosen = rows.find((x) => x.id === selected.current)
    if (chosen) {
      m.setView([chosen.y, chosen.x], mode === 'Detailed' ? -5 : -7)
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
        const signature = `${key}:${m!.getZoom() > -6}:${r.id === focus}`
        const prior = liveMarkers.get(key)
        if (prior && prior.signature === signature) {
          prior.marker.setLatLng(pos)
          continue
        }
        prior?.marker.remove()
        const title = n > 1 ? n + ' locations' : r.name
        const picture = document.createElement('img')
        picture.alt = ''
        picture.src = symbol(r.category)
        const marker = L.marker(pos, {
          title,
          alt: title,
          icon: L.divIcon({
            className:
              'pin ' +
              (n > 1 ? 'cluster ' : 'single ') +
              (r.type === 'context' && n === 1 ? 'waypoint ' : '') +
              (places.every((x) => x.state.done) ? 'visited ' : '') +
              (r.id === focus ? 'selectedPlace' : ''),
            iconSize: n > 1 ? [32, 32] : [26, 26],
            html: n > 1 ? String(n) : picture,
          }),
          pane: n > 1 ? 'clustersPane' : 'locationMarkersPane',
        }).addTo(group)
        marker.on('click', () => {
          if (n > 1) m!.setView(pos, m!.getZoom() + 1.5)
          else if (r.type === 'context') {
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
            (m!.getZoom() > -6 || r.id === focus || rows.length === 1),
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
  }, [rows, hide, data, list, world, directory, mode])
  useEffect(() => {
    const m = map.current
    const point = live?.player?.position
    if (!m || !point || live?.validation?.position_valid !== true || world !== 'Cyrodiil') {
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
    if (followLive) m.setView([point.y, point.x], Math.max(m.getZoom(), -6), { animate: false })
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
      if (e.key === 'Escape' && !document.querySelector('dialog[open]'))
        expand(false)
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
  }, [])
  async function toggleFullscreen() {
    const next = !wide
    expand(next)
    if (next && viewRef.current?.requestFullscreen) {
      try { await viewRef.current.requestFullscreen() } catch { /* CSS fullscreen remains available. */ }
    } else if (!next && document.fullscreenElement) {
      try { await document.exitFullscreen() } catch { /* already exited */ }
    }
  }
  function reset() {
    find('')
    setCategory('')
    setStatus('all')

    hidePins(false)
    resetRoutes((i) => i + 1)
    map.current?.fitBounds(projection(world))
  }
  return (
    <div ref={viewRef} className={'worldView ' + (wide ? 'enlarged' : '')}>
      <div className="pagehead">
        <h1>World map</h1>
        <Chips
          options={areas}
          active={world}
          set={(v) => {
            select(v)
            browse(false)
            sessionStorage.setItem('world', v)
            reset()
          }}
        />
        <div className="line">
          <Chips
            options={['Map', 'List', 'Guide']}
            active={directory ? 'Guide' : list ? 'List' : 'Map'}
            set={(v) => {
              view(v === 'List')
              browse(v === 'Guide')
              hidePins(false)
            }}
          />
          <button
            className="icon"
            onClick={toggleFullscreen}
            aria-label={wide ? 'Exit fullscreen' : 'Fullscreen map'}
          >
            {wide ? <Shrink /> : <Expand />}
          </button>
          <button className="icon" onClick={() => setFiltersOpen(!filtersOpen)} aria-label={filtersOpen ? 'Hide map filters' : 'Show map filters'}>
            <SlidersHorizontal />
          </button>
        </div>
      </div>
      {directory ? (
        <Directory guideId={guideId} />
      ) : (
        <div className={'mapDesk ' + (!filtersOpen ? 'filtersClosed' : '')}>
          <div className="mapFilters card">
            {ready?.world === world && !list && world !== areas[2] && (
              <RoadControls
                key={world}
                map={ready.instance}
                world={world}
                rows={[
                  ...(data || []),
                  ...(world === areas[0] ? ref?.landmarks || [] : []),
                ]}
                mode={mode}
                setMode={setMode}
                hide={hidePins}
                reset={resetCount}
                player={livePoint}
              />
            )}
            <div className="searchbox">
              <Search />
              <input
                type="search"
                aria-label="Find a location"
                placeholder="Find a location…"
                value={search}
                onChange={(e) => {
                  find(e.target.value)
                  setCategory('')
                }}
              />
            </div>
            <select
              aria-label="Discovery status"
              value={status}
              onChange={(e) => {
                setStatus(e.target.value)
                setCategory('')
              }}
            >
              {Object.entries({
                all: 'All locations',
                remaining: 'Undiscovered',
                completed: 'Discovered',
                cleared: 'Cleared',
                favorite: 'Favorites',
              }).map(([k, v]) => (
                <option key={k} value={k}>
                  {v}
                </option>
              ))}
            </select>

            <div className="line split">
              <h3>Categories</h3>
              <button className="link" onClick={reset}>
                Reset
              </button>
            </div>
            <div className="placeTypes">
              {['', ...types].map((t) => (
                <button
                  key={t}
                  aria-pressed={t === category}
                  onClick={() => setCategory(t === category ? '' : t)}
                >
                  {t && <img alt="" src={symbol(t)} />}
                  <span>{t || 'Show all'}</span>
                  <b>
                    {t
                      ? all.filter((x) => x.category === t).length
                      : all.length}
                  </b>
                </button>
              ))}
            </div>
          </div>
          <div className="mapBoard">
            <div className="line split wrap mapTools">
              <span>
                {error?.message ||
                  (!data
                    ? 'Opening map…'
                    : rows.length
                      ? rows.length + ' results'
                      : 'No matches')}
              </span>
              {live?.connection?.status === 'connected' && live.player?.position && (
                <span className="livePosition" title="Read-only external process telemetry">
                  Live · X {live.player.position.x.toFixed(1)} · Y {live.player.position.y.toFixed(1)} · Z {live.player.position.z.toFixed(1)}
                  {' · ' + (live.connection?.transport === 'paired-http' ? 'paired mirror' : 'local reader')}
                </span>
              )}
              {!list && (
                <div className="line">
                  {livePoint && world === 'Cyrodiil' && (
                    <button className={'link ' + (followLive ? 'activeTool' : '')} onClick={() => lockLive(!followLive)}>
                      {followLive ? <LockKeyhole /> : <UnlockKeyhole />}
                      {followLive ? 'Following player' : 'Follow player'}
                    </button>
                  )}
                  <button className={'link ' + (showGrid ? 'activeTool' : '')} onClick={() => setShowGrid(!showGrid)}>
                    {showGrid ? 'Hide grid' : 'Show grid'}
                  </button>
                  {world === 'Cyrodiil' && mode !== 'Detailed' && (
                    <button className={'link ' + (showCityPlans ? 'activeTool' : '')} onClick={() => setShowCityPlans(!showCityPlans)}>
                      {showCityPlans ? 'Hide city plans' : 'Show city plans'}
                    </button>
                  )}
                  <button className="link" onClick={() => hidePins(!hide)}>
                    {hide ? <Eye /> : <EyeOff />}
                    {hide ? 'Show pins' : 'Hide pins'}
                  </button>
                  <button className="link" onClick={fit}>
                    <LocateFixed />
                    Fit markers
                  </button>
                </div>
              )}
            </div>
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
                <span className="north">↑ N</span>
                {world === 'Cyrodiil' && mode === 'Detailed' && (
                  <a className="mapSource" href="https://gamemap.uesp.net/ob/?world=oblivion" target="_blank" rel="noreferrer">
                    Detailed imagery © UESP ↗
                  </a>
                )}
                {wide && (
                  <button className="mapOnlyExit" onClick={toggleFullscreen} aria-label="Exit map-only mode">
                    <Shrink />
                  </button>
                )}
              </div>
            )}
            {failed && !list && (
              <p>
                Part of the map could not load. Try another map layer.
              </p>
            )}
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
        </div>
      )}
    </div>
  )
}
