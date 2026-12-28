import { useState, useEffect } from 'react'
import { RefreshCw, Heart, Flame, Zap, Shield, ChevronDown, CloudDownload } from 'lucide-react'
import { JournalImage, Meter, Modal } from './Journal'
import { api, client, load, Row, useAtlas, percent, pretty } from './data'
import { artifactArt, artifacts } from './artifacts'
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
const skillIconName = (name: string) =>
  name === 'Hand to Hand' ? 'HandToHand' : name.replaceAll(' ', '')
export const skillIcon = (name: string) =>
  'https://en.uesp.net/wiki/Special:FilePath/OB-icon-skill-' +
  encodeURIComponent(skillIconName(name)) +
  '.png'
export const skillPerks: Record<string, string[]> = {
  Acrobatics: ['Attack while jumping or falling', 'Dodge and roll abilities', '50% less fatigue loss when jumping', 'Water jumping'],
  Alchemy: ['Use only 1 effect', 'Use 2 effects', 'Use 3 effects', 'Use 4 effects', 'Create single-ingredient potions'],
  Alteration: ['Cast Novice spells', 'Cast Apprentice spells', 'Cast Journeyman spells', 'Cast Expert spells', 'Cast Master spells'],
  Armorer: ['Hammers last twice as long', 'Repair magic items', 'Repair to 125% condition', 'One hammer lasts forever'],
  Athletics: ['Regenerate fatigue 25% faster when running', 'Regenerate fatigue 50% faster when running', 'Regenerate fatigue 75% faster when running', 'No running penalty to fatigue regeneration'],
  Blade: ['Basic power attack', 'Standing power attack', 'Side power attacks; chance to disarm', 'Backwards power attack; chance of knockdown', 'Forwards power attack; chance of paralysis'],
  Block: ['No fatigue loss when blocking', 'Weapons and shields are not damaged; enemies may recoil'],
  Blunt: ['Basic power attack', 'Standing power attack', 'Side power attacks; chance to disarm', 'Backwards power attack; chance of knockdown', 'Forwards power attack; chance of paralysis'],
  Conjuration: ['Cast Novice spells', 'Cast Apprentice spells', 'Cast Journeyman spells', 'Cast Expert spells', 'Cast Master spells'],
  Destruction: ['Cast Novice spells', 'Cast Apprentice spells', 'Cast Journeyman spells', 'Cast Expert spells', 'Cast Master spells'],
  'Hand to Hand': ['Basic power attack', 'Standing power attack', 'Side power attacks; chance to disarm and damage normal-weapon-immune creatures', 'Backwards power attack; chance of knockdown and blocking knockback', 'Forwards power attack; chance of paralysis, knockback and disarm when blocking'],
  'Heavy Armor': ['Armor degrades at 150%', 'Armor degrades at 100%', 'Armor degrades at 50%', 'Armor encumbers only 50%', 'Armor does not affect encumbrance'],
  Illusion: ['Cast Novice spells', 'Cast Apprentice spells', 'Cast Journeyman spells', 'Cast Expert spells', 'Cast Master spells'],
  'Light Armor': ['Armor degrades at 150%', 'Armor degrades at 100%', 'Armor degrades at 50%', 'Armor does not affect encumbrance', 'Armor rating increases 50% when wearing only light armor'],
  Marksman: ['No fatigue loss when drawing a bow', 'Zoom ability', 'Chance of knockdown', 'Chance of paralysis'],
  Mercantile: ['Prices are not reduced for damaged items', 'Merchants buy anything', 'Invest in a shop to increase its gold by 500', 'Merchants have 500 more gold; buy and sell at base cost'],
  Mysticism: ['Cast Novice spells', 'Cast Apprentice spells', 'Cast Journeyman spells', 'Cast Expert spells', 'Cast Master spells'],
  Restoration: ['Cast Novice spells', 'Cast Apprentice spells', 'Cast Journeyman spells', 'Cast Expert spells', 'Cast Master spells'],
  Security: ['Up to 4 tumblers fall on a mis-pick', 'Up to 3 tumblers fall on a mis-pick', 'Up to 2 tumblers fall on a mis-pick', 'Only 1 tumbler falls on a mis-pick', 'No tumblers fall on a mis-pick'],
  Sneak: ['Sneak attacks deal 4× melee or 2× ranged damage', 'Sneak attacks deal 6× melee or 3× ranged damage', 'No footwear sneak penalty', 'No running sneak penalty', 'Armor rating is ignored for sneak attacks'],
  Speechcraft: ['One free wheel rotation', 'Disposition falls 50% slower', 'Hate It loss drops from 150% to 100%', 'Bribes cost half as much'],
}
const weaponSkills = new Set(['Blade', 'Blunt', 'Hand to Hand', 'Marksman'])
export function ArtifactTracker() {
  const { cid } = useAtlas()
  const storageKey = 'atlas-artifacts-v1-' + cid
  const [checked, setChecked] = useState<Record<string, boolean>>(() => {
    try { return JSON.parse(localStorage.getItem(storageKey) || '{}') } catch { return {} }
  })
  useEffect(() => {
    try { setChecked(JSON.parse(localStorage.getItem(storageKey) || '{}')) } catch { setChecked({}) }
  }, [storageKey])
  const toggle = (id: string) => setChecked((old) => {
    const next = { ...old, [id]: !old[id] }
    localStorage.setItem(storageKey, JSON.stringify(next))
    return next
  })
  const count = artifacts.filter(([, id]) => checked[id]).length
  return <section className="artifactTracker" aria-label="Artifact tracker">
    <div className="artifactHeading"><div><span className="eyebrow">Unique collection</span><h2>Artifact tracker</h2></div><strong>{count} / {artifacts.length}</strong></div>
    <p>Track the fifteen classic artifacts and open each exact FormID in the Item guide.</p>
    <div className="artifactGrid">{artifacts.map(([name, id, category, editor]) => <label className={checked[id] ? 'artifactCard checked' : 'artifactCard'} key={id}>
      <input type="checkbox" checked={!!checked[id]} onChange={() => toggle(id)} aria-label={'Mark ' + name + ' collected'} />
      <span><a href={'#items/' + encodeURIComponent(id)}><img className="artifactImage" src={artifactArt(name)} alt={name + ' artwork'} onError={(e) => { e.currentTarget.onerror = null; e.currentTarget.src = api + 'art/icon/' + id }} /><strong>{name}</strong><small>{category} · {editor}</small><code>{id}</code></a></span>
    </label>)}</div>
  </section>
}

export function Reserves({ s, journal = false }: { s: Row; journal?: boolean }) {
  return (
    <div className={journal ? "saveVitals journalVitals" : "saveVitals"}>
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

export function JournalStats({ skills = false }: { skills?: boolean }) {
  const { summary } = useAtlas()
  const { character: c, groups, cleared } = summary
  const s = c.steam
  return (
    <>
      {skills && !s && <p>Sync a Classic save to see your character’s skills and stats.</p>}
      {skills && s && (
        <div className="saveReadout">
          <div className="characterNumbers" aria-label="Current character stats">
            {[
              ['Level', s.level],
              ['Strength', s.strength],
              ['Health', s.health],
              ['Magicka', s.magicka],
              ['Stamina', s.stamina],
              ['Luck', s.magic?.luck],
            ].map(([label, value]) => (
              <span key={String(label)}><small>{label}</small><b>{value ?? '—'}</b></span>
            ))}
          </div>
          {s.magic?.skills && (
            <div className="characterSkills" aria-label="Current skills">
              {(() => {
                const all = Object.keys(s.magic.skills)
                const g = summary.skillGroups
                const names = [...(g?.major || []), ...(g?.minor || [])]
                const valid = g?.checksum === s.checksum && g?.major?.length === 7 && g?.minor?.length === 14 &&
                  new Set(names).size === 21 && all.length === 21 && names.every(n => Number.isInteger(s.magic.skills[n]))
                const render = (title: string, names: string[]) => names.length ? <section className="skillGroup" key={title}><h4>{title}</h4><div>{names.map(name => <span className="skillBadge" key={name}><img className="skillEmblem" src={skillIcon(name)} alt={name + ' skill emblem'} /><a className="skillLink" href={'#skills/' + encodeURIComponent(name)}>{name}</a><b>{s.magic.skills[name]}</b><em className="skillRole">{weaponSkills.has(name) ? 'Weapon skill' : 'Skill perks'}</em><a className="skillDetail" href={'#skills/' + encodeURIComponent(name)}>View perks →</a></span>)}</div></section> : null
                if (!valid) return <>{render('Current skills', all)}<small>Class unavailable. Sync a Classic save to verify major and minor skills.</small></>
                return <>
                  {render('Major skills', g.major)}
                  {render('Minor skills', g.minor)}
                  <details className="skillChecks">
                    <summary>{g.name} &middot; {g.sources.length === 1 ? 'Class verified against synced save' : 'Class inferred from two matching saves'} &middot; 7 major / 14 minor</summary>
                    {g.sources.length === 2 && <p>Both neighboring saves agree on the class. Values come from your journal. Sync a current save to verify directly.</p>}
                    <small style={{overflowWrap:'anywhere'}}>Journal save SHA-256 {g.checksum}<br/>Skill data SHA-256 {g.digest}
                      {g.sources.length === 2 && g.sources.map((hash:string)=><span key={hash}><br/>Supporting save SHA-256 {hash}</span>)}
                    </small>
                  </details>
                </>
              })()}
            </div>
          )}
          <small>
            Classic · Level {s.level} base stats · {when(s.saved)}
          </small>
        </div>
      )}
      {!skills && <details className="saveLines" open>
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
                <a key={line} href={'#quests/' + encodeURIComponent(line)} className="saveQuestline">
                  <JournalImage name={line} />
                  <span><strong>{line}</strong><small>{g.done} / {g.total}</small><Meter n={g.done} d={g.total} /></span>
                  <b>{percent(g.done, g.total)}</b>
                </a>
              )
            )
          })}
        </div>
      </details>}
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
        className="steamTrigger"
        onClick={() => setShow(true)}
      >
        <span className="steamOrb"><CloudDownload size={18} /></span>
        <span className="steamButtonText"><strong>Sync from Steam</strong><small>Classic save</small></span>
        <RefreshCw className="steamRefresh" size={14} />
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
            {s.magic && (
              <details>
                <summary>Magic skills · {s.magic.spells?.length ?? 'Unknown'} known records</summary>
                <p>Luck {s.magic.luck ?? 'unknown'}. Base skills are used for spell cost estimates.</p>
                <div className="line wrap">
                  {['Alteration', 'Conjuration', 'Destruction', 'Illusion', 'Mysticism', 'Restoration'].map((name) => (
                    <span key={name}>{name} · {s.magic.skills?.[name] ?? '—'}</span>
                  ))}
                </div>
              </details>
            )}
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
