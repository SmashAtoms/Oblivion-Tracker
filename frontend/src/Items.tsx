import { Names } from './Directory'
import { useState } from 'react'
import { ArrowUpDown, Search, Scale, X, Star } from 'lucide-react'
import {
  api,
  choose,
  classicWeaponDamage,
  fmt,
  param,
  query,
  Row,
  useAtlas,
} from './data'
import { Chips, Detail, Modal, useFilters } from './Journal'
import { BookButton } from './Guide'
import { Skin, Scene } from './Theme'

const sections: Record<string, string[]> = {
  Armor: ['Light armor', 'Heavy armor', 'All armor'],
  Weapons: ['Blade', 'Blunt', 'Bows', 'Arrows', 'All weapons'],
  Alchemy: ['Ingredients', 'Potions', 'Apparatus'],
  Books: ['Books'],
  'All items': [],
}
const pictures: Record<string, string> = {
  Armor: 'armor',
  Weapons: 'arms',
  Alchemy: 'potion',
  Books: 'book',
  'All items': 'satchel',
}
const guidePages: Record<string, number[]> = {
  'Light armor': [57, 57],
  'Heavy armor': [57, 57],
  'All armor': [57, 57],
  Blade: [58, 58],
  Blunt: [58, 59],
  Bows: [59, 59],
  Arrows: [59, 59],
  'All weapons': [58, 59],
  Ingredients: [63, 65],
  Potions: [60, 62],
  Apparatus: [60, 62],
}
const columns: Record<string, string[]> = {
  Armor: ['Weight', 'Health', 'Value', 'Armor'],
  Weapons: ['Weight', 'Value', 'Speed', 'Reach', 'Damage'],
  Ammunition: ['Weight', 'Value', 'Damage'],
  Apparatus: ['Weight', 'Value', 'Quality'],
  Bows: ['Weight', 'Value', 'Damage'],
}
const special = [
  'Light armor',
  'Heavy armor',
  'Blade',
  'Blunt',
  'Bows',
  'Arrows',
]
const noInternal = (key: string) =>
  key !== 'Enchantment' && key !== 'Effect codes'
const fact = (r: Row, key: string) =>
  key === 'Level'
    ? r.available
    : (r.info[key] ??
      (key === 'Value'
        ? r.info['Base value']
        : key === 'Effects'
          ? r.info['Effect codes']
          : null))
const characterWeaponDamage = (r: Row, summary: Row) => {
  const base = Number(r.info?.Damage)
  const strength = Number(summary.character?.steam?.strength)
  const type = String(r.info?.Type || '').toLowerCase()
  const skillName = type.includes('bow')
    ? 'Marksman'
    : type.includes('blunt')
      ? 'Blunt'
      : 'Blade'
  const skill = Number(summary.character?.steam?.magic?.skills?.[skillName])
  return Number.isFinite(base) && Number.isFinite(strength) && Number.isFinite(skill)
    ? Math.round(classicWeaponDamage(base, strength, skill))
    : null
}
const characterArmorRating = (r: Row, summary: Row) => {
  const base = Number(r.info?.Armor)
  const type = String(r.info?.Type || r.category || '').toLowerCase()
  const skillName = type.includes('heavy') ? 'Heavy Armor' : 'Light Armor'
  const skill = Number(summary.character?.steam?.magic?.skills?.[skillName])
  return Number.isFinite(base) && Number.isFinite(skill)
    ? Math.round(base * (0.35 + skill * 0.0065))
    : null
}
function Comparison({ rows, close }: { rows: Row[]; close: () => void }) {
  const labels = Array.from(
    new Set(
      rows.flatMap((r) =>
        Object.keys(r.info)
          .filter(noInternal)
          .map((k) => (k === 'Base value' ? 'Value' : k)),
      ),
    ),
  )
  return (
    <Modal label="Compare items" close={close}>
      <div className="comparePage">
        <div className="eyebrow">Item guide</div>
        <h2>Compare items</h2>
        <div className="scrollTable">
          <table className="tiers">
            <thead>
              <tr>
                <th scope="col">Base stats</th>
                {rows.map((r) => (
                  <th scope="col" key={r.id}>
                    <img alt="" src={api + 'art/icon/' + r.id} />
                    <Names text={r.name} />
                    <small>
                      {r.level ? 'Level ' + r.level + ' · ' : ''}
                      {r.form}
                    </small>
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {labels.map((k) => (
                <tr key={k}>
                  <th scope="row">{k}</th>
                  {rows.map((r) => (
                    <td key={r.id}>{fact(r, k) ?? '—'}</td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {rows.some((r) => r.level) && (
          <p>
            Leveled items show the first tier. Open the item to see every level.
          </p>
        )}
      </div>
    </Modal>
  )
}
export function Items({ slug = '' }: { slug?: string }) {
  const { cid, summary, open } = useAtlas()
  const ref = query('reference/index')
  const [f, set] = useFilters('field-guide-v2')
  const [selected, select] = useState<Row[]>([]),
    [comparing, compare] = useState(false)
  const requested = decodeURIComponent(slug || '')
  const chapter: string = (sections[requested] ? requested : f.chapter) || 'Armor'
  const choices = sections[chapter] || []
  const section: string = f.section ?? choices[0] ?? ''
  const guide = special.includes(section)
  const category =
    chapter === 'All items'
      ? f.category || ''
      : chapter === 'Alchemy'
        ? section
        : section === 'Arrows'
          ? 'Ammunition'
          : chapter
  const cursor = f.cursor || 0
  const equipment = query('reference/equipment?character_id=' + cid, guide)
  const general = query(
    'items?' +
      param({
        character_id: cid,
        cursor,
        category,
        q: f.q,
        status: f.status,
        sort: f.sort || 'name',
        descending: f.descending,
      }),
    !guide,
  )
  const current = guide ? equipment : general
  const tier = Number(f.tier || 0)
  const material = f.material || ''
  const part: Row[] = guide
    ? (equipment.data || []).filter((r: Row) => r.section === section)
    : []
  const materials = Array.from(new Set(part.map((r) => r.material)))
  const rows: Row[] = guide
    ? part
        .filter(
          (r) =>
            (!material || material === r.material) &&
            (!tier || (r.available != null && r.available <= tier)),
        )
        .sort((a, b) => {
          if (!f.sort) return a.position - b.position
          const x = f.sort === 'name' ? a.name : fact(a, f.sort),
            y = f.sort === 'name' ? b.name : fact(b, f.sort)
          if (x == null || y == null)
            return x == null ? (y == null ? 0 : 1) : -1
          return (
            (f.descending ? -1 : 1) *
            (typeof x === 'string' ? x.localeCompare(y) : x - y)
          )
        })
    : general.data?.rows || []
  const count = guide ? rows.length : general.data?.total || 0
  const fields =
    columns[section] ||
    columns[category] ||
    (category ? ['Weight', 'Value'] : ['Weight', 'Value', 'Damage', 'Armor'])
  const isWeaponList = chapter === 'Weapons' || ['Blade', 'Blunt', 'Bows'].includes(category)
  const isArmorList = chapter === 'Armor' || ['Light armor', 'Heavy armor'].includes(category)
  const displayFields = [
    ...fields,
    ...(isWeaponList && fields.includes('Damage') ? ['My damage'] : []),
    ...(isArmorList && fields.includes('Armor') ? ['My armor'] : []),
  ]
  const effects = [
    'Ingredients',
    'Potions',
    'Sigil stones',
    'Apparel',
  ].includes(category)
  const pages =
    guidePages[section] ||
    guidePages[category] ||
    (chapter === 'All items' && !category ? [57, 59] : undefined)
  const heading =
    chapter === 'All items'
      ? category || 'All items'
      : section === 'Blade' || section === 'Blunt'
        ? section + ' weapons'
        : section
  const reset = (name: string, sub = sections[name][0] || '') =>
    set({
      chapter: name,
      section: sub,
      category: '',
      tier: '',
      material: '',
      sort: '',
      descending: false,
      status: 'all',
      q: '',
    })
  function lookup(q: string) {
    set({
      q,
      chapter: 'All items',
      section: '',
      category: chapter === 'All items' ? category : '',
      material: '',
      tier: '',
      sort: '',
      descending: false,
      status: chapter === 'All items' ? f.status || 'all' : 'all',
    })
  }
  function toggle(r: Row) {
    if (selected.some((x) => x.id === r.id))
      select(selected.filter((x) => x.id !== r.id))
    else if (selected.length < 3) select([...selected, r])
  }
  function sort(key: string) {
    set({
      sort: key,
      descending:
        !!key &&
        (f.sort === key ? !f.descending : key !== 'name' && key !== 'Level'),
    })
  }
  return (
    <div className="compendium">
      <div className="guideHero">
        <Scene name="study" className="etch" />
        <div>
          <div className="eyebrow">The Imperial Library</div>
          <h1>Item guide</h1>
        </div>
        <div className="searchbox">
          <Search />
          <input
            type="search"
            aria-label="Find an item"
            value={f.q || ''}
            placeholder={
              'Search ' +
              (chapter === 'All items' && category
                ? category.toLowerCase()
                : 'all ' + fmt(summary.totals.items[1]) + ' items') +
              '…'
            }
            onChange={(e) => lookup(e.target.value)}
          />
        </div>
      </div>
      <div className="bookTabs">
        {Object.keys(sections).map((k) => (
          <button key={k} aria-pressed={chapter === k} onClick={() => reset(k)}>
            <Skin name={pictures[k]} />
            {k}
          </button>
        ))}
      </div>
      <div className="folio">
        <div className="folioControls">
          {choices.length > 1 && (
            <Chips
              options={choices.map((t) => [t, t])}
              active={section}
              set={(t) => reset(chapter, t)}
            />
          )}
          {chapter === 'All items' && (
            <select
              aria-label="Item category"
              value={category}
              onChange={(e) =>
                set({ category: e.target.value, sort: '', descending: false })
              }
            >
              <option value="">All categories</option>
              {summary.groups.items.map((g: Row) => (
                <option key={g.name} value={g.name}>
                  {g.name} ({fmt(g.total)})
                </option>
              ))}
            </select>
          )}
          {guide ? (
            <div className="line wrap">
              <select
                aria-label="Material"
                value={material}
                onChange={(e) => set({ material: e.target.value })}
              >
                <option value="">All materials</option>
                {materials.map((m) => (
                  <option key={m}>{m}</option>
                ))}
              </select>
              <select
                aria-label="Available by level"
                value={tier}
                onChange={(e) => set({ tier: e.target.value })}
              >
                <option value="0">All levels</option>
                {Array.from(
                  new Set<number>([
                    summary.character.level,
                    ...part.map((r) => r.available).filter(Boolean),
                  ]),
                )
                  .sort((a, b) => a - b)
                  .map((n) => (
                    <option key={n} value={n}>
                      {n === summary.character.level
                        ? 'My level · ' + n
                        : 'By level ' + n}
                    </option>
                  ))}
              </select>
            </div>
          ) : (
            <Chips
              options={[
                ['all', 'All'],
                ...(chapter === 'All items' ||
                chapter === 'Weapons' ||
                chapter === 'Armor'
                  ? ['leveled', 'enchanted']
                  : []),
                'favorite',
              ]}
              active={f.status || 'all'}
              set={(status) => set({ status })}
            />
          )}
        </div>
        <div className="sheetTitle">
          <div>
            <h2>{heading}</h2>
            <small aria-live="polite">
              {current.isLoading
                ? 'Opening…'
                : fmt(count) + (count === 1 ? ' entry' : ' entries')}
              {guide ? ' · Standard equipment' : ''}
            </small>
          </div>
          <div className="line wrap">
            {(material ||
              tier ||
              f.q ||
              f.sort ||
              (chapter === 'All items' && category) ||
              (f.status && f.status !== 'all')) && (
              <button
                className="inlineLink"
                onClick={() => reset(chapter, section)}
              >
                Reset filters
              </button>
            )}
            {ref.data?.available && pages && (
              <BookButton start={pages[0]} end={pages[1]} />
            )}
          </div>
        </div>
        <div className="phoneSort">
          <label>
            Sort by{' '}
            <select
              aria-label="Sort items"
              value={f.sort || ''}
              onChange={(e) => sort(e.target.value)}
            >
              {guide && <option value="">Guide order</option>}
              {['name', ...displayFields, ...(guide ? ['Level'] : [])].map((k) => (
                <option key={k} value={k}>
                  {k === 'name' ? 'Name' : k}
                </option>
              ))}
            </select>
          </label>
          <button
            disabled={guide && !f.sort}
            className="soft"
            onClick={() =>
              set({ sort: f.sort || 'name', descending: !f.descending })
            }
          >
            {f.descending ? 'High to low ↓' : 'Low to high ↑'}
          </button>
        </div>
        <div className="scrollTable itemSheet">
          <table aria-label={heading}>
            <thead>
              <tr>
                {['name', ...displayFields, ...(guide ? ['Level'] : [])].map((k) => (
                  <th
                    key={k}
                    scope="col"
                    aria-sort={
                      k === f.sort
                        ? f.descending
                          ? 'descending'
                          : 'ascending'
                        : 'none'
                    }
                  >
                    <button
                      aria-label={'Sort by ' + (k === 'name' ? 'item name' : k)}
                      onClick={() => sort(k)}
                    >
                      {k === 'name'
                        ? 'Item'
                        : k === 'Level'
                          ? 'Level'
                          : k === 'Damage'
                            ? 'Base damage'
                          : k === 'Armor'
                            ? 'Base armor'
                          : k === 'Value' && category === 'Armor'
                            ? 'Price'
                            : k}
                      {k === f.sort ? (
                        f.descending ? (
                          ' ↓'
                        ) : (
                          ' ↑'
                        )
                      ) : (
                        <ArrowUpDown size={12} />
                      )}
                    </button>
                  </th>
                ))}
                {effects && <th scope="col">Effects</th>}
                <th
                  className="pair"
                  scope="col"
                  title="Compare up to three items"
                >
                  <Scale size={18} />
                  <span>Compare</span>
                </th>
              </tr>
            </thead>
            <tbody>
              {rows.map((r: Row) => {
                const picked = selected.some((x) => x.id === r.id)
                return (
                  <tr
                    key={r.id}
                    className={picked ? 'picked' : ''}
                    onClick={() => open(r)}
                  >
                    <td>
                      <div className="itemLink">
                        <button aria-label={'View ' + r.name}>
                          <img
                            src={api + 'art/icon/' + r.id}
                            loading="lazy"
                            alt=""
                          />
                        </button>
                        <span>
                          <Names text={r.name} />{' '}
                          {r.state.favorite && (
                            <Star size={13} fill="currentColor" />
                          )}
                          {(!guide || r.editor === 'ChainmailShield') && (
                            <small>
                              {r.editor === 'ChainmailShield'
                                ? 'Chainmail set'
                                : r.info.Type || r.category}
                              {rows.some(
                                (v: Row) => v.id !== r.id && v.name === r.name,
                              )
                                ? ' · ' + r.form
                                : ''}
                              {r.variants > 1
                                ? ' · ' +
                                  r.variants +
                                  ' variants · Lvl ' +
                                  r.level
                                : ''}
                            </small>
                          )}
                        </span>
                      </div>
                    </td>
                    {[...displayFields, ...(guide ? ['Level'] : [])].map((k) => (
                      <td key={k} data-stat={k}>
                        {k === 'My damage'
                          ? characterWeaponDamage(r, summary) ?? 'Sync needed'
                          : k === 'My armor'
                            ? characterArmorRating(r, summary) ?? 'Sync needed'
                          : fact(r, k) ?? '—'}
                      </td>
                    ))}
                    {effects && (
                      <td className="effectText" data-stat="Effects">
                        {fact(r, 'Effects') || '—'}
                      </td>
                    )}
                    <td className="pair" onClick={(e) => e.stopPropagation()}>
                      <label>
                        <input
                          type="checkbox"
                          checked={picked}
                          disabled={!picked && selected.length >= 3}
                          aria-label={'Compare ' + r.name + ' ' + r.form}
                          onChange={() => toggle(r)}
                        />
                        <span>Compare</span>
                      </label>
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
        {!rows.length && (
          <p>
            {current.error?.message ||
              (current.isLoading
                ? 'Reading the guide…'
                : 'No items match these filters.')}
          </p>
        )}
        {!guide && (count > 45 || cursor > 0) && (
          <div className="pagination">
            <button
              className="soft"
              disabled={!cursor}
              onClick={() => {
                set({ cursor: Math.max(0, cursor - 45) })
                window.scrollTo(0, 0)
              }}
            >
              Previous
            </button>
            <small>
              {cursor + 1}–{Math.min(cursor + 45, count)} of {fmt(count)}
            </small>
            <button
              className="soft"
              disabled={cursor + 45 >= count}
              onClick={() => {
                set({ cursor: cursor + 45 })
                window.scrollTo(0, 0)
              }}
            >
              Next
            </button>
          </div>
        )}
        <p className="footnote">
          {guide
            ? 'Level shows the guide’s typical availability for each material. A dash means the guide gives no level. '
            : ''}
          Base stats come from your classic game. Weapon and armor lists show raw base values plus character-scaled My damage/My armor when the relevant skills are synced; missing sync data leaves the base values visible.{' '}
          {guide
            ? ''
            : 'Leveled items show the first tier. Open an item to see the rest.'}
        </p>
      </div>
      {!!selected.length && (
        <div className="compareBar">
          <div className="chosen">
            {selected.map((r) => (
              <button
                key={r.id}
                onClick={() => toggle(r)}
                aria-label={'Remove ' + r.name}
              >
                <img alt="" src={api + 'art/icon/' + r.id} />
                <span>{r.name}</span>
                <X size={14} />
              </button>
            ))}
          </div>
          <button
            className="primary"
            disabled={selected.length < 2}
            onClick={() => compare(true)}
          >
            <Scale size={17} />
            {selected.length < 2
              ? 'Pick one more'
              : 'Compare ' + selected.length}
          </button>
        </div>
      )}
      {comparing && <Comparison rows={selected} close={() => compare(false)} />}
      {/^(?:family:)?classic:[\w. '-]+:[0-9a-f]{6}$/i.test(slug) && (
        <Detail
          key={slug}
          target={{ id: slug, type: 'items' }}
          close={() => choose('items')}
        />
      )}
    </div>
  )
}
