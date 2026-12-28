import { LocationBanner } from './LocationBanner'
import { Names, personHits, foldName, supplement } from './Directory'
import { useQuery } from '@tanstack/react-query'
import { useBestiary } from './Bestiary'
import { PlaceGuide } from './PlaceGuide'
import { cities, useAlmanac } from './Almanac'
import {
  useQuestIndex,
  useQuestProgress,
  HallNav,
  cityRows,
  QuestDownload,
} from './QuestIndex'
import { useEffect, useState, useRef, ReactNode, CSSProperties } from 'react'
import {
  Check,
  ChevronRight,
  ChevronLeft,
  Search,
  Star,
  X,
  ArrowUpRight,
  Link2,
  MapPin,
  BookOpen,
} from 'lucide-react'
import {
  api,
  Row,
  labels,
  pages,
  verbs,
  useAtlas,
  param,
  query,
  pretty,
  fmt,
  tabs,
  choose,
  classicWeaponDamage,
} from './data'
import { artifactArt, artifactById } from './artifacts'
export function Meter({ n, d }: { n: number; d: number }) {
  return (
    <div
      className="meter"
      role="progressbar"
      aria-label="Progress"
      aria-valuenow={n}
      aria-valuemax={d}
    >
      <i style={{ width: (d ? (100 * n) / d : 0) + '%' }} />
    </div>
  )
}
export function Modal({
  children,
  close,
  label,
  small = false,
}: {
  children: ReactNode
  close: () => void
  label: string
  small?: boolean
}) {
  const ref = useRef<HTMLDialogElement>(null)
  useEffect(() => {
    const el = ref.current!
    el.showModal()
    el.querySelector<HTMLInputElement>(
      'input[type=search],input[name=profileName]',
    )?.focus()
    return () => el.close()
  }, [])
  return (
    <dialog
      aria-label={label}
      ref={ref}
      className={small ? 'modal small' : 'modal'}
      onCancel={(e) => {
        // A guide page or item preview can sit above another open dialog.
        if (e.target !== e.currentTarget) return
        e.stopPropagation()
        e.preventDefault()
        close()
      }}
      onClick={(e) => {
        if (e.target === ref.current) close()
      }}
    >
      <section>
        <button
          autoFocus={false}
          aria-label="Close"
          className="close icon"
          onClick={close}
        >
          <X />
        </button>
        {children}
      </section>
    </dialog>
  )
}
export function Chips({
  options,
  active,
  set,
}: {
  options: any[]
  active: string
  set: (s: string) => void
}) {
  return (
    <div className="chips">
      {options.map((o) => {
        let [id, name] = Array.isArray(o) ? o : [o, pretty(o)]
        return (
          <button key={id} aria-pressed={active === id} onClick={() => set(id)}>
            {name}
          </button>
        )
      })}
    </div>
  )
}
export function Result({ r, mini = false }: { r: Row; mini?: boolean }) {
  const { open, change, busy } = useAtlas()
  const [optimistic, set] = useState<boolean | null>(null)
  const done = optimistic ?? !!r.state.done
  const multi = r.type === 'items' && r.variants > 1
  const info =
    r.type === 'items'
      ? multi
        ? r.variants + ' variants'
        : r.form
      : r.type === 'quests' &&
          r.state.status &&
          r.state.status !== 'not_started'
        ? pretty(r.state.status)
        : ''

  return (
    <div className={'entry ' + (done ? 'done' : '')}>
      {r.type !== 'items' && (
        <button
          className="check"
          role="checkbox"
          aria-checked={done}
          aria-label={verbs[r.type] + ' · ' + r.name}
          disabled={!!busy}
          onClick={async () => {
            if (multi) return open(r)
            set(!done)
            try {
              await change(r, { done: !done })
            } finally {
              set(null)
            }
          }}
        >
          <span>{done && <Check size={16} />}</span>
        </button>
      )}
      <button className="entrybody" onClick={() => open(r)}>
        {r.type === 'quests' && (
          <img
            alt=""
            className="rowIcon"
            loading="lazy"
            src={api + 'art/icon/' + r.id}
          />
        )}
        <span>
          {r.name}
          {r.state.favorite && (
            <Star className="gold" size={14} fill="currentColor" />
          )}
          {r.state.notes && <BookOpen size={15} />}
          {!mini && r.state.notes && (
            <small className="notePreview">
              {r.state.notes
                .split(separator)
                .map((n: string) => readNote(n).title || readNote(n).body)
                .join(' · ')
                .slice(0, 150)}
            </small>
          )}
        </span>
        {!mini && <small>{r.category}</small>}
        {info && !mini && <small>{info}</small>}

        <ChevronRight size={16} />
      </button>
    </div>
  )
}
const separator = '\n\n─── ◆ ───\n\n'
function readNote(value: string) {
  const end = value.indexOf('\n')
  return value.startsWith('## ') && end > 3
    ? { title: value.slice(3, end), body: value.slice(end + 1) }
    : { title: '', body: value }
}
export function Notes({
  initial = '',
  save,
  label = 'Personal notes',
}: {
  initial: string
  save: (v: string) => Promise<any>
  label?: string
  height?: number
}) {
  const notes = initial ? initial.split(separator) : []
  const [editing, edit] = useState<number | null>(null)
  const [title, setTitle] = useState(''),
    [body, setBody] = useState('')
  const [base, remember] = useState(initial)
  const [pending, lock] = useState(false),
    [error, fail] = useState('')
  const [deleting, ask] = useState<number | null>(null)
  const limit = label === 'Field notes' ? 30000 : 12000
  function begin(i: number) {
    const entry = readNote(notes[i] || '')
    remember(initial)
    setTitle(entry.title)
    setBody(entry.body)
    edit(i)
    ask(null)
    fail('')
  }
  const blank = editing === null && !notes.length
  const dirty = editing !== null && base !== initial
  const next = [...notes]
  next[editing ?? notes.length] =
    (title.trim() ? '## ' + title.trim() + '\n' : '') + body.trim()
  const value = next.join(separator)
  async function commit(text: string) {
    lock(true)
    fail('')
    try {
      if (await save(text)) {
        setTitle('')
        setBody('')
        edit(null)
        ask(null)
      } else fail('Could not save. Your draft is still here.')
    } finally {
      lock(false)
    }
  }
  const composer = (
        <div className="compose">
          <input
            aria-label="Note title"
            value={title}
            placeholder="Title (optional)"
            maxLength={100}
            onChange={(e) => {
              if (blank) begin(0)
              setTitle(e.target.value)
            }}
          />
          <textarea
            aria-label={label}
            placeholder="Write a reminder, a route or a discovery…"
            value={body}
            maxLength={limit}
            onChange={(e) => {
              if (blank) begin(0)
              setBody(e.target.value)
            }}
          />
          {dirty && (
            <p role="alert">
              Another screen changed these notes. Copy your draft before
              canceling to see the latest entries.
            </p>
          )}
          <div className="line wrap">
            <small>
              {value.length.toLocaleString()} / {limit.toLocaleString()}
            </small>
            {!blank && (
              <button
                className="link"
                disabled={pending}
                onClick={() => {
                  edit(null)
                  setBody('')
                  setTitle('')
                  fail('')
                }}
              >
                Cancel
              </button>
            )}
            <button
              className="soft"
              disabled={
                pending ||
                dirty ||
                !body.trim() ||
                value.length > limit ||
                value === initial
              }
              onClick={() => commit(value)}
            >
              Save notes
            </button>
          </div>
        </div>
  )
  return (
    <div className="notes notebook">
      {notes.map((n, i) => {
        const row = readNote(n)
        if (editing === i) return <div key={i} className="noteLeaf editingNote">{composer}</div>
        return (
          <div key={i} className="noteLeaf">
            <div className="line split">
              <strong>
                <Names text={row.title || 'Entry ' + (i + 1)} />
              </strong>
              {editing === null && (
                <div className="line">
                  <button className="link" onClick={() => begin(i)}>
                    Edit
                  </button>
                  <button
                    className="link"
                    onClick={() => {
                      remember(initial)
                      ask(i)
                    }}
                  >
                    Delete
                  </button>
                </div>
              )}
            </div>
            <div className="noteBody">
              <Names text={row.body} />
            </div>
            {deleting === i && (
              <div className="line wrap">
                <button className="soft" onClick={() => ask(null)}>
                  Keep
                </button>
                <button
                  className="soft"
                  disabled={pending || base !== initial}
                  onClick={() =>
                    commit(notes.filter((_, j) => j !== i).join(separator))
                  }
                >
                  Delete this note
                </button>
              </div>
            )}
          </div>
        )
      })}
      {(blank || editing === notes.length) && composer}
      {editing === null && !blank && <button className="soft addNote" onClick={() => begin(notes.length)}>+ Add note</button>}
      {error && <p role="alert">{error}</p>}
    </div>
  )
}
// Keep the subject in frame when landscape cards are cropped to fit the grid.
const framing: Record<string, CSSProperties> = {
  'Main Quest': { objectPosition: '50% 33%', filter: 'brightness(1.14)' },
  'Fighters Guild': { objectPosition: '50% 32%' },
  'Mages Guild': { objectPosition: '50% 60%', filter: 'brightness(1.45)' },
  'Thieves Guild': { objectPosition: '65% 44%', filter: 'brightness(1.48)' },
  'Dark Brotherhood': { objectPosition: '50% 90%', filter: 'brightness(1.85)' },
  Arena: { objectPosition: '50% 24%' },
  'Daedric Quests': { objectPosition: '50% 5%' },
  'Shivering Isles': { objectPosition: '50% 62%' },
  'Knights of the Nine': { objectPosition: '50% 36%' },
  'Official Add-ons': { objectPosition: '50% 28%' },
  'Master Training': { objectPosition: '50% 34%' },
  'Imperial City': { objectPosition: '60% 25%' },
  Cheydinhal: { filter: 'brightness(1.25)' },
  Kvatch: { objectPosition: '50% 76%', filter: 'brightness(1.2)' },
}

export function JournalImage({
  name,
  header = false,
}: {
  name: string
  header?: boolean
}) {
  const { data } = query('art/journal?gallery=2')
  const [failed, fail] = useState(false)
  if (failed || !data?.includes(name)) return null
  return (
    <img
      className={header ? 'groupPicture' : 'painting'}
      alt=""
      loading={header || name === 'Main Quest' ? 'eager' : 'lazy'}
      src={api + 'art/journal/' + encodeURIComponent(name) + '?gallery=2'}
      style={framing[name]}
      onError={() => fail(true)}
    />
  )
}

function QuestCategory({ group }: { group: Row }) {
  const { name, done, total } = group
  return (
    <a
      href={'#quests/' + encodeURIComponent(name)}
      className={'card category' + (name === 'Main Quest' ? ' featured' : '')}
    >
      <JournalImage name={name} />
      <div className="categoryCaption">
        <div className="line">
          <strong>{name}</strong>
          <ChevronRight aria-hidden="true" />
        </div>
        <div className="line">
          <Meter n={done} d={total} />
          <small>
            {done} / {total}
          </small>
        </div>
      </div>
    </a>
  )
}

export function CategoryGrid() {
  const { summary } = useAtlas()
  const ref = query('reference/index').data
  const { data: index, error } = useQuestIndex()
  const progress = useQuestProgress(!!index)
  const [term, find] = useState('')
  const fold = (v: string) => v.toLowerCase().replaceAll('’', "'").trim()
  const needle = fold(term)
  const matches: Row[] = needle
    ? Object.values<Row>(ref?.articles || {})
        .map((a) => {
          const q = index?.quests[a.ed]
          return q
            ? {
                ...a,
                steps: [
                  ...q.quick.map((s: Row) => s.text),
                  q.giver,
                  q.loc,
                  q.reward,
                  q.insight,
                  ...q.notes,
                  ...q.parts.map((s: Row) => s.text),
                ],
              }
            : a
        })
        .filter((a) =>
          fold([a.name, a.category, a.ed, ...a.steps].join(' ')).includes(
            needle,
          ),
        )
        .sort(
          (a, b) =>
            Number(fold(b.name).startsWith(needle)) -
              Number(fold(a.name).startsWith(needle)) || a.order - b.order,
        )
    : []
  const groups: Row[] = summary.groups.quests.map((g: Row) => {
    const city = index?.cities[g.name]
    if (!city || !progress.data) return g
    return {
      ...g,
      total: city.starts.length,
      done: city.starts.filter(
        (ed: string) => progress.data[index!.quests[ed].id]?.state.done,
      ).length,
    }
  })
  const order: Record<string, string[]> = {
    Questlines: [
      'Main Quest',
      'Fighters Guild',
      'Mages Guild',
      'Thieves Guild',
      'Dark Brotherhood',
      'Arena',
      'Daedric Quests',
    ],
    'Expansions & add-ons': [
      'Shivering Isles',
      'Knights of the Nine',
      'Official Add-ons',
    ],
    'Other pursuits': ['Master Training', 'Homes'],
  }
  const byName = new Map(groups.map((g) => [g.name, g]))
  const named = new Set(Object.values(order).flat())
  const regions = ['City & Regional', 'Settlements & Wilderness']
  order['Cities & regions'] = groups
    .map((g) => g.name)
    .filter((name) => !named.has(name))
    .sort((a, b) => Number(regions.includes(a)) - Number(regions.includes(b)))
  return (
    <>
      <div className="pagehead journalHeading">
        <h1>Quest journal</h1>
        <div className="searchbox journalSearch">
          <Search />
          <input
            type="search"
            aria-label="Search quests and walkthroughs"
            placeholder="Find a quest, place or person…"
            value={term}
            onChange={(e) => find(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === 'Enter' && matches.length) {
                e.preventDefault()
                choose('quest/' + matches[0].ed)
              }
              if (e.key === 'Escape') find('')
            }}
          />
        </div>
        <a className="soft" href="#quests/all">
          All quests <ChevronRight />
        </a>
      </div>
      {needle ? (
        <div className="finder">
          <div className="line split">
            <span role="status">
              {!ref
                ? 'Searching…'
                : matches.length +
                  ' ' +
                  (matches.length === 1 ? 'match' : 'matches') +
                  ' in quests and walkthroughs'}
            </span>
            <button className="link" onClick={() => find('')}>
              Clear search
            </button>
          </div>
          {matches.map((a) => {
            const cue = a.steps.find((v: string) => fold(v).includes(needle))
            return (
              <a href={'#quest/' + a.ed} key={a.id} className="related">
                <img
                  className="rowIcon"
                  src={api + 'art/icon/' + a.id}
                  alt=""
                  loading="lazy"
                />
                <div>
                  <strong>{a.name}</strong>
                  <small>
                    {a.category}
                    {cue ? ' · ' + cue : ''}
                  </small>
                </div>
                <ChevronRight size={18} />
              </a>
            )
          })}
        </div>
      ) : (
        Object.entries(order).map(([label, names]) => {
          const rows = names.flatMap((name) => byName.get(name) ?? [])
          return (
            rows.length > 0 && (
              <section className="questSection" key={label}>
                <h3>{label}</h3>
                {label === 'Cities & regions' && index && progress.data && (
                  <p className="questHint">
                    City totals include guild quests that start there. Each
                    quest counts once in your journal.
                  </p>
                )}
                <div className="categories">
                  {rows.map((g) => (
                    <QuestCategory group={g} key={g.name} />
                  ))}
                </div>
              </section>
            )
          )
        })
      )}
      {index && <QuestDownload />}
      {(error || progress.error) && (
        <p role="status">
          Showing the original categories. {(error || progress.error)?.message}
        </p>
      )}
    </>
  )
}
export function useFilters(key: string) {
  const initial = () => JSON.parse(sessionStorage.getItem(key) || '{}')
  const [values, set] = useState<Row>(initial)
  function update(x: Row) {
    const next = { ...values, cursor: 0, ...x }
    set(next)
    sessionStorage.setItem(key, JSON.stringify(next))
  }
  return [values, update] as const
}
export function Filters({
  kind,
  f,
  update,
  fixed = false,
}: {
  kind: string
  f: Row
  update: (x: Row) => void
  fixed?: boolean
}) {
  const { summary } = useAtlas()
  const groups = summary.groups[kind] || []
  const extra: Row = {
    quests: ['in_progress', 'failed', 'blocked'],
    items: ['leveled', 'enchanted'],
    people: [],
    locations: ['cleared'],
  }

  return (
    <div className="filters">
      <div className="line wrap">
        <div className="searchbox">
          <Search />
          <input
            type="search"
            aria-label={'Filter ' + labels[kind]}
            value={f.q || ''}
            onChange={(e) => update({ q: e.target.value })}
            placeholder={'Search ' + labels[kind].toLowerCase() + '…'}
          />
        </div>
        {!fixed && (
          <select
            aria-label="Category"
            value={f.category || ''}
            onChange={(e) => update({ category: e.target.value })}
          >
            <option value="">
              All {kind === 'people' ? 'classes' : 'categories'}
            </option>
            {groups.map((g: Row) => (
              <option key={g.name}>{g.name}</option>
            ))}
          </select>
        )}
        {kind === 'quests' && (
          <select
            aria-label="Sort quests"
            value={f.sort || 'journal'}
            onChange={(e) => update({ sort: e.target.value })}
          >
            <option value="journal">
              {f.category === 'Main Quest' ? 'Questline order' : 'Guide order'}
            </option>
            <option value="name">Name A–Z</option>
          </select>
        )}
      </div>
      <Chips
        options={[
          ...tabs.slice(0, 2),
          ['completed', verbs[kind]],
          ...extra[kind],
          'favorite',
        ]}
        active={f.status || 'all'}
        set={(status) => update({ status })}
      />
    </div>
  )
}
export function List({
  kind,
  group = '',
  preset = '',
  title = '',
}: {
  kind: string
  group?: string
  preset?: string
  title?: string
}) {
  const { cid } = useAtlas()
  const [f, update] = useFilters('filter:' + kind + group + preset)
  const opts = {
    ...f,
    character_id: cid,
    source: undefined,
    category: group || f.category,
    browse: (kind === 'search' && !preset) || undefined,
    status: preset || f.status,
  }
  const index = useQuestIndex(kind === 'quests' && !preset).data
  const city = kind === 'quests' && !preset && index?.cities[opts.category]
  const progress = useQuestProgress(!!city)
  const result = query(kind + '?' + param(opts), !city)
  const related = f.scope === 'related'
  const cityList =
    city && progress.data
      ? cityRows(related ? city.related : city.starts, index!, progress.data, f)
      : null
  const { data, error, isLoading } = city
    ? {
        ...progress,
        data: cityList && { rows: cityList, total: cityList.length },
      }
    : result
  const cursor = f.cursor || 0
  return (
    <>
      {!preset && (
        <>
          <div className="pagehead">
            {group && <JournalImage name={group} header key={group} />}
            <div style={{ flex: 1 }}>
              {kind === 'quests' && (
                <a className="back" href="#quests">
                  <ChevronLeft /> Quest journal
                </a>
              )}
              <h1>{title || group || labels[kind]}</h1>
            </div>
            {data && <small>{fmt(data.total)} entries</small>}
          </div>
          {city && (
            <div className="citySwitch line wrap">
              <button
                className="soft"
                aria-pressed={!related}
                onClick={() => update({ scope: 'starts' })}
              >
                Starting here · {city.starts.length}
              </button>
              <button
                className="soft"
                aria-pressed={related}
                onClick={() => update({ scope: 'related' })}
              >
                Related · {city.related.length}
              </button>
              <a
                className="link"
                href={'#cities/' + encodeURIComponent(opts.category)}
              >
                Explore {opts.category} →
              </a>
            </div>
          )}
          {kind === 'quests' && (
            <HallNav
              index={index}
              city={city ? opts.category : undefined}
              guild={opts.category}
            />
          )}
          <Filters
            kind={kind}
            f={{ ...f, category: opts.category }}
            update={update}
            fixed={!!group}
          />
        </>
      )}
      {preset && (
        <div className="searchbox">
          <Search />
          <input
            type="search"
            aria-label="Filter entries"
            placeholder="Filter entries…"
            value={f.q || ''}
            onChange={(e) => update({ q: e.target.value })}
          />
        </div>
      )}
      <div className={kind === 'quests' ? 'card list questlist' : 'card list'}>
        {isLoading ? (
          <p>Opening journal…</p>
        ) : error ? (
          <p>{error.message}</p>
        ) : !data?.rows.length ? (
          <p>
            {preset
              ? 'Entries you save will appear here.'
              : 'No matches. Try another search or filter.'}
          </p>
        ) : (
          data.rows.map((r: Row, i: number) =>
            city &&
            f.sort !== 'name' &&
            data.rows[i - 1]?.category !== r.category ? (
              <div key={r.id}>
                <h3 className="originTitle">
                  {r.category === opts.category ? 'Local quests' : r.category}
                </h3>
                <Result r={r} />
              </div>
            ) : (
              <Result key={r.id} r={r} />
            ),
          )
        )}
      </div>
      {!city && data && (data.total > 45 || cursor > 0) && (
        <div className="pagination">
          <button
            className="soft"
            disabled={!cursor}
            onClick={() => {
              update({ cursor: Math.max(0, cursor - 45) })
              window.scrollTo(0, 0)
            }}
          >
            Previous
          </button>
          <small>
            {cursor + 1}–{Math.min(cursor + 45, data.total)} of{' '}
            {fmt(data.total)}
          </small>
          <button
            className="soft"
            disabled={cursor + 45 >= data.total}
            onClick={() => {
              update({ cursor: cursor + 45 })
              window.scrollTo(0, 0)
            }}
          >
            Next
          </button>
        </div>
      )}
    </>
  )
}
function Facts({ info }: { info: Row }) {
  return (
    <dl className="facts">
      {Object.entries(info).map(([k, v]) => (
        <div key={k}>
          <dt>{k}</dt>
          <dd>
            <Names text={v} />
          </dd>
        </div>
      ))}
    </dl>
  )
}
function ItemFacts({ r }: { r: Row }) {
  const { summary, manifest, directory } = useAtlas()
  const tiers: Row[] = r.variants || [r]
  const heroLevel = Number(summary.character.level)
  const eligible = tiers.filter((t) => t.level <= heroLevel)
  const initial = eligible.at(-1) || tiers[0]
  const [chosen, chooseTier] = useState(initial.id)
  const current = tiers.find((t) => t.id === chosen) || initial
  const artifact = artifactById(r.id)
  const cols = Array.from(
    new Set<string>(tiers.flatMap((t) => Object.keys(t.info))),
  ).filter(
    (k) => !['Type', 'Enchantment', 'Effects', 'Effect codes'].includes(k) &&
      !(r.sig === 'WEAP' && k === 'Health'),
  )
  const effects =
    current.info.Effects ||
    current.info['Effect codes'] ||
    current.info.Enchantment
  const weapon = r.sig === 'WEAP'
  const armor = r.sig === 'ARMO'
  const weaponSkill = current.info.Type?.toLowerCase().includes('bow')
    ? 'Marksman'
    : current.info.Type?.toLowerCase().includes('blunt')
      ? 'Blunt'
      : 'Blade'
  const steam = summary.character.steam
  const skills = steam?.magic?.skills || {}
  const strength = steam?.strength
  const skill = skills[weaponSkill]
  const baseDamage = Number(current.info.Damage)
  const calculatedDamage =
    weapon && strength != null && skill != null && Number.isFinite(baseDamage)
      ? classicWeaponDamage(baseDamage, Number(strength), Number(skill))
      : null
  const armorSkill = current.info.Type?.toLowerCase().includes('heavy')
    ? 'Heavy Armor'
    : 'Light Armor'
  const armorSkillValue = skills[armorSkill]
  const baseArmor = Number(current.info.Armor)
  const calculatedArmor =
    armor && armorSkillValue != null && Number.isFinite(baseArmor)
      ? baseArmor * (0.35 + Number(armorSkillValue) * 0.0065)
      : null
  const vendorGuide = useQuery<Row>({
    queryKey: ['weapon-vendors', manifest.snapshot_id],
    enabled: weapon,
    queryFn: () => supplement('almanac', manifest.snapshot_id),
    staleTime: Infinity,
  }).data
  const weaponVendors = weapon && vendorGuide
    ? Object.entries<Row>(vendorGuide.profiles || {})
        .filter(([, p]) => /\bWeapons\b/i.test(p.facts?.buys || ''))
        .map(([id, p]) => ({ id, name: directory?.byId[id]?.name || p.name, store: p.facts?.store }))
        .filter((p) => p.name)
        .sort((a, b) => a.name.localeCompare(b.name))
    : []
  return (
    <div className="itemEntry">
      {artifact && (
        <section className="artifactDetail" aria-label={artifact[0] + ' artifact lore'}>
          <img src={artifactArt(artifact[0])} alt={artifact[0] + ' artwork'} />
          <div><span className="eyebrow">Unique artifact · {artifact[3]}</span><h2>{artifact[0]}</h2><p>{artifact[4]}</p><h3>Lore</h3><p>{artifact[5]}</p></div>
        </section>
      )}
      <div className="itemSubhead">
        <h3>{current.info.Type || r.category}</h3>
        {r.variants && (
          <select
            aria-label="Item level"
            value={chosen}
            onChange={(e) => chooseTier(e.target.value)}
          >
            {tiers.map((v) => (
              <option value={v.id} key={v.id}>
                Level {v.level}
                {v.id === initial.id ? ' · Default' : ''}
              </option>
            ))}
          </select>
        )}
      </div>
      <div className="numericFacts">
        {cols.map((k) => (
          <div key={k}>
            <small>{weapon && k === 'Damage' ? 'Base damage' : k}</small>
            <b>{current.info[k] ?? '—'}</b>
          </div>
        ))}
      </div>
      {weapon && (
        <section className="damageCalculator" aria-label="Weapon damage calculator">
          <div className="itemSubhead">
            <div>
              <h3>Damage calculator</h3>
              <small>Estimated hit from your synced Classic stats</small>
            </div>
            {calculatedDamage != null && <strong>{Math.round(calculatedDamage)} damage</strong>}
          </div>
          {calculatedDamage != null ? (
            <div className="damageInputs">
              <span>Base damage <b>{baseDamage}</b></span>
              <span>{weaponSkill} <b>{skill}</b></span>
              <span>Strength <b>{strength}</b></span>
            </div>
          ) : (
            <p className="inlineNotice">Sync this character again from Steam to include Strength and calculate the weapon rating.</p>
          )}
          <small className="damageNote">Formula: base damage × (0.075 + Strength × 0.0005) × (1 + {weaponSkill} × 0.075). The game rounds this rating; weapon health is intentionally excluded.</small>
        </section>
      )}
      {armor && (
        <section className="damageCalculator" aria-label="Armor rating calculator">
          <div className="itemSubhead">
            <div>
              <h3>Armor rating calculator</h3>
              <small>Estimated rating from your synced Classic armor skill</small>
            </div>
            {calculatedArmor != null && <strong>{Math.round(calculatedArmor)} armor</strong>}
          </div>
          {calculatedArmor != null ? (
            <div className="damageInputs">
              <span>Base armor <b>{baseArmor}</b></span>
              <span>{armorSkill} <b>{armorSkillValue}</b></span>
              <span>Character level <b>{summary.character.level}</b></span>
            </div>
          ) : (
            <p className="inlineNotice">Sync this character again from Steam to include {armorSkill} and calculate the armor rating.</p>
          )}
          <small className="damageNote">Formula: base armor × (0.35 + {armorSkill} × 0.0065). Condition and shield bonuses are intentionally excluded.</small>
        </section>
      )}
      {effects && (
        <div className="enchantNote">
          <h3>Effects</h3>
          {effects}
        </div>
      )}
      {weapon && !!weaponVendors.length && (
        <section className="weaponVendors">
          <h3>Weapon merchants</h3>
          <p>People whose local guide records Weapons in their buying category.</p>
          <div className="vendorLinks">
            {weaponVendors.slice(0, 12).map((v) => (
              <a key={v.id} href={'#people/' + encodeURIComponent(v.id)}>
                <strong>{v.name}</strong><small>{v.store || 'Merchant'}</small>
              </a>
            ))}
          </div>
          {weaponVendors.length > 12 && <small>{weaponVendors.length - 12} more weapon merchants are in People.</small>}
        </section>
      )}
      {r.variants && (
        <>
          <h3>Stats by level</h3>
          <div className="scrollTable">
            <table className="tiers">
              <thead>
                <tr>
                  <th scope="col">Level</th>
                  {cols.map((k) => (
                    <th key={k} scope="col">
                      {k}
                    </th>
                  ))}
                  {effects && <th scope="col">Effects</th>}
                </tr>
              </thead>
              <tbody>
                {tiers.map((t) => (
                  <tr
                    key={t.id}
                    className={current.id === t.id ? 'currentTier' : ''}
                    onClick={() => chooseTier(t.id)}
                  >
                    <th scope="row">
                      <button
                        aria-pressed={current.id === t.id}
                        onClick={() => chooseTier(t.id)}
                      >
                        {t.level}
                      </button>
                    </th>
                    {cols.map((k) => (
                      <td key={k}>{t.info[k] ?? '—'}</td>
                    ))}
                    {effects && (
                      <td>
                        {t.info.Effects ||
                          t.info['Effect codes'] ||
                          t.info.Enchantment ||
                          '—'}
                      </td>
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <small>
            Selected tier · {current.form}. The default uses your character’s
            level.
          </small>
        </>
      )}
    </div>
  )
}
export function Detail({ target, close }: { target: Row; close: () => void }) {
  const { cid, change, open, busy, toast } = useAtlas()
  const { data: r, error } = query(
    target.type + '/' + target.id + '?character_id=' + cid,
  )
  const s = r?.state
  const external: Row = {
    quests: 'Quests',
    locations: '',
    people: r?.name?.replaceAll(' ', '_'),
    items: r?.sig === 'ARMO' ? 'Armor' : r?.sig === 'WEAP' ? 'Weapons' : '',
  }
  return (
    <Modal close={close} label="Journal entry">
      {!r ? (
        <p>{error?.message || 'Opening entry…'}</p>
      ) : (
        <>
          {r.type==='locations' ? <LocationBanner r={r} close={close}/> : <>
          <div className="eyebrow">
            {r.category}
            {r.type === 'items' && '   ·   ' + r.form}
          </div>
          <h2 className="name">
            {r.type === 'items' && (
              <img
                className="objectIcon"
                alt=""
                src={api + 'art/icon/' + r.id}
              />
            )}
            <Names text={r.name} skip={r.id} />
          </h2>
          </>}
          <div className={r.type==='locations'?'line wrap locationProgress':'line wrap'}>
            {r.type === 'locations' && (
              <label className="tick">
                <input
                  type="checkbox"
                  disabled={!!busy}
                  checked={s.done}
                  onChange={() => change(r, { done: !s.done })}
                />
                Discovered
              </label>
            )}
            {r.type === 'locations' && (
              <label className="tick">
                <input
                  type="checkbox"
                  checked={s.cleared}
                  onChange={() => change(r, { cleared: !s.cleared })}
                />
                Cleared
              </label>
            )}
            <button
              className={'soft ' + (s.favorite ? 'gold' : '')}
              onClick={() => change(r, { favorite: !s.favorite })}
            >
              <Star size={16} fill={s.favorite ? 'currentColor' : 'none'} />
              {s.favorite ? 'Favorited' : 'Favorite'}
            </button>
            {r.tags.map((t: string) => (
              <small key={t}>{t}</small>
            ))}
          </div>
          {toast && (
            <div className="inlineNotice">
              {toast.text}{' '}
              {toast.action && (
                <button className="link" onClick={toast.action}>
                  {toast.label}
                </button>
              )}
            </div>
          )}
          {r.type === 'items' ? (
            <ItemFacts r={r} />
          ) : (
            r.type !== 'locations' &&
            Object.keys(r.info).length > 0 && <Facts info={r.info} />
          )}
          {r.world && r.type!=='locations' && (
            <div className="line">
              <MapPin size={16} />
              {r.world}
              <a
                className="link"
                href={'#locations/' + encodeURIComponent(r.id)}
                onClick={()=>{
                  close()
                  window.dispatchEvent(new CustomEvent('atlas:show-place',{detail:r.id}))
                }}
              >
                Show on map
              </a>
            </div>
          )}
          {r.type === 'locations' && <PlaceGuide r={r} />}
          {r.type === 'people' && r.info['Recorded placement'] && (
            <small>Static placement. Characters can travel.</small>
          )}
          {r.links.length > 0 && (
            <>
              <h3>Related entries</h3>
              {r.links.map((l: Row) => (
                <button key={l.id} className="related" onClick={() => open(l)}>
                  <Link2 />
                  {l.name}
                  <small>{l.relation}</small>
                </button>
              ))}
            </>
          )}
          <h3>My notes</h3>
          <Notes initial={s.notes} save={(notes) => change(r, { notes })} />
          {r.type !== 'items' && (
            <details>
              <summary>Source &amp; identifiers</summary>
              <p>
                {r.plugin} · {r.sig} · {r.form}
                <br />
                {r.ed} · byte {r.offset}
              </p>
              <small>{r.sources.join(' · ')}</small>
              <p>Provisional catalog. Missing relationships are unverified.</p>
            </details>
          )}
          {external[r.type] && (
            <a
              className="back"
              target="_blank"
              rel="noreferrer"
              href={'https://en.uesp.net/wiki/Oblivion:' + external[r.type]}
            >
              UESP · {r.type === 'people' ? r.name : external[r.type]}{' '}
              <ArrowUpRight />
            </a>
          )}
        </>
      )}
    </Modal>
  )
}
export function SearchDialog({ close }: { close: () => void }) {
  const { cid, open, directory } = useAtlas()
  const beasts = useBestiary().data
  const [q, set] = useState(''),
    [type, filter] = useState(''),
    [index, pick] = useState(0)
  const { data, error } = query(
    'search?' +
      param({
        character_id: cid,
        q,
        type: ['cities', 'creatures'].includes(type) ? '' : type,
        limit: 20,
        browse: !!directory,
      }),
    !!q.trim() && !['cities', 'creatures'].includes(type),
  )
  const hits: Row[] = !type || type === 'people' ? personHits(directory, q) : []
  const almanac = useAlmanac().data
  const cityHits: Row[] =
    q.trim() && (!type || type === 'cities')
      ? cities
          .filter((c) => c.toLowerCase().includes(q.trim().toLowerCase()))
          .map((name) => ({
            name,
            id: name,
            type: 'cities',
            category: 'City guide',
          }))
      : []
  const term = foldName(q)
  if (term && almanac && (!type || type === 'cities' || type === 'locations')) {
    const places: Row[] = [
      ...almanac.cities.flatMap((c: Row) => c.places),
      ...(almanac.settlements || []),
    ]
    for (const p of places
      .filter((p) => p.href && foldName(p.name).includes(term))
      .sort(
        (a, b) =>
          Number(foldName(b.name) === term) - Number(foldName(a.name) === term),
      )) {
      cityHits.push({
        name: p.name,
        id: p.id,
        href: p.href,
        type: 'cities',
        category: [p.city, p.district, p.group].filter(Boolean).join(' · '),
      })
    }
  }
  const creatureHits =
    term && (!type || type === 'creatures') && beasts
      ? beasts.creatures
          .filter((r: Row) => r.search.includes(term))
          .sort(
            (a: Row, b: Row) => a.search.indexOf(term) - b.search.indexOf(term),
          )
          .map((r: Row) => ({
            name: r.name,
            id: r.name,
            type: 'creatures',
            category: r.group,
          }))
      : []
  const rows: Row[] = [
    ...cityHits.slice(0, type ? 20 : 3),
    ...creatureHits.slice(0, type ? 20 : 3),
    ...hits.slice(0, type ? 20 : 5),
    ...(data?.rows || []),
  ].slice(0, 20)
  const go = (r: Row) => {
    close()
    if (r.href && r.type === 'cities') {
      location.hash = r.href
      return
    }
    open(r)
  }
  return (
    <Modal close={close} label="Search the atlas">
      <h2>Search the atlas</h2>
      <div className="searchbox">
        <Search />
        <input
          autoFocus
          type="search"
          aria-label="Global search"
          value={q}
          onChange={(e) => {
            set(e.target.value)
            pick(0)
          }}
          placeholder="Name, category, EditorID or FormID…"
          onKeyDown={(e) => {
            if (!rows.length) return
            if (['ArrowDown', 'ArrowUp'].includes(e.key)) {
              e.preventDefault()
              const n =
                (index + (e.key === 'ArrowDown' ? 1 : -1) + rows.length) %
                rows.length
              pick(n)
              document
                .getElementById('hit-' + n)
                ?.scrollIntoView({ block: 'nearest' })
            }
            if (e.key === 'Enter' && rows[index]) {
              e.preventDefault()
              go(rows[index])
            }
          }}
        />
      </div>
      <Chips
        active={type}
        set={(s) => {
          filter(s)
          pick(0)
        }}
        options={[
          ['', 'All'],
          ...Object.entries(labels),
          ['cities', 'Cities & buildings'],
          ['creatures', 'Creatures'],
        ]}
      />
      <p>
        {error?.message ||
          (!q
            ? 'Search across your local catalog.'
            : data || type === 'cities' || type === 'creatures'
              ? fmt(
                  (data?.total || 0) +
                    hits.length +
                    cityHits.length +
                    creatureHits.length,
                ) + ' matches'
              : 'Searching…')}
      </p>
      {rows.map((r, i) => {
        const Icon = pages[r.type][1]
        return (
          <button
            key={r.id}
            id={'hit-' + i}
            className={'related ' + (i === index ? 'focus' : '')}
            onClick={() => go(r)}
          >
            <Icon />
            {r.name}
            <small>{r.category}</small>
          </button>
        )
      })}
    </Modal>
  )
}
