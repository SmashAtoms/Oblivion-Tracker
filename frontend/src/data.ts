import { useQuery, QueryClient } from '@tanstack/react-query'
import { createContext, useContext } from 'react'
import {
  LayoutDashboard,
  ScrollText,
  Sparkles,
  PawPrint,
  PackageOpen,
  Users,
  Castle,
  Map as AtlasMap,
  UserRound,
  Settings2,
} from 'lucide-react'
export type Row = Record<string, any>
export const api = '/api/v1/'
export const client = new QueryClient({
  defaultOptions: {
    queries: { retry: false, staleTime: 15000, refetchOnWindowFocus: true },
  },
})
let token = ''
export async function load(url: string, method = 'GET', body?: any) {
  const res = await fetch(api + url, {
    method,
    headers: {
      'X-Atlas-Token': token,
      'Content-Type': body instanceof File ? body.type : 'application/json',
    },
    body: body instanceof File ? body : JSON.stringify(body),
  })
  if (
    res.status === 401 &&
    location.hostname !== '127.0.0.1' &&
    location.hostname !== 'localhost'
  ) {
    location.reload()
    throw Error('Pair this browser again.')
  }
  const data = await res.json().catch(() => null)
  if (!res.ok)
    throw Error(
      typeof data?.detail === 'string'
        ? data.detail
        : data?.detail?.[0]?.msg ||
            'The local server could not save this change.',
    )
  if (url === 'health') token = data.token
  return data
}
export function query(path: string, enabled = true) {
  return useQuery({ queryKey: [path], queryFn: () => load(path), enabled })
}
export const pages: Row = {
  overview: ['Overview', LayoutDashboard],
  quests: ['Quests', ScrollText],
  items: ['Item guide', PackageOpen],
  spells: ['Spells', Sparkles],
  creatures: ['Creatures', PawPrint],
  people: ['People', Users],
  cities: ['All locations', Castle],
  locations: ['Map', AtlasMap],
  character: ['Character', UserRound],
  settings: ['Settings', Settings2],
}
export const labels: Row = {
  quests: 'Quests',
  items: 'Items',
  locations: 'Locations',
  people: 'People',
}
export const verbs: Row = {
  quests: 'Completed',
  items: 'Acquired',
  locations: 'Discovered',
  people: 'Met',
}
export const Context = createContext<Row>({})
export const useAtlas = () => useContext(Context)
export const fmt = (n: number) => n?.toLocaleString('en-US')

// Classic Oblivion's full-condition weapon rating before target effects.
// Weapon condition is intentionally omitted from the UI calculator.
export const classicWeaponDamage = (
  baseDamage: number,
  strength: number,
  skill: number,
) => baseDamage * (0.075 + strength * 0.0005) * (1 + skill * 0.075)
export const percent = (a: number, b: number) =>
  !b ? 'N/A' : a && a / b < 0.01 ? '<1%' : Math.floor((100 * a) / b) + '%'
export const pretty = (s: string) =>
  s?.replaceAll('_', ' ').replace(/^./, (c: string) => c.toUpperCase())
export const choose = (path: string) => {
  location.hash = path
}
export const param = (vals: Row) =>
  new URLSearchParams(
    Object.fromEntries(
      Object.entries(vals).filter(([, v]) => v !== undefined && v !== ''),
    ),
  ).toString()
export const tabs = ['all', 'remaining', 'completed']
export function normalize(r: Row) {
  return { ...r, state: r.state || {}, revision: r.revision || 0 }
}
