import { test, expect } from '@playwright/test'

test.beforeEach(async ({ request, page }) => {
  const x = await (await request.get('/api/v1/health')).json()
  expect(x.test_mode).toBe(true)
  test.skip(
    !(await request.get('/atlas-almanac/sha256.txt')).ok(),
    'Private city reference build required',
  )
  const response = await request.post('/api/v1/characters', {
    headers: { 'x-atlas-token': x.token },
    data: { name: 'DEMO' },
  })
  expect(response.ok()).toBe(true)
  const id = (await response.json()).id
  await page.addInitScript((id) => localStorage.setItem('character', id), id)
})

test('City guide links residents, quest starts and numbered landmarks', async ({
  page,
}) => {
  const errors: string[] = []
  page.on('pageerror', (e) => errors.push(e.message))
  await page.goto('/#people')
  await page.locator('a[href="#cities"]').first().click()
  await expect(page.locator('.cityTile')).toHaveCount(10)
  await page.getByLabel('Search all cities').fill('Morvayn')
  await expect(page.locator('.cityTile')).toHaveCount(1)
  await page.locator('.cityTile').click()
  await expect(page.locator('.cityHero h1')).toHaveText('Anvil')
  await page
    .getByRole('button', { name: "Find Morvayn's Peacemakers on local map" })
    .click()
  await expect(page.locator('.cityMapPane li')).toHaveCount(27)
  await expect(page.locator('li.picked b')).toHaveText('8')
  await page.getByLabel('Zoom in').click()
  await expect
    .poll(() =>
      page
        .locator('.cityMapImage img')
        .evaluate(
          (el: HTMLImageElement) =>
            el.naturalWidth > 0 && el.width > el.parentElement!.clientWidth,
        ),
    )
    .toBe(true)
  await expect(page.locator('.townPlan')).toContainText('150%')
  await page.locator('li.picked button').click()
  await expect(page.getByLabel('Search places')).toHaveValue(
    "Morvayn's Peacemakers",
  )
  await page
    .locator('.cityGuide')
    .getByText('Varel Morvayn', { exact: true })
    .click()
  await expect(page.locator('.personSheet h1')).toHaveText('Varel Morvayn')
  await page.goBack()
  await expect(page.getByLabel('Search places')).toHaveValue(
    "Morvayn's Peacemakers",
  )
  const nav = page.locator('.cityGuide .readingTabs')
  await nav.getByRole('button', { name: /^People/ }).click()
  await expect(page.locator('.personTile')).toHaveCount(71)
  await page.getByLabel('Search people').fill('Azzan')
  await page.locator('.personTile').first().click()
  await expect(page.locator('.personSheet h1')).toHaveText('Azzan')
  await expect(page.locator('.folioQuest').first()).toContainText(
    'Fighters Guild',
  )
  await page.goBack()
  await expect(page.getByLabel('Search people')).toHaveValue('Azzan')
  await nav.getByRole('button', { name: /^Quests/ }).click()
  await expect(page.locator('.cityQuests h2').first()).toContainText(
    'Quests starting here 12',
  )
  await expect(page.locator('.cityQuests h2').last()).toContainText(
    'Related quests 6',
  )
  await page.getByText('A Rat Problem', { exact: true }).click()
  await expect(page.locator('article.paper h1')).toHaveText('A Rat Problem')
  await page.setViewportSize({ width: 360, height: 800 })
  await page.goto('/#cities/Imperial%20City')
  await nav.getByRole('button', { name: 'Local map' }).click()
  await page
    .getByLabel('Local map', { exact: true })
    .selectOption({ label: 'Market District' })
  await expect(page.locator('.cityMapPane li').first()).toBeVisible()
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth),
  ).toBeLessThanOrEqual(360)
  expect(errors).toEqual([])
})

test('Person URLs preserve the A–Z directory, show questline artwork and link to items', async ({
  page,
}) => {
  const errors: string[] = []
  page.on('pageerror', (e) => errors.push(e.message))
  await page.goto('/#people')
  await page.getByRole('button', { name: 'M', exact: true }).click()
  await page.getByLabel('Next people').first().click()
  const tile = page.locator('.personTile').filter({ hasText: 'Mankar Camoran' })
  await tile.click()
  const profile = page.locator('.personSheet')
  await expect(profile.locator('h1')).toHaveText('Mankar Camoran')
  await expect(page.locator('dialog[open]')).toHaveCount(0)
  await expect(profile.locator('.folioQuest')).toHaveCount(2)
  await expect(profile.locator('.folioQuest img').first()).toHaveAttribute(
    'src',
    /journal\/Main%20Quest/,
  )
  await expect(profile.locator('.actorLinks a')).toHaveCount(2)
  await profile.getByRole('button', { name: 'Items & magic' }).click()
  await expect(profile.locator('.actorSpell')).toHaveCount(5)
  await profile.locator('.actorSpell summary').first().click()
  await expect(profile.locator('.actorSpell[open] a')).toBeVisible()
  await profile.getByText("Mankar Camoran's Robe", { exact: true }).click()
  await expect(page.locator('dialog h2.name').last()).toContainText(
    "Mankar Camoran's Robe",
  )
  await page.keyboard.press('Escape')
  await profile.getByRole('button', { name: 'My notes' }).click()
  await profile.getByLabel('Personal notes').fill('DEMO field report')
  await profile.getByText('Save notes').click()
  await expect(profile.locator('.noteLeaf')).toContainText('DEMO field report')
  await page.goBack()
  await expect(tile).toBeVisible()
  await expect(page.locator('.personPager').first()).toContainText('25–48')
  await page.goto('/#people/Mankar_Camoran')
  await expect(profile.locator('h1')).toHaveText('Mankar Camoran')
  await profile.getByRole('button', { name: 'My notes' }).click()
  await expect(profile.locator('.noteLeaf')).toContainText('DEMO field report')
  await profile.locator('.back').click()
  await expect(tile).toBeVisible()
  expect(errors).toEqual([])
})
