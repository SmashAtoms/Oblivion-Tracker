import { ArtifactTracker, SteamButton, JournalStats, Reserves } from './SteamSync'
import { SkillPage } from './SkillPage'
import { Identity, FieldNotes } from './Identity'
import { Spells } from './Spells'
import { Creatures } from './Creatures'
import { People } from './People'
import { Cities } from './Cities'
import { GuildHall } from './QuestIndex'
import { useDirectory } from './Directory'
import { useState, useEffect, lazy, Suspense } from 'react'
import { Orbit } from 'lucide-react'
const Companion = lazy(() => import('./features/companion/Companion'))
import {
  Search,
  Settings,
  ChevronDown,
  ArrowRight,
  Plus,
  Check,
  Menu,
  PenLine,
  ChevronRight,
  SlidersHorizontal,
  Database,
  ArrowUpRight,
  CircleCheck,
  BookOpen,
  Feather,
  X,
  Undo2,
} from 'lucide-react'
import {
  api,
  load,
  client,
  query,
  Context,
  Row,
  labels,
  pages,
  useAtlas,
  fmt,
  choose,
  percent,
} from './data'
import {
  CategoryGrid,
  List,
  Meter,
  Detail,
  SearchDialog,
  Notes,
  Result,
  Modal,
} from './Journal'
import {
  MapPage,
  Character,
  Settings as SettingsPage,
  Importer,
  GuideSetup,
  ProfileEditor,
} from './Other'
import { Etching, Compass } from './Etching'
import { Article } from './Guide'
import { Items } from './Items'
import { Skin, Scene, sceneTitles } from './Theme'
function Overview() {
  const { summary: s, edit, saveProfile, wall } = useAtlas()
  const c = s.character,
    field = query('reference/fieldbook').data
  const [view, setView] = useState('Questlines')
  const active = !!s.active.length
  const quests = active ? s.active : s.suggested
  return (
    <>
      <section className="hero">
        {wall === 'etching' ? (
          <Etching />
        ) : wall === 'none' ? null : !wall || wall in sceneTitles ? (
          <Scene
            name={wall || 'vista'}
            className="etch"
            fallback={<Etching />}
          />
        ) : (
          <img className="etch" alt="" src={api + 'wallpapers/' + wall} />
        )}
        <a
          href="#settings/appearance"
          aria-label="Change journal artwork"
          className="pictureLink"
          title="Change journal artwork"
        >
          <SlidersHorizontal size={16} />
        </a>
        <div className="scrim" />
        <div className="bio">
          <div className="steamHeader">
            <div className="eyebrow">
              <span className="diamond" />
              Character journal
            </div>
            <SteamButton />
          </div>
          <div className="heroName">
            <h1>{c.name}</h1>
            <button
              className="icon"
              aria-label="Edit character"
              onClick={() => edit(c)}
            >
              <PenLine size={17} />
            </button>
          </div>
          <Identity c={c} />
          {c.steam && <Reserves s={c.steam} journal />}
          {c.steam && <small className="saveStamp">Classic save · {new Date(c.steam.saved).toLocaleString()}</small>}
        </div>
      </section>
      <div className="stats dashboardStats">
        {['quests', 'locations', 'items', 'spells'].map((kind) => {
          const Icon = pages[kind][1],
            [n, d] = s.totals[kind] || [0, 0]
          return (
            <a className={'card stat ' + kind} key={kind} href={'#' + kind}>
              <Scene
                className="statPainting"
                name={
                  kind === 'quests'
                    ? 'chapel'
                    : kind === 'locations'
                      ? 'ruins'
                      : kind === 'spells'
                        ? 'inn'
                        : 'study'
                }
              />
              <div className="line">
                <span className="badge">
                  <Skin
                    name={
                      kind === 'quests'
                        ? 'scroll'
                        : kind === 'locations'
                          ? 'map'
                          : kind === 'spells'
                            ? 'gem'
                            : 'book'
                    }
                    fallback={<Icon />}
                  />
                </span>
                <strong>
                  {pages[kind][0] === 'Map' ? 'Locations' : pages[kind][0]}
                </strong>
                <ChevronRight className="angle" />
              </div>
              {kind === 'spells' ? (
                <div className="lookup">
                  <b>{field?.playerSpells ?? 'Six'}</b>{' '}
                  {field ? 'player spells' : 'magic schools'}
                  <small>Ranks, effects and teachers</small>
                </div>
              ) : kind === 'items' ? (
                <div className="lookup">
                  <b>{fmt(d)}</b> entries
                  <small>Look up stats and effects</small>
                </div>
              ) : (
                <>
                  <div className="line split numbers">
                    <div>
                      <b>{fmt(n)}</b> / {fmt(d)}
                    </div>
                    <small>{percent(n, d)}</small>
                  </div>
                  <Meter n={n} d={d} />
                </>
              )}
            </a>
          )
        })}
      </div>
      <div className="playDashboard">
        <section className="card dashboardPanel">
          <div className="dashboardViews" role="group" aria-label="Journal sections">
            {['Questlines', 'Skills', 'Artifacts', 'Field notes', 'Recent'].map(name =>
              <button key={name} aria-pressed={view === name} onClick={() => setView(name)}>{name}</button>
            )}
          </div>
          <div className="dashboardBody">
            {view === 'Questlines' && <JournalStats />}
            {view === 'Skills' && <JournalStats skills />}
            {view === 'Artifacts' && <ArtifactTracker key={c.id} />}
            <div hidden={view !== 'Field notes'}><FieldNotes key={c.id} c={c} /></div>
            {view === 'Recent' && (s.recent.length ? s.recent.map((r: Row) =>
              <Result key={r.id} r={r} />) : <p>No recent updates.</p>)}
          </div>
        </section>
        <section className="card panel dashboardActive">
          <div className="line split">
            <h2>
              <Skin name="journal" fallback={<BookOpen />} />
              {active ? 'Continue quests' : 'Main quest'}
            </h2>
            <a
              href={active ? '#quests/all' : '#quests/Main%20Quest'}
              className="link"
            >
              View journal <ArrowRight />
            </a>
          </div>
          {quests.length ? (
            quests.map((r: Row) => <Result key={r.id} r={r} mini />)
          ) : (
            <p>No remaining main quests.</p>
          )}
        </section>
      </div>
    </>
  )
}
function AppBody({
  manifest,
  characters,
}: {
  manifest: Row
  characters: Row[]
}) {
  const [selected, select] = useState(localStorage.getItem('character') || '')
  const [guidesAcknowledged, acknowledgeGuides] = useState(false)
  const cid = characters.find((x) => x.id === selected)?.id || characters[0]?.id
  const { data: directory, error: directoryError } = useDirectory(
    cid ? manifest?.snapshot_id : undefined,
  )
  const { data: summary, error } = query(
    'characters/' + cid + '/summary',
    !!cid && !!manifest,
  )
  const [trip,setTrip]=useState<Row|null>(null)
  const [route, routeTo] = useState(location.hash),
    [search, showSearch] = useState(false),
    [target, setTarget] = useState<Row | null>(null),
    [editor, edit] = useState<Row | null>(null),
    [picker, pick] = useState(false),
    [nav, toggle] = useState(false)
  const [wall, wallpaper] = useState(localStorage.getItem('art') || '')
  const [toast, message] = useState<Row | null>(null),
    [busy, loading] = useState(false)
  const setWall = (id: string) => {
    localStorage.setItem('art', id)
    wallpaper(id)
  }
  const notify = (text: string, action?: () => any, label = 'Undo') =>
    message({ text, action, label })
  const [page = 'overview', group = '', place = ''] = decodeURIComponent(
    route.slice(1) || 'overview',
  ).split('/')
  const open = (r: Row | null) => {
    if (
      r?.type === 'people' ||
      r?.type === 'cities' ||
      r?.type === 'creatures'
    ) {
      setTarget(null)
      choose(r.type + '/' + encodeURIComponent(r.id))
      return
    }
    if (r?.type === 'quests') {
      setTarget(null)
      choose('quest/' + encodeURIComponent(r.ed || r.editor || r.id))
    } else setTarget(r)
  }
  const switchTo = (id: string) => {
    setTrip(null)
    localStorage.setItem('character', id)
    select(id)
    open(null)
    message(null)
    pick(false)
  }
  useEffect(() => {
    const onChange = () => {
      sessionStorage.setItem('y:' + route, String(window.scrollY))
      if(!location.hash.startsWith('#locations')) setTrip(null)
      routeTo(location.hash)
      message(null)
      toggle(false)
      open(null)
      showSearch(false)
      pick(false)
      window.scrollTo(0, 0)
    }
    const onKey = (e: KeyboardEvent) => {
      if (
        (e.ctrlKey || e.metaKey) &&
        e.key.toLowerCase() === 'k' &&
        !editor &&
        cid
      ) {
        e.preventDefault()
        open(null)
        showSearch(true)
      }
      if (e.key === 'Escape') {
        toggle(false)
        pick(false)
      }
    }
    window.addEventListener('hashchange', onChange)
    window.addEventListener('keydown', onKey)
    const home = !route || route === '#overview'
    const t = home ? undefined : setTimeout(
      () =>
        window.scrollTo(0, Number(sessionStorage.getItem('y:' + route) || 0)),
      170,
    )
    return () => {
      clearTimeout(t)
      window.removeEventListener('hashchange', onChange)
      window.removeEventListener('keydown', onKey)
    }
  }, [route, editor, cid])
  useEffect(() => {
    const id = setTimeout(() => message(null), 6500)
    return () => clearTimeout(id)
  }, [toast])
  async function saveProfile(form: Row) {
    const { id, notes, ...data } = form
    try {
      const r = await load(
        id ? 'characters/' + id : 'characters',
        id ? 'PATCH' : 'POST',
        data,
      )
      await client.invalidateQueries()
      switchTo(r.id)
      notify(id ? 'Character saved' : 'Character created')
      return true
    } catch (e: any) {
      notify(e.message)
      return false
    }
  }
  async function change(r: Row, delta: Row) {
    if (busy) return
    message(null)
    loading(true)
    const cacheKey = [r.type + '/' + r.id + '?character_id=' + cid]
    const previous = client.getQueryData<Row>(cacheKey)
    if (previous) {
      const state = { ...previous.state }
      if (delta.stage)
        state.stages = { ...state.stages, [delta.stage]: delta.checked }
      if (delta.variant && delta.done != null)
        state.acquired = { ...state.acquired, [delta.variant]: delta.done }
      else if (delta.done != null) state.done = delta.done
      if (delta.cleared != null) state.cleared = delta.cleared
      if (delta.favorite != null) state.favorite = delta.favorite
      if (delta.status) state.status = delta.status
      client.setQueryData(cacheKey, { ...previous, state })
    }
    try {
      const s = await load(
        'characters/' + cid + '/' + r.type + '/' + r.id,
        'PUT',
        { revision: r.revision, ...delta },
      )
      await client.invalidateQueries({
        predicate: (q) =>
          !String(q.queryKey[0]).startsWith('reference/') &&
          !['catalog/manifest', 'characters', 'wallpapers', 'health'].includes(
            String(q.queryKey[0]),
          ),
      })
      if (delta.undo) notify('Change undone')
      else notify('Saved · ' + r.name, () => applyUndo(r, s.revision))
      return true
    } catch (e: any) {
      if (previous) client.setQueryData(cacheKey, previous)
      await client.invalidateQueries()
      notify(e.message, () => change(r, delta), 'Retry')
      return false
    } finally {
      loading(false)
    }
  }
  async function applyUndo(r: Row, rev: number) {
    try {
      await load('characters/' + cid + '/' + r.type + '/' + r.id, 'PUT', {
        revision: rev,
        undo: true,
      })
      await client.invalidateQueries()
      notify('Change undone')
    } catch (e: any) {
      notify(e.message)
    }
  }
  const c = summary?.character
  const health=client.getQueryData<Row>(['health'])
  const lab=!!(health?.companion && !health.remote && location.hostname==='127.0.0.1')
  const [enabled,enable]=useState(()=>localStorage.getItem('companion')!=='off' && (location.hash==='#atlas-ai'||localStorage.getItem('companion')==='on'))
  const setEnabled=(value:boolean)=>{localStorage.setItem('companion',value?'on':'off');enable(value)}
  useEffect(()=>{if(lab && enabled)localStorage.setItem('companion','on')},[lab,enabled])
  const ctx = {
    trip:trip?.cid===cid ? trip : null,
    finishTrip:()=>setTrip(null),
    startTrip:(r:Row)=>{
      setTrip({id:r.id,world:r.world,cid})
      if(page!=='locations') choose('locations')
    },
    directory,
    directoryError,
    remote: !!client.getQueryData<Row>(['health'])?.remote,
    version: client.getQueryData<Row>(['health'])?.version,
    cid,
    summary,
    characters,
    manifest,
    open,
    edit,
    change,
    busy,
    saveProfile,
    switchTo,
    notify,
    wall,
    setWall,
    toast,
  }
  return (
    <Context.Provider value={ctx}>
      <header>
        <button
          className="icon menu"
          aria-label="Menu"
          onClick={() => toggle(!nav)}
        >
          <Menu />
        </button>
        <a href="#overview" className="brand" onClick={() => { if (page === "overview") window.scrollTo(0, 0) }}>
          <Skin name="seal" className="brandSeal" fallback={<Compass />} />
          <span>
            Oblivion <em>Atlas</em>
          </span>
          <small className="brandVersion">v{ctx.version}</small>
        </a>
        {c && (
          <>
            <button
              className="global"
              aria-label="Search the atlas"
              onClick={() => showSearch(true)}
            >
              <Search />
              <span>Search the atlas…</span>
              <kbd>Ctrl K</kbd>
            </button>
            <div className="actions">
              <button
                className="profile"
                aria-expanded={picker}
                aria-label="Switch character"
                onClick={() => pick(!picker)}
              >
                <span className="avatar">{c.name[0]}</span>
                <span>{c.name}</span>
                <ChevronDown />
              </button>
              <a href="#settings" className="icon" aria-label="Settings">
                <Settings />
              </a>
            </div>
          </>
        )}
      </header>
      {picker && (
        <>
          <div className="dismiss" onClick={() => pick(false)} />
          <div className="picker card">
            {characters.map((x) => (
              <button key={x.id} onClick={() => switchTo(x.id)}>
                {x.name}
                {x.id === cid && <Check />}
              </button>
            ))}
            <button
              onClick={() => {
                pick(false)
                edit({})
              }}
            >
              <Plus />
              New character
            </button>
          </div>
        </>
      )}
      {c && (
        <>
          {nav && <div className="dismiss" onClick={() => toggle(false)} />}
          <aside className={nav ? 'shown' : ''}>
            <nav>
              {Object.entries<any>(lab && enabled ? {...pages,'atlas-ai':['Oblivion Atlas AI',Orbit]} : pages)
                .filter(([id]) => id !== 'settings')
                .map(([id, [name, Icon]]) => (
                  <a
                    href={id === 'cities' ? '#cities/all' : '#' + id}
                    key={id}
                    aria-label={name}
                    title={name}
                    onClick={() => { toggle(false); if (id === "overview" && page === id) window.scrollTo(0, 0) }}
                    aria-current={
                      (page === 'quest' || page === 'halls'
                        ? 'quests'
                        : page === 'places'
                          ? 'locations'
                          : page) === id
                        ? 'page'
                        : undefined
                    }
                  >
                    {id === 'atlas-ai' || id === 'people' ||
                    id === 'cities' ||
                    id === 'creatures' ? (
                      <Icon />
                    ) : (
                      <Skin
                        name={
                          (
                            {
                              overview: 'seal',
                              quests: 'journal',
                              items: 'satchel',
                              spells: 'gem',
                              locations: 'map',
                              character: 'portrait',
                            } as Row
                          )[id]
                        }
                        fallback={<Icon />}
                      />
                    )}
                    <span>{name}</span>
                  </a>
                ))}
            </nav>
            <div className="railDecoration">
              <Compass />
            </div>
            <div className="foot">
              <a
                href="#settings/data"
                title={ctx.remote ? 'Second PC' : 'Data audit'}
                aria-label={ctx.remote ? 'Second PC' : 'Data audit'}
              >
                <Database />
                <span>
                  Classic edition
                  <small>
                    <i /> {ctx.remote ? 'Paired browser' : 'Local catalog'}
                  </small>
                </span>
              </a>
            </div>
          </aside>
        </>
      )}
      <main key={cid} className={c ? 'page-' + page : 'setup'}>
        {!manifest ? (
          ctx.remote ? (
            <p>Set up the catalog on your gaming PC first.</p>
          ) : (
            <Importer />
          )
        ) : !characters.length && !guidesAcknowledged ? (
          <GuideSetup next={() => acknowledgeGuides(true)} />
        ) : !characters.length ? (
          <div className="card padded">
            <div className="eyebrow">Classic edition · Step 3 of 3</div>
            <h1>Start a journal</h1>
            <p>
              Your catalog is ready. Create your first character to start
              tracking quests and locations. Each character has separate
              progress and notes.
            </p>
            <button className="primary" onClick={() => edit({})}>
              Create character
            </button>
          </div>
        ) : !summary ? (
          <p>{error?.message || 'Reading local progress…'}</p>
        ) : page === 'atlas-ai' && lab && enabled ? (
          <div id="companion-home" />
        ) : page === 'quests' ? (
          group ? (
            <List
              key={group}
              kind="quests"
              group={group === 'all' ? '' : group}
              title={group === 'all' ? 'All quests' : group}
            />
          ) : (
            <CategoryGrid />
          )
        ) : page === 'quest' ? (
          <Article key={group} slug={group} />
        ) : page === 'halls' ? (
          <GuildHall key={group} name={group} />
        ) : page === 'spells' ? (
          <Spells key={group} teacher={group} />
        ) : page === 'magic-reference' ? (
          <Spells key={'reference/' + group} teacher={group} reference />
        ) : page === 'creatures' ? (
          <Creatures key={group} slug={group} />
        ) : page === 'people' ? (
          <People slug={group} />
        ) : page === 'cities' ? (
          <Cities key={group + place} slug={group} place={place} />
        ) : page === 'items' ? (
          <Items slug={group} />
        ) : page === 'places' ? (
          <MapPage key={'places' + group} guideId={group} focus="" />
        ) : page === 'locations' ? (
          <MapPage key={group} focus={group} />
        ) : page === 'character' ? (
          <Character key={group} tab={group} />
        ) : page === 'skills' ? (
          <SkillPage name={group} />
        ) : page === 'settings' ? (
          <>
            {lab && <div className="card padded"><label><input type="checkbox" checked={enabled} onChange={e=>setEnabled(e.target.checked)}/> Enable Oblivion Atlas AI</label> {enabled && <a href="#atlas-ai">Choose companion</a>}</div>}
            <SettingsPage tab={group} />
          </>
        ) : (
          <Overview />
        )}
      </main>
      {lab && enabled && <div style={{position:'fixed',bottom:2,left:'50%',transform:'translateX(-50%)',background:'#251e17',color:'#eccd8d',padding:'2px 9px',fontSize:12,pointerEvents:'none',zIndex:2000}}>Atlas AI · Experimental answers</div>}
      {lab && enabled && c && <Suspense fallback={null}><Companion key={[cid,c.edition,c.steam?.checksum,manifest.snapshot_id].join('/')} page={page} group={group}/></Suspense>}
      {search && <SearchDialog close={() => showSearch(false)} />}
      {target && (
        <Detail key={target.id} target={target} close={() => open(null)} />
      )}
      {editor && (
        <ProfileEditor
          initial={editor.id ? editor : undefined}
          close={() => edit(null)}
        />
      )}
      {toast && !target && (
        <div className="toast" role="status">
          {toast.text}
          {toast.action && (
            <button className="link" onClick={toast.action}>
              {toast.label}
            </button>
          )}
          <button
            className="icon"
            aria-label="Dismiss"
            onClick={() => message(null)}
          >
            <X size={16} />
          </button>
        </div>
      )}
    </Context.Provider>
  )
}
export function App() {
  const a = query('health'),
    m = query('catalog/manifest', !!a.data),
    c = query('characters', !!a.data)
  // Detect saves in another browser without repeatedly fetching the full catalog.
  useEffect(() => {
    if (!a.data) return
    let revision = a.data.revision
    let cancelled = false,
      running = false
    const check = async () => {
      if (document.hidden || running || cancelled) return
      running = true
      try {
        const current = await load('health')
        if (!cancelled && revision !== current.revision) {
          revision = current.revision
          await client.invalidateQueries({
            predicate: (q) =>
              /^(characters|quests|items|people|locations|maps|search|reference\/equipment)\b/.test(
                String(q.queryKey[0]),
              ),
          })
        }
      } catch {
        // A sleeping host can reconnect on a later check.
      } finally {
        running = false
      }
    }
    const id = setInterval(check, 4000)
    document.addEventListener('visibilitychange', check)
    return () => {
      cancelled = true
      clearInterval(id)
      document.removeEventListener('visibilitychange', check)
    }
  }, [a.data?.token])
  const issue = a.error || m.error || c.error
  if (issue)
    return (
      <main className="setup">
        <h2>Could not open your atlas</h2>
        <p>{issue.message}</p>
        <button className="soft" onClick={() => location.reload()}>
          Reconnect
        </button>
      </main>
    )
  if (!c.data || m.data === undefined)
    return <div className="opening">Opening Oblivion Atlas…</div>
  return <AppBody manifest={m.data} characters={c.data} />
}
