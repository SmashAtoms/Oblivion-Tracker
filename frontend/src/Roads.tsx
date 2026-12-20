import { useEffect, useState, useMemo } from 'react'
import L from 'leaflet'
import { query, Row, api } from './data'
import { Route } from 'lucide-react'
type Point = [number, number]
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
  map,
  world,
  rows,
  mode,
  setMode,
  hide,
  reset,
  player,
}: {
  map: L.Map
  world: string
  rows: Row[]
  mode: string
  setMode: (v: string) => void
  hide: (v: boolean) => void
  reset: number
  player?: Point | null
}) {
  const { data, error } = query('reference/roads')
  const [road, select] = useState(''),
    [from, start] = useState(''),
    [to, end] = useState('')
  const [visible, show] = useState(true)
  const graph: Graph = data?.[world]
  const router = useMemo(() => graph && network(graph), [graph])
  const options = useMemo(
    () => [...rows].sort((a, b) => a.name.localeCompare(b.name)),
    [rows],
  )
  const source = options.find((x) => x.id === from),
    dest = options.find((x) => x.id === to)
  function clear() {
    start('')
    end('')
    select('')
    hide(false)
  }
  useEffect(() => {
    clear()
  }, [reset])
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
  useEffect(() => {
    const m = map
    if (!m || !router || !road) return
    const custom = road === 'Custom'
    if (
      custom &&
      ((!source && from !== '__player__') ||
        (!dest && to !== '__player__') ||
        ((from === '__player__' || to === '__player__') && !player))
    )
      return
    const stops: Point[] = custom
      ? [
          from === '__player__' ? player! : [source!.y, source!.x],
          to === '__player__' ? player! : [dest!.y, dest!.x],
        ]
      : routes[road][1]
    const path = router(stops)
    if (path.length < 2) return
    const group = L.layerGroup().addTo(m)
    for (const [color, weight] of [
      ['#391810', 7],
      ['#ffb338', 4],
    ] as [string, number][]) {
      L.polyline(path, {
        color,
        weight,
        interactive: false,
        pane: 'activeRoutesPane',
        className: 'travelLine',
      }).addTo(group)
    }
    const endpoints = custom ? stops : [path[0], path[path.length - 1]]
    endpoints.forEach((p, i) => {
      if (custom)
        L.polyline([p, i ? path[path.length - 1] : path[0]], {
          color: '#fffae9',
          weight: 3,
          dashArray: '6 5',
          interactive: false,
          pane: 'activeRoutesPane',
        }).addTo(group)
      if (i && road === 'Red Ring Road') return
      const title = document.createElement('span')
      title.textContent = custom
          ? (i ? (to === '__player__' ? { name: 'Current player' } : dest) : (from === '__player__' ? { name: 'Current player' } : source))!.name
        : road === 'Red Ring Road'
          ? road
          : routes[road][0].split(' → ').at(i ? -1 : 0)!
      L.circleMarker(p, {
        color: '#341604',
        fillColor: '#ffbf55',
        fillOpacity: 1,
        radius: 6,
        weight: 2,
        pane: 'activeRoutesPane',
      })
        .addTo(group)
        .bindTooltip(title, {
          permanent: true,
          pane: 'labelsPane',
          direction: i ? 'bottom' : 'top',
        })
    })
    m.fitBounds(L.latLngBounds([...path, ...endpoints]), {
      padding: [55, 55],
      maxZoom: -5,
    })
    return () => {
      group.remove()
    }
  }, [map, road, router, source?.id, dest?.id, from, to, player?.[0], player?.[1]])
  return (
    <div className="roadPanel">
      <div className="line wrap">
        <select
          aria-label="Map layer"
          value={mode}
          onChange={(e) => setMode(e.target.value)}
        >
          <option>Terrain</option>
          {world === 'Cyrodiil' && <option value="Detailed">Detailed · UESP</option>}
          <option>Parchment</option>
        </select>
        {mode !== 'Detailed' && (
          <label className="tick">
            <input
              type="checkbox"
              checked={visible}
              onChange={() => show(!visible)}
            />
            Roads
          </label>
        )}
      </div>
      {mode === 'Detailed' && <small>Roads are part of the detailed imagery.</small>}
      <div className="line">
        <Route size={17} />
        <select
          aria-label="Plan a route"
          value={road}
          onChange={(e) => {
            const v = e.target.value
            select(v)
            hide(!!v)
            show(true)
          }}
        >
          <option value="">Plan a route</option>
          <option value="Custom">Choose two places</option>
          {world === 'Cyrodiil' &&
            Object.keys(routes).map((k) => <option key={k}>{k}</option>)}
        </select>
      </div>
      {road === 'Custom' && (
        <>
          {['From', 'To'].map((label, i) => (
            <select
              aria-label={label}
              key={label}
              value={i ? to : from}
              onChange={(e) => (i ? end : start)(e.target.value)}
            >
              <option value="">{label}…</option>
              {player && <option value="__player__">Current player</option>}
              {options.map((v) => (
                <option key={v.id} value={v.id}>
                  {v.name}
                </option>
              ))}
            </select>
          ))}
          <small>
            Dashes show the gap to a road. Terrain and crossings may block a
            direct approach.
          </small>
        </>
      )}
      {routes[road] && <small>{routes[road][0]} · Estimated corridor</small>}
      {road && (
        <button className="link" onClick={clear}>
          Clear route
        </button>
      )}
      {error ? (
        <small>{error.message}</small>
      ) : !graph ? (
        <small>Reading roads…</small>
      ) : null}
    </div>
  )
}
