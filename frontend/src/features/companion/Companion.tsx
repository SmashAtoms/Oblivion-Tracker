import {useState,useEffect,useRef,useLayoutEffect, type CSSProperties} from 'react'
import {createPortal} from 'react-dom'
import {Feather,Minus,Maximize2,Minimize2,Pin,Settings2,RotateCcw,GripHorizontal,Trash2,ShieldCheck,ScrollText,BookOpen,MapPin} from 'lucide-react'
import {load,chat,useAtlas,type Row} from '../../data'
import {currentPlayer} from '../../LiveCell'
import {themes,type Theme} from './themes'
import type {Prefs,Context,Message,Result} from './types'
import {Review} from './Review'
import './companion.css'

const defaults:Prefs={version:1,theme:'scroll',serious:false,remember:false,shortcut:'i',model:''}
const examples=['Can I raise Endurance without leveling?','Who teaches Restoration near Chorrol?','Which Daedric shrines can I do at my level?','What are my active quests?']
const id=()=>crypto.randomUUID()
const format=(s:string)=>new Date(s).toLocaleString()
const mode='Offline search & calculations'

export default function Companion({page,group}:{page:string,group:string}){
 const {cid,summary,manifest}=useAtlas(), c=summary.character, save=c.steam
 const home=page==='atlas-ai'
 const [host,setHost]=useState<HTMLElement|null>(null)
 const [prefs,setPrefs]=useState(defaults),[history,setHistory]=useState<Message[]>([])
 const [open,show]=useState(home),[pin,setPin]=useState(false),[wide,expand]=useState(false),[options,configure]=useState(false)
 const [hints,setHints]=useState(true),[demo,setDemo]=useState(false),[busy,working]=useState(false),[error,report]=useState(''),[ready,setReady]=useState(false)
 const [live,setLive]=useState<Row>(),[draft,write]=useState(''),[pos,move]=useState<number[]>(),[packs,setPacks]=useState<string[]>([])
 const [v3,setV3]=useState(false)
 const [phase,setPhase]=useState(false),[level,setLevel]=useState('hints'),[threads,setThreads]=useState<Row[]>()
 const [status,setStatus]=useState(''),[pending,setPending]=useState(''),[partial,setPartial]=useState('')
 const [models,setModels]=useState<{pin:string,runtime:boolean,models:string[],names?:Row,status?:string,error?:string,gpu?:boolean}>(),[pack,setPack]=useState<Row>(),[notice,tell]=useState('')
 const conversation=useRef<string>(id()),active=useRef(''),box=useRef<HTMLDivElement>(null),log=useRef<HTMLDivElement>(null),input=useRef<HTMLInputElement>(null)
 const theme=themes[prefs.theme]
 const unavailable=models?.status==='unavailable'||!!(prefs.model&&!models?.models.includes(prefs.model))
 async function rescan(){
   tell('Checking local model files…')
   try{
     const x=await load('companion/models','POST',context())
     setModels(x);tell(x.status==='unavailable'?'No verified runtime and model pair.':'Local weights verified · '+x.pin)
   }catch{tell('Could not inspect the local runtime.')}
 }
 async function forgetChats(){
   if(!confirm('Delete all companion conversations for this character, including other saves and disclosure levels?'))return
   try{await load('companion/delete?all_sessions=true','POST',context());fresh()}catch(e){report((e as Error).message)}
 }
 const context=():Context=>({version:1,request:id(),conversation:conversation.current,cid,edition:c.edition,snapshot:manifest.snapshot_id,save:save?.checksum||'',route:page,selected:group,world:live?.player?.worldspace||'',cell:live?.player?.cell||'',hints,disclosure:level,phase2:phase,phase3:v3})
 const refresh=()=>load('companion/position').then(data=>setLive(currentPlayer(data)?data:undefined)).catch(()=>setLive(undefined))
 async function sync(change?:Prefs,forget=false){
   const data=await load('companion/state'+(forget?'?forget=true':''),'POST',{context:context(),prefs:change})
   setPrefs(data.prefs);setPacks(data.packs);setModels(data.models)
   if(!change||forget)setHistory(data.history)
   setReady(true)
 }
 useEffect(()=>{
   let valid=true
   setReady(false)
   load('companion/state','POST',{context:context()}).then(x=>{if(valid){setPhase(!!x.phase2);setV3(!!x.phase3);setPrefs(x.prefs);setHistory(x.phase2?[]:x.history);setPacks(x.packs);setModels(x.models);setReady(true)}}).catch(e=>report(e.message))
   return ()=>{valid=false;if(active.current)cancel()}
 },[hints,level,cid,save?.checksum,manifest.snapshot_id])
 useLayoutEffect(()=>{
   setHost(home?document.getElementById('companion-home'):null)
   if(home)show(true)
   else if(!pin)show(false)
 },[page])
 useEffect(()=>{if(open){void refresh();if(!home)input.current?.focus({preventScroll:true})}},[open])

 useEffect(()=>{const el=log.current,last=el?.lastElementChild;if(el&&last)el.scrollTop+=last.getBoundingClientRect().top-el.getBoundingClientRect().top-12},[history,open,options,pending,partial])
 function cancel(){
   const request=active.current
   active.current='';working(false);setPending('');setPartial('')
   if(request){report('Canceled.');void load('companion/cancel','POST',contextForCancel(request)).catch(()=>{})}
 }
 function contextForCancel(request:string){return {...context(),request}}
 function reset(){move(undefined);expand(false);if(box.current){box.current.style.width='';box.current.style.height=''}}
 function clamp(x:number,y:number){
   const rect=box.current?.getBoundingClientRect()
   if(rect)move([Math.max(0,Math.min(innerWidth-rect.width,x)),Math.max(0,Math.min(innerHeight-rect.height,y))])
 }
 useLayoutEffect(()=>{
   if(!box.current||home)return
   const reflow=()=>{if(pos)clamp(...pos as [number,number])}
   const observer=new ResizeObserver(reflow)
   observer.observe(box.current)
   window.addEventListener('resize',reflow)
   return ()=>{observer.disconnect();window.removeEventListener('resize',reflow)}
 },[home,open,pos?.[0],pos?.[1],wide])
 useEffect(()=>{
   const key=(e:KeyboardEvent)=>{
     if(e.altKey&&e.shiftKey&&e.key.toLowerCase()===prefs.shortcut){e.preventDefault();show(!open)}
     if(e.key==='Escape'&&open&&!document.querySelector('dialog[open]')&&(home||e.target===document.body||e.target===window||box.current?.contains(e.target instanceof Node?e.target:document.activeElement))){e.preventDefault();e.stopPropagation();if(options)configure(false);else if(busy)cancel();else show(false)}
   }
   window.addEventListener('keydown',key,true)
   return ()=>window.removeEventListener('keydown',key,true)
 },[open,prefs.shortcut,options,busy])
 function change(values:Partial<Prefs>){
   const next={...prefs,...values};setPrefs(next)
   void sync(next).catch(e=>report(e.message))
 }
 function fresh(){
   conversation.current=id();setHistory([]);setThreads(undefined);write('');report('');configure(false)
 }
 async function browse(name?:string){
   try{
    if(!name){setThreads(await load('companion/sessions','POST',context()));configure(false);return}
    const rows=await load('companion/session','POST',{...context(),conversation:name})
    fresh();conversation.current=name;setHistory(rows)
   }catch(e){report((e as Error).message)}
 }
 async function navigate(r:Result,i:number){
   const turn={...context(),request:r.request}
   try{
     const target=await load('companion/action/'+i,'POST',turn)
     if(target!==r.actions[i].target||turn.conversation!==conversation.current||!box.current)return
     if(page==='locations')window.open(target,'_blank','noopener')
     else location.hash=target
   }catch(e){report((e as Error).message)}
 }
 async function send(text:string,regen=false){
   const q=text.trim()
   if(!ready||!q||busy)return
   const ctx=context(),last=history.at(-1)?.r
   active.current=ctx.request;working(true);report('');write('');configure(false);void refresh()
   const example=demo||q==='Try the DEMO comparison'||(last?.evidence.some(e=>e.id==='demo')&&/^(show|what if)/i.test(q))
   try{
     const body={...ctx,question:q,previous:last?.topic||'',demo:!!example,regenerate:regen}
     setThreads(undefined);setPending(q);setPartial('');setStatus('Checking Atlas')
     const r:Result=phase?await chat(body,x=>{
       if(active.current!==ctx.request)return
       if(x.status)setStatus(x.status)
       if(x.delta&&!matchMedia("(prefers-reduced-motion: reduce)").matches)setPartial(s=>s+x.delta)
     }):await load('companion/ask','POST',body)
     if(active.current===r.request&&r.version===1)setHistory(h=>[...(regen?h.slice(0,-1):h).slice(phase?-39:-11),{q,r}])
   }catch(e){if(active.current===ctx.request)report((e as Error).message)}
   finally{if(active.current===ctx.request){working(false);active.current='';setPending('');setPartial('')}}
 }
 async function clear(forget=false){
   if(phase&&!window.confirm(forget?'Erase this character’s AI settings and all chats?':'Delete this conversation?'))return
   cancel()
   try{
     if(forget)await sync(undefined,true)
     else await load(phase?'companion/delete':'companion/clear','POST',context())
     fresh()
   }catch(e){report((e as Error).message)}
 }
 async function manage(action:string,body:any){
   try{
     const data=await load('companion/'+action,'POST',body)
     if(action==='pack'){tell(data.id+' · '+data.count+' sections · '+(data.replaces?'Replace current pack':'New pack'));return true}
     tell(action==='rebuild'?data+' records indexed.':'Updated. The index refreshes on the next search.')
     setPack(undefined)
     const status=await load('companion/state','POST',{context:context()})
     setPacks(status.packs)
   }catch{tell('Could not validate this change. Check the local file and try again.')}
 }
 const art=(name:Theme)=><span aria-hidden className={'ai-art '+name} style={{backgroundImage:'url("'+themes[name].art+'")'}}/>
 const style={'--gold':theme.accent,...(!home&&pos?{left:pos[0],top:pos[1],right:'auto',bottom:'auto'}:{})} as CSSProperties
 const choices=<div className="ai-choices">{(Object.keys(themes) as Theme[]).map(k=><button type="button" disabled={!ready} key={k} aria-pressed={prefs.theme===k} onClick={()=>{change({theme:k});show(true)}} style={{'--gold':themes[k].accent} as CSSProperties}>{art(k)}<span>{themes[k].name}<small>{themes[k].style}</small></span></button>)}</div>
 const launcher=<button style={style} className="ai-orb" onClick={()=>show(true)} aria-label={'Open '+theme.name} title={'Open '+theme.name}>{art(prefs.theme)}</button>
 const panel=<div ref={box} style={style} className={'ai-panel '+(home?'':'ai-float ')+(wide?'ai-wide':'')} role="region" aria-label="Atlas companion">
   <div className="ai-top">
   {!home&&<button aria-label="Move companion" className="ai-grip" onPointerDown={e=>{
      const rect=box.current!.getBoundingClientRect(),dx=e.clientX-rect.left,dy=e.clientY-rect.top
      e.currentTarget.setPointerCapture(e.pointerId)
      e.currentTarget.onpointermove=p=>{if(p.buttons)clamp(p.clientX-dx,p.clientY-dy)}
    }}><GripHorizontal/></button>}
   {art(prefs.theme)}<div className="ai-name">{theme.name}<small>{c.name} · Classic · Level {c.level??'—'}</small></div>
   <button disabled={!ready} title="Companion settings" aria-label="Companion settings" aria-pressed={options} onClick={()=>{setThreads(undefined);configure(!options)}}><Settings2/></button>
   <button title="Keep open across pages" aria-label="Pin companion" aria-pressed={pin} onClick={()=>setPin(!pin)}><Pin/></button>
   {!home&&<button aria-label="Reset position" title="Reset position" onClick={reset}><RotateCcw/></button>}
   <button aria-label="Expand companion" title="Expand companion" onClick={()=>{reset();expand(!wide)}}>{wide?<Minimize2/>:<Maximize2/>}</button>
   <button aria-label="Minimize companion" title="Minimize companion" onClick={()=>show(false)}><Minus/></button>
   </div>
   <div className="ai-vitals"><span>{save?'Save · '+format(save.saved):'No save imported'}</span>{save&&<span>Saved maxima · Health {save.health??'—'} · Magicka {save.magicka??'—'} · Fatigue {save.stamina??'—'}</span>}<button onClick={refresh} title="Refresh position"><MapPin size={13}/>{live?'Unconfirmed · '+(live.cell_name||live.player.worldspace||live.player.cell)+' · '+new Date(live.timestamp*1000).toLocaleTimeString():'Live position unavailable'}</button></div>
   {phase&&<div className="ai-tools">
     <select aria-label="Operating mode" disabled={busy} value={prefs.mode} onChange={e=>change({mode:e.target.value})}>
       <option value="classic">Classic</option><option value="hybrid">Hybrid</option><option value="neural">Neural</option>
     </select>
     <select aria-label="Disclosure" disabled={busy} value={level} onChange={e=>{
       const next=e.target.value
       if(next==='full'&&!confirm('Allow quest outcomes, identities and unreviewed excerpts in this chat?'))return
       fresh();setHints(next!=='full');setLevel(next)
     }}><option value="hints">Hints only</option><option value="guided">Guided</option><option value="full">Full knowledge</option></select>
     <button disabled={busy} onClick={fresh}>New chat</button>
     <button disabled={busy} aria-pressed={!!threads} onClick={()=>threads?setThreads(undefined):void browse()}>History</button>
   </div>}
   {threads?<div className="ai-log ai-settings"><h3>Conversations · {level}</h3>
     <small>For this character and save · {prefs.remember?'Stored locally':'In this preview session'}</small>
     {threads.map(x=><button className="ai-thread" key={x.id} onClick={()=>void browse(x.id)}>{x.title}<small>{x.count} turns · {x.summary}</small></button>)}
     {!threads.length&&<p>No conversations here yet.</p>}
   </div>:options?<div className="ai-log ai-settings">
     {choices}
     <label><input type="checkbox" checked={prefs.serious} onChange={()=>change({serious:!prefs.serious})}/> Serious dialogue</label>
     <label><input type="checkbox" checked={prefs.remember} onChange={()=>change({remember:!prefs.remember})}/> Remember the last {phase?40:12} questions {phase?'per chat ':''}for this character on this device</label>
     <label>Shortcut <select value={prefs.shortcut} onChange={e=>change({shortcut:e.target.value})}>{['i','j','u','off'].map(k=><option key={k} value={k}>{k==='off'?'Off':'Alt + Shift + '+k.toUpperCase()}</option>)}</select></label>
     <div><button disabled={busy} onClick={()=>void clear()}>Clear conversation</button> {phase&&<button disabled={busy} onClick={()=>void forgetChats()}>Delete all chats</button>} <button disabled={busy} onClick={()=>void clear(true)}>Forget this character’s AI settings and chat</button></div>
     <p>Classic rules · Endurance bonuses, training limits and Conjuration casts with known remaining XP. Shrine checks cover level only. You can also calculate Magicka, maximum Fatigue, armor, level health gains and estimated weapon ratings with named inputs. Enchanting and alchemy are unavailable.</p>
     <p>Try “Calculate Magicka intelligence 50 race bonus 0 sign bonus 50” or “Calculate armor base 10 skill 70 condition 90”.</p>
     <h3>Local model</h3>
     {phase?<><small>llama.cpp {models?.pin} · {busy?status:unavailable?'Unavailable · Classic fallback':'Available · loads on demand, unloads after each turn'} {models?.error}</small>
     <button disabled={busy} onClick={()=>void rescan()}>Verify local models</button><small>{notice}</small>
     <label>Weights <select value={prefs.model} onChange={e=>change({model:e.target.value})}><option value="">Auto · {Object.values(models?.names||{})[0]||'none'}</option>{models?.models.map(k=><option key={k} value={k}>{models.names?.[k]}</option>)}</select></label>
     <label>Resource profile <select value={prefs.resource} onChange={e=>change({resource:e.target.value})}><option value="low">Low resource · 2 threads</option><option value="balanced">Balanced · 3 threads</option><option value="high">High quality · 4 threads</option></select></label>
     <label>Device <select value={prefs.device} onChange={e=>change({device:e.target.value})}><option value="auto">Auto · {models?.gpu?'Vulkan':'CPU'}</option><option value="cpu">CPU</option><option value="gpu">Vulkan with CPU fallback</option></select></label>
     <label>Context limit <select value={prefs.context_size} onChange={e=>change({context_size:Number(e.target.value)})}>{[2048,4096,8192].map(x=><option key={x}>{x}</option>)}</select></label>
     <small>Profile caps apply. Classic handles calculations and unverified answers. No cloud requests.</small>
     </>:<><select aria-label="Answer mode" value={prefs.model} onChange={e=>change({model:e.target.value})}>
       <option value="">{mode}</option>
       {models?.models.map(m=><option key={m} value={m} disabled={!models.runtime}>CPU · {m.slice(0,12)}</option>)}
     </select>
     <small>{models?.runtime?'CPU runtime installed':'llama-cpp-python '+models?.pin+' unavailable'} · {models?.models.length||0} installed models. Use the offline model picker in the development guide.</small></>}
     {v3&&<Review context={context()}/>}
     <h3>Local knowledge</h3>
     <small>Import a plain JSON pack. Unreviewed excerpts require Full knowledge.</small>
     <input type="file" aria-label="Preview knowledge pack" accept=".json" onChange={async e=>{
        const file=e.target.files?.[0];setPack(undefined)
        if(!file||!file.name.endsWith('.json')||file.size>128000){tell('Choose a JSON file under 128 KB.');return}
        try{const p=JSON.parse(await file.text());if(await manage('pack',{context:context(),pack:p}))setPack(p)}catch{tell('Invalid JSON.')}
     }}/>
     {pack&&<button onClick={()=>void manage('pack?apply=true',{context:context(),pack})}>Install {pack.id}</button>}
     {packs.map(name=><button key={name} onClick={()=>void manage('rollback?name='+encodeURIComponent(name),context())}>Roll back {name}</button>)}
     <button onClick={()=>void manage('rebuild',context())}>Rebuild index</button>
     <p role="status">{notice}</p>
   </div>:<div className="ai-log" ref={log} role="log" aria-live="polite">
    {!pending&&!history.length&&<div className="ai-welcome"><div className="ai-stars">✧　✦　✧</div><h2>{prefs.serious?'How can I help?':theme.greeting}</h2>
     <div className="ai-examples">{examples.map((q,i)=><button key={q} disabled={busy||!ready} onClick={()=>void send(q)}>{i%2?<BookOpen/>:<ScrollText/>}{q}</button>)}</div></div>}
    {history.map(({q,r},index)=><article key={r.request}>
       <div className="ai-question">{q}</div>
       <strong>{theme.name}</strong>{r.persona&&<span className="ai-voice"> · {r.persona}</span>}{phase&&<small>{r.mode} · {r.kind} {r.metrics?.total_ms!=null?'· '+(r.metrics.total_ms/1000).toFixed(1)+' s':''}</small>}
       <p>{!v3&&!r.basis&&!prefs.serious&&r.evidence.length>0&&<em>{prefs.theme==='prince'?['A moment of alarming clarity!', 'The numbers behave. How suspicious!', 'A useful answer? How scandalous!'][index%3]:theme.aside}{prefs.theme==='scroll'?'… ': ' '}</em>}{r.answer}</p>
       {r.cards?.length?<div className="ai-cards">{r.cards.slice(0,home||wide?2:1).map((c,i)=><section key={i}><small>{c.kind.toUpperCase()}</small><strong>{c.title}</strong><div>{c.detail}</div></section>)}</div>:null}
       {r.comparison?.length===2&&<div className="ai-compare"><table><thead><tr>{Object.keys(r.comparison[0]).map(k=><th key={k}>{k}</th>)}</tr></thead><tbody>{r.comparison.map((row,i)=><tr key={i}>{Object.values(row).map((v,j)=><td key={j}>{v}</td>)}</tr>)}</tbody></table></div>}
       {r.warnings.map(w=><small key={w}>{w}</small>)}
       {r.steps.length>0&&<details open={/math/i.test(q)}><summary>Show the math</summary>{r.steps.map(x=><p key={x}>{x}</p>)}</details>}
       {r.evidence.length>0&&<details><summary>Sources ({r.evidence.length})</summary>{r.basis&&<p>{r.basis}</p>}{r.evidence.map((e,i)=><small key={i}>{e.title} · {e.provenance} · {e.section} · {e.revision.slice(0,16)}</small>)}{r.facts.map((f,i)=><small key={i}>{f.field} · {String(f.value??'Unknown')} {f.unit}</small>)}</details>}
       {r.missing.length>0&&<small>Unknown · {r.missing.join(', ')}</small>}
       {v3&&r.diagnostic&&<details><summary>Response details</summary><small>Requested {r.selected_mode} · {r.diagnostic}</small></details>}
       <div className="ai-links" aria-label="Open records">{r.actions.slice(0,!v3||home||wide?undefined:2).map((a,i)=><a key={a.target} href={a.target} onClick={r.scope?e=>{e.preventDefault();void navigate(r,i)}:undefined}>{a.label} ↗</a>)}</div>
       {phase&&<div className="ai-links"><button onClick={e=>{const button=e.currentTarget;void navigator.clipboard.writeText(r.answer).then(()=>button.textContent='Copied').catch(()=>report('Clipboard unavailable.'))}}>Copy</button>{history.at(-1)?.r===r&&<button disabled={busy} onClick={()=>void send(q,true)}>Regenerate</button>}</div>}
       {v3&&r.scope&&<Review request={r.request} context={context()}/>}
       {history.at(-1)?.r===r&&<div className="ai-links">{r.suggestions.filter(x=>x!==q&&(x!=='Show the math'||!r.steps.length)).slice(0,v3?2:undefined).map(x=><button disabled={busy} key={x} onClick={()=>void send(x)}>{x}</button>)}</div>}
     </article>)}
    {pending&&<article><div className="ai-question">{pending}</div><strong>{theme.name}</strong><p>{partial||status+'…'}</p></article>}
   </div>}
   {error&&<div role="alert">{error}</div>}
   <div className="ai-bottom">
    <form onSubmit={e=>{e.preventDefault();void send(draft)}}>
      <input ref={input} aria-label="Ask your companion" placeholder={demo?'Ask about the DEMO training order…':'Ask about a person, place, quest or skill…'} value={draft} maxLength={500} onChange={e=>write(e.target.value)}/>
      {busy?<button type="button" onClick={cancel}>{phase?'Stop':'Cancel'}</button>:<button disabled={!ready||!draft.trim()} aria-label="Send question"><Feather/></button>}
    </form>
    <div className="ai-status"><span><ShieldCheck/>{busy?status:phase?(prefs.mode==='classic'?'Classic · offline':unavailable?'Model unavailable · Classic':(models?.names?.[prefs.model]||Object.values(models?.names||{})[0])+' · ready'):history.at(-1)?.r.mode||mode}</span>
    {!phase&&<label><input type="checkbox" disabled={busy} checked={hints} onChange={()=>{if(hints&&!window.confirm('Reveal quest details and unreviewed excerpts in future answers?'))return;setHistory([]);setHints(!hints)}}/> Hints only</label>}
    <label title="Use the sample training order for Endurance questions"><input type="checkbox" checked={demo} onChange={()=>setDemo(!demo)}/> DEMO leveling</label>
    <button title="Clear conversation" aria-label="Clear conversation" disabled={busy} onClick={()=>void clear()}><Trash2/></button></div>
   </div>
 </div>
 if(home)return host?createPortal(<section className="ai-home" style={style}>
   <div className="eyebrow"><span className="diamond"/>Offline companion · Classic edition</div><h1>Oblivion Atlas AI</h1>
   {choices}{open?panel:launcher}
 </section>,host):null
 return open?panel:launcher
}
