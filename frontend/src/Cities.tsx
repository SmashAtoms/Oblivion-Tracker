import { useEffect, useRef, useState } from 'react'
import {
  ArrowUpRight,
  ChevronLeft,
  ChevronRight,
  MapPin,
  Search,
  ZoomIn,
  ZoomOut,
} from 'lucide-react'
import { Row, query, useAtlas } from './data'
import { Names, foldName, personHref, PersonLink } from './Directory'
import { useAlmanac, QuestRows, wikiUrl, cityHref } from './Almanac'
import { useFilters } from './Journal'
import { Portrait } from './People'

const sections = [
  'Shops & services',
  'Inns & taverns',
  'Guilds & temples',
  'Government',
  'Homes',
  'Landmarks',
  'Other residents',
]
const src = (data: Row, filename: string) =>
  '/atlas-almanac/' + data.images[filename]
const peopleIn = (place: Row) =>
  (place.people as Row[]).map((p): Row => ({ ...p, place }))
const match = (s: string, needle: string) =>
  foldName(s).includes(foldName(needle))
const terms = (place: Row) =>
  [
    place.name,
    place.district,
    place.group,
    place.sale ? 'House for sale' : '',
    ...place.people.flatMap((p: Row) => [p.name, ...p.services]),
  ].join(' ')
function Crest({ data, c }: { data: Row; c: Row }) {
  return c.crest ? (
    <img className="cityCrest" src={src(data, c.crest)} alt="" />
  ) : null
}
function CityIndex({ data }: { data: Row }) {
  const [f, update] = useFilters('cityIndex')
  const q = f.q || ''
  const rows: Row[] = data.cities.filter((c: Row) =>
    match(
      [
        c.name,
        c.region,
        ...c.places.map(terms),
        ...c.starts.map((s: Row) => s.name),
        ...c.related.map((s: Row) => s.name),
      ].join(' '),
      q,
    ),
  )
  return (
    <div className="cityIndex">
      <div className="pagehead">
        <h1>Cities</h1>
        <div className="searchbox">
          <Search size={18} />
          <input
            type="search"
            value={q}
            onChange={(e) => update({ q: e.target.value })}
            aria-label="Search all cities"
            placeholder="City, shop, resident or quest…"
          />
        </div>
      </div>
      {['Cyrodiil', 'Shivering Isles'].map((region) => {
        const cities = rows.filter((c) =>
          region === 'Cyrodiil'
            ? c.name !== 'New Sheoth'
            : c.name === 'New Sheoth',
        )
        if (!cities.length) return null
        return (
          <div className="cityRealm" key={region}>
            <div className="eyebrow">{region}</div>
            <div className="cityGrid">
              {cities.map((c) => {
                const residents = new Set(
                  c.places.flatMap((p: Row) => p.people.map((a: Row) => a.id)),
                )
                const serviceMatch =
                  q && c.places.find((s: Row) => match(terms(s), q))
                const questMatch =
                  q && [...c.starts, ...c.related].find((s) => match(s.name, q))
                return (
                  <a
                    className="card cityTile"
                    href={cityHref(c.name)}
                    key={c.name}
                    onClick={() => {
                      sessionStorage.setItem(
                        'city:' + c.name,
                        JSON.stringify(
                          questMatch && !serviceMatch
                            ? { tab: 'Quests', q }
                            : { q: serviceMatch && !match(c.name, q) ? q : '' },
                        ),
                      )
                    }}
                  >
                    <div className="cityCanvas">
                      {c.art && <img alt="" src={src(data, c.art)} loading="lazy" />}
                      <Crest c={c} data={data} />
                    </div>
                    <div className="cityCaption">
                      <div>
                        <small>{c.region}</small>
                        <strong>{c.name}</strong>
                      </div>
                      <ChevronRight size={19} />
                    </div>
                    <div className="cityCount">
                      {serviceMatch && !match(c.name, q)
                        ? serviceMatch.name
                        : questMatch
                          ? questMatch.name
                          : residents.size +
                            ' people · ' +
                            (c.starts.length + c.related.length) +
                            ' quests'}
                    </div>
                  </a>
                )
              })}
            </div>
          </div>
        )
      })}
      {!rows.length && (
        <p>
          No city matches.{' '}
          <button className="link" onClick={() => update({ q: '' })}>
            Clear search
          </button>
        </p>
      )}
      <a
        className="link"
        href={wikiUrl('Oblivion:Cities')}
        target="_blank"
        rel="noreferrer"
      >
        UESP · Cities <ArrowUpRight size={15} />
      </a>
    </div>
  )
}
function CityMap({
  c,
  data,
  f,
  update,
}: {
  c: Row
  data: Row
  f: Row
  update: (s: Row) => void
}) {
  const [zoom, scale] = useState(1)
  const current = useRef<HTMLLIElement>(null)
  const imageBox = useRef<HTMLDivElement>(null)
  useEffect(() => {
    if (current.current)
      current.current.parentElement!.scrollTop = Math.max(
        0,
        current.current.offsetTop - 80,
      )
  }, [f.marker, f.map])
  const active = c.maps.find((m: Row) => m.name === f.map) || c.maps[0]
  return (
    <div className="townPlan">
      <div className="line wrap split">
        {c.maps.length > 1 ? (
          <select
            aria-label="Local map"
            value={active.name}
            onChange={(e) => {
              update({ map: e.target.value, marker: 0 })
              scale(1)
              imageBox.current?.scrollTo(0, 0)
            }}
          >
            {c.maps.map((m: Row) => (
              <option key={m.name}>{m.name}</option>
            ))}
          </select>
        ) : (
          <h2>{active.name} map</h2>
        )}
        {active.image && <div className="line">
          <button
            className="icon"
            aria-label="Zoom out"
            disabled={zoom <= 1}
            onClick={() => scale(zoom - 0.5)}
          >
            <ZoomOut />
          </button>
          <button className="link" onClick={() => scale(1)}>
            {Math.round(100 * zoom)}%
          </button>
          <button
            className="icon"
            aria-label="Zoom in"
            disabled={zoom >= 3}
            onClick={() => scale(zoom + 0.5)}
          >
            <ZoomIn />
          </button>
          <a
            className="link"
            href={src(data, active.image)}
            target="_blank"
            rel="noreferrer"
          >
            Full size <ArrowUpRight size={14} />
          </a>
        </div>}
      </div>
      <div
        className={'cityMapPane' + (active.points.length ? '' : ' overviewMap')}
      >
        <div className="cityMapImage" ref={imageBox}>
          {active.image ? <img
            key={active.name}
            src={src(data, active.image)}
            alt={'Map of ' + active.name}
            style={{ width: 100 * zoom + '%' }}
          /> : <p>Run Build guides.cmd again to retry this map download.</p>}
        </div>
        {active.points.length > 0 ? (
          <div>
            <h3>Map key</h3>
            <ol>
              {active.points.map((name: string, i: number) => {
                const room = c.places.find(
                  (place: Row) =>
                    (place.district || c.name) === active.name &&
                    place.markers.includes(i + 1),
                )
                return (
                  <li
                    key={i}
                    ref={i + 1 === f.marker ? current : undefined}
                    className={i + 1 === f.marker ? 'picked' : ''}
                  >
                    <b>{i + 1}</b>
                    {room ? (
                      <button
                        onClick={() =>
                          update({
                            tab: 'Places',
                            group: '',
                            district: room.district,
                            q: room.name,
                            marker: i + 1,
                          })
                        }
                      >
                        {name}
                        <ChevronRight size={13} />
                      </button>
                    ) : (
                      <span>{name}</span>
                    )}
                  </li>
                )
              })}
            </ol>
          </div>
        ) : (
          <p>
            {c.maps.length > 1
              ? 'Choose a district above for its numbered map and key.'
              : 'Overview of the city after the attack.'}
          </p>
        )}
      </div>
    </div>
  )
}
function CityEntry({ c, data }: { c: Row; data: Row }) {
  const { directory } = useAtlas()
  const ref = query('reference/index').data
  const [f, update] = useFilters('city:' + c.name)
  const tab = f.tab || 'Places',
    group = f.group || '',
    q = f.q || '',
    district = f.district || '',
    service = f.service || ''
  const list = useRef<HTMLDivElement>(null)
  const pin = ref?.names?.[c.name]
  const places: Row[] = c.places
  const residents = places.flatMap(peopleIn)
  const districts = Array.from(
    new Set(places.map((v) => v.district).filter(Boolean)),
  )
  const services = Array.from(
    new Set<string>(
      residents.flatMap((p) =>
        p.services.map((s: string) => s.split(' · ')[0]),
      ),
    ),
  ).sort()
  const rows = places.filter(
    (p) =>
      (!district || p.district === district) &&
      (!group || group === p.group) &&
      match(terms(p), q),
  )
  const people = residents
    .filter(
      (p) =>
        (!district || p.place.district === district) &&
        (!service ||
          p.services.some((t: string) => t.split(' · ')[0] === service)) &&
        match(
          [
            p.name,
            p.place.name,
            ...p.services,
            directory?.byId[p.id]?.job || '',
          ].join(' '),
          q,
        ),
    )
    .sort((a, b) => a.name.localeCompare(b.name))
  const quests = (rows: Row[]) =>
    rows.filter(
      (s) =>
        match([s.name, s.category, s.district].join(' '), q) &&
        (!district || s.district === district),
    )
  const starts = quests(c.starts),
    related = quests(c.related)
  const empty =
    tab === 'Places'
      ? !rows.length
      : tab === 'People'
        ? !people.length
        : tab === 'Quests'
          ? !starts.length && !related.length
          : false
  function switchTo(tab: string, more: Row = {}) {
    update({ tab, q: '', district: '', group: '', service: '', ...more })
  }
  function goMap(p: Row) {
    switchTo('Local map', { map: p.district || c.name, marker: p.markers[0] })
    list.current?.scrollIntoView({ block: 'start' })
  }
  return (
    <article className="cityGuide">
      <div className="line split wrap profileCrumbs">
        <a href="#cities" className="back">
          <ChevronLeft size={16} />
          Cities
        </a>
        <div className="line">
          {pin && c.name !== 'New Sheoth' && (
            <a
              className="link"
              href={'#locations/' + encodeURIComponent(pin.id)}
            >
              <MapPin size={15} />
              World map
            </a>
          )}
          <a
            className="link"
            target="_blank"
            rel="noreferrer"
            href={wikiUrl(c.title)}
          >
            UESP <ArrowUpRight size={15} />
          </a>
        </div>
      </div>
      <div className="cityHero card">
        {c.art && <img className="cityPanorama" src={src(data, c.art)} alt={c.name} />}
        <div className="cityIntro">
          <div className="line">
            <Crest data={data} c={c} />
            <div>
              <div className="eyebrow">{c.region}</div>
              <h1>{c.name}</h1>
            </div>
          </div>
          <p>{c.summary}</p>
          <div className="localTip">
            <Names text={c.tip} />
          </div>
        </div>
      </div>
      <div ref={list} className="readingTabs" aria-label="City sections">
        {['Places', 'People', 'Quests', 'Local map'].map((s) => (
          <button
            key={s}
            aria-pressed={tab === s}
            onClick={() => switchTo(s, { marker: 0, map: '' })}
          >
            {s}
            {s !== 'Local map' && (
              <small>
                {s === 'Places'
                  ? places.length
                  : s === 'People'
                    ? residents.length
                    : c.starts.length + c.related.length}
              </small>
            )}
          </button>
        ))}
      </div>
      {tab === 'Local map' ? (
        <CityMap c={c} data={data} f={f} update={update} />
      ) : (
        <>
          <div className="line wrap townFilters">
            <div className="searchbox">
              <Search size={16} />
              <input
                type="search"
                aria-label={'Search ' + tab.toLowerCase()}
                placeholder={
                  tab === 'Quests'
                    ? 'Quest or questline…'
                    : tab === 'People'
                      ? 'Name, trade or location…'
                      : 'Building, service or resident…'
                }
                value={q}
                onChange={(e) => update({ q: e.target.value })}
              />
            </div>
            {districts.length > 0 && (
              <select
                aria-label="District"
                value={district}
                onChange={(e) => update({ district: e.target.value })}
              >
                <option value="">All districts</option>
                {districts.map((s) => (
                  <option key={s}>{s}</option>
                ))}
              </select>
            )}
            {tab === 'Places' && (
              <select
                aria-label="Place category"
                value={group}
                onChange={(e) => update({ group: e.target.value })}
              >
                <option value="">All categories</option>
                {sections
                  .filter((s) => places.some((p) => p.group === s))
                  .map((s) => (
                    <option key={s}>{s}</option>
                  ))}
              </select>
            )}
            {tab === 'People' && (
              <select
                aria-label="City service"
                value={service}
                onChange={(e) => update({ service: e.target.value })}
              >
                <option value="">All services</option>
                {services.map((s) => (
                  <option key={s}>{s}</option>
                ))}
              </select>
            )}
            {(q || group || district || service) && (
              <button className="link" onClick={() => switchTo(tab)}>
                Reset
              </button>
            )}
          </div>
          {empty && (
            <p>
              No matches here.{' '}
              <button className="link" onClick={() => switchTo(tab)}>
                Clear filters
              </button>
            </p>
          )}
          {tab === 'Places' &&
            sections.map((s) => {
              const entries = rows.filter((p) => p.group === s)
              if (!entries.length) return null
              return (
                <div className="placeSection" key={s}>
                  <h2>
                    {s} <small>{entries.length}</small>
                  </h2>
                  <div className="establishments">
                    {entries.map((p) => (
                      <div className="business card" key={p.district + p.name}>
                        <div className="line split">
                          <div>
                            {p.district && <small>{p.district}</small>}
                            <h3>{p.name}</h3>
                          </div>
                          {p.markers.length > 0 && (
                            <button
                              className="mapNumber"
                              aria-label={'Find ' + p.name + ' on local map'}
                              title="Local map"
                              onClick={() => goMap(p)}
                            >
                              <MapPin size={14} />
                              {p.markers.join(', ')}
                            </button>
                          )}
                        </div>
                        {p.sale && <small className="gold">Player home</small>}
                        {p.people.map((r: Row) => (
                          <div className="businessGuest" key={r.id}>
                            <PersonLink
                              r={{ ...r, type: 'people' }}
                              label={r.name}
                            />
                            {r.services.length > 0 && (
                              <small>{r.services.join(' · ')}</small>
                            )}
                          </div>
                        ))}
                        {!p.people.length && !p.sale && (
                          <small>No listed residents</small>
                        )}
                        {p.title && (
                          <a
                            className="buildingRef"
                            href={wikiUrl(p.title)}
                            target="_blank"
                            rel="noreferrer"
                          >
                            UESP <ArrowUpRight size={12} />
                          </a>
                        )}
                      </div>
                    ))}
                  </div>
                </div>
              )
            })}
          {tab === 'People' && (
            <div className="peopleGrid">
              {people.map((person) => {
                const p = directory?.byId[person.id]
                return (
                  <a
                    className="card personTile"
                    href={personHref(person)}
                    key={person.id + person.place.name + person.place.district}
                  >
                    {p ? <Portrait p={p} /> : <span />}
                    <div>
                      <strong>{person.name}</strong>
                      <span>{person.services.join(' · ') || p?.job}</span>
                      <small>
                        {person.place.name === 'Other'
                          ? person.place.district || c.name
                          : person.place.name}
                      </small>
                    </div>
                    <ChevronRight className="tileAngle" size={16} />
                  </a>
                )
              })}
            </div>
          )}
          {tab === 'Quests' && (
            <div className="cityQuests">
              {!!starts.length && (
                <>
                  <h2>
                    Quests starting here <small>{starts.length}</small>
                  </h2>
                  <QuestRows rows={starts} />
                </>
              )}
              {!!related.length && (
                <>
                  <h2>
                    Related quests <small>{related.length}</small>
                  </h2>
                  <QuestRows rows={related} />
                </>
              )}
            </div>
          )}
        </>
      )}
      <details className="checks">
        <summary>City references</summary>
        <p>
          Residents and services follow the UESP city directories. Some people
          move, and access can depend on quests and add-ons. Map numbers refer
          to the original map key.
        </p>
        <div className="line wrap">
          {Object.entries(c.revisions).map(([name, rev]) => (
            <a
              key={name}
              className="link"
              target="_blank"
              rel="noreferrer"
              href={
                'https://en.uesp.net/w/index.php?title=' +
                encodeURIComponent(name) +
                '&oldid=' +
                rev
              }
            >
              {name.split(':')[1]} ↗
            </a>
          ))}
        </div>
        <p>
          UESP contributors · CC BY-SA 2.5 · Game artwork © Bethesda Softworks
        </p>
        <div className="hashLine">
          Local guide SHA-256 <code>{data.checksum}</code>
        </div>
      </details>
    </article>
  )
}
export function Cities({ slug }: { slug: string }) {
  const { data, error } = useAlmanac()
  if (error) return <p>{error.message}</p>
  if (!data) return <p>Opening city guides…</p>
  const city = data.cities.find(
    (c: Row) =>
      c.name.toLowerCase() === slug.toLowerCase().replaceAll('_', ' '),
  )
  return city ? <CityEntry c={city} data={data} /> : <CityIndex data={data} />
}
