import {BookOpen,Route,Home} from 'lucide-react'
import {VisitTimes} from './PersonLife'
import {buildings} from './BuildingIndex'
import {sites} from './BuildingRoutes'
import {Interior} from './Interior'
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
import { useQuestIndex, hallHref } from './QuestIndex'
import { Portrait } from './People'
import { BookButton } from './Guide'

const sections = [
  'Shops & services',
  'Inns & taverns',
  'Guilds & temples',
  'Government',
  'Homes',
  'Landmarks',
  'Settlements',
  'Farms',
  'Other residents',
]
const src = (data: Row, filename: string) =>
  '/atlas-almanac/' + data.images[filename]
const peopleIn = (place: Row) =>
  (place.people as Row[]).map((p): Row => ({ ...p, place }))
const match = (s: string, needle: string) =>
  foldName(s).includes(foldName(needle))
const placeSlug = (name: string) =>
  foldName(name)
    .replace(/^the /, '')
    .replace(/[^a-z0-9]/g, '')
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
        <a className="placeAtlasButton" href="#cities/all">
          Browse all locations <ChevronRight size={16} />
        </a>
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
                      {c.art && (
                        <img alt="" src={src(data, c.art)} loading="lazy" />
                      )}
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
function overviewArt(data: Row, place: Row, city: Row) {
  if (city.art) return { file: city.art, label: city.name + ' overview' }
  const parent = data.settlements.find(
    (v: Row) =>
      v.art &&
      v.name === place.district.replace(/ \((settlement|place)\)$/, ''),
  )
  return parent ? { file: parent.art, label: parent.name + ' overview' } : null
}
function Photo({
  data,
  place,
  city,
  hero = false,
}: {
  data: Row
  place: Row
  city: Row
  hero?: boolean
}) {
  const overview = place.art ? null : overviewArt(data, place, city)
  const file = place.art || overview?.file
  if (!file) return null
  return (
    <div className={hero ? 'placeDetailPhoto' : 'placeAtlasImage'}>
      <img
        src={src(data, file)}
        alt={place.art ? place.name : overview?.label}
        loading={hero ? 'eager' : 'lazy'}
      />
      <span>{place.art ? place.group : overview?.label}</span>
    </div>
  )
}

function PlaceCard({
  city,
  place,
  data,
}: {
  city: Row
  place: Row
  data: Row
}) {
  return (
    <a className="placeAtlasCard" href={place.href}>
      <Photo data={data} place={place} city={city} />
      <div className="placeAtlasBody">
        <small>
          {city.name === 'Settlements' ? place.realm : city.name}
          {place.district ? ' · ' + place.district : ''}
        </small>
        <h3>
          {place.name} <ChevronRight size={16} />
        </h3>
        <p>{place.lore}</p>
        <div className="placeAtlasMeta">
          {place.room && <strong>{place.room}</strong>}
          {!!place.people.length && (
            <span>
              {place.people.length}{' '}
              {place.people.length === 1 ? 'person' : 'people'}
            </span>
          )}
          {place.guide?.length ? (
            <span>Prima p. {place.guide[0].page}</span>
          ) : null}
        </div>
      </div>
    </a>
  )
}

function AllPlaces({
  data,
  outside = false,
}: {
  data: Row
  outside?: boolean
}) {
  const [f, update] = useFilters(outside ? 'settlementSearch' : 'allPlaces')
  const q = f.q || ''
  const group = f.group || ''
  const world = query('reference/directory').data || []
  const settlementSite = {
    ...data.settlementSite,
    places: data.settlements || [],
  }
  const locationSources = outside
    ? [settlementSite]
    : [...data.cities, settlementSite]
  const rows: Row[] = locationSources.flatMap((city: Row) =>
    city.places
      .filter((p: Row) => !p.directoryOnly)
      .map((place: Row) => ({ ...place, cityRecord: city })),
  )
  const pinned = new Set([...rows, ...data.cities].map((p) => foldName(p.name)))
  const worldRows: Row[] =
    outside || (group && group !== 'World map') || f.city
      ? []
      : world.filter(
          (r: Row) =>
            !pinned.has(foldName(r.name)) &&
            match([r.name, ...r.finds].join(' '), q),
        )
  const eligible = rows.filter(
    (place) =>
      (!group || place.group === group) &&
      (!f.city || place.city === f.city) &&
      match(
        [
          terms(place),
          place.city,
          place.realm,
          place.room,
          place.lore,
          ...place.quests.map((t: Row) => t.name),
        ].join(' '),
        q,
      ),
  )
  const exact = eligible.filter((p) => foldName(p.name) === foldName(q))
  const filtered = exact.length ? exact : eligible
  const categories = sections.filter((name) =>
    rows.some((p) => p.group === name),
  )
  return (
    <div className="allPlacesPage">
      <div className="line split wrap">
        <div>
          <div className="eyebrow">Cyrodiil &amp; the Shivering Isles</div>
          <h1>{outside ? 'Beyond the cities' : 'All locations'}</h1>
        </div>
        <a
          className="placeAtlasButton"
          href={outside ? '#cities/all' : '#cities'}
        >
          {outside ? 'All locations' : 'City guides & maps'}{' '}
          <ChevronRight size={16} />
        </a>
      </div>
      <div className="line wrap allPlacesFilters">
        <div className="searchbox">
          <Search size={17} />
          <input
            aria-label="Search all locations"
            type="search"
            placeholder="Place, person, service or quest…"
            value={q}
            onChange={(e) => update({ q: e.target.value })}
          />
        </div>
        {!outside && (
          <select
            aria-label="City or region"
            value={f.city || ''}
            onChange={(e) => update({ city: e.target.value, group: '' })}
          >
            <option value="">All regions</option>
            {locationSources.map((c: Row) => (
              <option value={c.name} key={c.name}>
                {c.name === 'Settlements' ? 'Beyond the cities' : c.name}
              </option>
            ))}
          </select>
        )}
        <select
          aria-label="Location category"
          value={group}
          onChange={(e) => update({ group: e.target.value })}
        >
          <option value="">All categories</option>
          {categories.map((s) => (
            <option key={s}>{s}</option>
          ))}
          {!outside && !f.city && <option>World map</option>}
        </select>
        {(q || group || f.city) && (
          <button
            className="link"
            onClick={() => update({ q: '', group: '', city: '' })}
          >
            Clear filters
          </button>
        )}
      </div>
      <div className="line wrap split placeResults">
        <span>
          {filtered.length} places{' '}
          {worldRows.length > 0 && (
            <>
              {' '}
              ·{' '}
              <button
                className="link"
                onClick={() => update({ group: 'World map' })}
              >
                {worldRows.length} world map entries
              </button>
            </>
          )}
        </span>
        <a
          className="link"
          href={wikiUrl('Oblivion:Places')}
          target="_blank"
          rel="noreferrer"
        >
          UESP · Places <ArrowUpRight size={15} />
        </a>
      </div>
      {!outside && !group && !f.city && (
        <div className="cityShortcuts">
          {data.cities
            .filter((c: Row) => match(c.name, q))
            .map((c: Row) => (
              <a key={c.name} href={cityHref(c.name)}>
                <Crest data={data} c={c} />
                {c.name}
              </a>
            ))}
        </div>
      )}
      {categories.map((name) => {
        const places = filtered.filter((p) => p.group === name)
        if (!places.length) return null
        return (
          <section className="placeAtlasSection" key={name}>
            <h2>
              {name} <small>{places.length}</small>
            </h2>
            <div className="placeAtlasGrid">
              {places.map((p) => (
                <PlaceCard
                  key={p.id}
                  city={p.cityRecord}
                  place={p}
                  data={data}
                />
              ))}
            </div>
          </section>
        )
      })}
      {!!worldRows.length && (
        <section className="placeAtlasSection">
          <h2>
            World map <small>{worldRows.length}</small>
          </h2>
          <div className="worldList">
            {worldRows.map((r) => (
              <a key={r.id} href={'#places/' + encodeURIComponent(r.id)}>
                <MapPin size={15} />
                <span>{r.name}</span>
                <ChevronRight size={15} />
              </a>
            ))}
          </div>
        </section>
      )}
      {!filtered.length && !worldRows.length && (
        <p>No locations match those filters.</p>
      )}
      <details className="checks">
        <summary>Source coverage &amp; checksums</summary>
        <p>
          {data.placeStats.places} place pages · {data.placeStats.withUesp} UESP
          records · {data.placeStats.withPrima} Prima mentions ·{' '}
          {data.placeStats.portraits} place photos
        </p>
        <p>
          UESP contributors · CC BY-SA 2.5 · Game artwork © Bethesda Softworks
        </p>
        <div className="hashLine">
          SHA-256 <code>{data.checksum}</code>
        </div>
        <a
          className="link"
          download="Atlas-Location-Checks.json"
          href="/atlas-almanac/index.json"
        >
          Download location data and checksums
        </a>
      </details>
    </div>
  )
}

export function PlaceDetail({
  close,
  city,
  place,
  data,
}: {
  close?:()=>void
  city: Row
  place: Row
  data: Row
}) {
  const { directory,startTrip,manifest } = useAtlas()
  const record=sites[place.id]
  const site=record && record.placeHash===place.checksum && buildings.snapshot===manifest?.snapshot_id ? record : null
  const file=place.art && data.images[place.art]
  const example=site?.wikiCell && site?.wiki && (place.id==='place:leyawiin:rajahirrshouse'
    ? "Ra'Jahirr keeps his wine on the ground floor. The chest there holds three bottles of skooma. Look beside the entrance for Gods and Worship. Ra'Jhan also carries a key to this house."
    : place.id==='place:imperialcity:mysticemporium'
    ? "Calindil trades in enchanted equipment and books. Look for the Hands of the Atronach, Feather Shoes and Fortify Fatigue Pants. With Wizard’s Tower installed, Aurelinwae also recharges enchanted items and sells tower upgrades."
    : '')
  const ref = query('reference/index').data
  const hall = city.name + ' ' + place.name
  const halls = useQuestIndex().data?.halls
  const pin = ref?.names?.[place.name]
  const fieldPage = query('reference/directory').data?.find(
    (r: Row) => r.name === place.name,
  )
  const outside = city.name === 'Settlements'
  const people: Row[] = place.people
  const checks: Row[] = place.checks
  const linked = [
    ...data.settlements,
    ...data.cities.flatMap((c: Row) => c.places),
  ].filter(
    (p: Row) =>
      p.href &&
      p.id !== place.id &&
      (place.neighbors?.includes(p.title) ||
        (outside &&
          (p.name === place.district ||
            p.district === place.name ||
            p.district === place.name + ' (settlement)'))),
  )
  return (
    <article className="placeDetailPage interiorPage">
      <div className="line split wrap">
        <a className="back" href={cityHref(city.name)}>
          <ChevronLeft size={16} />
          {outside ? 'Beyond the cities' : city.name}
        </a>
        <a className="link" href="#cities/all">
          All locations <ChevronRight size={15} />
        </a>
      </div>
      <div className={'locationBanner'+(file?' hasPhoto':'')}>
        {file&&<img className="locationPhoto" src={'/atlas-almanac/'+file} alt={place.name}/>}
        <div className="locationHeading">
          <div className="bannerKind"><Home size={20}/>{place.group}<i/></div>
          <h1>{halls?.[hall] ? hall : place.name}</h1>
          {site?<div className="locationActions">
            <button onClick={()=>{close?.();startTrip(site)}}><Route size={21}/>Route</button>
            <a href={'#locations/'+encodeURIComponent(place.id)} onClick={()=>{close?.();window.dispatchEvent(new CustomEvent('atlas:show-place',{detail:place.id}))}}><MapPin size={19}/>Show on map</a>
          </div>:<small>Entrance unavailable for this catalog.</small>}
          <div className="locationWorld"><MapPin size={16}/>{[outside?place.realm:city.name,place.district,site?.approach?'Approach via '+site.approach:site?.gate?'District gate':''].filter(Boolean).join(' · ')}</div>
        </div>
        {file&&<a className="locationCredit" href={wikiUrl(place.title)} target="_blank" rel="noreferrer">UESP ↗</a>}
      </div>
      <div>
        <div className="placeDetailIntro">
          <h2><BookOpen size={20}/>Overview</h2>
          <p>
            <Names text={place.lore} />
          </p>
          {example&&<p>{example} <a className="link" href={'https://en.uesp.net/w/index.php?oldid='+site.revision} target="_blank" rel="noreferrer">UESP revision {site.revision}</a></p>}
          {!!site?.mentions?.length && <p><strong>Items mentioned by UESP</strong> · {site.mentions.slice(0,5).join(', ')}{site.mentions.length>5?' and '+(site.mentions.length-5)+' more':''}. Matched by name to room records.</p>}
          <div className="placeDetailFacts">
            {place.room && <span>{place.room}</span>}
            {place.tradeGold && (
              <span>
                {place.proprietor ? place.proprietor + ' · ' : ''}
                {place.tradeGold} barter gold
              </span>
            )}
            {place.sale && <span>Player home</span>}
            {fieldPage && (
              <a
                className="mapNumber"
                href={'#places/' + encodeURIComponent(fieldPage.id)}
              >
                Map guide &amp; loot
              </a>
            )}
            {place.markers.length > 0 && (
              <a
                className="mapNumber"
                href={cityHref(city.name)}
                onClick={() =>
                  sessionStorage.setItem(
                    'city:' + city.name,
                    JSON.stringify({
                      tab: 'Local map',
                      map: place.district || city.name,
                      marker: place.markers[0],
                    }),
                  )
                }
              >
                <MapPin size={15} />
                Local map · {place.markers.join(', ')}
              </a>
            )}
            {!site && ['locations', 'context'].includes(pin?.type) && (
              <a
                className="mapNumber"
                href={'#locations/' + encodeURIComponent(pin.id)}
              >
                <MapPin size={15} />
                World map
              </a>
            )}
          </div>
          <div className="line wrap">
            {halls?.[hall] && (
              <a className="link" href={hallHref(hall)}>
                Guild contracts &amp; training →
              </a>
            )}
            {place.sources.uesp.sha256 && (
              <a
                className="link"
                href={wikiUrl(place.title)}
                target="_blank"
                rel="noreferrer"
              >
                UESP article <ArrowUpRight size={14} />
              </a>
            )}
          </div>
        </div>
      </div>
      {!!site?.zones.length && <details className="roomToggle" key={place.id}>
        <summary>Interior maps &amp; loot by room · {site.zones.length} {site.zones.length===1?'zone':'zones'}</summary>
        <DeferredRoom site={site}/>
      </details>}
      <div className="placeDetailColumns">
        <section className="placeDetailPanel">
          <h2>People &amp; services</h2>
          {people.length ? (
            <div className="placePeopleList">
              {people.map((r) => {
                const p = directory?.byId[r.id]
                return (
                  <div className="placeContact" key={r.id}>
                    {p && <Portrait p={p} />}
                    <div>
                      <PersonLink r={{ ...r, type: 'people' }} label={r.name} />
                      <small>
                        {r.services.join(' · ') ||
                          (r.name === place.proprietor ? 'Proprietor' : p?.job)}
                      </small>
                      <VisitTimes p={p||r}/>
                    </div>
                  </div>
                )
              })}
            </div>
          ) : (
            <p>No linked people recorded.</p>
          )}
        </section>
        <section className="placeDetailPanel">
          <h2>Field notes</h2>
          {place.note && <p>{place.note}</p>}
          {place.guide.length > 0 && (
            <div className="placeGuideNote line split wrap">
              <BookButton
                start={place.guide[0].page}
                end={place.guide[0].page}
              />
              <small>
                {place.guide[0].number
                  ? 'Map entry ' + place.guide[0].number
                  : 'Name mention'}
              </small>
            </div>
          )}
          {place.guide.length > 1 && (
            <details className="otherPages">
              <summary>
                More Prima references · {place.guide.length - 1}
              </summary>
              {place.guide.slice(1).map((g: Row) => (
                <div key={g.page} className="placeGuideNote line split wrap">
                  <BookButton start={g.page} end={g.page} />
                  <small>
                    {g.number ? 'Map entry ' + g.number : 'Name mention'}
                  </small>
                </div>
              ))}
            </details>
          )}
          {!place.guide.length && <p>No matching Prima entry found.</p>}
          {!!linked.length && (
            <>
              <h3>Connected places</h3>
              <div className="line wrap">
                {linked.map((v: Row) => (
                  <a className="link" key={v.id} href={v.href}>
                    {v.name}
                  </a>
                ))}
              </div>
            </>
          )}
        </section>
      </div>
      {!!place.quests.length && (
        <section className="placeQuestPanel">
          <h2>Related quests</h2>
          <QuestRows rows={place.quests} />
        </section>
      )}
      <details className="checks placeChecks">
        <summary>
          Cross-checks &amp; checksums ·{' '}
          {checks.length
            ? checks.length + ' comparisons'
            : site?.pair?'Door pair matched':'No comparable fields'}
        </summary>
        <p>
          {place.sources.uesp.revision
            ? 'UESP revision ' + place.sources.uesp.revision
            : 'City directory only'}{' '}
          ·{' '}
          {place.guide.length
            ? place.guide[0].number
              ? 'Prima map entry'
              : 'Prima mentions only'
            : 'No Prima match'}
        </p>
        <p>
          Names are listed when present in both the UESP article and the
          numbered Prima entry. A shared name alone cannot verify a schedule or
          a service.
        </p>
        {site&&<>
          <p>{site.approach?'Approach only · '+site.approach:site.pair?'Reciprocal doors · '+site.pair.join(' ↔ '):'World pin · '+site.pin} · X {site.x} · Y {site.y}</p>
          <p>{site.wiki?'Archived UESP revision hash matched':'No verified article match'}{site.wikiCell?' · Interior code matched · '+site.code:''}</p>
          {example&&<p>{place.id.includes('rajahirr')?'Skooma × 3 and Gods and Worship':'Hands of the Atronach, Feather Shoes and Fortify Fatigue Pants'} · Game records and UESP agree.</p>}
          <div className="hashLine">Route and rooms SHA-256 <code>{site.hash}</code></div>
        </>}
        {checks.map((c) => (
          <div className="checkLine" key={c.field}>
            <span>{c.field}</span>
            <span>
              {c.match
                ? '✓ ' + c.actual
                : 'Review · UESP ' + c.expected + ' / Prima ' + c.actual}
            </span>
          </div>
        ))}
        <div className="hashLine">
          Place SHA-256 <code>{place.checksum}</code>
        </div>
        {place.sources.uesp.sha256 && (
          <div className="hashLine">
            UESP text SHA-256 <code>{place.sources.uesp.sha256}</code>
          </div>
        )}
        {place.imageSha256 && (
          <div className="hashLine">
            Image SHA-256 <code>{place.imageSha256}</code>
          </div>
        )}
        {place.guide.map((g: Row) => (
          <div className="hashLine" key={g.page}>
            Prima p. {g.page} SHA-256 <code>{g.sha256}</code>
          </div>
        ))}
      </details>
    </article>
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
        {active.image && (
          <div className="line">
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
          </div>
        )}
      </div>
      <div
        className={'cityMapPane' + (active.points.length ? '' : ' overviewMap')}
      >
        <div className="cityMapImage" ref={imageBox}>
          {active.image ? (
            <img
              key={active.name}
              src={src(data, active.image)}
              alt={'Map of ' + active.name}
              style={{ width: 100 * zoom + '%' }}
            />
          ) : (
            <p>Run Build guides.cmd again to retry this map download.</p>
          )}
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
                      <a href={room.href}>
                        {name} <ChevronRight size={13} />
                      </a>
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
  const guide = useQuestIndex().data
  const tab = f.tab || 'Places',
    group = f.group || '',
    q = f.q || '',
    district = f.district || '',
    service = f.service || ''
  const list = useRef<HTMLDivElement>(null)
  const pin = ref?.names?.[c.name]
  const places: Row[] = c.places.filter((p: Row) => !p.directoryOnly)
  const residents: Row[] = c.places.flatMap(peopleIn)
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
        {c.art && (
          <img className="cityPanorama" src={src(data, c.art)} alt={c.name} />
        )}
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
                        <a
                          className="businessPhoto"
                          href={p.href}
                          aria-label={'Open ' + p.name}
                        >
                          <Photo data={data} place={p} city={c} />
                        </a>
                        <div className="line split">
                          <div>
                            {p.district && <small>{p.district}</small>}
                            <h3>
                              <a className="link" href={p.href}>
                                {p.name} →
                              </a>
                            </h3>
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
                        <p className="businessStory">{p.lore}</p>
                        <div className="businessFacts">
                          {p.room && <span>{p.room}</span>}
                          {p.tradeGold && (
                            <span>{p.tradeGold} barter gold</span>
                          )}
                          {p.sale && <span>Player home</span>}
                          {guide?.halls[c.name + ' ' + p.name] && (
                            <a
                              className="link"
                              href={hallHref(c.name + ' ' + p.name)}
                            >
                              Guild contracts →
                            </a>
                          )}
                        </div>
                        {[...p.people]
                          .sort(
                            (a, b) =>
                              Number(b.name === p.proprietor) -
                              Number(a.name === p.proprietor),
                          )
                          .slice(0, 3)
                          .map((r: Row) => (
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
                        <a className="businessMore" href={p.href}>
                          {p.people.length > 3
                            ? 'All ' + p.people.length + ' people'
                            : 'View details'}
                          {p.quests.length > 0
                            ? ' · ' +
                              p.quests.length +
                              (p.quests.length === 1 ? ' quest' : ' quests')
                            : ''}
                          <ChevronRight size={15} />
                        </a>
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
              {guide?.cities[c.name]?.starts.length > 0 && (
                <a
                  className="link"
                  href={'#quests/' + encodeURIComponent(c.name)}
                >
                  Quest journal · {guide!.cities[c.name].starts.length}{' '}
                  trackable starts →
                </a>
              )}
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
export function Cities({ slug, place }: { slug: string; place?: string }) {
  const { data, error } = useAlmanac()
  if (error) return <p>{error.message}</p>
  if (!data) return <p>Opening city guides…</p>
  if (slug.toLowerCase() === 'all') return <AllPlaces data={data} />
  const city = data.cities.find(
    (c: Row) =>
      c.name.toLowerCase() === slug.toLowerCase().replaceAll('_', ' '),
  )
  const isSettlements = slug.toLowerCase() === 'settlements'
  const location =
    city ||
    (isSettlements
      ? { ...data.settlementSite, places: data.settlements || [] }
      : null)
  if (!location) return <CityIndex data={data} />
  const selected =
    place &&
    location.places.find(
      (p: Row) => !p.directoryOnly && placeSlug(p.name) === placeSlug(place),
    )
  if (selected)
    return <PlaceDetail city={location} place={selected} data={data} />
  return isSettlements ? (
    <AllPlaces data={data} outside />
  ) : (
    <CityEntry c={location} data={data} />
  )
}

function DeferredRoom({site}:{site:Row}){
 const [shown,set]=useState(false)
 const ref=useRef<HTMLDivElement>(null)
 useEffect(()=>{
   const panel=ref.current?.closest('details')
   if(!panel)return
   const update=()=>set(panel.open)
   update()
   panel.addEventListener('toggle',update)
   return ()=>panel.removeEventListener('toggle',update)
 },[])
 return <div ref={ref}>{shown&&<Interior site={site}/>}</div>
}
