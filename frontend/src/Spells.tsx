import { useState } from 'react'
import { Names } from './Directory'
import { api, query, Row, useAtlas } from './data'
import {
  creatureHref,
  creaturePhoto,
  spellTitle,
  summonAt,
  summonHP,
  useBestiary,
} from './Bestiary'
import { BookButton } from './Guide'
import { Modal } from './Journal'
import { Search, ChevronRight } from 'lucide-react'
import { SteamButton } from './SteamSync'
const schools = [
  'Alteration',
  'Conjuration',
  'Destruction',
  'Illusion',
  'Mysticism',
  'Restoration',
]
const ranks = ['Novice', 'Apprentice', 'Journeyman', 'Expert', 'Master']
function effect(e: Row) {
  return [
    spellTitle(e.name),
    e.amount ? e.amount + ' pts' : '',
    e.seconds ? e.seconds + ' sec' : '',
    e.area ? e.area + ' ft' : '',
  ]
    .filter(Boolean)
    .join(' · ')
}
function EffectIcon({ s }: { s: Row }) {
  const icon = s.effects[0]?.icon || s.school
  return icon ? (
    <img
      loading="lazy"
      className="effectIcon"
      src={api + 'art/field/' + icon}
      alt=""
      onError={(e) => (e.currentTarget.style.visibility = 'hidden')}
    />
  ) : null
}
export function Spells({ teacher = '', reference = false }: { teacher?: string; reference?: boolean }) {
  const bestiary = useBestiary().data
  const character = useAtlas().summary.character
  const player = Number(character.level) || 1
  const magic = character.steam?.magic
  const known = new Set<string>(magic?.spells || [])
  const { data: costs } = query('characters/' + character.id + '/spell-costs', !!magic?.skills)
  const { data, error } = query('reference/spells')
  const info = query('reference/fieldbook').data
  const [school, select] = useState(''),
    [rank, level] = useState(''),
    [category, filter] = useState(
      '',
    ),
    [text, find] = useState(teacher),
    [selected, show] = useState<Row | null | undefined>(
      teacher.startsWith('classic:') ? undefined : null,
    ),
    [sort, order] = useState('Name')
  const rows: Row[] = (data || []).filter(
    (s: Row) =>
      (reference ? !s.playerSource && !known.has(s.id) : !!s.playerSource || (s.kind === 'Spell' && known.has(s.id) && !s.name.toLowerCase().includes('blessing'))) &&
      (!school || s.school === school) &&
      (!rank || s.rank === rank) &&
      (!category ||
        (category === 'Known' && known.has(s.id)) ||
        category === s.kind ||
        (category === 'Review' && s.guide && !s.checked)) &&
      [
        spellTitle(s.name),
        s.id,
        s.editor,
        s.school,
        ...s.vendors,
        ...s.effects.map((e: Row) => spellTitle(e.name)),
      ]
        .join(' ')
        .toLowerCase()
        .includes(text.toLowerCase().trim()),
  )
  if (sort === 'Rank')
    rows.sort((a, b) => ranks.indexOf(a.rank) - ranks.indexOf(b.rank))
  if (sort === 'Cost') rows.sort((a, b) => (costs?.[a.id] ?? a.cost) - (costs?.[b.id] ?? b.cost))
  const detail =
    selected === undefined ? data?.find((s: Row) => s.id === teacher) : selected
  const spell = detail && bestiary?.bySpell[detail.id]
  const summoned = spell && bestiary?.byName[summonAt(spell, player).entry]
  return (
    <div className="spellGuide">
      <div className="pagehead">
        <h1>{reference ? 'NPC and other magic' : 'Spells'}</h1>
        <div className="line wrap">
          <a href={reference ? '#spells' : '#magic-reference'} className="beastSwitch">
            {reference ? 'Player spells' : 'NPC and other magic'} <ChevronRight size={15} />
          </a>
          {!reference && <SteamButton />}
          <a href="#creatures/summons" className="beastSwitch">
            Browse summons <ChevronRight size={15} />
          </a>
          {info?.guide && <BookButton start={26} end={30} />}
        </div>
      </div>
      <div className="schoolCards">
        {schools.map((s) => (
          <button
            key={s}
            aria-pressed={school === s}
            onClick={() => select(school === s ? '' : s)}
          >
            <img alt="" src={api + 'art/field/' + s} />
            <span>{s}</span>
          </button>
        ))}
      </div>
      <div className="line wrap spellFilters">
        <div className="searchbox">
          <Search size={17} />
          <input
            type="search"
            aria-label="Find spells"
            placeholder="Spell, effect or teacher…"
            value={text}
            onChange={(e) => find(e.target.value)}
          />
        </div>
        <select
          aria-label="Spell type"
          value={category}
          onChange={(e) => filter(e.target.value)}
        >
          <option value="">{reference ? 'All reference records' : 'All player spells'}</option>
          {!reference && magic?.spells && <option value="Known">Known in save</option>}
          {reference && ['Spell', 'Power', 'Lesser power', 'Ability', 'Disease', 'Poison'].map(
            (v) => (
              <option key={v}>{v}</option>
            ),
          )}
        </select>
        <select
          aria-label="Skill rank"
          value={rank}
          onChange={(e) => level(e.target.value)}
        >
          <option value="">All ranks</option>
          {ranks.map((v) => (
            <option key={v}>{v}</option>
          ))}
        </select>
        <select
          aria-label="Sort spells"
          value={sort}
          onChange={(e) => order(e.target.value)}
        >
          {['Name', 'Rank', 'Cost'].map((v) => (
            <option value={v} key={v}>
              Sort by {v.toLowerCase()}
            </option>
          ))}
        </select>
        <button
          className="link"
          onClick={() => {
            select('')
            level('')
            find('')
            filter('')
            order('Name')
          }}
        >
          Reset
        </button>
      </div>
      <details>
        <summary>How spell costs are estimated</summary>
        <p>
          Each effect uses its base cost, magnitude, duration, area and range.
          Saved school skill and Luck adjust the result. Fixed cost spells use
          their recorded cost. Sync a Classic save to refresh these values.
          Temporary effects and changes to game settings can alter the in-game cost.
        </p>
        <p>
          <a href="https://cs.uesp.net/wiki/Category:Spell_Cost" target="_blank" rel="noreferrer">UESP cost formula</a>
          {' · '}
          <a href="https://en.uesp.net/wiki/Oblivion:Spells" target="_blank" rel="noreferrer">UESP spells</a>
          {' · '}
          <a href="https://en.uesp.net/wiki/Oblivion:List_of_Spells_by_Effect" target="_blank" rel="noreferrer">Spells by effect</a>
        </p>
      </details>
      {!data ? (
        <p>{error?.message || 'Reading the spell tables…'}</p>
      ) : (
        <>
          <div className="line split wrap">
            <h2>
              {school || 'All schools'} · {rows.length}
            </h2>
            <small>
              {reference ? 'Abilities, blessings and other records' : 'Spells with evidence of player availability'}
              {' · '}{costs ? 'Estimated cost from saved skills' : 'Base cost · sync a save for estimates'}
            </small>
          </div>
          <div className="spellTable">
            <div className="spellRow heading">
              <span>Name</span>
              <span>Skill level</span>
              <span>Range</span>
              <span>Effect</span>
              <span>Cost</span>
            </div>
            {rows.map((s) => (
              <button key={s.id} className="spellRow" onClick={() => show(s)}>
                <span>
                  <EffectIcon s={s} />
                  <span>
                    <b>{spellTitle(s.name)}</b>
                    <small>
                      {s.school || 'Other'} · {s.kind}
                    </small>
                  </span>
                </span>
                <span>{s.rank || '—'}</span>
                <span>
                  {[...new Set(s.effects.map((e: Row) => e.target))].join(
                    ' / ',
                  )}
                </span>
                <span>
                  {s.effects.map(effect).join(' + ') || 'No recorded effects'}
                </span>
                <span>
                  {costs?.[s.id] != null ? costs[s.id] : s.cost + ' base'}
                  <ChevronRight size={16} />
                </span>
              </button>
            ))}
            {!rows.length && (
              <p>No matches. Try another school or reset the filters.</p>
            )}
          </div>
          {info?.guide && (
            <p>
              <small>
                Across all records, {info.spellNames} name matches in Prima’s
                school and tome tables. {info.spellMatches} also match a school,
                rank and range. Check individual entries for differences.
              </small>
            </p>
          )}
        </>
      )}
      {detail && (
        <Modal label="Spell details" close={() => show(null)}>
          <div className="eyebrow">
            {detail.school} · {detail.kind}
          </div>
          <h2 className="line">
            <EffectIcon s={detail} />
            <Names text={spellTitle(detail.name)} />
          </h2>
          <p>
            {detail.rank} · Base cost {detail.cost}
            {costs?.[detail.id] != null ? ` · Estimated casting cost ${costs[detail.id]}` : ''}
            {detail.auto ? ' · Auto-calculated' : ' · Fixed base cost'}
          </p>
          {detail.auto && detail.calculatedBase != null && detail.calculatedBase !== detail.cost && (
            <p>Effect calculation gives a base cost of {detail.calculatedBase}. The game record may differ.</p>
          )}
          <p><small>Availability · {detail.playerSource || 'Player access unverified'}</small></p>
          {detail.effects.map((e: Row, i: number) => (
            <div className="spellEffect" key={i}>
              <b>{effect(e)}</b>
              <small>
                {e.school} · {e.target} · {e.code}
              </small>
            </div>
          ))}
          {summoned && (
            <a href={creatureHref(summoned.name)} className="spellBeast">
              {summoned.image && <img alt="" src={creaturePhoto(summoned)} />}
              <span>
                <b>{summoned.name}</b>
                <small>
                  {summonHP(spell, player) ?? 'Variable'} health ·{' '}
                  {spell.seconds} sec · View creature
                </small>
              </span>
              <ChevronRight size={16} />
            </a>
          )}
          {detail.mixed && (
            <p>
              Multiple schools. The displayed school follows a matching standard
              guide entry or an estimate based on the effects.
            </p>
          )}
          {!!detail.vendors.length && (
            <>
              <h3>Potential teachers</h3>
              <p>
                <Names text={detail.vendors.join(' · ')} />
              </p>
              <small>
                Spell sellers with this record. Access can depend on faction
                membership and other conditions.
              </small>
            </>
          )}
          {detail.page && (
            <>
              <h3>{detail.checked ? 'Guide match' : 'Guide difference'}</h3>
              <p>
                Prima lists {detail.guide[3]} · {detail.guide[1]} ·{' '}
                {detail.guide[2]}. The table above uses the game record.
              </p>
              <BookButton start={detail.page} end={detail.page} />
            </>
          )}
          <p>
            <small>
              {detail.editor} · {detail.id}
            </small>
          </p>
        </Modal>
      )}
    </div>
  )
}
