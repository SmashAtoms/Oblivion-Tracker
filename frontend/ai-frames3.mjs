// Browser frames on a stationary map, separate from game frames. DEMO host only.
import {chromium,expect} from '@playwright/test'
const browser=await chromium.launch({channel:'msedge'})
const origin='http://127.0.0.1:5183'
const page=await browser.newPage({viewport:{width:1440,height:960}})
await page.route('**/*',r=>new URL(r.request().url()).origin===origin?r.continue():r.abort())
const measure=()=>page.evaluate(()=>new Promise(resolve=>{
 const intervals=[]
 let prior
 function frame(now){
   if(prior!==undefined)intervals.push(now-prior)
   prior=now
   if(intervals.length<480)return requestAnimationFrame(frame)
   intervals.sort((a,b)=>a-b)
   resolve({n:intervals.length,median:intervals[239],p95:intervals[455],max:intervals[479]})
 }
 requestAnimationFrame(frame)
}))
try{
 await page.goto(origin+'/#atlas-ai')
 await expect(page.locator('.ai-name')).toContainText('DEMO1')
 const mode=page.getByLabel('Operating mode')
 if(await mode.inputValue()!=='hybrid'){
    const saved=page.waitForResponse(r=>r.url().endsWith('/companion/state')&&r.request().postDataJSON()?.prefs?.mode==='hybrid')
    await mode.selectOption('hybrid')
    await saved
 }
 await expect(mode).toHaveValue('hybrid')
 await page.getByRole('link',{name:'Map',exact:true}).click()
 await page.locator('.leaflet-container').first().waitFor()
 await page.waitForTimeout(1200)
 await page.locator('.ai-orb').click()
 const pane=page.locator('.leaflet-map-pane').first()
 const before=await pane.getAttribute('style')
 const field=page.getByLabel('Ask your companion')
 await field.fill('Who is Jauffre?')
 const idle=await measure()
 const response=page.waitForResponse(r=>r.url().endsWith('/companion/chat'))
 const active=measure()
 await field.press('Enter')
 const result=JSON.parse((await (await response).text()).trim().split('\n').at(-1)).result
 console.log(JSON.stringify({idle,active:await active,mode:result.mode,metrics:result.metrics}))
 expect(result.metrics.gpu).toBe(1)
 expect(result.metrics.generation_ms).toBeGreaterThan(0)
 expect(await pane.getAttribute('style')).toBe(before)
}finally{await browser.close()}
