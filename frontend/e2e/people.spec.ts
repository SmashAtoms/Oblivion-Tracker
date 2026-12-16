import { test, expect } from '@playwright/test'
test('People, links, local sources and interior loot on a disposable journal', async ({
  page,
  request,
}) => {
  const x = await (await request.get('/api/v1/health')).json()
  expect(x.test_mode).toBe(true)
  test.skip(
    !(await request.get('/atlas-people/sha256.txt')).ok(),
    'Private reference build required',
  )
  const response = await request.post('/api/v1/characters', {
    headers: { 'x-atlas-token': x.token },
    data: { name: 'DEMO' },
  })
  const id = (await response.json()).id
  await page.addInitScript((id) => localStorage.setItem('character', id), id)
  const errors: string[] = []
  page.on('pageerror', (err) => errors.push(err.message))
  await page.goto('/#people')
  await expect(page.locator('.personTile')).toHaveCount(24)
  await page.getByLabel('Find a person').fill('Agata')
  await page.locator('.personTile').first().click()
  const person = page.locator('.personSheet')
  await expect(person).toContainText('Leyawiin Mages Guild')
  await expect
    .poll(() =>
      person
        .locator('.profileAside img.personArt')
        .evaluate((i) => (i as HTMLImageElement).naturalWidth),
    )
    .toBeGreaterThan(100)
  await person.getByRole('button', { name: 'Sources' }).click()
  await expect(person.locator('.personChecks')).toContainText('p. 538')
  await expect(person.locator('.personChecks')).toContainText('p. 154')
  await person.getByLabel('Met', { exact: true }).check()
  await expect(page.locator('.toast')).toContainText('Saved')
  await person.getByRole('button', { name: 'Overview' }).click()
  await person.locator('.actorLinks a').filter({ hasText: 'Dagail' }).click()
  await expect(person.locator('h1')).toHaveText('Dagail')
  await page.goBack()
  await expect(person.locator('h1')).toHaveText('Agata')
  await expect(person.getByLabel('Met', { exact: true })).toBeChecked()
  await person.getByRole('link', { name: 'Sells spells' }).click()
  await expect(page.getByLabel('Find spells')).toHaveValue('Agata')
  await page.locator('button.spellRow').first().click()
  await page.getByRole('link', { name: 'Agata', exact: true }).click()
  await expect(person.locator('h1')).toHaveText('Agata')
  await person
    .getByText('Leyawiin Recommendation', { exact: true })
    .first()
    .click()
  await expect(page.locator('article.paper h1')).toHaveText(
    'Leyawiin Recommendation',
  )
  await page.keyboard.press('Control+k')
  await page.getByLabel('Global search').fill('Lucien Lachance')
  await page.locator('#hit-0').click()
  await expect(person.locator('h1')).toHaveText('Lucien Lachance')
  await page.goto('/#overview')
  await page.getByLabel('Field notes').fill('Ask Agata, then Jauffre.')
  await page.getByText('Save notes').click()
  await expect(page.locator('.noteLeaf .personLink')).toHaveCount(2)
  await page.goto('/#items')
  await page.getByRole('button', { name: 'All items', exact: true }).click()
  await page.getByLabel('Find an item').fill('Arnora')
  await page.locator('.itemLink .personLink').first().click()
  await expect(person.locator('h1')).toHaveText('Arnora Auria')
  await page.goto('/#places/classic:oblivion.esm:0158BC')
  await expect(page.locator('.zoneTabs button')).toHaveCount(2)
  await expect(page.locator('.zoneTabs')).not.toContainText('Outside')
  await expect(page.locator('.placedLoot .lootItem')).toHaveCount(7)
  await expect(page.locator('.bossLoot')).toContainText('Boss coffin')
  await page.locator('.browseLoot').click()
  const browser = page.locator('.lootBrowser')
  await browser.getByLabel('Find possible loot').fill('Daedric Warhammer')
  await expect(browser.locator('.lootItem')).not.toHaveCount(0)
  await browser.getByLabel('List level').fill('1')
  await expect(browser.locator('.lootItem')).toHaveCount(0)
  await browser.getByLabel('List level').fill('20')
  await browser
    .getByRole('button', { name: 'View Daedric Warhammer', exact: true })
    .first()
    .click()
  await expect(page.locator('dialog h2.name').last()).toContainText(
    'Daedric Warhammer',
  )
  await page.keyboard.press('Escape')
  await expect(browser).toBeVisible()
  await page.keyboard.press('Escape')
  await page.locator('.roomJump').last().click()
  await expect(page.locator('.zoneTabs [aria-pressed=true]')).toContainText(
    'Sarcophagus Chamber',
  )
  await page.keyboard.press('Escape')
  await page.goto('/#places')
  await page.getByLabel('Guide coverage').selectOption('boss')
  await expect(page.locator('.directoryRow').first()).toBeVisible()
  await page.setViewportSize({ width: 360, height: 800 })
  await page.goto('/#people/Agata')
  await expect(person.locator('h1')).toHaveText('Agata')
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth),
  ).toBeLessThanOrEqual(360)
  expect(
    await person.evaluate((e) => e.scrollWidth - e.clientWidth),
  ).toBeLessThanOrEqual(2)
  expect(errors).toEqual([])
})
