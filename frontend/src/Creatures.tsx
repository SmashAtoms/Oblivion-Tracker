import { useState } from 'react'
import {
  ArrowLeft,
  ArrowRight,
  Search,
  PawPrint,
  Sparkles,
  Shield,
  Heart,
  ChevronRight,
} from 'lucide-react'
import { api, Row, useAtlas } from './data'
import { Names, foldName } from './Directory'
import { BookButton } from './Guide'
import { wikiUrl } from './Almanac'
import { useFilters, Chips } from './Journal'
import {
  creatureHref,
  creaturePhoto,
  creatureLevel,
  stat,
  summonAt,
  summonHP,
  useBestiary,
} from './Bestiary'

const groups = [
  'Animals',
  'Monsters',
  'Goblins',
  'Undead',
  'Daedra',
  'Shivering Isles',
]
function Photo({ r }: { r: Row }) {
  const [failed, setFailed] = useState(false)
  const fallback = api + 'art/icon/' + r.actor?.id
  return !failed ? (
    <img loading="lazy" src={r.image || r.photo ? creaturePhoto(r) : fallback} alt={r.name} onError={(e) => {
      if (e.currentTarget.src !== fallback) e.currentTarget.src = fallback
      else setFailed(true)
    }} />
  ) : (
    <PawPrint />
  )
}
function Traits({ a }: { a: Row }) {
  const effects: Row[] = []
  for (const ability of a.abilities.filter((v: Row) => v.kind === 4))
    for (const e of ability.effects)
      if (
        e.code !== 'SEFF' &&
        !effects.some((v) => v.code === e.code && v.amount === e.amount)
      )
        effects.push(e)
  const diseases = [
    ...new Set<string>(
      a.abilities.filter((v: Row) => v.kind === 1).map((v: Row) => v.name),
    ),
  ]
  return (
    <>
      <div className="beastTraits">
        {effects.map((e: Row) => (
          <span
            key={e.code + e.amount}
            className={e.code.startsWith('WK') ? 'weak' : ''}
          >
            {e.name}
            {e.amount
              ? ' ' + e.amount + (e.code === 'REHE' ? ' / sec' : '%')
              : ''}
          </span>
        ))}
      </div>
      {diseases.length > 0 && (
        <div className="beastDisease">
          <b>Disease risk</b>
          <p>{diseases.join(' · ')}</p>
          <small>
            {diseases.length > 1
              ? 'Possible diseases from the encounter’s disease pool.'
              : 'Carried by this creature.'}{' '}
            Check your active effects after combat.
          </small>
        </div>
      )}
    </>
  )
}
function SummonCard({ s, data, level }: { s: Row; data: Row; level: number }) {
  const t = summonAt(s, level),
    r = data.byName[t.entry],
    hp = summonHP(s, level)
  return (
    <article className="summonCard">
      <a className="summonPortrait" href={creatureHref(r.name)}>
        <Photo r={r} />
      </a>
      <div>
        <small>{s.kind === 'Spell' ? s.rank + ' · Conjuration' : s.kind}</small>
        <h3>
          <a href={(s.kind === 'Spell' ? '#spells/' : '#magic-reference/') + encodeURIComponent(s.id)}>{s.name}</a>
        </h3>
        <p className="summonNumbers">
          <b>
            {hp ?? 'Variable'} health
            {stat(t.actor, 'health', level) == null && hp != null
              ? ' (UESP)'
              : ''}
          </b>
          <span>{s.seconds} sec</span>
          <span>{s.cost} base magicka</span>
        </p>
        <p>
          {s.vendors.length > 0 ? (
            <>
              <span className="muted">Teachers </span>
              <Names text={s.vendors.join(' · ')} />
            </>
          ) : (
            s.source
          )}
        </p>
        {s.vendors.length > 0 && s.source && <small>{s.source}</small>}
        <a className="beastTextLink" href={creatureHref(r.name)}>
          Creature stats <ArrowRight size={14} />
        </a>
        {(s.checks.uesp?.match === false ||
          s.checks.prima?.match === false) && (
          <small className="beastDifference">
            Source difference recorded. Game stats shown.
          </small>
        )}
        <details className="summonEvidence">
          <summary>Summoned creature details</summary>
          <p>
            Creature level {creatureLevel(t.actor, level)} ·{' '}
            {stat(t.actor, 'magicka', level) ?? 'Auto'} magicka · {t.actor.soul}{' '}
            soul
          </p>
          <Traits a={t.actor} />
          {stat(t.actor, 'health', level) == null && (
            <p>
              Health is the UESP reference for an actor with automatic game
              stats.
            </p>
          )}
        </details>
        <details className="summonEvidence">
          <summary>Spell cross-checks</summary>
          <p>
            UESP spell ID &amp; duration{' '}
            {s.checks.spell?.match ? 'agree' : 'await comparison'}.
          </p>
          {s.checks.uesp?.match === false && (
            <p>
              UESP lists {s.checks.uesp.health} health. The game record gives{' '}
              {summonHP(s, level)} at this preview level.
            </p>
          )}
          {s.checks.prima?.seconds != null && (
            <p>
              Prima lists {s.checks.prima.seconds} sec. Game duration{' '}
              {s.seconds} sec.
              {s.checks.prima.page
                ? ' See p. ' + s.checks.prima.page + '.'
                : ''}
            </p>
          )}
          {!s.checks.prima?.checked && (
            <p>No individual Prima spell comparison is recorded.</p>
          )}
          <p>
            Summons use their own creature records. Their defenses and
            statistics may differ from the wild encounter.
          </p>
        </details>
      </div>
    </article>
  )
}
function Checks({ r, data }: { r: Row; data: Row }) {
  const checks: Row[] = r.checks
  return (
    <details className="beastChecks">
      <summary>Sources &amp; cross-checks</summary>
      <p>
        Classic game records are shown above. UESP is the February 2025 archive.
        Prima references use the supplied Game of the Year guide.
      </p>
      <p>
        <a href={wikiUrl(r.article)} target="_blank" rel="noreferrer">
          UESP creature article ↗
        </a>
        {r.prima && (
          <>
            {' '}
            · Prima p. {r.prima.page}
            {!Object.keys(r.prima.stats).length ? ' · name mention only' : ''}
          </>
        )}
      </p>
      {checks.length > 0 ? (
        <div className="beastCheckTable">
          <div>
            <b>Field</b>
            <b>Source</b>
            <b>Reference</b>
            <b>Game</b>
          </div>
          {checks.map((c: Row, i: number) => (
            <div key={i} className={!c.match ? 'difference' : ''}>
              <span>{c.field}</span>
              <span>{c.source}</span>
              <span>{String(c.reference)}</span>
              <span>
                {String(c.game)} {c.match ? '✓' : '· differs'}
              </span>
            </div>
          ))}
        </div>
      ) : (
        <p>
          This entry has source references. Individual stat agreement has not
          been established.
        </p>
      )}
      <p>
        Each entry, source text and picture has a SHA-256 checksum. A checksum
        records the version checked and does not establish factual agreement.
      </p>
      <a
        href="/atlas-creatures/index.json"
        download="Atlas-Creature-Checks.json"
      >
        Download references &amp; checksums (.json)
      </a>
      <p>
        <small>{data.credit}</small>
      </p>
    </details>
  )
}
export function Creatures({ slug = '' }: { slug?: string }) {
  const { data, error } = useBestiary()
  const profile = useAtlas().summary.character
  const [f, update] = useFilters('creatures')
  const [level, setLevel] = useState(Number(profile.level) || 1)
  const summons = slug === 'summons'
  const r = data?.byName[slug]
  const term = foldName(f.q || '')
  if (!data)
    return (
      <div className="bestiary">
        <h1>Creatures</h1>
        <p>{error?.message || 'Opening the illustrated bestiary…'}</p>
      </div>
    )
  const entries: Row[] = data.creatures.filter(
    (v: Row) =>
      (!f.group || v.group === f.group) && (!term || v.search.includes(term)),
  )
  const spells: Row[] = data.summons.filter(
    (s: Row) =>
      (!f.rank ||
        (f.rank === 'Powers'
          ? s.kind !== 'Spell'
          : s.kind === 'Spell' && s.rank === f.rank)) &&
      (!term ||
        foldName(
          [s.name, s.creature, s.source, ...s.vendors].join(' '),
        ).includes(term)),
  )
  const bar = (
    <label className="beastLevel">
      Preview at player level{' '}
      <input
        aria-label="Preview player level"
        type="number"
        min="1"
        max="255"
        value={level}
        onChange={(e) =>
          setLevel(Math.min(255, Math.max(1, Number(e.target.value) || 1)))
        }
      />
    </label>
  )
  if (slug && !summons && !r)
    return (
      <div className="bestiary">
        <a href="#creatures">← Creatures</a>
        <h1>Creature unavailable</h1>
        <p>Choose an entry from the bestiary.</p>
      </div>
    )
  if (r) {
    const a = r.actor,
      lvl = creatureLevel(a, level),
      hp = stat(a, 'health', level)
    const siblings: Row[] = data.creatures.filter(
      (v: Row) => v.family === r.family && v.name !== r.name,
    )
    return (
      <div className="bestiary beastArticle">
        <a className="beastTextLink" href="#creatures">
          <ArrowLeft size={16} /> Back to creatures
        </a>
        <div className="beastArticleHead">
          <div className="beastLargePhoto">
            <Photo r={r} />
            <small>
              Original game image via UESP
              {r.group === 'Shivering Isles'
                ? ' · Some ranks share a family portrait'
                : ''}
            </small>
          </div>
          <div>
            <div className="eyebrow">
              {r.group}
              {r.group !== a.kind ? ' · ' + a.kind : ''}
            </div>
            <h1>{r.name}</h1>
            <p className="beastBlurb">{r.blurb}</p>
            {r.variant && <p>{r.variant}</p>}
            <div className="beastStats">
              <div>
                <Heart size={17} />
                <strong>{hp ?? r.wikiHpLabel ?? 'Auto'}</strong>
                <small>Health{hp === null ? ' · UESP reference' : ''}</small>
              </div>
              <div>
                <Shield size={17} />
                <strong>{lvl}</strong>
                <small>Creature level</small>
              </div>
              <div>
                <strong>{a.soul}</strong>
                <small>Soul</small>
              </div>
            </div>
            {r.encounter != null && (
              <p className="muted">
                Typical encounters from player level {r.encounter}
                {r.encounter !== lvl
                  ? ' · creature level and encounter threshold differ'
                  : ''}
                .
              </p>
            )}
            {bar}
            {a.scaled && (
              <p>
                <small>
                  Stats scale with player level. Effective creature level {lvl},
                  after the record’s level limits.
                </small>
              </p>
            )}
            <div className="line wrap">
              {r.prima && (
                <BookButton start={r.prima.page} end={r.prima.page} />
              )}
              <a
                className="beastTextLink"
                href={wikiUrl(r.article)}
                target="_blank"
                rel="noreferrer"
              >
                UESP article ↗
              </a>
            </div>
          </div>
        </div>
        <div className="beastColumns">
          <section>
            <h2>Combat &amp; defenses</h2>
            <Traits a={a} />
            <div className="beastMinorStats">
              {['magicka', 'fatigue', 'damage'].map((k) => (
                <div key={k}>
                  <span>{k === 'damage' ? 'Attack damage' : k}</span>
                  <b>
                    {k === 'damage'
                      ? (a.damage ?? 'Weapon')
                      : (stat(a, k, level) ?? 'Auto')}
                  </b>
                </div>
              ))}
            </div>
            <small>
              Representative encounter record. Equipment, spells, scripts and
              difficulty can affect combat.
            </small>
          </section>
          <section>
            <h2>Notable drops</h2>
            <p className="muted">Wild encounters · random loot can vary</p>
            <div className="beastDrops">
              {r.drops.map((d: Row, i: number) => (
                <div key={i}>
                  {d.id ? (
                    <a href={'#items/' + encodeURIComponent(d.id)}>
                      {d.name}
                      <ChevronRight size={15} />
                    </a>
                  ) : (
                    <span>{d.name}</span>
                  )}
                  {d.chance != null && <small>{d.chance}% chance</small>}
                </div>
              ))}
            </div>
            {!r.drops.length && (
              <p>
                No ordinary loot is indexed for this representative record.
                Quest rewards and scripted drops may differ.
              </p>
            )}
            <small>Summoned allies do not provide normal corpse loot.</small>
          </section>
        </div>
        {!!r.spells.length && (
          <section className="beastSection">
            <div className="line split wrap">
              <h2>Summon this creature</h2>
              <a href="#creatures/summons">All summons →</a>
            </div>
            <p>
              Summoned versions use their own records. Duration and base magicka
              are shown for each spell.
            </p>
            <div className="summonGrid">
              {r.spells.map((s: Row) => (
                <SummonCard key={s.id} s={s} data={data} level={level} />
              ))}
            </div>
          </section>
        )}
        {!!siblings.length && (
          <section className="beastSection">
            <h2>Related creatures</h2>
            <div className="beastSiblings">
              {siblings.map((v) => (
                <a key={v.name} href={creatureHref(v.name)}>
                  {v.name}
                  <ChevronRight size={14} />
                </a>
              ))}
            </div>
          </section>
        )}
        <Checks r={r} data={data} />
      </div>
    )
  }
  return (
    <div className="bestiary">
      <div className="beastHeading">
        <div>
          <div className="eyebrow">
            A field guide to Cyrodiil &amp; the Isles
          </div>
          <h1>{summons ? 'Conjuration summons' : 'Creatures'}</h1>
          <p>
            {summons
              ? 'Choose an ally. Compare its health, duration and where to learn the spell.'
              : 'Know what you’re facing. Browse creatures, defenses and the loot they leave behind.'}
          </p>
        </div>
        <a
          className="beastSwitch"
          href={summons ? '#creatures' : '#creatures/summons'}
        >
          {summons ? <PawPrint size={18} /> : <Sparkles size={18} />}
          {summons ? 'Browse creatures' : 'Browse summons'}
          <ArrowRight size={17} />
        </a>
      </div>
      <div className="beastToolbar">
        <div className="searchbox">
          <Search size={18} />
          <input
            aria-label="Find creatures"
            type="search"
            placeholder={
              summons
                ? 'Spell, creature or teacher…'
                : 'Name, loot, disease or defense…'
            }
            value={f.q || ''}
            onChange={(e) => update({ q: e.target.value })}
          />
        </div>
        {summons ? (
          bar
        ) : (
          <select
            aria-label="Creature family"
            value={f.group || ''}
            onChange={(e) => update({ group: e.target.value })}
          >
            <option value="">All families</option>
            {groups.map((g) => (
              <option key={g}>{g}</option>
            ))}
          </select>
        )}
      </div>
      {summons && (
        <Chips
          active={f.rank || ''}
          set={(rank) => update({ rank })}
          options={[
            ['', 'All summons'],
            'Novice',
            'Apprentice',
            'Journeyman',
            'Expert',
            'Master',
            'Powers',
          ]}
        />
      )}
      <div className="line split">
        <p className="muted">
          {summons ? spells.length : entries.length}{' '}
          {summons ? 'spells & powers' : 'creatures'}
          {!summons
            ? ' · ' + data.stats.photos + ' original UESP pictures'
            : ''}
        </p>
        {(f.q || f.group || f.rank) && (
          <button
            className="link"
            onClick={() => update({ q: '', group: '', rank: '', limit: 24 })}
          >
            Clear filters
          </button>
        )}
      </div>
      {summons ? (
        <>
          <p className="summonNotice">
            Health uses the summoned creature’s record at your preview level.
            Base magicka is before skill adjustments. Powers have their own
            usage limits.
          </p>
          <div className="summonGrid">
            {spells.map((s) => (
              <SummonCard key={s.id} s={s} data={data} level={level} />
            ))}
          </div>
        </>
      ) : (
        <div className="beastGrid">
          {entries.slice(0, f.limit || 24).map((v: Row) => (
            <a className="beastCard" key={v.name} href={creatureHref(v.name)}>
              <div className="beastCardPhoto">
                <Photo r={v} />
                <span>{v.group}</span>
              </div>
              <div className="beastCardBody">
                <h2>
                  {v.name}
                  <ChevronRight size={18} />
                </h2>
                <div className="beastCardStats">
                  <span>
                    <Heart size={14} />
                    {v.actor.scaled ? 'Scaling' : (v.actor.health ?? 'Auto')} HP
                  </span>
                  <span>Level {v.actor.scaled ? 'scales' : v.actor.level}</span>
                  {v.spells.length > 0 && (
                    <Sparkles size={16} aria-label="Summon available" />
                  )}
                </div>
                <p>{v.blurb}</p>
                <small>
                  {v.drops
                    .filter(
                      (d: Row) =>
                        d.category === 'Ingredients' ||
                        d.category === 'Ingredient',
                    )
                    .map((d: Row) => d.name)
                    .join(' · ') || v.actor.soul + ' soul'}
                </small>
              </div>
            </a>
          ))}
        </div>
      )}
      {!summons && entries.length > (f.limit || 24) && (
        <button
          className="beastMore"
          onClick={() => update({ limit: (f.limit || 24) + 24 })}
        >
          Show more creatures <ArrowRight size={16} />
        </button>
      )}
      {!entries.length && !summons && (
        <p>No matching creatures. Try another name or clear the filters.</p>
      )}
      <p className="beastFoot">
        Classic &amp; official add-ons · UESP archive + Prima references ·{' '}
        <a
          href="/atlas-creatures/index.json"
          download="Atlas-Creature-Checks.json"
        >
          Download cross-checks
        </a>
      </p>
    </div>
  )
}
