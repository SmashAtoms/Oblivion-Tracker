import { useQuery } from '@tanstack/react-query'
import { ChevronRight, ArrowUpRight, BookOpen } from 'lucide-react'
import { Row, query, useAtlas, api } from './data'
import { supplement } from './Directory'
import { JournalImage } from './Journal'

export const cities = [
  'Anvil',
  'Bravil',
  'Bruma',
  'Cheydinhal',
  'Chorrol',
  'Imperial City',
  'Kvatch',
  'Leyawiin',
  'Skingrad',
  'New Sheoth',
]
export function cityFor(s: string) {
  return (
    cities.find(
      (n) =>
        s === n ||
        s.startsWith(n + ',') ||
        s.startsWith(n + ' ') ||
        s === 'The ' + n,
    ) ||
    (['Bliss', 'Crucible'].some((n) => s.startsWith(n)) ? 'New Sheoth' : '')
  )
}
export function cityHref(name: string) {
  return '#cities/' + encodeURIComponent(name)
}
export function useAlmanac(enabled = true) {
  const { manifest, directory } = useAtlas()
  return useQuery<Row>({
    queryKey: ['reference/almanac', manifest?.snapshot_id],
    enabled: enabled && !!manifest?.snapshot_id,
    staleTime: Infinity,
    queryFn: () => supplement('almanac', manifest.snapshot_id),
    select: (almanac) => {
      if (directory && almanac.directory !== directory.checksum)
        throw Error('This city guide belongs to another People directory.')
      return almanac
    },
  })
}
export function wikiUrl(title: string) {
  return (
    'https://en.uesp.net/wiki/' +
    title
      .split(':')
      .map((v) =>
        v
          .split('#')
          .map((s) => encodeURIComponent(s.replaceAll(' ', '_')))
          .join('#'),
      )
      .join(':')
  )
}
export function QuestRows({ rows }: { rows: Row[] }) {
  const ref = query('reference/index').data
  const gallery = query('art/journal').data
  const meta = new Map(
    (Object.values(ref?.articles || {}) as Row[]).map((q) => [q.id, q]),
  )
  return (
    <div className="folioQuests">
      {rows.map((q) => {
        const quest = meta.get(q.id) || q
        const kind = quest.category || 'Quest'
        return (
          <a
            className="folioQuest"
            key={q.id || q.title}
            href={
              q.id
                ? '#quest/' + encodeURIComponent(quest.ed || q.id)
                : wikiUrl(q.title)
            }
            target={q.id ? undefined : '_blank'}
            rel="noreferrer"
          >
            <div className="questSwatch">
              {gallery?.includes(kind) && <JournalImage name={kind} />}
              {q.id ? (
                <img
                  className="questSeal"
                  loading="lazy"
                  src={api + 'art/icon/' + q.id}
                  alt=""
                />
              ) : (
                <BookOpen size={20} />
              )}
            </div>
            <div>
              <small>
                {kind}
                {q.district ? ' · ' + q.district : ''}
              </small>
              <strong>{q.name}</strong>
            </div>
            {q.id ? <ChevronRight size={16} /> : <ArrowUpRight size={16} />}
          </a>
        )
      })}
    </div>
  )
}
