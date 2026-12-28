import {chromium,expect} from '@playwright/test'
const origin='http://127.0.0.1:5183'
const browser=await chromium.launch({channel:'msedge'})
const page=await browser.newPage({viewport:{width:1440,height:940}})
const errors=[]
page.on('pageerror',e=>errors.push(e.message))
page.on('dialog',d=>d.accept())
page.setDefaultTimeout(30000)
await page.route('**/*',route=>new URL(route.request().url()).origin===origin?route.continue():route.abort())
const latest=page.locator('.ai-log article').last()
const mode=process.argv[2]||'classic'
async function ask(q){
 const input=page.getByLabel('Ask your companion')
 await input.fill(q)
 await expect(page.getByLabel("Send question")).toBeEnabled()
 const start=Date.now()
 const res=page.waitForResponse(x=>x.url().endsWith('/companion/chat'))
 await input.press('Enter')
 const response=await res
 const r=JSON.parse((await response.text()).trim().split('\n').at(-1)).result
 if(!r)throw Error('no result')
 await expect(latest.getByText('Regenerate',{exact:true})).toBeVisible({timeout:30000})
 console.log(JSON.stringify({q,selected:mode,actual:r.mode,text:r.answer.slice(0,260),actions:r.actions.map(x=>x.target),ms:Date.now()-start,metrics:r.metrics}))
 return r
}
try{
 await page.goto(origin+'/#atlas-ai')
 await expect(page.locator('.ai-name')).toContainText('DEMO1')
 const select=page.getByLabel('Operating mode')
 if((await select.inputValue())!==mode){
    const saved=page.waitForResponse(x=>x.url().endsWith('/companion/state'))
    await select.selectOption(mode)
    await saved
 }
 await expect(select).toHaveValue(mode)
 const ready=page.waitForResponse(x=>x.url().endsWith('/companion/state')&&x.request().postDataJSON()?.context?.disclosure==='full')
 await page.getByLabel('Disclosure').selectOption('full')
 await ready
 await expect(page.getByText('New chat')).toBeEnabled()
 let first=await ask('Why is Azura ignoring me?')
 let next=await ask('I’m level 2 and have the dust.')
 let seller=await ask('Can I buy it instead?')
 expect(first.answer).toMatch(/Glow Dust/)
 expect(next.answer).toMatch(/6 am/)
 expect(seller.answer).toMatch(/Ogier/)
 await expect(latest.getByRole('link',{name:/Ogier/})).toBeVisible()
 let where=await ask('Show me where that is.')
 expect(where.answer).toMatch(/which|choose/i)
 let shop=await ask('Ogier Georick')
 await latest.getByRole('link',{name:/map|entrance/i}).first().click()
 await page.locator('.leaflet-container').first().waitFor()
 await expect(page.getByText('The Main Ingredient',{exact:false}).first()).toBeVisible({timeout:10000})
 await page.getByRole('link',{name:'Oblivion Atlas AI',exact:true}).first().click()
 let reward=await ask('Back to Azura. What do I get?')
 expect(reward.answer).toMatch(/Azura.s Star/)
 await latest.getByRole('link',{name:/Star/}).first().click()
 await expect(page.locator('h1,h2,h3,dialog[open]').filter({hasText:/Azura.s Star/}).first()).toBeVisible({timeout:9000})
 expect(errors).toEqual([])
 console.log("PASS",mode)
}finally{await browser.close()}
