import { useQuery } from '@tanstack/react-query'
import { ChevronLeft, MapPin } from 'lucide-react'
import { Row, load, useAtlas, param } from './data'
import { supplement, personHref, foldName } from './Directory'
import { cityHref, QuestRows, wikiUrl } from './Almanac'
import { JournalImage } from './Journal'
import { Portrait } from './People'

export function useQuestIndex(enabled = true) {
  const { manifest, directory } = useAtlas()
  return useQuery<Row>({
    queryKey: ['reference/quest-index', manifest.snapshot_id],
    enabled,
    staleTime: Infinity,
    queryFn: () => supplement('quests', manifest.snapshot_id),
    select: (index) => {
      if (directory && index.directory !== directory.checksum)
        throw Error('Rebuild the quest links for this People directory.')
      return index
    },
  })
}

// Progress lives only on the existing quest ID. Never persist a copy on a hall or city.
export function useQuestProgress(enabled: boolean) {
  const { cid } = useAtlas()
  return useQuery<Record<string, Row>>({
    queryKey: ['quests/index', cid],
    enabled: !!cid && enabled,
    queryFn: async () => {
      const page = (cursor: number) =>
        load('quests?' + param({ character_id: cid, limit: 100, cursor }))
      const first = await page(0)
      const more = await Promise.all(
        Array.from({ length: Math.ceil(first.total / 100) - 1 }, (_, i) =>
          page((i + 1) * 100),
        ),
      )
      const byId = Object.fromEntries(
        [first, ...more].flatMap((p) => p.rows.map((r: Row) => [r.id, r])),
      )
      if (Object.keys(byId).length !== first.total)
        throw Error('Unable to read every quest. Refresh the journal.')
      return byId
    },
  })
}
export function cityRows(ids: string[], index: Row, progress: Row, f: Row) {
  const q = foldName(f.q || '')
  const rows = ids.flatMap((ed) => {
    const guide = index.quests[ed],
      r = progress[guide.id]
    if (!r) return []
    if (
      q &&
      !foldName(
        [
          r.name,
          r.category,
          ed,
          r.id,
          guide.objective,
          guide.giver,
          guide.loc,
          ...Object.keys(guide.links),
        ].join(' '),
      ).includes(q)
    )
      return []
    const s = r.state
    const flags: Row = {
      all: true,
      remaining: !s.done,
      completed: s.done,
      favorite: s.favorite,
    }
    const key = f.status || 'all'
    return (key in flags ? flags[key] : s.status === key) ? [r] : []
  })
  if (f.sort === 'name') rows.sort((a, b) => a.name.localeCompare(b.name))
  return rows
}
export const hallHref = (name: string) => '#halls/' + encodeURIComponent(name)
export function HallNav({
  index,
  city,
  guild,
  current,
}: {
  index?: Row
  city?: string
  guild?: string
  current?: string
}) {
  const halls = Object.values<Row>(index?.halls || {}).filter((h) =>
    city ? h.city === city : h.guild === guild,
  )
  if (!halls.length) return null
  return (
    <nav aria-label="Guild halls" className="hallNav">
      <strong>Guild halls</strong>
      {halls.map((h) => (
        <a
          key={h.name}
          aria-current={current === h.name ? 'page' : undefined}
          href={hallHref(h.name)}
        >
          {city ? h.guild : h.city}
        </a>
      ))}
    </nav>
  )
}
export function GuildHall({ name }: { name: string }) {
  const { directory } = useAtlas()
  const { data: index, error } = useQuestIndex()
  const hall = index?.halls[name]
  if (!hall)
    return (
      <p>
        {error?.message || (index ? 'Hall unavailable.' : 'Opening hall…')}{' '}
        <a className="link" href="#quests">
          Quest journal
        </a>
      </p>
    )
  const { city, guild } = hall
  const local = cityHref(city)
  const jobs = (ids: string[]) => ids.map((ed) => index!.quests[ed])
  return (
    <article className="guildPage">
      <a className="back" href={'#quests/' + encodeURIComponent(guild)}>
        <ChevronLeft size={16} />
        {guild}
      </a>
      <div className="pagehead hallTitle">
        <JournalImage name={guild} header />
        <div>
          <a className="link" href={local}>
            {city} city guide
          </a>
          <h1>{name}</h1>
          <p>{hall.directions}</p>
        </div>
        {hall.markers.length > 0 && (
          <a
            className="soft"
            href={local}
            onClick={() =>
              sessionStorage.setItem(
                'city:' + city,
                JSON.stringify({
                  tab: 'Local map',
                  map: city,
                  marker: hall.markers[0],
                }),
              )
            }
          >
            <MapPin size={16} /> Local map · {hall.markers.join(', ')}
          </a>
        )}
      </div>
      <HallNav index={index} guild={guild} current={name} />
      <div className="hallColumns">
        <div>
          <h2>Quests starting in {city}</h2>
          {hall.starts.length ? (
            <QuestRows rows={jobs(hall.starts)} />
          ) : (
            <p>
              No {guild} contracts start in {city}.
            </p>
          )}
          {!!hall.related.length && (
            <>
              <h2>Related quests &amp; membership</h2>
              <QuestRows rows={jobs(hall.related)} />
            </>
          )}
          <a className="link" href={'#quests/' + encodeURIComponent(city)}>
            All quests in {city} →
          </a>
        </div>
        <div>
          <h2>Members &amp; services</h2>
          {hall.people.map((r: Row) => {
            const p = directory?.byId[r.id]
            return (
              <a className="hallMember" key={r.id} href={personHref(r)}>
                <Portrait p={p || r} />
                <span>
                  <strong>{r.name}</strong>
                  <small>{r.services.join(' · ') || p?.job}</small>
                </span>
              </a>
            )
          })}
        </div>
      </div>
      <a
        className="link"
        target="_blank"
        rel="noreferrer"
        href={wikiUrl('Oblivion:' + name)}
      >
        Hall on UESP ↗
      </a>
    </article>
  )
}
export function QuestDownload() {
  return (
    <div className="line wrap questExport">
      <a
        className="link"
        href="/atlas-quests/index.json"
        download="Atlas-Quest-Links.json"
      >
        Download quest links &amp; checksums (JSON)
      </a>
      <a
        className="link"
        href="/atlas-quests/sha256.txt"
        download="Atlas-Quest-Links.sha256"
      >
        SHA-256
      </a>
    </div>
  )
}
