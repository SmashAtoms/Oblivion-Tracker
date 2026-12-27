import {sharedIds} from './SharedMarkers'
import { currentPlayer, matchingZone, usePosition } from './LiveCell'
import { LocationBanner, LocationChecks, LocationCoverage, useLocations } from './LocationBanner'
import { useEffect, useRef, useState, useMemo } from 'react'
import { api, load, query, Row, useAtlas } from './data'
import { BookButton } from './Guide'
import { StoryCoverage, StoryEvidence } from './GuideChecks'
import { wikiUrl, useAlmanac } from './Almanac'
import { Names, PersonLink, foldName } from './Directory'
import { LocationLoot, useLoot, useLootRooms } from './Loot'
import {
  BookOpen, KeyRound, Download,
  ChevronRight,
  Map as MapIcon,
  PackageOpen,
  ChevronDown,
} from 'lucide-react'
import { Modal } from './Journal'

const article = (s: string) =>
  'https://en.uesp.net/wiki/Oblivion:' +
  encodeURIComponent(s.replaceAll(' ', '_'))
const symbols: Record<string, string> = {
  Door: '#21547a',
  Hazard: '#9a3120',
  Mechanism: '#12675f',
  Boss: '#98272c',
  'Boss chest': '#793075',
  Container: '#725138',
}
function name(p: Row) {
  if (p.exit) return 'Exit'
  if (p.kind === 'Boss chest') return 'Boss ' + p.name.toLowerCase()
  if (p.kind === 'Boss')
    return p.letter === 'A' ? 'Undead guardian' : 'Boss encounter'
  if (p.letter === 'T') return 'Cave-in'
  return p.name || p.kind
}
export function floorPoints(
  zone: Row,
  points: Row[],
  original: boolean,
  tomb: boolean,
) {
  const orient = ([y, x]: number[]) => (tomb ? [y, x] : [x, -y])
  const raw = [...zone.nodes, ...zone.points.map((p: Row) => [p.y, p.x])].map(
    orient,
  )
  const xs = raw.map((p) => p[0]),
    ys = raw.map((p) => p[1])
  const x0 = Math.min(...xs),
    x1 = Math.max(...xs),
    y0 = Math.min(...ys),
    y1 = Math.max(...ys)
  const scale = Math.min(575 / Math.max(x1 - x0, 1), 505 / Math.max(y1 - y0, 1))
  function project(pair: number[]) {
    const [x, y] = orient(pair)
    return original
      ? [333 + x / 8, 194 + y / 8]
      : [345 + scale * (x - (x0 + x1) / 2), 315 + scale * (y - (y0 + y1) / 2)]
  }
  const nodes = zone.nodes.map(project)
  const lines = zone.edges
    .map(
      ([a, b]: number[]) => 'M' + nodes[a].join(' ') + 'L' + nodes[b].join(' '),
    )
    .join('')
  const used: number[][] = []
  const marks = points.map((p) => {
    const [x, y] = project([p.y, p.x])
    let u = x,
      v = y
    for (let i = 0; i < 150; i++) {
      if (
        u >= 19 &&
        v >= 19 &&
        u <= 671 &&
        v <= 625 &&
        used.every(([a, b]) => Math.hypot(u - a, v - b) > 36)
      )
        break
      const radius = 12 * Math.sqrt(i + 1)
      u = x + radius * Math.cos(i * 2.4)
      v = y + radius * Math.sin(i * 2.4)
    }
    used.push([u, v])
    return { x, y, u, v }
  })
  return { lines, marks, project }
}
function Plan({
  position,
  zone,
  r,
  image,
  tomb,
  showLoot,
}: {
  position?:Row
  zone: Row
  r: Row
  image: boolean
  tomb: boolean
  showLoot?: () => void
}) {
  const { change, busy } = useAtlas()
  const [showAll, toggle] = useState(false),
    [selected, pick] = useState(''),
    [zoom, scale] = useState(1),
    [original, useOriginal] = useState(image)
  const list = useRef<HTMLDivElement>(null),
    frame = useRef<HTMLDivElement>(null)
  const ordered: Row[] = [...zone.points].sort(
    (a, b) =>
      (a.priority ?? (a.kind === 'Container' ? 200 : 100)) -
        (b.priority ?? (b.kind === 'Container' ? 200 : 100)) ||
      name(a).localeCompare(name(b)),
  )
  const focus = ordered.filter(
    (p) => (p.kind !== 'Container' || p.contents) && (!tomb || !!p.letter),
  )
  const points = showAll || !focus.length ? ordered : focus
  const {lines,marks,project}=useMemo(()=>floorPoints(zone,points,original,tomb),[zone,showAll,original,tomb])
  const here=position && project([position.y,position.x])
  const visible=here && here[0]>=0 && here[0]<=690 && here[1]>=0 && here[1]<=644
  const [follow,setFollow]=useState(true)
  useEffect(()=>{
    const el=frame.current
    if(!follow || !el || zoom<=1 || !visible || !here) return
    el.scrollTo({left:here[0]*el.scrollWidth/690-el.clientWidth/2,top:here[1]*el.scrollHeight/644-el.clientHeight/2})
  },[follow,zoom,visible,here?.[0],here?.[1]])
  const isDone = (p: Row) => !!r.state?.stages?.['find:' + p.id]
  const current = points.find((p) => p.id === selected) || points[0]
  function center(i: number) {
    const p = points[i]
    setFollow(false)
    pick(p.id)
    const el = frame.current
    if (el && zoom > 1) {
      el.scrollTo({
        left: (marks[i].u / 690) * el.scrollWidth - el.clientWidth / 2,
        top: (marks[i].v / 644) * el.scrollHeight - el.clientHeight / 2,
        behavior: 'smooth',
      })
    }
  }
  return (
    <>
      {position && <div className="cellReading">
        <strong>{visible?'Live · '+zone.name:'Position outside the mapped area'}</strong>
        <span>X {Math.round(position.x)} · Y {Math.round(position.y)} · Z {Math.round(position.z)}</span>
        {visible && <button className="link" onClick={()=>setFollow(!follow)}>{follow?'Following inside':'Follow inside'}</button>}
      </div>}
      <div className="planTools line split wrap">
        <div className="line wrap">
          <b>
            <Names text={zone.name} />
          </b>
          {!!zone.plants && (
            <small>
              {zone.plants}{' '}
              {zone.plants === 1 ? 'stalk cluster' : 'stalk clusters'}
            </small>
          )}
          {showLoot && (
            <button className="link" onClick={showLoot}>
              <PackageOpen />
              Room loot
            </button>
          )}
        </div>
        <div className="line wrap">
          {focus.length > 0 && focus.length < ordered.length && (
            <label className="tick">
              <input
                type="checkbox"
                checked={showAll}
                onChange={() => toggle(!showAll)}
              />
              All markers ({ordered.length})
            </label>
          )}
          {image && (
            <button className="link" onClick={() => useOriginal(!original)}>
              {original ? 'Game paths' : 'Marked map'}
            </button>
          )}
          <button
            className="soft"
            aria-label="Zoom out"
            disabled={zoom === 1}
            onClick={() => scale(zoom - 0.5)}
          >
            −
          </button>
          <button className="link" onClick={() => scale(1)}>
            {zoom * 100}%
          </button>
          <button
            className="soft"
            aria-label="Zoom in"
            disabled={zoom >= 3}
            onClick={() => scale(zoom + 0.5)}
          >
            +
          </button>
        </div>
      </div>
      <div className="floorPlan">
        <div>
          <div className="planFrame" ref={frame}>
            <svg
              viewBox="0 0 690 644"
              style={{ width: zoom * 100 + '%' }}
              aria-label={zone.name + ' marked plan'}
            >
              {original ? (
                <image href={api + 'art/amelion'} width="690" height="644" />
              ) : (
                <>
                  <path
                    d={lines}
                    fill="none"
                    stroke="#54351e"
                    strokeWidth="24"
                    strokeLinecap="round"
                    opacity=".47"
                  />
                  <path
                    d={lines}
                    fill="none"
                    stroke="#eddbaf"
                    strokeWidth="18"
                    strokeLinecap="round"
                  />
                  <path
                    d={lines}
                    fill="none"
                    stroke="#916940"
                    strokeWidth="1.3"
                    opacity=".55"
                  />
                </>
              )}
              {marks.map(({ x, y, u, v }, i) => (
                <g key={i}>
                  <line
                    x1={x}
                    y1={y}
                    x2={u}
                    y2={v}
                    stroke="#421906"
                    strokeWidth="2.5"
                  />
                  <circle cx={x} cy={y} r="3" fill="#421906" />
                </g>
              ))}
              {marks.map(({ u, v }, i) => {
                const p = points[i],
                  active = p === current
                const select = () => {
                  pick(p.id)
                  const row = list.current?.children[i] as HTMLElement
                  if (row && list.current)
                    list.current.scrollTop =
                      row.offsetTop - list.current.clientHeight / 3
                }
                return (
                  <g
                    key={p.id}
                    role="button"
                    tabIndex={0}
                    aria-label={i + 1 + ' ' + name(p)}
                    onClick={select}
                    onKeyDown={(e) => {
                      if (e.key === 'Enter' || e.key === ' ') {
                        e.preventDefault()
                        select()
                      }
                    }}
                    style={{ cursor: 'pointer' }}
                  >
                    <title>{name(p)}</title>
                    <circle
                      cx={u}
                      cy={v}
                      r={active ? 19 : 16}
                      stroke={active ? '#fff9df' : '#f7e5bc'}
                      strokeWidth={active ? 4 : 2}
                      fill={
                        isDone(p) ? '#39723e' : symbols[p.kind] || '#825311'
                      }
                    />
                    <text
                      x={u}
                      y={v + 6.5}
                      fontSize={19}
                      fontWeight="bold"
                      fill="white"
                      textAnchor="middle"
                    >
                      {isDone(p) ? '✓' : i + 1}
                    </text>
                  </g>
                )
              })}
              {visible && here && <g aria-label="Live interior position" role="img" pointerEvents="none"
                transform={'translate('+here.join(' ')+') scale('+1/zoom+')'}>
                <circle r="14" fill="#8a1f13" stroke="#fff1bc" strokeWidth="3"/>
                <circle r="6" fill="#ffdc75"/>
                <path d="M0 -19V-11M0 11V19M-19 0H-11M11 0H19" stroke="#481107" strokeWidth="2"/>
              </g>}
            </svg>
          </div>
          <small className="mapCaption">
            {original
              ? 'Your UESP image with local markers. Letters match the map key.'
              : 'Game path sketch · connections between navigation points. Walls and height changes are omitted.'}
          </small>
        </div>
        <div className="placeKey">
          <div className="line split">
            <h3><KeyRound size={19}/> Map key</h3>
            <small>
              {ordered.filter(isDone).length} / {ordered.length} checked
            </small>
          </div>
          <div className="markerList" ref={list}>
            {points.map((p, i) => (
              <div
                key={p.id}
                className={
                  'markerRow ' +
                  (p === current ? 'active ' : '') +
                  (isDone(p) ? 'marked' : '')
                }
              >
                <button onClick={() => center(i)}>
                  <b style={{ background: symbols[p.kind] || '#825311' }}>
                    {i + 1}
                  </b>
                  <span>
                    <small>
                      {p.kind}
                      {p.letter ? ' · ' + p.letter : ''}
                      {p.locked ? ' · Lock' : ''}
                      {p.conditional ? ' · Conditional' : ''}
                    </small>
                    <strong>{name(p)}</strong>
                    {p.hint && <span>{p.hint}</span>}
                  </span>
                </button>
                {!r.id.startsWith('guide-') && (
                  <input
                    aria-label={'Check ' + name(p)}
                    type="checkbox"
                    disabled={busy}
                    checked={isDone(p)}
                    onChange={(e) => {
                      pick(p.id)
                      change(r, {
                        stage: 'find:' + p.id,
                        checked: e.target.checked,
                      })
                    }}
                  />
                )}
              </div>
            ))}
            {!points.length && <p>No highlighted placements in this zone.</p>}
          </div>
          {current && (
            <small className="pointReadout">
              <Names text={name(current)} /> · X {current.x} · Y {current.y} · Z{' '}
              {current.z}
            </small>
          )}
        </div>
      </div>
    </>
  )
}
export function PlaceGuide({ r }: { r: Row }) {
  const { directory } = useAtlas()
  const atlas = useAlmanac().data
  const place =
    atlas &&
    [
      ...(atlas.settlements || []),
      ...atlas.cities.flatMap((c: Row) => c.places),
    ].find((p: Row) => p.href && (sharedIds[r.id] ? p.id === sharedIds[r.id] : p.name === r.name))
  const people: Row[] = directory?.places[foldName(r.name)] || []
  const { data: d, error } = query('reference/places/' + r.id)
  const { loot, rooms, error: lootError } = useLootRooms(d?.zones || [])
  const guide = useRef<HTMLDivElement>(null)
  const [index, set] = useState(0)
  const live=usePosition()
  const player=currentPlayer(live.isError?undefined:live.data)
  const indexEntry=useLocations().data?.entries?.[r.id]
  const active=matchingZone(player,indexEntry,d)
  useEffect(()=>{if(active) set(d.zones.indexOf(active))},[active,d])
  if (!d)
    return <p>{error?.message || 'Indexing game maps and guide pages…'}</p>
  const tomb = r.id.endsWith(':0158BC')
  const story = directory?.placeStories?.[r.id]
  const zones: Row[] = d.zones
  const zone = zones[index] || zones[0]
  const all: Row[] = zones.flatMap((z: Row) => z.points)
  const finds = rooms.reduce((n, room) => n + room.finds.length, 0)
  const danger = all.filter((p: Row) => p.kind === 'Hazard').length
  const bosses = all.filter((p: Row) => p.kind === 'Boss chest').length
  const wiki = d.wiki
  const firstPage = d.prima?.page || story?.pages[0]
  const pages = [
    ...new Set<number>([...(story?.pages || []), ...(d.mentions || [])]),
  ].filter((n) => n !== firstPage && !(tomb && n === 141 && d.prima))
  const address = wiki?.name || d.name
  const unresolved = d.checks.filter((c: Row) => !c.match)
  function jumpTo(selector: string) {
    const target = guide.current?.querySelector<HTMLElement>(selector)
    target?.focus({ preventScroll: true })
    target?.scrollIntoView({ block: 'start' })
  }
  function goMap(i: number) {
    set(i)
    jumpTo('.zoneTabs button:nth-child(' + (i + 1) + ')')
  }
  return (
    <div className="expedition" ref={guide}>
      {place && (
        <a className="link" href={place.href}>
          People &amp; services at {place.name} →
        </a>
      )}
      <div className="overviewBlock">
      <h3 className="sectionGold"><BookOpen size={19}/>Overview</h3>
      <div className="siteBrief">
        <div>
          <div className="eyebrow">
            {wiki?.tags.join(' · ') || 'Field guide'}
          </div>
          {story && (
            <p className="placeLead">
              <Names text={story.blurb} />
            </p>
          )}
          {tomb && !story && (
            <p>
              Find the graveyard northeast of Leyawiin on the east bank of the
              Lower Niben. Look for Nirnroot near the entrance. Use door D to
              descend and C to return for the helmet.
            </p>
          )}
          {d.prima ? (
            <details className="guideNote" open={!story}>
              <summary>Prima field notes · Map entry {d.prima.number}</summary>
              <p>
                <Names text={d.prima.text} />
              </p>
              {d.alias && <small>Possible name variant · {d.prima.name}</small>}
            </details>
          ) : (
            !story && (
              <p>
                {wiki ? 'Indexed in UESP Places. ' : ''}No matching numbered
                Prima entry. Check the map key and linked pages for details.
              </p>
            )
          )}
          {tomb && (
            <p className="tip">
              <b>Amelion’s Debt</b> · Pay 1,000 gold to keep the sword and
              cuirass. Check the ledge after returning from the chamber before
              dropping down.
            </p>
          )}
        </div>
        <div className="sourceLinks">
          {firstPage && (
            <BookButton start={firstPage} end={d.prima?.end || firstPage} />
          )}
          {tomb && d.prima && <BookButton start={141} end={141} />}
          <a
            className="link"
            href={
              story?.title
                ? wikiUrl(story.title)
                : r.world === 'Shivering Isles' || r.world === 'The Fringe'
                  ? 'https://en.uesp.net/wiki/Shivering:' +
                    encodeURIComponent(r.name.replaceAll(' ', '_'))
                  : article(address)
            }
            target="_blank"
            rel="noreferrer"
          >
            UESP · {address.replaceAll('_', ' ')} ↗
          </a>
          {pages.length > 0 && (
            <details>
              <summary>Guide mentions ({pages.length})</summary>
              {pages.map((n) => (
                <BookButton key={n} start={n} end={n} />
              ))}
            </details>
          )}
        </div>
      </div>
      </div>
      {zones.length > 0 && (!!rooms.length || danger>0 || zones.length>1) && (
        <div className="siteFacts interiorNav">
          {!!rooms.length && (
            <button
              className="jumpLoot"
              onClick={() => jumpTo('.lootTitle h3')}
            >
              <PackageOpen />
              <span>
                <strong>Loot by room</strong>
                <small>
                  {[
                    finds
                      ? finds +
                        (finds === 1 ? ' notable find' : ' notable finds')
                      : '',
                    bosses
                      ? bosses +
                        (bosses === 1 ? ' boss container' : ' boss containers')
                      : '',
                  ]
                    .filter(Boolean)
                    .join(' · ')}
                </small>
              </span>
              <ChevronDown />
            </button>
          )}
          <button onClick={() => goMap(index)}>
            <MapIcon />
            <span>
              <strong>Interior maps</strong>
              <small>
                {zones.length} {zones.length === 1 ? 'zone' : 'zones'}
                {danger
                  ? ' · ' + danger + (danger === 1 ? ' hazard' : ' hazards')
                  : ''}
              </small>
            </span>
            <ChevronDown />
          </button>
        </div>
      )}
      {people.length > 0 && (
        <details className="locals">
          <summary>People linked to this place ({people.length})</summary>
          <div className="line wrap">
            {people.map((p) => (
              <PersonLink key={p.id} r={p} label={p.name} />
            ))}
          </div>
          <small>Recorded locations can change during quests.</small>
        </details>
      )}
      {zones.length > 0 && !loot && (
        <small>{lootError?.message || 'Reading interior loot…'}</small>
      )}
      {loot && !!rooms.length && (
        <LocationLoot rooms={rooms} loot={loot} choose={goMap} />
      )}
      {zones.length > 0 && (
        <>
          <h3 className="sectionGold"><MapIcon size={19}/>Interior map <small>{zones.length} {zones.length===1?'zone':'zones'}</small></h3>
          <div className="zoneTabs">
            {zones.map((z: Row, i: number) => (
              <button
                key={z.id}
                aria-pressed={zone === z}
                onClick={() => set(i)}
              >
                {i + 1 + '. '}
                {z.name}
              </button>
            ))}
          </div>
          <Plan
            key={zone.id}
            zone={zone}
            position={active===zone ? player.position : undefined}
            r={r}
            image={d.image && index === 0}
            tomb={tomb}
            showLoot={
              rooms.some((room) => room.index === index)
                ? () => jumpTo('[data-zone="' + index + '"] h4')
                : undefined
            }
          />
        </>
      )}
      {!zones.length && (
        <p>
          No linked interior found. This entry is a reference for the
          surrounding area.
        </p>
      )}
      <details className="checks">
        <summary>
          Cross-checks &amp; checksums
          {d.checks.length
            ? ' · ' +
              (d.checks.length - unresolved.length) +
              ' map facts matched · ' +
              unresolved.length +
              ' for review'
            : ''}
        </summary>
        <LocationChecks r={r} mapHash={d.mapHash} loot={loot}/>
        <StoryEvidence note={story} />
        <p>
          Interior link · {d.zones.length ? d.via : 'No mapped interior'}.
          Matches compare individual facts. A missing marker does not rule out
          loot, leveled contents or scripted events.
        </p>
        {d.checks.map((c: Row, i: number) => (
          <div key={i} className="checkLine">
            <span>{c.field}</span>
            <span>
              {c.match
                ? '✓ ' + c.expected
                : c.expected + ' / ' + c.actual + ' · Review'}
            </span>
          </div>
        ))}
        <div className="hashLine">
          Map SHA-256 <code>{d.mapHash}</code>
        </div>
        <div className="hashLine">
          Compiled notes SHA-256 <code>{d.notesHash}</code>
        </div>
        {loot && (
          <div className="hashLine">
            Interior loot SHA-256 <code>{loot.checksum}</code>
          </div>
        )}
        {zone && (
          <div className="hashLine">
            {zone.name} SHA-256 <code>{d.zoneHashes[zone.id]}</code>
          </div>
        )}
        {d.wikiHash && (
          <div className="hashLine">
            UESP place data SHA-256 <code>{d.wikiHash}</code>
          </div>
        )}
        {wiki &&
          (tomb ? ['Places', 'Amelion_Tomb'] : ['Places']).map((k) => (
            <div key={k} className="hashLine">
              <a
                className="link"
                href={
                  'https://en.uesp.net/w/index.php?title=Oblivion:' +
                  k +
                  '&oldid=' +
                  d.sources[k][0]
                }
                target="_blank"
                rel="noreferrer"
              >
                UESP · {k.replaceAll('_', ' ')} · revision {d.sources[k][0]} ↗
              </a>
              <code>{d.sources[k][1]}</code>
            </div>
          ))}
        {d.prima && (
          <div className="hashLine">
            Prima note SHA-256 <code>{d.prima.sha}</code>
          </div>
        )}
        {wiki && (
          <a
            className="link"
            href={article('Places')}
            target="_blank"
            rel="noreferrer"
          >
            UESP contributors · Places · CC BY-SA 2.5 ↗
          </a>
        )}
      </details>
    </div>
  )
}
export function Directory({ guideId }: { guideId?: string }) {
  const { data, error } = query('reference/directory')
  const { data: loot } = useLoot(true)
  const info = query('reference/fieldbook').data
  const [text, find] = useState(''),
    [filter, set] = useState(''),
    [selected, select] = useState<Row | null | undefined>(undefined)
  const target =
    selected === undefined && guideId?.startsWith('guide-')
      ? data?.find((v: Row) => v.id === guideId)
      : selected
  const { open, remote, directory } = useAtlas()
  const [checking, check] = useState(false),
    [message, report] = useState('')
  async function verify() {
    check(true)
    report('Comparing game files, maps and guide pages with the saved index…')
    try {
      const v = await load('reference/verify', 'POST')
      report(
        v.ok
          ? 'Local checksums match across ' +
              v.zones +
              ' interior records and ' +
              v.places +
              ' guide entries. ' +
              (v.guide ? 'Prima PDF verified. ' : 'No matching Prima PDF. ') +
              (v.picture ? 'Amelion image verified. ' : '') +
              'UESP uses previously reviewed revisions.'
          : 'Review changed sections · ' + v.changed.join(', '),
      )
    } catch (e: any) {
      report(e.message)
    } finally {
      check(false)
    }
  }
  if (!data || !info)
    return <p>{error?.message || 'Reading the location index…'}</p>
  const rows = data
    .map((v: Row) => ({ ...v, ...loot?.directory?.[v.id] }))
    .filter(
      (v: Row) =>
        (!filter ||
          (filter === 'both' && v.wiki && v.page) ||
          (filter === 'shared' &&
            directory?.placeStories?.[v.id]?.matched.length) ||
          (filter === 'missing' &&
            !directory?.placeStories?.[v.id]?.matched.length) ||
          (filter === 'loot' && v.finds.length) ||
          (filter === 'boss' && v.boss) ||
          (filter === 'zones' && v.zones) ||
          (filter === 'review' && v.review) ||
          (filter === 'alias' && v.alias) ||
          (filter === 'extra' && v.id.startsWith('guide-'))) &&
        [v.name, ...v.finds]
          .join(' ')
          .toLowerCase()
          .includes(text.trim().toLowerCase()),
    )
    .sort((a: Row, b: Row) => a.name.localeCompare(b.name))
  return (
    <div className="directory">
      <div className="line wrap split">
        <h2>Location guide</h2>
        {!remote && (
          <div className="line wrap">
            <button className="soft" onClick={verify} disabled={checking}>
              {checking ? 'Verifying…' : 'Verify local files'}
            </button>
            <a href={api + 'reference/audit'} download className="link">
              <Download size={16} />
              Download checksums
            </a>
          </div>
        )}
      </div>
      <p>
        {info.zones} interior zones · {info.wiki} UESP matches · {info.prima}{' '}
        Prima entries · {info.both} in both
      </p>
      <LocationCoverage/>
      {message && <p role="status">{message}</p>}
      {directory?.coverage && (
        <details className="checks">
          <summary>People &amp; location sources</summary>
          <StoryCoverage />
        </details>
      )}
      <div className="line wrap">
        <small>
          {info.agree} matching facts · {info.review} unresolved ·{' '}
          {info.supplemental} additional references
        </small>
        <button
          className="link"
          onClick={() => {
            set('review')
            find('')
          }}
        >
          Review differences
        </button>
      </div>
      <div className="line wrap">
        <input
          type="search"
          placeholder="Find a place or treasure…"
          aria-label="Search locations and loot"
          value={text}
          onChange={(e) => find(e.target.value)}
        />
        <select
          aria-label="Guide coverage"
          value={filter}
          onChange={(e) => set(e.target.value)}
        >
          <option value="">All entries</option>
          <option value="loot">Notable loot</option>
          {loot && <option value="boss">Boss containers</option>}
          <option value="zones">Interior maps</option>
          <option value="both">Both sources</option>
          {directory?.coverage && (
            <>
              <option value="shared">Shared background details</option>
              <option value="missing">No shared background detail</option>
            </>
          )}
          <option value="review">Needs review</option>
          <option value="alias">Name variants</option>
          <option value="extra">Additional references</option>
        </select>
        <small>{rows.length} results</small>
      </div>
      <p>
        <small>
          Additional references have no tracked world pin. Map checksums cover
          game paths and placements. Source text hashes record the UESP
          revisions reviewed and your local guide pages.
        </small>
      </p>
      <div className="card list">
        {rows.map((v: Row) => (
          <button
            className="directoryRow"
            key={v.id}
            onClick={() =>
              v.id.startsWith('guide-')
                ? select(v)
                : open({ ...v, type: 'locations' })
            }
          >
            <span>
              <strong>{v.name}</strong>
              <small>
                {[...new Set(v.finds)].slice(0, 4).join(' · ') || 'Field notes'}
              </small>
            </span>
            <span>
              {v.zones ? v.zones + (v.zones === 1 ? ' zone' : ' zones') : '—'}
            </span>
            <span>
              {v.wiki ? 'UESP' : ''} {v.page ? 'p. ' + v.page : ''}
              {v.alias ? ' · Variant' : ''}
              {v.review ? ' · Review' : ''}
            </span>
            <ChevronRight size={16} />
          </button>
        ))}
      </div>
      {target && (
        <Modal label={target.name} close={() => select(null)}>
          <LocationBanner r={target} close={()=>select(null)}/>
          <PlaceGuide r={target} />
        </Modal>
      )}
    </div>
  )
}

export function LiveInterior({player,leave}:{player:Row;leave:()=>void}){
  const {cid}=useAtlas()
  const index=useLocations()
  const id=useMemo(()=>Object.keys(index.data?.entries || {}).find(k=>index.data!.entries[k].zoneHashes[player.cell]),[index.data,player.cell])
  const entry=id && index.data?.entries[id]
  const detail=query('reference/places/'+id,!!id)
  const tracked=!!id && id.startsWith('classic:')
  const location=query('locations/'+id+'?character_id='+cid,tracked)
  const zone=matchingZone(player,entry,detail.data)
  const place=tracked?location.data:{id,name:entry?.name}
  const {loot,rooms}=useLootRooms(zone?[zone]:[])
  const pane=useRef<HTMLDivElement>(null)
  useEffect(()=>{if(pane.current) pane.current.scrollTop=0},[player.cell])
  return <div className="liveInterior expedition" ref={pane}>
    <div className="line split wrap"><strong>{entry?.name || 'Interior'} · {player.cell.split(':').at(-1)}</strong>
      <button className="soft" onClick={leave}>View world map</button>
    </div>
    {zone && place ? <Plan key={zone.id} zone={zone} r={place} image={false}
      tomb={!!id?.endsWith(':0158BC')} position={player.position}
      showLoot={rooms.length?()=>pane.current?.querySelector<HTMLElement>('.lootTitle h3')?.focus():undefined}/> :
      <p>{index.isLoading || detail.isLoading || location.isLoading ? 'Checking interior map…':
        'No matching checked floor plan. Outdoor tracking is paused.'}</p>}
    {zone && place && loot && rooms.length>0 && <LocationLoot key={zone.id} rooms={rooms} loot={loot} choose={()=>{if(pane.current) pane.current.scrollTop=0}}/>}
  </div>
}
