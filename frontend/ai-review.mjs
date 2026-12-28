// Run from the release-source root against the dedicated preview.
import {chromium,expect} from '@playwright/test'
const browser=await chromium.launch({channel:'msedge'})
const origin='http://127.0.0.1:5183'
const names=['The Elder Scroll','Sheogorath','The Watcher']
const external=new Set(),errors=[]
try{
 for(const scale of [1,1.5]){
 const page=await browser.newPage({viewport:scale===1?{width:1280,height:800}:{width:1536,height:900},deviceScaleFactor:scale})
 page.setDefaultTimeout(6000)
 page.on('pageerror',e=>errors.push(e.message))
 const states=new Map()
 await page.route('**/*',async route=>{
  const req=route.request(),url=new URL(req.url())
  if(url.origin!==origin){external.add(url.hostname);return route.abort()}
  if(url.pathname.endsWith('/companion/position'))return route.fulfill({json:{}})
  if(url.pathname.endsWith('/companion/state')){
    const t=req.postDataJSON()
    const key=t.context.cid
    if(!states.has(key)){
      const response=await route.fetch()
      const data=await response.json()
      states.set(key,{...data,history:[],prefs:{...data.prefs,theme:'scroll',serious:false,remember:false}})
    }
    if(t.prefs)states.get(key).prefs=t.prefs
    return route.fulfill({json:states.get(key)})
  }
  if(url.pathname.endsWith('/characters')||url.pathname.endsWith('/summary')){
    const response=await route.fetch()
    const data=await response.json()
    for(const [i,c] of (Array.isArray(data)?data:[data.character]).entries()){
      c.name='DEMO '+(i+1);c.level=10
      if(c.steam)Object.assign(c.steam,{saved:'2025-01-01T12:00:00Z',health:100,magicka:100,stamina:100})
    }
    return route.fulfill({response,json:data})
  }
  return route.continue()
 })
 await page.goto(origin+'/#atlas-ai')
 await page.getByLabel('DEMO leveling').check()
 await expect(page.getByText('Can I raise Endurance without leveling?')).toBeEnabled()
 await page.evaluate(()=>document.fonts.ready)
 if(scale===1)await page.screenshot({path:'.local/ai-home.png'})
 const start=Date.now()
 await page.getByText('Can I raise Endurance without leveling?').click()
 await expect(page.locator('.ai-log')).toContainText('+5')
 console.log('Visible answer ms',Date.now()-start)
 await expect(page.locator('.ai-log')).toContainText('+4')
 await page.getByText('What if I train Heavy Armor first?').click()
 await expect(page.locator('.ai-log')).toContainText('first locks in +4')
 for(const [i,name] of names.entries()){
    await page.locator('.ai-choices button').nth(i).click()
    await expect(page.locator('.ai-name')).toContainText(name)
    await expect(page.locator('.ai-log')).toContainText('+5')
    if(scale===1)await page.screenshot({path:'.local/ai-'+i+'-open.png'})
    await page.getByLabel('Minimize companion').click()
    const launcher=page.getByLabel('Open '+name)
    if(scale===1)await launcher.screenshot({path:'.local/ai-'+i+'-mini.png'})
    await launcher.click()
 }
 await page.getByLabel('Companion settings').click()
 await page.getByLabel('Serious dialogue').check()
 await page.getByLabel('Companion settings').click()
 await expect(page.locator('.ai-log em')).toHaveCount(0)
 expect([...external]).toEqual([])
 await page.getByRole('link',{name:'Map',exact:true}).click()
 const map=page.locator('.leaflet-container').first()
 await map.waitFor()
 await page.waitForTimeout(800)
 const prior=await map.elementHandle()
 const pane=page.locator('.leaflet-map-pane').first()
 const position=await pane.getAttribute('style')
 for(let j=0;j<5;j++){
   await page.getByLabel('Open The Watcher').click()
   await page.keyboard.press('Escape')
 }
 await expect(page.getByLabel('Open The Watcher')).toBeVisible()
 expect(await prior.evaluate(n=>n.isConnected)).toBeTruthy()
 expect(await pane.getAttribute('style')).toEqual(position)
 await page.getByLabel('Open The Watcher').click()
 await page.getByLabel('Pin companion').click()
 await page.getByLabel('Expand companion').click()
 await page.getByLabel('Reset position').click()
 const grip=await page.getByLabel('Move companion').boundingBox()
 await page.mouse.move(grip.x+5,grip.y+5)
 await page.mouse.down();await page.mouse.move(100,150);await page.mouse.up()
 await page.setViewportSize({width:850,height:680})
 await page.waitForTimeout(160)
 const rect=await page.locator('.ai-panel').boundingBox()
 expect(rect.x+rect.width).toBeLessThanOrEqual(851)
 expect(rect.y+rect.height).toBeLessThanOrEqual(681)
 await page.setViewportSize({width:1280,height:800})
 await page.getByLabel('Minimize companion').click()
 await page.getByLabel('Switch character').click()
 await page.locator('.picker button').nth(1).click()
 await expect(page.getByLabel('Open The Elder Scroll')).toBeVisible()
 await page.getByLabel('Open The Elder Scroll').click()
 await expect(page.locator('.ai-log')).not.toContainText('first locks')
 await page.getByLabel('Minimize companion').click()
 await page.getByLabel('Settings',{exact:true}).click()
 await page.getByLabel('Enable Oblivion Atlas AI').uncheck()
 await expect(page.locator('.ai-orb')).toHaveCount(0)
 await expect(page.getByRole('link',{name:'Oblivion Atlas AI'})).toHaveCount(0)
 console.log('DEMO pass',scale,'map external hosts blocked',[...external])
 external.clear()
 await page.close()
 }
 expect(errors).toEqual([])
}finally{await browser.close()}
