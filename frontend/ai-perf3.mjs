// Disposable DEMO only. First displayed validated text measured via the actual widget.
import {chromium,expect} from '@playwright/test'
const browser=await chromium.launch({channel:'msedge'})
const origin='http://127.0.0.1:5183'
const page=await browser.newPage({viewport:{width:1440,height:960}})
await page.route('**/*',route=>new URL(route.request().url()).origin===origin?route.continue():route.abort())
page.setDefaultTimeout(90000)
const version=process.argv[2]
try{
 await page.goto(origin+'/#atlas-ai')
 await expect(page.locator('.ai-name')).toContainText('DEMO1')
 const get=label=>label==='Device'?page.locator('select').filter({has:page.locator('option[value=gpu]')}):page.getByLabel(label,{exact:true})
 const change=async(label,value)=>{
    if(await get(label).inputValue()===value)return
    const saved=page.waitForResponse(r=>r.url().endsWith('/companion/state')&&!!r.request().postDataJSON()?.prefs)
    await get(label).selectOption(value)
    await saved
 }
 await change('Operating mode','hybrid')
 await get('Disclosure').selectOption('guided')
 for(const device of ['gpu','cpu']){
   await get('Companion settings').click()
   await change('Device',device)
   await get('Companion settings').click()
   const qs=['Why is Azura ignoring me?','Where is A Stranger?','Who is Jauffre?','Why is Azura ignoring me?','Where is A Stranger?','Who is Jauffre?']
   for(const [i,q] of qs.entries()){
      await page.getByText('New chat',{exact:true}).click()
      const input=get('Ask your companion')
      await input.fill(q)
      const response=page.waitForResponse(r=>r.url().endsWith('/companion/chat'))
      await page.evaluate(()=>{
        let start
        window.run={}
        const form=document.querySelector('.ai-bottom form')
        form.addEventListener('submit',()=>{start=performance.now()},{once:true,capture:true})
        const observer=new MutationObserver(()=>{
          const last=document.querySelector('.ai-log article:last-child')
          const p=last?.querySelector('p')
          const text=p?.textContent?.trim()||''
          if(!start||!text||/^(Consulting|Checking|Interpreting|Loading|Generating|Retrying)/.test(text))return
          const elapsed=performance.now()-start
          window.run.first??=elapsed
          if(/[.?!](\s|$)/.test(text)||last.querySelector('details')){
             window.run.sentence=elapsed;observer.disconnect()
          }
        })
        observer.observe(document.querySelector('.ai-log'),{subtree:true,characterData:true,childList:true})
      })
      await input.press('Enter')
      const r=JSON.parse((await (await response).text()).trim().split('\n').at(-1)).result
      await page.getByText('Regenerate',{exact:true}).waitFor()
      const stats=await page.evaluate(()=>window.run)
      console.log(JSON.stringify({version,device,i,q,...stats,...r.metrics,mode:r.mode,engine:r.engine}))
      if(!r.metrics?.generation_ms||r.metrics.gpu!==Number(device==='gpu'))throw Error('Device probe did not generate.')
   }
 }
}finally{await browser.close()}
