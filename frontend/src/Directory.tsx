import { useQuery } from '@tanstack/react-query'
import { Row, useAtlas } from './data'

export async function supplement(section: string, snapshot: string) {
  const path = '/atlas-' + section + '/'
  const [file, stamp] = await Promise.all(
    ['index.json', 'sha256.txt'].map((name) =>
      fetch(path + name, { cache: 'no-cache' }),
    ),
  )
  if (!file.ok || !stamp.ok) throw Error('Run Build guides.cmd on the gaming PC after building the Classic catalog, then refresh this page.')
  const bytes = await file.arrayBuffer(),
    checksum = (await stamp.text()).trim()
  if (!/^[a-f0-9]{64}$/.test(checksum))
    throw Error('Invalid reference checksum.')
  // SubtleCrypto is not available on plain HTTP on the paired LAN screen.
  const checked = !!globalThis.crypto?.subtle
  if (checked) {
    const hash = await crypto.subtle.digest('SHA-256', bytes)
    if (
      Array.from(new Uint8Array(hash), (x) =>
        x.toString(16).padStart(2, '0'),
      ).join('') !== checksum
    )
      throw Error('Reference checksum changed. Rebuild the local index.')
  }
  const data = JSON.parse(new TextDecoder().decode(bytes))
  if (data.schema !== 1 || data.snapshot !== snapshot)
    throw Error('The reference belongs to a different Classic catalog.')
  return { ...data, checksum, checked }
}
export const foldName = (v: string) =>
  v
    .normalize('NFKD')
    .replace(/\p{M}/gu, '')
    .toLowerCase()
    .replace(/[’‘]/g, "'")
    .replace(/[-']/g, ' ')
    .replace(/\s+/g, ' ')
    .trim()
export function indexPeople(data: Row) {
  const places: Record<string, Row[]> = {}
  const byId: Row = {},
    byName: Row = {},
    aliases: Row = {}
  const rows: Row[] = data.people
  for (const p of rows) {
    p.category = [p.job, p.city || p.site].filter(Boolean).join(' · ')
    p.search = foldName(
      [
        ...p.aliases,
        p.id,
        p.city,
        p.site,
        p.race,
        p.job,
        ...p.services,
        ...p.affiliations,
        ...p.quests.map((q: Row) => q.name),
      ].join(' '),
    )
    byId[p.id] = p
    for (const location of new Set<string>([...p.site.split(' · '), p.city])) {
      if (location) (places[foldName(location)] ??= []).push(p)
    }
    for (const a of p.links) {
      aliases[a] = p
      byName[a.toLowerCase()] = p
    }
  }
  const rx = new RegExp(
    '(?<![\\p{L}\\d-])(' +
      Object.keys(aliases)
        .sort((a, b) => b.length - a.length)
        .map((a) =>
          a
            .replace(/[.*+?^$\x7b\x7d()|[\]\\]/g, '\\$&')
            .replaceAll("'", "['’‘]"),
        )
        .join('|') +
      ')(?![\\p{L}\\d-])',
    'giu',
  )
  return { ...data, rows, byId, byName, aliases, rx, places } as Row
}
export function useDirectory(snapshot?: string) {
  return useQuery({
    queryKey: ['reference/people-directory', snapshot],
    queryFn: async () => indexPeople(await supplement('people', snapshot!)),
    enabled: !!snapshot,
    staleTime: Infinity,
  })
}
export function personHits(directory: Row | undefined, q: string) {
  const term = foldName(q)
  if (!term || !directory) return []
  return (directory.rows as Row[])
    .filter(
      (p) =>
        p.aliases.some((a: string) => foldName(a).includes(term)) ||
        p.id.toLowerCase().endsWith(term),
    )
    .sort((a, b) => {
      const score = (p: Row) =>
        Math.min(
          ...p.aliases.map((a: string) =>
            foldName(a) === term ? 0 : foldName(a).startsWith(term) ? 1 : 2,
          ),
        )
      return score(a) - score(b)
    })
}
export function personHref(r: Row) {
  return '#people/' + encodeURIComponent(r.id)
}
export function PersonLink({ r, label }: { r: Row; label: string }) {
  const { open } = useAtlas()
  return (
    <a
      className="inlineLink personLink"
      href={personHref(r)}
      title={'View ' + r.name}
      onClick={(e) => {
        e.stopPropagation()
        if (!e.metaKey && !e.ctrlKey && !e.shiftKey && !e.altKey) {
          e.preventDefault()
          open(r)
        }
      }}
    >
      {label}
    </a>
  )
}
// Attach links only to indexed names and aliases. Never rewrite stored notes.
export function Names({ text, skip }: { text: string; skip?: string }) {
  const { directory } = useAtlas()
  if (!directory || !text || typeof text !== 'string') return <>{text}</>
  return (
    <>
      {text.split(directory.rx).map((v, i) => {
        if (!(i % 2)) return v
        const p = directory.byName[v.toLowerCase().replace(/[’‘]/g, "'")]
        return p && p.id !== skip ? <PersonLink key={i} r={p} label={v} /> : v
      })}
    </>
  )
}
