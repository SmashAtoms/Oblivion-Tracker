// Known read-only routes from DEMO Full knowledge projections.
import {chromium,expect} from '@playwright/test'
const browser=await chromium.launch({channel:'msedge'})
const root='http://127.0.0.1:5183'
const page=await browser.newPage()
const errors=[]
page.on('pageerror',e=>errors.push(e.message))
await page.route('**/*',async route=>{
 const req=route.request(),u=new URL(req.url())
 if(u.origin!==root||req.method()!=='GET')return route.abort()
 return route.continue()
})
try{
 for(const [url,name] of [
   ['#people/classic%3Aoblivion.esm%3A023999','Jauffre'],
   ['#quest/journal%3Aclassic%3Aoblivion.esm%3A01E72C','Bruma Gate'],
   ['#quest/MQ02','Deliver the Amulet'],
   ['#items/classic%3Aoblivion.esm%3A000C0C','Iron Longsword'],
   ['#spells/classic%3Aoblivion.esm%3A0A97B4','Bound Boots']
 ]){
  await page.goto(root+'/'+url)
  const title=page.locator('h1,h2,h3,dialog[open]').filter({hasText:name}).first()
  await expect(title).toBeVisible({timeout:9000})
  console.log('PASS',name)
 }
 expect(errors).toEqual([])
}finally{await browser.close()}
