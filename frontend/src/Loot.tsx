import { useEffect, useRef, useState } from 'react'
import { createPortal } from 'react-dom'
import { useQuery } from '@tanstack/react-query'
import { ChevronRight, MapPin, Coins, PackageOpen, Search } from 'lucide-react'
import { Detail, Modal } from './Journal'
import { Row, api, useAtlas, fmt, query, param } from './data'
import { Names, supplement, foldName } from './Directory'
import { Skin } from './Theme'

export function useLoot(enabled: boolean) {
  const { manifest } = useAtlas()
  return useQuery<Row>({
    queryKey: ['reference/loot', manifest.snapshot_id],
    queryFn: () => supplement('loot', manifest.snapshot_id),
    enabled,
    staleTime: Infinity,
  })
}

function Find({
  item,
  extra = '',
  view,
}: {
  item: Row
  extra?: string
  view: (r: Row) => void
}) {
  const value = item.price > 0 && (
    <>
      {fmt(item.price)} <Coins size={14} aria-label="gold" />
    </>
  )
  return (
    <div className="lootItem">
      {item.link ? (
        <>
          <a
            className="lootLink"
            href={'#items/' + encodeURIComponent(item.link)}
            aria-label={item.name}
            aria-haspopup="dialog"
            onClick={(event) => {
              if (
                event.ctrlKey ||
                event.metaKey ||
                event.shiftKey ||
                event.altKey ||
                event.button !== 0
              )
                return
              event.preventDefault()
              view(item)
            }}
          >
            <img src={api + 'art/icon/' + item.link} alt="" loading="lazy" />
            <span>
              <strong>{item.name}</strong>
              {item.count > 1 && <b> × {item.count}</b>}
              {extra && <small>{extra}</small>}
            </span>
          </a>
          <button
            className="link"
            aria-label={'View ' + item.name}
            title="Item guide · base value"
            aria-haspopup="dialog"
            onClick={() => view(item)}
          >
            {value || 'Details'}
            <ChevronRight size={15} />
          </button>
        </>
      ) : (
        <>
          <span>
            <Names text={item.name} />
            {item.count > 1 && <b> × {item.count}</b>}
            {extra && <small>{extra}</small>}
          </span>
          {value && <small>{value}</small>}
        </>
      )}
    </div>
  )
}

function LootBrowser({
  rows,
  title,
  close,
  view,
}: {
  rows: Row[]
  title: string
  close: () => void
  view: (r: Row) => void
}) {
  const [text, find] = useState(''),
    [tier, atLevel] = useState(''),
    [group, filter] = useState(''),
    [limit, more] = useState(30),
    [sort, order] = useState('Value')
  const results = rows
    .filter(
      (r) =>
        (!group || r.group === group) &&
        (!tier ||
          r.spans.some(
            ([lo, hi]: number[]) => lo <= Number(tier) && Number(tier) <= hi,
          )) &&
        foldName(r.name + ' ' + r.group).includes(foldName(text)),
    )
    .sort(
      (a, b) =>
        (sort === 'Value'
          ? b.price - a.price
          : sort === 'Level'
            ? a.level - b.level
            : 0) || a.name.localeCompare(b.name),
    )
  return (
    <Modal label="Possible boss loot" close={close}>
      <div className="lootBrowser">
        <div className="eyebrow">{title}</div>
        <h2>Possible boss loot</h2>
        <p>
          Choose a list level to see which entries can roll. The game can adjust
          the level, and each roll is random.
        </p>
        <div className="line wrap">
          <label className="lootLevel">
            List level{' '}
            <input
              type="number"
              aria-label="List level"
              placeholder="All"
              min={1}
              max={65535}
              value={tier}
              onChange={(e) => {
                atLevel(e.target.value)
                more(30)
              }}
            />
          </label>
          <div className="searchbox">
            <Search size={17} />
            <input
              type="search"
              aria-label="Find possible loot"
              value={text}
              placeholder="Find an item…"
              onChange={(e) => {
                find(e.target.value)
                more(30)
              }}
            />
          </div>
          <select
            aria-label="Loot category"
            value={group}
            onChange={(e) => {
              filter(e.target.value)
              more(30)
            }}
          >
            <option value="">All categories</option>
            {Array.from(new Set(rows.map((r) => r.group)))
              .sort()
              .map((s) => (
                <option key={s}>{s}</option>
              ))}
          </select>
          <select
            aria-label="Sort possible loot"
            value={sort}
            onChange={(e) => order(e.target.value)}
          >
            {['Value', 'Level', 'Name'].map((s) => (
              <option key={s} value={s}>
                Sort by {s.toLowerCase()}
              </option>
            ))}
          </select>
        </div>
        <div className="line split">
          <strong>{fmt(results.length)} possible entries</strong>
          <small>Base value · gold</small>
        </div>
        {results.slice(0, limit).map((item) => (
          <Find
            key={item.id}
            item={item}
            extra={item.group + ' · ' + item.range}
            view={view}
          />
        ))}
        {results.length > limit && (
          <button className="soft" onClick={() => more(limit + 30)}>
            Show more
          </button>
        )}
      </div>
    </Modal>
  )
}

function Chest({
  p,
  pool,
  items,
  view,
}: {
  p: Row
  pool: Row
  items: Row
  view: (r: Row) => void
}) {
  const [browse, show] = useState(false)
  const title =
    'Boss ' + p.name.toLowerCase() + (p.letter ? ' · ' + p.letter : '')
  const rows: Row[] = Object.entries(pool.possible)
    .map(([id, level]) => {
      const spans = pool.limited?.[id] || [[level, 65535]]
      const range =
        'List level ' +
        spans
          .map(([lo, hi]: number[]) =>
            hi === 65535 ? lo + '+' : lo === hi ? String(lo) : lo + '–' + hi,
          )
          .join(', ')
      return { ...items[id], level, id, spans, range }
    })
    .sort((a: Row, b: Row) => b.price - a.price || a.name.localeCompare(b.name))
  const groups = Array.from(new Set(rows.map((r) => r.group)))
  const early = rows.filter((r) => r.level <= 5)
  const examples: Row[] = []
  for (const r of [
    ...early.slice(0, 1),
    ...early.filter((r) => r.group !== early[0]?.group).slice(0, 1),
    ...rows,
  ]) {
    if (!examples.some((other) => other.group === r.group)) examples.push(r)
    if (examples.length === 4) break
  }
  return (
    <div className="bossLoot">
      <h5>
        <PackageOpen size={18} />
        {title}
        {p.locked ? ' · Locked' : ''}
        {p.conditional ? ' · Conditional' : ''}
      </h5>
      {Object.keys(pool.fixed).length > 0 && (
        <>
          <small>Recorded contents</small>
          {Object.entries(pool.fixed).map(([id, count]) => (
            <Find key={id} item={{ ...items[id], count }} view={view} />
          ))}
        </>
      )}
      {rows.length > 0 && (
        <>
          <small>Possible rolls · {groups.join(' · ')}</small>
          <div className="lootColumns">
            {examples.map((item) => (
              <Find key={item.id} item={item} extra={item.range} view={view} />
            ))}
          </div>
          <button
            className="soft browseLoot"
            aria-haspopup="dialog"
            onClick={() => show(true)}
          >
            Browse {fmt(rows.length)} possible{' '}
            {rows.length === 1 ? 'drop' : 'drops'} <ChevronRight size={16} />
          </button>
        </>
      )}
      {!rows.length && !Object.keys(pool.fixed).length && (
        <small>No readable contents. Scripts can change this container.</small>
      )}
      {browse && (
        <LootBrowser
          rows={rows}
          title={title}
          close={() => show(false)}
          view={view}
        />
      )}
    </div>
  )
}
function groupFinds(rows: Row[]) {
  const grouped = new Map<string, Row>()
  for (const row of rows) {
    const k = [row.item, row.box, row.conditional].join('|')
    const prev = grouped.get(k)
    if (prev) prev.count += row.count
    else grouped.set(k, { ...row })
  }
  return [...grouped.values()].sort(
    (a, b) =>
      Number(!!b.kind) - Number(!!a.kind) ||
      b.price - a.price ||
      a.name.localeCompare(b.name),
  )
}
function Valuables({ finds, view }: { finds: Row[]; view: (r: Row) => void }) {
  const [expanded, show] = useState(false)
  return (
    <div className="placedLoot">
      <h5>
        Notable finds <small>{finds.length}</small>
      </h5>
      <div className="lootColumns">
        {(expanded ? finds : finds.slice(0, 6)).map((item) => (
          <Find
            key={item.ref + item.item}
            item={item}
            extra={[
              item.kind || item.group,
              item.box ? 'In ' + item.box : '',
              item.conditional ? 'Conditional' : '',
            ]
              .filter(Boolean)
              .join(' · ')}
            view={view}
          />
        ))}
      </div>
      {finds.length > 6 && (
        <button className="link" onClick={() => show(!expanded)}>
          {expanded
            ? 'Show fewer'
            : 'Show ' + (finds.length - 6) + ' more finds'}
        </button>
      )}
    </div>
  )
}
export function useLootRooms(zones: Row[]) {
  const { cid } = useAtlas()
  const { data: loot, error } = useLoot(!!zones.length)
  // A plant marker records its placement. The guide entry is its harvested ingredient.
  const hasNirnroot = zones.some((z) =>
    z.points.some((p: Row) => p.kind === 'Nirnroot'),
  )
  const { data: ingredients } = query(
    'items?' +
      param({
        character_id: cid,
        category: 'Ingredients',
        source: 'oblivion.esm',
        q: 'Nirnroot',
      }),
    hasNirnroot,
  )
  const nirnroot = ingredients?.rows.find((r: Row) => r.name === 'Nirnroot')
  const rooms = loot
    ? zones
        .map((zone, index) => {
          const chests: Row[] = zone.points.filter((p: Row) => loot.refs[p.id])
          const fixed: Row[] = (loot.finds[zone.id] || []).map((r: Row) => ({
            ...r,
            ...loot.items[r.item],
          }))
          for (const p of zone.points) {
            if (p.kind === 'Nirnroot')
              fixed.push({
                ...p,
                name: 'Nirnroot',
                kind: 'Ingredient',
                count: 1,
                item: nirnroot?.id || p.id,
                ref: p.id,
                link: nirnroot?.id,
              })
          }
          return { zone, index, chests, finds: groupFinds(fixed) }
        })
        .filter((room) => room.chests.length || room.finds.length)
    : []
  return { loot, rooms, error }
}

export function LocationLoot({
  rooms,
  loot,
  choose,
}: {
  rooms: ReturnType<typeof useLootRooms>['rooms']
  loot: Row
  choose: (i: number) => void
}) {
  const [item, setItem] = useState<Row | null>(null)
  const trigger = useRef<HTMLElement | null>(null)
  function view(next: Row) {
    trigger.current =
      document.activeElement instanceof HTMLElement
        ? document.activeElement
        : null
    setItem(next)
  }
  useEffect(() => {
    if (!item && trigger.current) {
      trigger.current.focus({ preventScroll: true })
      trigger.current = null
    }
  }, [item])
  return (
    <div className="locationLoot">
      <div className="lootTitle">
        <Skin name="satchel" fallback={<PackageOpen />} />
        <h3 tabIndex={-1}>Loot by room</h3>
        <small>Base value per item · gold</small>
      </div>
      {rooms.map(({ zone, index, finds, chests }) => (
        <div key={zone.id} data-zone={index} className="lootZone">
          <div className="lootRoomHeading">
            <h4 tabIndex={-1}>{zone.name}</h4>
            <button
              className="link roomJump"
              aria-label={'View map of ' + zone.name}
              onClick={() => choose(index)}
            >
              <MapPin size={15} />
              View map
              <ChevronRight size={15} />
            </button>
          </div>
          {!!finds.length && <Valuables finds={finds} view={view} />}
          {chests.map((p: Row) => (
            <Chest
              key={p.id}
              p={p}
              pool={loot.pools[loot.refs[p.id]]}
              items={loot.items}
              view={view}
            />
          ))}
        </div>
      ))}
      <small>
        Boss loot varies by level and roll. Finds include placed items, fixed
        container contents and valuables worth 100 gold or more. Quests and
        scripts can change what appears.
      </small>
      {/* The item sheet's parchment styling should only affect its own dialog. */}
      {item &&
        createPortal(
          <Detail
            target={{ id: item.link, type: 'items' }}
            close={() => setItem(null)}
          />,
          document.body,
        )}
    </div>
  )
}
