import { useEffect, useState, useMemo } from 'react'
import L from 'leaflet'
import { query, Row, api } from './data'
import { Route } from 'lucide-react'
type Point = [number, number]
type Graph = { nodes: Point[]; edges: [number, number][] }
const distance = (a: Point, b: Point) => Math.hypot(a[0] - b[0], a[1] - b[1])
// The game has several isolated road fragments. Snap routes to the largest connected network.
export function network({ nodes, edges }: Graph) {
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
    main.reduce((a, b) =>
      distance(p, nodes[a]) < distance(p, nodes[b]) ? a : b,
    )
  function leg(start: Point, end: Point) {
    const a = closest(start),
      b = closest(end)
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
    const path = [nodes[b]]
    for (let i = b; i !== a; i = prev[i]) path.push(nodes[prev[i]])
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
  for (const x of steps)
    for (const y of steps) {
      L.imageOverlay(
        api + 'art/terrain/' + (cyro ? '60' : '40728') + '/' + x + '/' + y,
        [
          [y * 4096, x * 4096],
          [(y + 32) * 4096, (x + 32) * 4096],
        ],
        { interactive: false, className: 'landscapeTile', alt: 'Game terrain' },
      )
        .on('error', failed)
        .addTo(m)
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
}: {
  map: L.Map
  world: string
  rows: Row[]
  mode: string
  setMode: (v: string) => void
  hide: (v: boolean) => void
  reset: number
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
    if (!m || !graph || !visible) return
    const group = L.layerGroup().addTo(m)
    const geometry = graph.edges.map(([a, b]) => [
      graph.nodes[a],
      graph.nodes[b],
    ])
    const ink = mode === 'Terrain'
    L.polyline(geometry, {
      interactive: false,
      color: ink ? '#311a0d' : '#fff2c8',
      weight: 4,
      opacity: 0.68,
    }).addTo(group)
    L.polyline(geometry, {
      interactive: false,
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
    if (custom && (!source || !dest)) return
    const stops: Point[] = custom
      ? [
          [source!.y, source!.x],
          [dest!.y, dest!.x],
        ]
      : routes[road][1]
    const path = router(stops)
    const group = L.layerGroup().addTo(m)
    for (const [color, weight] of [
      ['#391810', 7],
      ['#ffb338', 4],
    ] as [string, number][]) {
      L.polyline(path, {
        color,
        weight,
        interactive: false,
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
        }).addTo(group)
      if (i && road === 'Red Ring Road') return
      const title = document.createElement('span')
      title.textContent = custom
        ? (i ? dest : source)!.name
        : road === 'Red Ring Road'
          ? road
          : routes[road][0].split(' → ').at(i ? -1 : 0)!
      L.circleMarker(p, {
        color: '#341604',
        fillColor: '#ffbf55',
        fillOpacity: 1,
        radius: 6,
        weight: 2,
      })
        .addTo(group)
        .bindTooltip(title, {
          permanent: true,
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
  }, [map, mode, road, router, source?.id, dest?.id, visible])
  return (
    <div className="roadPanel">
      <div className="line wrap">
        <select
          aria-label="Map layer"
          value={mode}
          onChange={(e) => setMode(e.target.value)}
        >
          <option>Terrain</option>
          <option>Parchment</option>
        </select>
        <label className="tick">
          <input
            type="checkbox"
            checked={visible}
            onChange={() => show(!visible)}
          />
          Roads
        </label>
      </div>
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
