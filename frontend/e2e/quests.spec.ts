import { test, expect } from '@playwright/test'
import { createHash } from 'node:crypto'

test.beforeEach(async ({ request, page }) => {
  const health = await (await request.get('/api/v1/health')).json()
  expect(health.test_mode).toBe(true)
  const stamp = await request.get('/atlas-quests/sha256.txt')
  test.skip(!stamp.ok(), 'Build private quest references first')
  const guide = await request.get('/atlas-quests/index.json')
  expect(
    createHash('sha256')
      .update(await guide.body())
      .digest('hex'),
  ).toBe((await stamp.text()).trim())
  const c = await request.post('/api/v1/characters', {
    headers: { 'x-atlas-token': health.token },
    data: { name: 'DEMO' },
  })
  expect(c.ok()).toBeTruthy()
  await page.addInitScript(
    (id) => localStorage.setItem('character', id),
    (await c.json()).id,
  )
})
test('Journal links show a single outcome without checking off a stage', async ({
  page,
}) => {
  await page.goto('/#quest/MQ04')
  await expect(page.locator('.routeSteps li')).toHaveCount(5)
  await expect(page.locator('#step-1')).toContainText(
    'Take Martin to Weynon Priory',
  )
  await expect(page.locator('#step-3')).toContainText('chapel')
  await page
    .getByRole('button', { name: 'Details for step 3', exact: true })
    .click()
  await expect(page.locator('#part-2')).toBeFocused()
  await page.locator('#part-2 .returnStep').click()
  await expect(page.locator('#step-3')).toBeFocused()
  await page.locator('#step-3').getByText('Stage 20', { exact: true }).click()
  await expect(page.locator('#stage-20')).toContainText('I found Jauffre')
  await expect(page.locator('#stage-20 input')).not.toBeChecked()
  await expect(page.locator('#stage-50')).toContainText('Reveal journal text')
  await page.getByRole('button', { name: 'Hide spoilers' }).click()
  await expect(page.locator('#stage-20')).toContainText('Reveal journal text')
  await expect(page.locator('#part-5')).toContainText('Optional')
  await expect(page.locator('#part-5 a[href^="#items/"]')).toContainText(
    'Akaviri Katana',
  )
  await page.locator('#step-1 a').first().click()
  await expect(page.locator('.personSheet h1')).toHaveText('Brother Martin')
  await page.goBack()
  await page.locator('#step-1 a').last().click()
  await expect(page.locator('dialog h2').first()).toContainText('Weynon Priory')
  await page.keyboard.press('Escape')
  await page.goto('/#quest/FGC02Protect')
  await expect(page.locator('.routeSteps li')).toHaveCount(5)
  await expect(page.locator('.questFacts')).toContainText('Fame +1')
  await expect(page.locator('#tips a[href^="#items/"]')).toHaveText(
    'Boots of the Eel',
  )
  await expect(page.locator('.questFacts a[href^="#halls/"]')).toHaveText(
    'Anvil Fighters Guild',
  )
  if (await page.locator('.inPlace summary').count()) {
    await page.locator('.inPlace summary').click()
    await expect(page.locator('.inPlace img').first()).toBeVisible()
  }
  await page.setViewportSize({ width: 360, height: 800 })
  await expect
    .poll(() => page.evaluate(() => document.documentElement.scrollWidth))
    .toBe(360)
  await page.locator('#tips a[href^="#items/"]').click()
  await expect(page.locator('dialog')).toContainText('Boots of the Eel')
})
test('Guild, hall and city use one quest ID and one progress state', async ({
  page,
}) => {
  await page.goto('/#quests/Anvil')
  await expect(page.locator('.citySwitch')).toContainText('Starting here · 11')
  await expect(page.locator('.questlist .entry')).toHaveCount(11)
  await page.getByText('Related · 6').click()
  await expect(page.locator('.questlist .entry')).toHaveCount(6)
  await page.getByText('Starting here · 11').click()
  await expect(page.locator('.questlist')).toContainText('Anvil Recommendation')
  const check = page.getByRole('checkbox', {
    name: 'Completed · The Unfortunate Shopkeeper',
  })
  await check.click()
  await expect(check).toHaveAttribute('aria-checked', 'true')
  await expect(check).toBeEnabled()
  await page.locator('a.back[href="#quests"]').click()
  await expect(page.locator('.category[href="#quests/Anvil"]')).toContainText(
    '1 / 11',
  )
  const guild = page.locator('.category[href="#quests/Fighters%20Guild"]')
  await expect(guild).toContainText('1 / 22')
  await guild.click()
  await expect(check).toHaveAttribute('aria-checked', 'true')
  await expect(page.locator('.hallNav a')).toHaveCount(7)
  await page.locator('.hallNav a').getByText('Anvil').click()
  await expect(page.locator('h1')).toHaveText('Anvil Fighters Guild')
  await expect(page.locator('.hallMember').first()).toContainText('Azzan')
  await page.getByText('Local map · 15').click()
  await expect(page.locator('li.picked b')).toHaveText('15')
  await page.locator('li.picked a').click()
  await expect(page.locator('.placeDetailPage h1')).toHaveText(
    'Anvil Fighters Guild',
  )
  await page.getByRole('link', { name: 'Guild contracts & training' }).click()
  await expect(page.locator('h1')).toHaveText('Anvil Fighters Guild')
  await page.goto('/#quests/all')
  await expect(page.locator('.pagehead')).toContainText('258 entries')
  await page.getByLabel('Category', { exact: true }).selectOption('Anvil')
  await expect(page.locator('.questlist .entry')).toHaveCount(11)
})
