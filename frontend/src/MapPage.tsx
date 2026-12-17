import { RoadControls, terrain } from './Roads'
import { Directory } from './PlaceGuide'
import { useState, useEffect, useRef, useMemo } from 'react'
import { Search, LocateFixed, Eye, EyeOff, Expand, Shrink } from 'lucide-react'
import L from 'leaflet'
import { useAtlas, query, api, Row, param } from './data'
import { Chips, Result } from './Journal'

const areas = ['Cyrodiil', 'Shivering Isles', 'The Fringe']
const symbol = (s: string) => api + 'art/symbol/' + encodeURIComponent(s)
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
    [wide, expand] = useState(false)
  const [directory, browse] = useState(guideId !== undefined)
  useEffect(() => {
    if (guideId?.startsWith('classic:'))
      open({ id: guideId, type: 'locations' })
  }, [guideId])
  const [mode, setMode] = useState('Terrain')
  const [resetCount, resetRoutes] = useState(0)
  const [ready, setReady] = useState<{ world: string; instance: L.Map } | null>(
    null,
  )
  const [failed, fail] = useState(false)
  const mapRef = useRef<HTMLDivElement>(null),
    map = useRef<L.Map | null>(null)
  const selected = useRef(focus)
  const ref = query('reference/index').data
  const { data, error } = query(
    'maps/' +
      encodeURIComponent(world) +
      '/markers?' +
      param({ character_id: cid, status }),
  )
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
      zoomAnimation: false,
      fadeAnimation: false,
      markerZoomAnimation: false,
      minZoom: -12,
      maxZoom: -2,
      zoomSnap: 0.125,
      zoomDelta: 0.75,
      attributionControl: false,
      maxBounds: bounds.pad(0.18),
    })
    map.current = m
    L.imageOverlay(api + 'art/world/' + encodeURIComponent(world), bounds, {
      alt: world + ' world map',
      interactive: false,
    })
      .on('error', () => fail(true))
      .addTo(m)
    if (mode === 'Terrain' && world !== areas[2])
      terrain(m, world, () => fail(true))
    m.fitBounds(bounds)
    setReady({ world, instance: m })
    const resize = new ResizeObserver(() => {
      if (map.current === m) m.invalidateSize()
    })
    resize.observe(mapRef.current)
    return () => {
      resize.disconnect()
      setReady(null)
      map.current = null
      m.stop()
      m.remove()
    }
  }, [world, list, directory])
  useEffect(() => {
    const m = map.current
    if (!m || world === areas[2]) return
    if (mode === 'Terrain') {
      let exists = false
      m.eachLayer((a) => {
        if (
          a instanceof L.ImageOverlay &&
          a.options.className === 'landscapeTile'
        )
          exists = true
      })
      if (!exists) terrain(m, world, () => fail(true))
    } else
      m.eachLayer((a) => {
        if (
          a instanceof L.ImageOverlay &&
          a.options.className === 'landscapeTile'
        )
          m.removeLayer(a)
      })
  }, [mode])
  useEffect(() => {
    const m = map.current
    if (!m || !data || !rows.length || hide) return
    const chosen = rows.find((x) => x.id === selected.current)
    if (chosen) {
      m.setView([chosen.y, chosen.x], -7)
      selected.current = ''
    } else if (
      search ||
      world === areas[2] ||
      category ||
      (world === areas[1] && m.getZoom() < -8.5)
    )
      fit()
    const group = L.layerGroup().addTo(m)
    function draw() {
      group.clearLayers()
      const bins = new Map<string, Row[]>()
      for (const r of rows) {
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
      for (const { rows: places } of merged) {
        const r = places[0],
          n = places.length
        const pos = extent(places).getCenter()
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
      }
    }
    draw()
    m.on('zoomend', draw)
    return () => {
      m.off('zoomend', draw)
      group.remove()
    }
  }, [rows, hide, data, list, world, directory])
  useEffect(() => {
    const key = (e: KeyboardEvent) => {
      if (e.key === 'Escape' && !document.querySelector('dialog[open]'))
        expand(false)
    }
    window.addEventListener('keydown', key)
    return () => window.removeEventListener('keydown', key)
  }, [])
  function reset() {
    find('')
    setCategory('')
    setStatus('all')

    hidePins(false)
    resetRoutes((i) => i + 1)
    map.current?.fitBounds(projection(world))
  }
  return (
    <div className={'worldView ' + (wide ? 'enlarged' : '')}>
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
            onClick={() => expand(!wide)}
            aria-label={wide ? 'Exit fullscreen' : 'Fullscreen map'}
          >
            {wide ? <Shrink /> : <Expand />}
          </button>
        </div>
      </div>
      {directory ? (
        <Directory guideId={guideId} />
      ) : (
        <div className="mapDesk">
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
              {!list && (
                <div className="line">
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
              </div>
            )}
            {failed && !list && (
              <p>
                Part of the local map could not load. Try the parchment layer.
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
                  href="https://en.uesp.net/wiki/Oblivion:Roads"
                >
                  UESP roads ↗
                </a>
              )}
            </small>
          </div>
        </div>
      )}
    </div>
  )
}
