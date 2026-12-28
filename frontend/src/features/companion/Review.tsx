import {useState,useRef} from 'react'
import {load,type Row} from '../../data'
import type {Context} from './types'

export function Review({context,request}:{context:Context,request?:string}){
 const [open,toggle]=useState(false),[issue,setIssue]=useState('incorrect'),[note,write]=useState('')
 const [consent,allow]=useState(false),[items,set]=useState<Row[]>([]),[status,tell]=useState('')
 const trigger=useRef<HTMLButtonElement>(null)
 const refresh=async()=>set(await load('companion/feedback','POST',context))
 const close=()=>{toggle(false);allow(false);write('');trigger.current?.focus()}
 async function save(){
   if(!consent||!request)return
   try{
     await load('companion/report','POST',{context:{...context,request},issue,correction:note,consent})
     close();tell('Saved locally for review. Manage in settings.')
   }catch(e){tell((e as Error).message)}
 }
 async function remove(id:string){
   if(!confirm(id==='all'?'Delete all local feedback for this character across disclosure levels?':'Withdraw and delete this report?'))return
   try{await load('companion/withdraw/'+id+'?confirm=true','POST',context);await refresh();tell('Deleted.')}catch(e){tell((e as Error).message)}
 }
 function download(){
   const a=document.createElement('a')
   a.href=URL.createObjectURL(new Blob([JSON.stringify(items,null,2)],{type:'application/json'}))
   a.download='atlas-feedback.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000)
 }
 return <div className="ai-review">
  <button ref={trigger} aria-expanded={open} onClick={()=>{
    if(open){close();return}
    if(!request)void refresh().catch(e=>tell(e.message))
    toggle(true);tell('')
  }}>{request?'Report issue':'Manage local feedback'}</button>
  {open&&(request?<section>
   <label>Issue <select value={issue} onChange={e=>setIssue(e.target.value)}>
   {['incorrect','wrong subject','spoiler','bad link','unclear','missing source'].map(i=><option key={i}>{i}</option>)}</select></label>
   <label>Proposed correction (optional)<textarea value={note} maxLength={320} onChange={e=>write(e.target.value)} placeholder="Keep personal details out of this note."/></label>
   <label><input type="checkbox" checked={consent} onChange={e=>allow(e.target.checked)}/> Save my note, issue, record IDs, source revisions and validation result locally for this character. No chat transcript or training.</label>
   <button disabled={!consent} onClick={()=>void save()}>Save locally</button>
   <button onClick={close}>Cancel</button>
  </section>:<section>
   <small>Reports in this disclosure level · {items.length}</small>
   {items.map(x=><div key={x.id}>{x.issue} · {x.status}<p>{x.proposed}</p><button onClick={()=>void remove(x.id)}>Withdraw</button></div>)}
   <button disabled={!items.length} onClick={download}>Export JSON</button><button onClick={()=>void remove('all')}>Delete all feedback</button>
  </section>)}
  {status&&<small role="status">{status}</small>}
 </div>
}
