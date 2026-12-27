import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Clock3, BookOpen, MessageCircle, MapPin } from 'lucide-react'
import { Row, api, useAtlas } from './data'
import { Names, supplement } from './Directory'
import { useAlmanac } from './Almanac'

export function clockHour(hour: number) {
  const h = ((hour % 24) + 24) % 24
  return (h % 12 || 12) + (h < 12 ? ' am' : ' pm')
}
function calendarLabel(s: Row) {
  if (s.daily) return 'Every day'
  const days = ['Sundas', 'Morndas', 'Tirdas', 'Middas', 'Turdas', 'Fredas', 'Loredas',
    'Morndas–Fredas', 'Loredas & Sundas', 'Morndas, Middas & Fredas', 'Tirdas & Turdas']
  const months = ['Morning Star', "Sun’s Dawn", 'First Seed', "Rain’s Hand", 'Second Seed', 'Mid Year',
    "Sun’s Height", 'Last Seed', 'Hearthfire', 'Frostfall', "Sun’s Dusk", 'Evening Star', 'Spring', 'Summer', 'Autumn', 'Winter']
  return [s.day >= 0 ? days[s.day] || 'Selected weekdays' : '',
    s.month >= 0 ? months[s.month] || 'Selected months' : '', s.date > 0 ? 'Day ' + s.date : ''].filter(Boolean).join(' · ') || 'Selected days'
}
function useLife(p: Row): {data: Row | undefined; error: Error | null} {
  const { manifest, directory } = useAtlas()
  const index = useQuery<Row>({
    queryKey: ['personality-files', manifest.snapshot_id],
    queryFn: () => supplement('personality', manifest.snapshot_id),
    select: data => {
      if (directory && data.directory !== directory.checksum)
        throw Error('The People guide has changed. Rebuild the routines guide.')
      return data
    },
    staleTime: Infinity,
  })
  const profile = useQuery<Row>({
    queryKey: ['personality-profile', index.data?.checksum, p.id],
    enabled: !!index.data?.people[p.id],
    queryFn: async () => {
      const file = index.data!.people[p.id].file
      if (!/^[a-f0-9]{64}\.json$/.test(file)) throw Error('Invalid profile reference.')
      const response = await fetch(api + 'reference/personality/' + file)
      if (!response.ok) throw Error('The routine profile is unavailable.')
      const bytes = await response.arrayBuffer()
      if (globalThis.crypto?.subtle) {
        const hash = await crypto.subtle.digest('SHA-256', bytes)
        const actual = Array.from(new Uint8Array(hash), x=>x.toString(16).padStart(2,'0')).join('')
        if (actual + '.json' !== file) throw Error('Routine profile checksum mismatch.')
      }
      const entry = JSON.parse(new TextDecoder().decode(bytes))
      if (entry.id !== p.id) throw Error('Routine profile identity mismatch.')
      return entry
    },
    staleTime: Infinity,
  })
  return {data: index.data && profile.data ? {...index.data, profile: profile.data, names: profile.data.names} : undefined, error: index.error || profile.error}
}
function articleLink(article: Row) {
  return 'https://en.uesp.net/w/index.php?title=' + encodeURIComponent(article.title) + '&oldid=' + article.revision
}
function conditionText(c: Row, names: Row) {
  if (!c.decoded) return 'Additional condition awaiting interpretation'
  const subject = c.target ? 'Conversation target · ' : ''
  const ref = c.reference?.endsWith(':000014') ? 'the player' : names[c.reference] || c.reference || ''
  const name = c.function === 76 ? 'Disposition' + (ref ? ' toward ' + ref : '')
    : c.function === 58 ? 'Quest stage · ' + ref
    : c.function === 59 ? 'Completed stage ' + c.p2 + ' · ' + ref
    : c.function === 72 ? 'Speaker is ' + ref
    : c.function === 79 ? 'Quest variable ' + c.p2 + ' · ' + ref
    : c.name
  return subject + name + ' ' + c.operator + ' ' + c.value + (c.orNext ? ' OR next condition' : '')
}
function Conditions({ row, names }: { row: Row; names: Row }) {
  return <details className="lifeEvidence">
    <summary>Conditions &amp; record</summary>
    {row.conditions.length ? <ul>{row.conditions.map((c: Row, i: number) =>
      <li key={i}>{conditionText(c, names)}{(!c.decoded || ![58, 59, 72, 76, 79].includes(c.function)) &&
        <details><summary>Raw condition</summary><code>{c.raw}</code></details>}</li>)}</ul>
      : <p>No conditions on this record.</p>}
    <p>Conditions joined by AND unless marked OR. Other game rules may apply.</p>
    {row.editor && <p>{row.editor} · Package priority {row.priority + 1}</p>}
    <code>{row.id}</code>
    <details><summary>Record SHA-256</summary><code>{row.hash}</code></details>
  </details>
}
function RoutineRow({ row, names, places, defaultPlace }: { row: Row; names: Row; places: Row[]; defaultPlace?: Row }) {
  const s = row.schedule
  const timed = s && s.hour >= 0 && s.hour < 24
  const place = row.place && (places.find((v: Row) => v.name === row.place) || defaultPlace)
  return <li className="routineRow">
    <div className="routineTime"><strong>{timed ? clockHour(s.hour) : 'Flexible'}</strong>
      <span>{timed && s.duration > 0 ? '– ' + clockHour(s.hour + s.duration) : 'No fixed end'}</span>
      {timed && s.hour + s.duration >= 24 && <small>{s.duration >= 24 ? s.duration + ' hours' : 'Ends next day'}</small>}
      <small>{s ? calendarLabel(s) : 'No calendar recorded'}</small></div>
    <div className="routineActivity"><h3>{row.action}</h3>
      {row.place && <p><MapPin size={14} /> {place?.href
        ? <a className="routinePlace" href={place.href}>{row.place}</a>
        : <Names text={row.place} />}</p>}
      {!!row.conditions.length && <small className="lifeTag">Conditional routine</small>}
      <Conditions row={row} names={names} />
    </div>
  </li>
}
export function PersonLife({ p }: { p: Row }) {
  const { data, error } = useLife(p)
  const atlas = useAlmanac().data
  const places: Row[] = atlas
    ? [...atlas.cities.flatMap((c: Row) => c.places), ...(atlas.settlements || [])]
    : []
  const siteNames = String(p.site || '').split(/ · |, /).map((v) => v.trim()).filter(Boolean)
  const defaultPlace = places.find((v: Row) => siteNames.includes(v.name)) ||
    places.find((v: Row) => v.people?.some((person: Row) => person.id === p.id))
  const life = data?.profile
  const [search, setSearch] = useState('')
  const [disposition, setDisposition] = useState(false)
  const [limit, setLimit] = useState(6)
  const routine: Row[] = life?.routine || []
  const timed = routine.filter(r => r.schedule?.hour >= 0).sort((a,b) => a.schedule.hour - b.schedule.hour)
  const flexible = routine.filter(r => !r.schedule || r.schedule.hour < 0)
  const dialogue: Row[] = (life?.dialogue || []).filter((r: Row) =>
    (!disposition || r.conditions.some((c: Row) => c.function === 76)) &&
    (r.questName + ' ' + r.lines.join(' ')).toLowerCase().includes(search.toLowerCase()))
  return <div className="personLife">
    <nav className="lifeNav" aria-label="Explore this person">
      {[['person-habits','Habits & character'],['person-routine','Daily routine'],['person-dialogue','Dialogue']].map(([id,label]) =>
        <button key={id} onClick={() => { const el=document.getElementById(id); el?.scrollIntoView({behavior:'smooth',block:'start'}); el?.focus({preventScroll:true}) }}>{label}</button>)}
    </nav>
    <section className="lifePanel" id="person-habits" tabIndex={-1}>
      <div className="lifeHeading"><BookOpen size={20}/><div><h2>Habits &amp; character</h2><p>The small details that bring this person to life.</p></div></div>
      {life?.observations.length ? <div className="habitGrid">{life.observations.map((o: Row,i:number) =>
        <div className="habitCard" key={i}><h3>{o.title}</h3><p><Names text={o.text} skip={p.id}/></p></div>)}</div>
        : <p className="muted">{data ? 'No personal observations have been added for this character yet.' : error ? 'Personal observations are unavailable.' : 'Reading personal observations…'}</p>}
      {life && life.article.revision > 0 && <small className="lifeAttribution">Observations adapted or excerpted from <a href={articleLink(life.article)} target="_blank" rel="noreferrer">UESP revision {life.article.revision}</a> · <a href="https://creativecommons.org/licenses/by-sa/2.5/" target="_blank" rel="noreferrer">CC BY-SA 2.5</a></small>}
    </section>
    <section className="lifePanel" id="person-routine" tabIndex={-1}>
      <div className="lifeHeading"><Clock3 size={20}/><div><h2>Daily routine</h2><p>Plan a visit around their usual activities.</p></div></div>
      <div className="serviceVisit">
        <div><span className="eyebrow">Service hours</span><strong>{p.hours?.replace(/(\d+)\s*(am|pm)\s*-\s*(\d+)\s*(am|pm)/gi, '$1 $2 – $3 $4') || 'No service hours recorded'}</strong></div>
        <div className="serviceChips">{p.services.map((s:string) => s === 'Sells spells'
          ? <a key={s} href={'#spells/'+encodeURIComponent(p.name)}>{s}</a>
          : <span key={s}>{s.replace(/\uFFFD/g, '·')}</span>)}</div>
      </div>
      <p className="lifeHelp">Times are in-game. Quests, combat and higher-priority activities can interrupt a routine. Service hours and personal routines may differ.</p>
      {timed.length ? <ol className="routineList">{timed.map(r => <RoutineRow key={r.id} row={r} names={data?.names || {}} places={places} defaultPlace={defaultPlace}/>)}</ol>
        : <p>No fixed daily times are recorded here.</p>}
      {!!flexible.length && <details className="flexibleRoutines"><summary>Other activities &amp; overrides · {flexible.length}</summary>
        <ol className="routineList">{flexible.map(r => <RoutineRow key={r.id} row={r} names={data?.names || {}} places={places} defaultPlace={defaultPlace}/>)}</ol></details>}
    </section>
    <section className="lifePanel" id="person-dialogue" tabIndex={-1}>
      <div className="lifeHeading"><MessageCircle size={20}/><div><h2>In their own words</h2><p>Dialogue reveals relationships, opinions and changing attitudes.</p></div></div>
      <details className="dialogueLibrary"><summary>Explore dialogue · {life?.dialogue.length || 0} responses · Spoilers</summary>
        <p className="lifeHelp">These responses explicitly name this actor in the game conditions. Availability can also depend on quest rules, the selected topic, earlier responses and scripts.</p>
        <div className="dialogueFilters"><input type="search" aria-label="Search character dialogue" placeholder="Search words or quests…" value={search} onChange={e=>{setSearch(e.target.value);setLimit(6)}}/>
          <label><input type="checkbox" checked={disposition} onChange={e=>{setDisposition(e.target.checked);setLimit(6)}}/>Disposition changes</label></div>
        <p aria-live="polite">{dialogue.length} matching responses</p>
        {dialogue.slice(0,limit).map(r => <details className="dialogueCard" key={r.id}>
          <summary><strong>{r.questName}</strong><span>{r.lines[0]}</span></summary>
          {r.lines.map((line:string,i:number)=><blockquote key={i}><Names text={line} skip={p.id}/></blockquote>)}
          <Conditions row={r} names={data?.names || {}}/>
        </details>)}
        {dialogue.length > limit && <button className="soft" onClick={()=>setLimit(limit+12)}>Show more responses</button>}
        {!dialogue.length && <p>No responses match this view. Shared or indirectly assigned dialogue may still exist in the game.</p>}
      </details>
    </section>
    {error && <p role="status">{error.message}</p>}
  </div>
}
export function LifeEvidence({ p }: { p: Row }) {
  const {data,error}=useLife(p)
  const life=data?.profile
  if(!life) return <p>{error?.message || 'Reading routine evidence…'}</p>
  return <details className="checks" open><summary>Routines &amp; dialogue evidence</summary>
    <p>{life.routine.length} packages · {life.dialogue.length} directly attributed responses</p>
    {data?.limitations.map((line:string)=><p key={line}>{line}</p>)}
    <p>Checksums confirm the recorded inputs and output. They do not prove that every possible line, scripted routine or personal detail has been covered.</p>
    <p>Across the directory, {data?.coverage.profiles} profiles were checked. {data?.coverage.infoAttributed} responses were attributed and {data?.coverage.infoOutsideAttribution} fell outside the attribution rule.</p>
    {Object.entries({Profile:life.checksum,Actor:life.actorHash,Article:life.article.hash,Archive:data?.archive,Directory:data?.directory,Supplement:data?.checksum}).map(([label,value]) =>
      value ? <div className="hashLine" key={label}>{label} SHA-256<code>{String(value)}</code></div> : null)}
  </details>
}

export function VisitTimes({p}:{p:Row}){
 const [open,toggle]=useState(false)
 return <details className="visitTimes" onToggle={e=>toggle(e.currentTarget.open)}>
  <summary>Daily routine{p.hours?' · '+p.hours:''}</summary>
  {open&&<VisitProfile p={p}/>}
 </details>
}
function VisitProfile({p}:{p:Row}){
 const {data,error}=useLife(p)
 if(!data)return <small>{error?'Routine unavailable.':'Reading schedule…'}</small>
 const list:Row[]=[...data.profile.routine].sort((a,b)=>(a.schedule?.hour>=0?a.schedule.hour:24)-(b.schedule?.hour>=0?b.schedule.hour:24))
 const note=data.profile.observations?.[0]
 return <>
  {note&&<p><Names text={note.text} skip={p.id}/> <a className="link" href={articleLink(data.profile.article)} target="_blank" rel="noreferrer">UESP</a></p>}
  <small>In-game time · Quests and other activities can change these plans.</small>
  {!list.length&&<small>No scheduled activities recorded.</small>}
  <ol className="routineList">{list.map(r=><RoutineRow key={r.id} row={r} names={data.names||{}} places={[]}/>)}</ol>
 </>}
