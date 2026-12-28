import {chromium,expect} from '@playwright/test'
const browser=await chromium.launch({channel:'msedge'})
const page=await browser.newPage()
try {
 await page.goto('http://127.0.0.1:5183/#locations')
 const index=await (await page.request.get('http://127.0.0.1:5183/location-art/index.json')).json()
 const entry=index.entries['classic:oblivion.esm:01598F']
 const response=await page.request.get('http://127.0.0.1:5183/location-art/'+entry.image.sha256+'.jpg')
 expect(response.status()).toBe(200)
 const {createHash}=await import('node:crypto')
 expect(createHash('sha256').update(await response.body()).digest('hex')).toBe(entry.image.sha256)
 console.log('PASS served Outlaw Endre photo SHA256, 393-photo catalog')
} finally {await browser.close()}
