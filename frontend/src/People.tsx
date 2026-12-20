import { useState } from 'react'
import { PersonLife, LifeEvidence } from './PersonLife'
import {
  ArrowUpRight,
  ChevronLeft,
  ChevronRight,
  MapPin,
  Search,
  Shield,
  ShieldCheck,
  Star,
  Users,
} from 'lucide-react'
import { api, useAtlas, Row, query, fmt } from './data'
import { Notes, List, useFilters } from './Journal'
import { Skin } from './Theme'
import { BookButton } from './Guide'
import { Names, foldName, personHref } from './Directory'
import { StoryCoverage, StoryEvidence } from './GuideChecks'
import { useQuestIndex, hallHref } from './QuestIndex'

import { useAlmanac, cityFor, cityHref, QuestRows, wikiUrl } from './Almanac'
const PER_PAGE = 24
export function Portrait({ p, large = false }: { p: Row; large?: boolean }) {
  const [failed, fail] = useState(false)
  return p.photo && !failed ? (
    <img
      className="personArt"
      alt={large ? p.name + ' portrait' : ''}
      src={'/atlas-people/' + p.photo.sha + (large ? '' : '-sm') + '.jpg'}
      loading={large ? 'eager' : 'lazy'}
      onError={() => fail(true)}
    />
  ) : (
    <span className="personArt missing" title="No confirmed portrait">
      <Skin name="portrait" fallback={<Users />} />
      {large && <small>No confirmed portrait</small>}
    </span>
  )
}
function WikiLink({ title, label }: { title: string; label: string }) {
  return (
    <a className="link" target="_blank" rel="noreferrer" href={wikiUrl(title)}>
      {label} <ArrowUpRight size={15} />
    </a>
  )
}
function Status({ status }: { status?: Row }) {
  if (!status) return null
  const Icon = status.base ? ShieldCheck : Shield
  return (
    <small
      className={'actorStatus' + (status.base ? ' protected' : '')}
      title={status.condition || 'Starting game record'}
    >
      <Icon size={15} aria-hidden="true" />
      {status.condition
        ? 'Initially ' + status.label.toLowerCase()
        : status.label}
    </small>
  )
}
function Checks({ p }: { p: Row }) {
  const { directory: d } = useAtlas()
  return (
    <details className="checks personChecks" open>
      <summary>Cross-checks &amp; checksums</summary>
      <StoryEvidence note={p.story} status={p.essential} />
      <h3>Game record</h3>
      <p>Classic · {p.id.split(':').slice(1).join(' · ')}</p>
      {p.rev ? (
        <>
          {!p.story && (
            <a
              className="link"
              href={
                'https://en.uesp.net/w/index.php?title=' +
                encodeURIComponent(p.title) +
                '&oldid=' +
                p.rev
              }
              target="_blank"
              rel="noreferrer"
            >
              UESP revision {p.rev} ↗
            </a>
          )}
          <p>Matches the game record on {p.matched.join(', ')}.</p>
          {p.different.length > 0 && (
            <p>Review (game / UESP) · {p.different.join(' · ')}</p>
          )}
        </>
      ) : (
        <p>No UESP base ID match.</p>
      )}
      {!!p.mentions.length && <h3>Prima pages</h3>}
      {p.mentions.map(([page, clue]: [number, string]) => (
        <div key={page} className="sourcePage">
          <BookButton start={page} end={page} />
          {clue ? 'On the same page · ' + clue : 'Name only'}
          {!p.story && <small>Page text SHA-256 · {d.pages[page]}</small>}
        </div>
      ))}
      {p.photo && (
        <WikiLink title={'File:' + p.photo.file} label="Portrait on UESP" />
      )}
      {Object.entries<string>({
        Profile: p.checksum,
        'Game record': p.recordHash,
        'UESP article': !p.story && p.wikiHash,
        'Original portrait': p.photo?.sha,
        'Prima PDF': !p.story && d.guide,
      }).map(
        ([label, value]) =>
          value && (
            <div className="hashLine" key={label}>
              {label} SHA-256 <code>{value}</code>
            </div>
          ),
      )}
    </details>
  )
}

const biographies: Record<string, string> = {
  'Mankar Camoran':
    'Founder of the Mythic Dawn and author of the four Commentaries. His children, Ruma Camoran and Raven Camoran, serve the cult alongside him.',
  Agata:
    'An Evoker in the Leyawiin Mages Guild. Ask Dagail for a recommendation, then return to Agata about the visions.',
  Jauffre:
    'Grandmaster of the Blades. Bring him the Amulet of Kings at Weynon Priory and ask about assistance before leaving.',
  'Brother Martin':
    'A priest at the Chapel of Akatosh in Kvatch. Jauffre sends you to find him after receiving the Amulet of Kings.',
  Carahil:
    'Head of the Anvil Mages Guild. Speak to her about a recommendation to investigate trouble on the Gold Road.',
  Azzan:
    'The Fighters Guild contact in Anvil. Ask him about contracts at the guild hall.',
  'Lucien Lachance':
    'A Speaker of the Dark Brotherhood and the guild’s first contact for new recruits.',
  'The Gray Fox':
    'Leader of the Thieves Guild. The guild’s fences and doyens can point you toward his assignments.',
  Baurus:
    'A Blade assigned to the Emperor’s protection. He helps trace the Mythic Dawn through the Imperial City.',
}
function Locations({ p }: { p: Row }) {
  const ref = query('reference/index').data
  const index = useQuestIndex().data
  const atlas = useAlmanac().data
  const places: Row[] = atlas
    ? [
        ...atlas.cities.flatMap((c: Row) => c.places),
        ...(atlas.settlements || []),
      ].filter(
        (v: Row) =>
          !v.directoryOnly &&
          v.people.some((person: Row) => person.id === p.id),
      )
    : []
  const halls = Object.values<Row>(index?.halls || {})
    .filter((h) => h.people.some((member: Row) => member.id === p.id))
    .map((h) => h.name)
  const options = [
    ...new Set<string>(
      [
        ...p.site.split(/ · |, /),
        p.city,
        ...halls,
        ...places.map((v) => v.name),
      ].filter(Boolean),
    ),
  ]
  if (!options.length) return null
  return (
    <div className="profilePlaces">
      <MapPin size={17} />
      <span>
        {options.map((name, i) => {
          const location = places.find((v) => v.name === name),
            entry = ref?.names?.[name],
            city = cityFor(name)
          return (
            <span key={name}>
              {i > 0 ? ' · ' : ''}
              {location ? (
                <a className="link" href={location.href}>
                  {name}
                </a>
              ) : index?.halls[name] ? (
                <a className="link" href={hallHref(name)}>
                  {name}
                </a>
              ) : city ? (
                <a href={cityHref(city)} className="link">
                  {name}
                </a>
              ) : ['locations', 'context'].includes(entry?.type) ? (
                <a
                  href={'#locations/' + encodeURIComponent(entry.id)}
                  className="link"
                >
                  {name}
                </a>
              ) : (
                <Names text={name} skip={p.id} />
              )}
            </span>
          )
        })}
      </span>
    </div>
  )
}
function ProfileLoadout({ extra, mankar }: { extra: Row; mankar: boolean }) {
  const { open } = useAtlas()
  const { data: spells, error } = query(
    'reference/spells',
    !!extra.spells.length,
  )
  const list = new Map((spells || []).map((s: Row) => [s.id, s]))
  return (
    <div className="loadout">
      {!!extra.equipment.length && (
        <div>
          <h2>Carried items</h2>
          <p>
            Direct inventory records. Equipment can change with level and quest
            stage.
          </p>
          {extra.equipment.map((r: Row, i: number) => (
            <button
              className="gearRow"
              key={r.id + i}
              onClick={() => open({ ...r, type: 'items' })}
            >
              <img loading="lazy" alt="" src={api + 'art/icon/' + r.id} />
              <span>
                {r.name} {r.count > 1 ? ' × ' + fmt(r.count) : ''}
              </span>
              <ChevronRight size={15} />
            </button>
          ))}
        </div>
      )}
      {!!extra.spells.length && (
        <div>
          <h2>{mankar ? 'Fixed abilities' : 'Spells & abilities'}</h2>
          <p>
            {mankar
              ? 'His other spells scale with skill. They include summoning, Silence, spell reflection, absorption and healing.'
              : 'Expand a spell for its effects. Known spells may be unavailable for purchase.'}
          </p>
          {extra.spells.map((s: Row, i: number) => {
            const record = list.get(s.id) as Row | undefined
            return (
              <details className="actorSpell" key={s.id + i}>
                <summary>
                  {s.name}
                  <small>
                    {[s.kind, s.school].filter(Boolean).join(' · ')}
                  </small>
                </summary>
                {record ? (
                  <>
                    {record.effects.map((e: Row, k: number) => (
                      <span key={k}>
                        {[
                          e.name,
                          e.amount ? e.amount + ' pts' : '',
                          e.seconds ? e.seconds + ' sec' : '',
                          e.target,
                        ]
                          .filter(Boolean)
                          .join(' · ')}
                      </span>
                    ))}
                    <a
                      className="link"
                      href={'#magic-reference/' + encodeURIComponent(s.id)}
                    >
                      Open spell guide <ChevronRight size={14} />
                    </a>
                  </>
                ) : (
                  error?.message || 'Reading spell…'
                )}
              </details>
            )
          })}
        </div>
      )}
    </div>
  )
}

const storeCategoryLinks: Record<string, [string, string]> = {
  Weapons: ['Weapons', 'Weapons'],
  Armor: ['Armor', 'Armor'],
  Clothing: ['Armor', 'Clothing'],
  Ammunition: ['Weapons', 'Arrows'],
  Books: ['Books', 'Books'],
  Ingredients: ['Alchemy', 'Ingredients'],
  Potions: ['Alchemy', 'Potions'],
  Apparatus: ['Alchemy', 'Apparatus'],
}

function StoreCatalog({ p, extra }: { p: Row; extra: Row }) {
  const { data: spells, error } = query('reference/spells')
  const facts = extra.facts || {}
  const categories = String(facts.sells || '')
    .split(/\s*[·,]\s*/)
    .map((v) => v.replace(/^sells\s+/i, '').trim())
    .filter(Boolean)
  const known = new Set<string>(extra.spells?.map((s: Row) => s.id) || [])
  const soldSpells = (spells || []).filter((s: Row) =>
    s.vendors?.some((name: string) => name.toLowerCase() === p.name.toLowerCase()),
  )
  const stock = (extra.equipment || []) as Row[]
  const hasStore = categories.length || soldSpells.length || stock.length || p.services.includes('Merchant') || p.services.includes('Sells spells')
  if (!hasStore) return null
  const uniqueCategories = Array.from(new Set(categories))
  return (
    <section className="storeCatalog" aria-label={p.name + ' store catalog'}>
      <div className="storeHeading">
        <div>
          <span className="eyebrow">Plan your visit</span>
          <h2>{facts.store || 'Store catalog'}</h2>
        </div>
        <span className="storeKind">{p.services.includes('Sells spells') ? 'Spell seller' : 'Merchant'}</span>
      </div>
      {uniqueCategories.length > 0 && (
        <>
          <h3>Store categories</h3>
          <div className="storeCategoryLinks">
            {uniqueCategories.map((category) => {
              const link = storeCategoryLinks[category]
              return link ? (
                <a key={category} href={'#items/' + encodeURIComponent(link[0])}>
                  <strong>{category}</strong><small>Open {link[1].toLowerCase()} in the Item guide</small>
                </a>
              ) : (
                <span key={category}><strong>{category}</strong><small>Category recorded in the local guide</small></span>
              )
            })}
          </div>
        </>
      )}
      {stock.length > 0 && (
        <>
          <h3>Recorded inventory</h3>
          <div className="storeItemLinks">
            {stock.map((item: Row, i: number) => (
              <a key={item.id + i} href={'#items/' + encodeURIComponent(item.id)}>
                <strong>{item.name}</strong><small>{item.count > 1 ? '× ' + item.count + ' · ' : ''}Open item guide</small>
              </a>
            ))}
          </div>
        </>
      )}
      {p.services.includes('Sells spells') && (
        <>
          <h3>Spells sold here</h3>
          {soldSpells.length ? (
            <div className="storeItemLinks">
              {soldSpells.slice(0, 24).map((spell: Row) => (
                <a key={spell.id} href={'#spells/' + encodeURIComponent(spell.id)}>
                  <strong>{spell.name}</strong><small>{[spell.school, spell.rank].filter(Boolean).join(' · ') || 'Open spell guide'}</small>
                </a>
              ))}
            </div>
          ) : (
            <p className="storeNote">The game records this person as a spell seller, but no directly attributed spell list is available in the current catalog.</p>
          )}
          {soldSpells.length > 24 && <small>{soldSpells.length - 24} more spells are available in the spell guide.</small>}
        </>
      )}
      {known.size > 0 && !soldSpells.length && <p className="storeNote">Known abilities are shown under Items &amp; magic. They are not automatically treated as shop stock.</p>}
      {error && <small className="storeNote">Spell catalog unavailable: {error.message}</small>}
    </section>
  )
}

function ProfilePage({ p }: { p: Row }) {
  const { cid, change, busy, directory } = useAtlas()
  const state = query('people/' + p.id + '?character_id=' + cid, p.tracked)
  const r = state.data
  const { data, error } = useAlmanac(!p.catalogOnly)
  const extra = p.catalogOnly ? undefined : data?.profiles[p.id],
    facts = extra?.facts || {}
  const [section, show] = useState('Overview')
  const first =
    p.story?.matched[0]?.page ??
    (p.mentions.find((v: any) => v[1]) || p.mentions[0])?.[0]
  const contacts: Row[] = (extra?.connections || [])
    .map((id: string) => directory.byId[id])
    .filter(Boolean)
  const spells = extra?.spells.length || 0,
    gear = extra?.equipment.length || 0
  const level = p.level
    ? String(p.level)
    : facts.level
        ?.replace(/^PC\b|^PC(?=[+-])/, 'Your level')
        .replace('Your level+0', 'Your level')
        .replace(/(Your level)([+-])(\d)/, '$1 $2 $3')
  const affiliation =
    p.name === 'Mankar Camoran'
      ? 'Mythic Dawn · Leader'
      : p.affiliations.join(' / ')
  const details = [
    ['Gender', p.gender],
    ['Level', level],
    ['Health', facts.health],
    ['Magicka', facts.magicka],
    ['Essential', !p.essential && facts.essential],
    ['Barter gold', facts.gold],
    ['Sells', facts.sells],
    ['Buys', facts.buys],
    ['Home', facts.house],
    ['Store', facts.store],
  ].filter(([k, v]) => v && v !== p.site)
  const bio = p.story?.blurb || biographies[p.name]
  const sections = [
    'Overview',
    ...(gear || spells ? ['Items & magic'] : []),
    ...(p.tracked ? ['My notes'] : []),
    ...(p.catalogOnly ? [] : ['Sources']),
  ]
  return (
    <article className="personSheet">
      <div className="line split wrap profileCrumbs">
        <a href="#people" className="back">
          <ChevronLeft size={16} />
          People
        </a>
        {p.title && <WikiLink title={p.title} label="UESP article" />}
      </div>
      <div className="profileLayout">
        <div className="profileAside">
          <Portrait p={p} large />
          <div className="profileStats">
            <div className="eyebrow">Character details</div>
            <dl>
              {details.map(([name, value]) => (
                <div key={name}>
                  <dt>{name}</dt>
                  <dd>
                    {['Health', 'Magicka'].includes(name) &&
                    /\bPC\b/.test(value) ? (
                      <details className="statFormula">
                        <summary>Scales with level</summary>
                        {String(value)
                          .replaceAll('PC', 'your level')
                          .replaceAll('x(', ' × (')}
                      </details>
                    ) : (
                      String(value).replaceAll('PC', 'your level')
                    )}
                  </dd>
                </div>
              ))}
            </dl>
          </div>
        </div>
        <div className="profileStory">
          <div className="profileIdentity">
            <div className="eyebrow">{p.realm}</div>
            <h1>{p.name}</h1>
            <div className="actorRole">
              {[...new Set([p.race, p.job, affiliation])]
                .filter(Boolean)
                .join(' · ')}
              <Status status={p.essential} />
            </div>
          </div>
          {p.essential?.condition && (
            <div className="actorCondition">{p.essential.condition}</div>
          )}
          <Locations p={p} />
          <div className="line wrap profileActions">
            {r && (
              <>
                <button
                  className={'soft ' + (r.state.favorite ? 'gold' : '')}
                  disabled={busy}
                  onClick={() => change(r, { favorite: !r.state.favorite })}
                >
                  <Star
                    size={16}
                    fill={r.state.favorite ? 'currentColor' : 'none'}
                  />
                  {r.state.favorite ? 'Favorited' : 'Favorite'}
                </button>
                <label className="tick">
                  <input
                    type="checkbox"
                    disabled={busy}
                    checked={!!r.state.done}
                    onChange={() => change(r, { done: !r.state.done })}
                  />
                  Met
                </label>
              </>
            )}
            {first && <BookButton start={first} end={first} />}
          </div>
          {state.error && <p>{state.error.message}</p>}
          <div className="readingTabs" aria-label="Profile sections">
            {sections.map((s) => (
              <button
                key={s}
                aria-pressed={section === s}
                onClick={() => show(s)}
              >
                {s}
              </button>
            ))}
          </div>
          <div className="storySection" hidden={section !== 'Overview'}>
            {bio && (
              <section className="profileIntroduction"><span className="eyebrow">At a glance</span>
                <p className="profileLead"><Names text={bio} skip={p.id} /></p>
              </section>
            )}
            {extra && <StoreCatalog p={p} extra={extra} />}
            <PersonLife p={p} />
            {!!p.quests.length && (
              <div className="profileQuests">
                <h2>
                  Related quests <small>{p.quests.length}</small>
                </h2>
                <QuestRows rows={p.quests} />
              </div>
            )}
            {p.name === 'Mankar Camoran' && (
              <details className="profileChapter">
                <summary>Story & encounters · Spoilers</summary>
                <p>
                  <strong>Lake Arrius Caverns.</strong> At the shrine, Mankar
                  addresses the Mythic Dawn before slipping through a portal
                  with the Amulet of Kings. The book he leaves behind, the
                  Mysterium Xarxes, is the key to following him.
                </p>
                <p>
                  <strong>Paradise.</strong> The portal leads to a realm of his
                  own making. His children join him in the palace of Carac
                  Agaialor. Recover the Amulet there before returning to Martin.
                </p>
              </details>
            )}
            {!!contacts.length && (
              <div className="actorLinks">
                <h2>
                  {p.name === 'Mankar Camoran' ? 'Family' : 'Related people'}
                </h2>
                <div>
                  {contacts.map((a) => (
                    <a href={personHref(a)} key={a.id}>
                      <Portrait p={a} />
                      <span>
                        {a.name}
                        <small>{a.job}</small>
                      </span>
                    </a>
                  ))}
                </div>
              </div>
            )}
            {!!extra?.topics?.length && (
              <div className="profileTopics">
                <h2>Further reading on UESP</h2>
                <div className="line wrap">
                  {extra.topics.map((section: string) => (
                    <WikiLink
                      key={section}
                      title={p.title + '#' + section}
                      label={section}
                    />
                  ))}
                </div>
              </div>
            )}
            {!bio &&
              !p.services.length &&
              !p.quests.length &&
              !extra?.topics?.length &&
              !contacts.length && (
                <p>
                  {p.site ? 'Recorded at ' + p.site + '. ' : ''}
                  {p.tracked
                    ? 'Use My notes to record where you met this character.'
                    : 'This entry is a reference for a Classic game record.'}
                </p>
              )}
          </div>
          {section === 'Items & magic' && extra && (
            <ProfileLoadout
              extra={extra}
              mankar={p.name === 'Mankar Camoran'}
            />
          )}
          {r && (
            <div className="profileNotes" hidden={section !== 'My notes'}>
              <h2>My notes</h2>
              <Notes
                initial={r.state.notes}
                save={(notes) => change(r, { notes })}
              />
            </div>
          )}
          {section === 'Sources' && (
            <div className="actorSources">
              {p.title && (
                <WikiLink title={p.title} label="Read the full UESP article" />
              )}
              <Checks p={p} />
              <LifeEvidence p={p} />
            </div>
          )}
          {error && <small>{error.message}</small>}
        </div>
      </div>
    </article>
  )
}
// Keep catalog links usable even on hosts without the private reference files.
function CatalogProfile({ id }: { id: string }) {
  const { cid } = useAtlas()
  const { data: r, error } = query(
    'people/' + encodeURIComponent(id) + '?character_id=' + cid,
  )
  if (!r)
    return (
      <p>
        <a href="#people" className="back">
          People
        </a>{' '}
        · {error?.message || 'Opening person…'}
      </p>
    )
  return (
    <ProfilePage
      key={r.id}
      p={{
        ...r,
        catalogOnly: true,
        tracked: true,
        realm: 'Classic catalog',
        site: r.info['Recorded placement'] || '',
        city: '',
        affiliations: [r.info.Affiliations].filter(Boolean),
        services: [],
        mentions: [],
        quests: r.links.filter((l: Row) => l.type === 'quests'),
      }}
    />
  )
}
export function People({ slug }: { slug: string }) {
  const { directory: d, directoryError } = useAtlas()
  const [f, set] = useFilters('people:filters:1')
  const [q, find] = useState(f.q || '')
  const [showInfo, info] = useState(false)
  const letter = f.letter || '',
    status = d?.coverage ? f.status || '' : '',
    service = f.service || '',
    city = f.city || ''
  const term = foldName(q)
  if (!d && directoryError && slug.startsWith('classic:'))
    return <CatalogProfile id={slug} />
  if (!d)
    return directoryError ? (
      <>
        <p>{directoryError.message} Showing your game catalog.</p>
        <List kind="people" title="People" />
      </>
    ) : (
      <p>Opening People…</p>
    )
  const rows: Row[] = d.rows
  const name = slug.replaceAll('_', ' ')
  const slugEntry =
    slug &&
    (Object.hasOwn(d.byId, slug)
      ? d.byId[slug]
      : rows.find(
          (p) =>
            p.name.toLowerCase() === name.toLowerCase() ||
            p.links.some((a: string) => a.toLowerCase() === name.toLowerCase()),
        ))
  if (slugEntry) return <ProfilePage key={slugEntry.id} p={slugEntry} />

  const cityGroups = (p: Row) =>
    p.city
      .replace(/\.$/, '')
      .split(/ then | · |, /)
      .slice(0, p.city.includes(' then ') ? 2 : 1)
      .map((name: string) =>
        name
          .replace(/^New Sheoth .+$/, 'New Sheoth')
          .replace('Anvil (Bay)', 'Anvil'),
      )
  const places = Array.from(
    new Set<string>(
      rows
        .flatMap(cityGroups)
        .filter((n) => n && n.length < 32 && !n.includes(' · ')),
    ),
  ).sort()
  const filtered = rows.filter(
    (p) =>
      (!letter || p.name[0].toUpperCase() === letter) &&
      (!status ||
        p.essential?.label === status ||
        (status === 'conditional' && p.essential?.condition) ||
        (status === 'review' && p.essential?.review)) &&
      (!city || cityGroups(p).includes(city)) &&
      (!service || p.services.some((s: string) => s.startsWith(service))) &&
      (!term || p.search.includes(term)),
  )
  if (term)
    filtered.sort(
      (a, b) =>
        Number(foldName(b.name).startsWith(term)) -
        Number(foldName(a.name).startsWith(term)),
    )
  const start = f.cursor || 0
  function reset() {
    find('')
    set({ q: '', letter: '', service: '', city: '', status: '' })
  }
  function turn(cursor: number) {
    set({ cursor })
    window.scrollTo(0, 0)
  }
  const stats = d.stats
  const pager = (
    <div className="line personPager">
      <button
        className="icon"
        aria-label="Previous people"
        disabled={start === 0}
        onClick={() => turn(start - PER_PAGE)}
      >
        <ChevronLeft />
      </button>
      <span>
        {filtered.length
          ? fmt(start + 1) +
            '–' +
            fmt(Math.min(start + PER_PAGE, filtered.length)) +
            ' of '
          : ''}
        {fmt(filtered.length)}
      </span>
      <button
        className="icon"
        aria-label="Next people"
        disabled={start + PER_PAGE >= filtered.length}
        onClick={() => turn(start + PER_PAGE)}
      >
        <ChevronRight />
      </button>
    </div>
  )
  return (
    <div className="peopleDirectory">
      <div className="pagehead">
        <h1>People</h1>
        <div className="line wrap personFilters">
          <div className="searchbox">
            <Search size={18} />
            <input
              type="search"
              aria-label="Find a person"
              placeholder="Name, class, guild or quest…"
              value={q}
              onChange={(e) => {
                find(e.target.value)
                set({ q: e.target.value, letter: '' })
              }}
            />
          </div>
          <select
            aria-label="City"
            value={city}
            onChange={(e) => set({ city: e.target.value })}
          >
            <option value="">All cities</option>
            {places.map((c) => (
              <option key={c}>{c}</option>
            ))}
          </select>
          <select
            aria-label="Service"
            value={service}
            onChange={(e) => set({ service: e.target.value })}
          >
            <option value="">All services</option>
            {[
              'Sells spells',
              'Trains',
              'Merchant',
              'Recharges',
              'Repairs',
              'Rooms',
              'Horses',
            ].map((s) => (
              <option key={s} value={s}>
                {s === 'Trains' ? 'Trainers' : s}
              </option>
            ))}
          </select>
          {d.coverage && (
            <select
              aria-label="Essential status"
              value={status}
              onChange={(e) => set({ status: e.target.value })}
            >
              <option value="">All statuses</option>
              <option value="Essential">Starts essential</option>
              <option value="Nonessential">Starts nonessential</option>
              <option value="conditional">Quest-dependent</option>
              <option value="review">Needs review</option>
            </select>
          )}
        </div>
      </div>
      {slug && !slugEntry && <p>That person is unavailable in this catalog.</p>}
      <div className="indexLetters">
        {['', ...'ABCDEFGHIJKLMNOPQRSTUVWXYZ'].map((l) => (
          <button
            key={l}
            aria-pressed={letter === l}
            onClick={() => {
              set({ letter: l, q: '' })
              find('')
            }}
          >
            {l || 'All'}
          </button>
        ))}
      </div>
      <div className="line split wrap directoryTitle">
        <div className="line wrap">
          <span className="eyebrow">
            {letter
              ? 'Names · ' + letter
              : term
                ? 'Search results'
                : 'People of Tamriel'}
          </span>
          {(letter || city || service || status || q) && (
            <button className="link" onClick={reset}>
              Clear filters
            </button>
          )}
        </div>
        {pager}
      </div>
      <div className="peopleGrid">
        {filtered.slice(start, start + PER_PAGE).map((p) => (
          <a key={p.id} className="card personTile" href={personHref(p)}>
            <Portrait p={p} />
            <div>
              <strong>
                {p.name}
                {p.title.includes(' (') &&
                  /\((Mania|Dementia|double)\)/.test(p.title) && (
                    <small> {p.title.slice(p.title.lastIndexOf('('))}</small>
                  )}
              </strong>
              <span>
                {[...new Set([p.race, p.job])].filter(Boolean).join(' · ')}
              </span>
              <small>
                <MapPin size={13} />
                {p.city || p.site || p.realm}
              </small>
              <Status status={p.essential} />
            </div>
            <ChevronRight className="tileAngle" size={16} />
          </a>
        ))}
      </div>
      {!filtered.length && (
        <p>
          No matches.{' '}
          <button className="link" onClick={reset}>
            Show everyone
          </button>
        </p>
      )}
      <div className="line split wrap personFoot">
        <button
          className="link"
          aria-expanded={showInfo}
          onClick={() => info(!showInfo)}
        >
          Sources &amp; coverage {showInfo ? '−' : '+'}
        </button>
        {filtered.length > PER_PAGE && pager}
      </div>
      {showInfo && (
        <div className="card padded coverage">
          <StoryCoverage />
          <p>
            {fmt(stats.total)} entries · {fmt(stats.portraits)} portraits ·{' '}
            {fmt(stats.uesp)} UESP base ID matches · {fmt(stats.prima)} Prima
            name matches · {fmt(stats.both)} in both.
          </p>
          <p>
            Profiles combine Classic game records with UESP’s February 2025
            archive. A name on a Prima page is a reading reference. It does not
            verify every detail. Only the {fmt(stats.catalog)} journal records
            support per-character notes and favorites.
          </p>
          <WikiLink title="Oblivion:NPCs" label="UESP contributors" /> ·{' '}
          <a
            className="link"
            href="https://creativecommons.org/licenses/by-sa/2.5/"
            target="_blank"
            rel="noreferrer"
          >
            CC BY-SA 2.5
          </a>{' '}
          · Game images © Bethesda Softworks
          <div className="hashLine">
            Directory SHA-256 ·{' '}
            {d.checked ? 'Checked in this browser' : 'Checked at build time'}
            <code>{d.checksum}</code>
          </div>
        </div>
      )}
    </div>
  )
}
