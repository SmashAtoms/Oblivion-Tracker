import {chromium} from '@playwright/test'
const browser=await chromium.launch({channel:'msedge'})
const origin='http://127.0.0.1:'+(process.argv[2]||5173)
const page=await browser.newPage({viewport:{width:1280,height:800}})
const external=new Set()
const phase=process.argv[3]||'off'
const cdp=await page.context().newCDPSession(page)
await cdp.send('Performance.enable')
const cpu=async()=> (await cdp.send('Performance.getMetrics')).metrics.find(x=>x.name==='TaskDuration').value
await page.addInitScript(v=>localStorage.setItem('companion',v),phase==='off'?'off':'on')
await page.route('**/*',r=>{let u=new URL(r.request().url());if(u.origin===origin||u.protocol==='data:')return r.continue();external.add(u.hostname);return r.abort()})
try{
for(let run=0;run<3;run++){
let start=Date.now()
await page.goto(origin+'/?bench='+run+'#locations')
await page.locator('.leaflet-container').first().waitFor({timeout:12000})
const ready=Date.now()-start
await page.waitForTimeout(800)
const before=await cpu()
const stats=await page.evaluate(async(phase)=>{
 const indexing=async()=>{
 if(phase!=='index')return
 const api='/api/v1/'
 const h=await (await fetch(api+'health')).json(), c=(await (await fetch(api+'characters')).json())[0],m=await (await fetch(api+'catalog/manifest')).json()
 const resp=await fetch(api+'companion/rebuild',{method:'POST',headers:{'x-atlas-token':h.token,'content-type':'application/json'},body:JSON.stringify({cid:c.id,save:c.steam?.checksum||'',edition:c.edition,request:'DEMO',conversation:'DEMO',snapshot:m.snapshot_id})})
 if(!resp.ok)throw Error('index failed')
 }
 const ix=indexing()
 const frames=[],lat=[],age=[]
 let prev=performance.now()
 const telemetry=async()=>{for(let i=0;i<25;i++){let t=performance.now(),s=await (await fetch('/api/v1/oate/position')).json();lat.push(performance.now()-t);if(s.snapshot_age!=null)age.push(s.snapshot_age);await new Promise(r=>setTimeout(r,55))}}
 const work=telemetry()
 for(let i=0;i<120;i++){await new Promise(requestAnimationFrame);let n=performance.now();frames.push(n-prev);prev=n}
 await work
 await ix
 const q=(a,p=.95)=>a.sort((a,b)=>a-b)[Math.floor(a.length*p)]?.toFixed(2)
 return {median:q(frames,.5),p95:q(frames),telemetry:q(lat),age:q(age),heapMB:Math.round(performance.memory.usedJSHeapSize/1048576)}
},phase)
console.log(JSON.stringify({phase,ready,...stats,cpuMs:Math.round(1000*((await cpu())-before)),external:[...external]}))
}
}finally{await browser.close()}
