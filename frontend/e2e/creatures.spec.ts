import { test, expect } from '@playwright/test'
import { createHash } from 'node:crypto'
test.beforeEach(async ({ request, page }) => {
  const h = await (await request.get('/api/v1/health')).json()
  expect(h.test_mode).toBe(true)
  const stamp = await request.get('/atlas-creatures/sha256.txt')
  test.skip(!stamp.ok(), 'Build local bestiary first')
  const file = await request.get('/atlas-creatures/index.json')
  expect(
    createHash('sha256')
      .update(await file.body())
      .digest('hex'),
  ).toBe((await stamp.text()).trim())
  const c = await request.post('/api/v1/characters', {
    headers: { 'x-atlas-token': h.token },
    data: { name: 'DEMO' },
  })
  expect(c.ok()).toBeTruthy()
  await page.addInitScript(
    (id) => localStorage.setItem('character', id),
    (await c.json()).id,
  )
})
test('Dread Zombie shows encounter level, defenses and linked loot', async ({
  page,
}) => {
  await page.goto('/#creatures/Dread%20Zombie')
  await expect(
    page.getByRole('heading', { name: 'Dread Zombie', exact: true }),
  ).toBeVisible()
  await expect(page.locator('.beastStats')).toContainText('340')
  await expect(page.locator('.beastStats')).toContainText('14')
  await expect(
    page.getByText('Typical encounters from player level 16', { exact: false }),
  ).toBeVisible()
  await expect(page.locator('.beastTraits')).toContainText(
    'Weakness to Fire 60%',
  )
  await expect(page.locator('.beastTraits')).toContainText(
    'Restore Health 5 / sec',
  )
  await expect(page.locator('.beastDisease')).toContainText('Astral Vapors')
  await page
    .locator('.beastDrops')
    .getByRole('link', { name: 'Mort Flesh' })
    .click()
  await expect(
    page.getByRole('heading', { name: 'Mort Flesh', exact: true }),
  ).toBeVisible()
})
test('Summons use actual spell actors and scaled Scamp health', async ({
  page,
}) => {
  await page.goto('/#creatures/summons')
  await expect(page.locator('.summonCard')).toHaveCount(34)
  await page
    .getByRole('searchbox', { name: 'Find creatures' })
    .fill('Summon Scamp')
  const card = page.locator('.summonCard')
  await expect(card).toHaveCount(1)
  await expect(card).toContainText('32 health')
  await page
    .getByRole('spinbutton', { name: 'Preview player level' })
    .fill('10')
  await expect(card).toContainText('80 health')
  await card.getByRole('link', { name: 'Summon Scamp', exact: true }).click()
  await expect(page.getByRole('dialog')).toBeVisible()
  await expect(page.locator('.spellBeast')).toContainText('Scamp')
  await page.locator('.spellBeast').click()
  await expect(
    page.getByRole('heading', { name: 'Scamp', exact: true }),
  ).toBeVisible()
})
test('Skeleton can be found by loot and opens its summon teachers', async ({
  page,
}) => {
  await page.goto('/#creatures')
  await page.getByRole('searchbox', { name: 'Find creatures' }).fill('Bonemeal')
  await page
    .locator('.beastCard')
    .filter({
      has: page.getByRole('heading', { name: 'Skeleton', exact: true }),
    })
    .click()
  await expect(page.locator('.summonCard')).toContainText('20 health')
  await expect(page.locator('.summonCard')).toContainText('40 sec')
  await expect(page.locator('.summonCard')).toContainText('Alberic Litte')
  await page.setViewportSize({ width: 390, height: 844 })
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBeTruthy()
})
