import { useState, useEffect } from 'react'
import { RefreshCw, Heart, Flame, Zap, Shield, ChevronDown } from 'lucide-react'
import { Modal } from './Journal'
import { client, load, Row, useAtlas, percent, pretty } from './data'
import './steam.css'

const when = (date: string) =>
  new Date(date).toLocaleString(undefined, {
    dateStyle: 'medium',
    timeStyle: 'short',
  })
const lines = [
  'Main Quest',
  'Fighters Guild',
  'Mages Guild',
  'Thieves Guild',
  'Dark Brotherhood',
  'Arena',
  'Daedric Quests',
  'Shivering Isles',
  'Knights of the Nine',
  'Official Add-ons',
  'Master Training',
  'Homes',
]

function Reserves({ s }: { s: Row }) {
  return (
    <div className="saveVitals">
      {(
        [
          ['Health', Heart, '#f6907f'],
          ['Magicka', Zap, '#88cbff'],
          ['Stamina', Shield, '#a9d992'],
          ['Gates shut', Flame, '#f7bf77'],
        ] as const
      ).map(([label, Icon, color], i) => (
        <span key={label}>
          <Icon color={color} size={17} aria-hidden="true" />
          <span>
            {i === 3 ? label : 'Max ' + label.toLowerCase()}
            <b>{s[['health', 'magicka', 'stamina', 'gates'][i]] ?? '—'}</b>
          </span>
        </span>
      ))}
    </div>
  )
}

export function JournalStats() {
  const { summary } = useAtlas()
  const { character: c, groups, cleared } = summary
  const s = c.steam
  return (
    <>
      {s && (
        <div className="saveReadout">
          <Reserves s={s} />
          <small>
            Classic · Level {s.level} base stats · {when(s.saved)}
          </small>
        </div>
      )}
      <details className="saveLines">
        <summary>
          <ChevronDown size={16} />
          Questlines <span>·</span> {cleared}{' '}
          {cleared === 1 ? 'location' : 'locations'} cleared{' '}
          {s?.explored != null && ' · ' + s.explored + ' explored in game'}
        </summary>
        <div>
          {lines.map((line) => {
            const g = groups.quests?.find((v: Row) => v.name === line)
            return (
              g && (
                <a key={line} href={'#quests/' + encodeURIComponent(line)}>
                  <span>{line}</span>
                  <small>
                    {g.done} / {g.total}
                  </small>
                  <b>{percent(g.done, g.total)}</b>
                </a>
              )
            )
          })}
        </div>
      </details>
    </>
  )
}

export function SteamButton() {
  const { remote, summary } = useAtlas()
  const [show, setShow] = useState(false)
  if (remote) return null
  return (
    <>
      <button
        type="button"
        className="soft steamTrigger"
        onClick={() => setShow(true)}
      >
        <RefreshCw size={15} />
        Steam sync
      </button>
      {show && (
        <SteamDialog key={summary.character.id} close={() => setShow(false)} />
      )}
    </>
  )
}

function SteamDialog({ close }: { close: () => void }) {
  const { summary, notify } = useAtlas()
  const c = summary.character
  const [slots, setSlots] = useState<Row[]>([]),
    [id, pick] = useState(''),
    [result, set] = useState<Row | null>(null)
  const [error, fail] = useState(''),
    [scan, rescan] = useState(0),
    [working, busy] = useState(false)
  const [clear, mark] = useState<string[]>([]),
    [link, confirm] = useState(false)
  useEffect(() => {
    let live = true
    load('steam/saves')
      .then((rows: Row[]) => {
        if (!live) return
        setSlots(rows)
        if (!rows.length) {
          fail('No Classic .ess saves found. Save your game, then scan again.')
          return
        }
        pick(
          (rows.find((r) => r.name === (c.steam?.name || c.name)) || rows[0])
            .id,
        )
      })
      .catch((e) => live && fail(e.message))
    return () => {
      live = false
    }
  }, [scan, c.id])
  useEffect(() => {
    if (!id) return
    let live = true
    load('steam/preview/' + c.id + '/' + id)
      .then((r) => live && set(r))
      .catch((e) => live && fail(e.message))
    return () => {
      live = false
    }
  }, [id, c.id])
  function reset(value: string) {
    set(null)
    fail('')
    pick(value)
    mark([])
    confirm(false)
    if (!value) {
      setSlots([])
      rescan((v) => v + 1)
    }
  }
  async function save() {
    if (!result || working) return
    busy(true)
    try {
      const r = await load('characters/' + c.id + '/steam', 'POST', {
        save: id,
        preview: result.preview,
        cleared: clear,
        confirm_link: link,
      })
      await client.invalidateQueries()
      notify('Steam sync complete · ' + r.changed + ' journal entries updated')
      close()
    } catch (e: any) {
      fail(e.message)
      busy(false)
    }
  }
  const s = result?.player
  const items: Row[] = result?.items || []
  const quests = items.filter((v) => v.type === 'quests'),
    locations = items.filter((v) => v.type === 'locations')
  const completed = quests.filter((v) => v.finished).length
  const dungeons = locations
    .filter((v) => v.evidence)
    .sort(
      (a, b) =>
        b.evidence.bosses - a.evidence.bosses ||
        b.evidence.rooms.length - a.evidence.rooms.length,
    )
  const changes = items.filter((v) => v.changed || clear.includes(v.id)).length
  return (
    <Modal close={() => !working && close()} label="Steam sync">
      <div className="saveReview">
        <div className="eyebrow">Steam · Oblivion Classic</div>
        <h2>Sync to {c.name}</h2>
        <div className="slotRow">
          <select
            aria-label="Game save"
            value={id}
            disabled={working || !slots.length}
            onChange={(e) => reset(e.target.value)}
          >
            {slots.map((v, i) => (
              <option key={v.id} value={v.id}>
                {i === 0 ? 'Latest · ' : ''}
                {v.name} · {v.kind} · {when(v.saved)}
              </option>
            ))}
          </select>
          <button className="soft" disabled={working} onClick={() => reset('')}>
            <RefreshCw size={14} />
            Scan again
          </button>
        </div>
        {error && <p role="alert">{error}</p>}
        {!result && !error && <p role="status">Reading local saves…</p>}
        {result && (
          <>
            <div className="saveOrigin">
              <strong>{s.name}</strong>
              <span>
                {[s.race, s.sign, s.location].filter(Boolean).join(' · ')}
              </span>
              <b>
                Level {c.level} → {s.level}
              </b>
            </div>
            <small>Saved {when(s.saved)}</small>
            <Reserves s={s} />
            <p>
              Base maximums at level {s.level} exclude equipment and temporary
              effects. Stamina is called Fatigue in Classic.
            </p>
            <details>
              <summary>
                Quests · {completed} completed · {quests.length - completed} in
                progress
              </summary>
              {[...new Set(quests.map((v) => v.category))].map((cat) => (
                <div key={cat}>
                  <h4>{cat}</h4>
                  {quests
                    .filter((v) => v.category === cat)
                    .map((v) => (
                      <div className="saveEntry" key={v.id}>
                        <span>{v.name}</span>
                        <small>
                          {v.stages} {v.stages === 1 ? 'stage' : 'stages'} ·{' '}
                          {v.changed ? pretty(v.status) : 'Unchanged'}
                        </small>
                      </div>
                    ))}
                </div>
              ))}
            </details>
            <details>
              <summary>
                Locations · {locations.length} unlocked{' '}
                {s.explored != null
                  ? ' · ' + s.explored + ' explored in game'
                  : ''}
              </summary>
              <p>
                Atlas counts matched fast-travel markers. The game keeps a
                separate exploration counter. Rumour-only markers stay
                unchecked.
              </p>
              {locations.map((v) => (
                <div key={v.id} className="saveEntry">
                  <span>{v.name}</span>
                  <small>{v.changed ? 'Discovered' : 'Already recorded'}</small>
                </div>
              ))}
            </details>
            {!!dungeons.length && (
              <details>
                <summary>
                  Review dungeon clears · {clear.length} selected
                </summary>
                <p>
                  Classic has no reliable cleared flag. Check the dungeons you
                  finished. Room changes and boss chest activity are clues and
                  may reset.
                </p>
                {dungeons.map(({ id: key, name, evidence: e, cleared }) => (
                  <label key={key}>
                    <input
                      type="checkbox"
                      disabled={working || cleared}
                      checked={cleared || clear.includes(key)}
                      onChange={(ev) =>
                        mark(
                          ev.target.checked
                            ? [...clear, key]
                            : clear.filter((k) => k !== key),
                        )
                      }
                    />
                    <span>
                      {name}
                      <small>
                        {cleared
                          ? 'Already cleared'
                          : e.rooms.length || e.bosses
                            ? [
                                e.rooms.join(', '),
                                e.bosses
                                  ? e.bosses + ' boss containers changed'
                                  : '',
                              ]
                                .filter(Boolean)
                                .join(' · ')
                            : 'No recorded interior changes'}
                      </small>
                    </span>
                  </label>
                ))}
              </details>
            )}
            {(result.skippedQuests > 0 || result.skippedMarkers > 0) && (
              <small>
                Outside the catalog · {result.skippedQuests} quest{' '}
                {result.skippedQuests === 1 ? 'record' : 'records'} ·{' '}
                {result.skippedMarkers}{' '}
                {result.skippedMarkers === 1 ? 'marker' : 'markers'} skipped
              </small>
            )}
            <p>
              Atlas backs up your journals before merging progress. Your name,
              build, notes and existing completions stay intact. Game files are
              read only.
            </p>
            {!result.linked && (
              <label className="saveLink">
                <input
                  type="checkbox"
                  checked={link}
                  disabled={working}
                  onChange={(e) => confirm(e.target.checked)}
                />
                <span>
                  Link <b>{s.name}</b> to <b>{c.name}</b> for this and future
                  syncs.
                </span>
              </label>
            )}
            <div className="saveActions">
              <button className="soft" disabled={working} onClick={close}>
                Cancel
              </button>
              <button
                className="primary"
                disabled={working || !!error || (!result.linked && !link)}
                onClick={save}
              >
                {working
                  ? 'Syncing…'
                  : 'Sync character · ' + changes + ' entries'}
              </button>
            </div>
          </>
        )}
      </div>
    </Modal>
  )
}
