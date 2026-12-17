import { test, expect } from '@playwright/test'
import { createHash } from 'node:crypto'

test.beforeEach(async ({ request, page }) => {
  const health = await (await request.get('/api/v1/health')).json()
  expect(health.test_mode).toBe(true)
  const stamp = await request.get('/atlas-almanac/sha256.txt')
  test.skip(!stamp.ok(), 'Build city references first')
  const guide = await request.get('/atlas-almanac/index.json')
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

test('all locations links to a place page and its residents', async ({
  page,
}) => {
  await page.goto('/#cities/all')
  await expect(page.locator('.placeAtlasCard')).toHaveCount(447)
  await page
    .getByRole('searchbox', { name: 'Search all locations' })
    .fill('Mystic Emporium')
  await page.locator('.placeAtlasCard').click()
  await expect(
    page.getByRole('heading', { name: 'Mystic Emporium', exact: true }),
  ).toBeVisible()
  await expect(page.locator('.placePeopleList a')).toHaveCount(2)
  await expect(page.locator('.placeGuideNote')).toHaveCount(4)
  await expect(page.locator('.placeGuideNote').first()).toContainText(
    'Map entry 5',
  )
  await page
    .locator('.placePeopleList')
    .getByRole('link', { name: 'Calindil', exact: true })
    .click()
  await expect(
    page.getByRole('heading', { name: 'Calindil', exact: true }),
  ).toBeVisible()
  await page.locator('.profilePlaces a[href$="/mysticemporium"]').click()
  await expect(page.locator('h1')).toHaveText('Mystic Emporium')
})

test('Flowing Bowl preserves the tavern detail and mobile layout', async ({
  page,
}) => {
  await page.goto('/#cities/Anvil/flowingbowl')
  await expect(
    page.getByRole('heading', { name: 'The Flowing Bowl', exact: true }),
  ).toBeVisible()
  await expect(page.locator('.placeDetailIntro')).toContainText(
    'no beds for rent',
  )
  await page.setViewportSize({ width: 390, height: 844 })
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBeTruthy()
})

test('settlement inns have their own page', async ({ page }) => {
  await page.goto('/#cities/all')
  await page
    .getByRole('searchbox', { name: 'Search all locations' })
    .fill('Wawnet Inn')
  await page.locator('a.placeAtlasCard[href*="wawnetinn"]').click()
  await expect(
    page.getByRole('heading', { name: 'Wawnet Inn', exact: true }),
  ).toBeVisible()
  await expect(page.locator('.placeDetailIntro')).toContainText('roadside inn')
  await expect(
    page
      .locator('.placePeopleList')
      .getByRole('link', { name: 'Nerussa', exact: true }),
  ).toBeVisible()
  await expect(page.locator('.placeDetailFacts')).toContainText(
    '10 gold per night',
  )
  await expect(page.locator('.placeQuestPanel')).toContainText(
    'A Venerable Vintage',
  )
})

test('Anvil businesses link directly from the city key and back', async ({
  page,
}) => {
  await page.goto('/#cities/Anvil')
  await expect(page.locator('.businessPhoto img')).toHaveCount(26)
  await page.getByRole('button', { name: 'Local map', exact: true }).click()
  await page.locator('.cityMapPane a[href$="/flowingbowl"]').click()
  await expect(page.locator('h1')).toHaveText('The Flowing Bowl')
  await expect(page.locator('.placeGuideNote').first()).toContainText(
    'Map entry 25',
  )
  await expect(page.locator('.placeGuideNote').first()).toContainText('529')
  await page.getByRole('link', { name: 'Local map · 19' }).click()
  await expect(page.locator('li.picked b')).toHaveText('19')
})
test('global search finds the farm, people and quest', async ({ page }) => {
  await page.goto('/#cities/all')
  await expect(page.locator('h1')).toHaveText('All locations')
  await page.keyboard.press('Control+k')
  await page.getByLabel('Global search').fill('Odiil Farm')
  await expect(page.locator('#hit-0')).toContainText('Farms')
  await page.getByLabel('Global search').press('Enter')
  await expect(page.locator('.placeDetailPage h1')).toHaveText('Odiil Farm')
  await expect(page.locator('.placePeopleList a')).toHaveCount(3)
  await expect(page.locator('.placeQuestPanel')).toContainText(
    'The Killing Field',
  )
})
test('a quest links to the store, the neighboring tavern and its guide evidence', async ({
  page,
}) => {
  await page.goto('/#quest/FGC02Protect')
  await page.locator('#step-2 a[href$="/lellesqualitymerchandise"]').click()
  await expect(page.locator('h1')).toContainText('Quality Merchandise')
  await page.locator('.placeDetailPanel a[href$="/flowingbowl"]').click()
  await page.locator('.placeChecks summary').click()
  await expect(page.locator('.placeChecks')).toContainText('No beds for rent')
  await expect(page.locator('.placeDetailPhoto img')).toHaveJSProperty(
    'complete',
    true,
  )
  await expect(page.locator('.placeQuestPanel')).toContainText(
    'The Unfortunate Shopkeeper',
  )
})
