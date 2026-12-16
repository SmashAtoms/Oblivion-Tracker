import { test, expect } from '@playwright/test'
test('field guide, map routes, journal and profile on an isolated catalog', async ({
  page,
  request,
}) => {
  const health = await (await request.get('/api/v1/health')).json()
  expect(health.test_mode).toBe(true)
  const headers = { 'x-atlas-token': health.token }
  const { id } = await (
    await request.post('/api/v1/characters', {
      headers,
      data: { name: 'DEMO Cartographer', race: 'Khajiit' },
    })
  ).json()
  await page.addInitScript((cid) => localStorage.setItem('character', cid), id)
  const errors: string[] = []
  page.on('pageerror', (e) => errors.push(e.message))
  page.on('response', (r) => {
    if (r.status() >= 400 && !r.url().includes('favicon'))
      errors.push(r.status() + ' ' + r.url())
  })
  await page.goto('/')
  await expect(page.locator('.journalBars .meter')).toHaveCount(2)
  await page.getByLabel('Edit character').click()
  await page
    .locator('select[name=job]')
    .selectOption('Battlemage', { timeout: 30000 })
  await page.locator('select[name=birthsign]').selectOption({ index: 1 })
  await page.getByRole('button', { name: 'Save changes' }).click()
  await expect(page.locator('.identity')).toContainText('Battlemage')
  await page.getByLabel('Note title').fill('Route')
  await page.getByLabel('Field notes').fill('Check the trail')
  await page.getByText('Save notes').click()
  await expect(page.locator('.noteLeaf')).toContainText('Check the trail')
  await page.getByText('+ Add note').click()
  await page.getByLabel('Field notes').fill('Check the ledge')
  await page.getByText('Save notes').click()
  await expect(page.locator('.noteLeaf')).toHaveCount(2)
  await page.screenshot({ path: 'test-results/journal.png' })
  await page.goto('/#spells')
  await page.getByLabel('Find spells').fill('Aegis')
  await page.locator('button.spellRow').first().click()
  await expect(page.getByRole('dialog')).toContainText('Aegis')
  await page.keyboard.press('Escape')
  await page.getByLabel('Find spells').fill('')
  await page.screenshot({ path: 'test-results/magic.png' })
  await page.goto('/#locations')
  await page.getByLabel('Plan a route').selectOption('Gold Road')
  await expect(page.locator('.travelLine').first()).toBeAttached()
  await expect
    .poll(
      () =>
        page
          .locator('.landscapeTile')
          .evaluateAll(
            (a) =>
              a.filter((i) => (i as HTMLImageElement).naturalWidth === 1024)
                .length,
          ),
      { timeout: 30000 },
    )
    .toBe(16)
  await page.screenshot({ path: 'test-results/route.png' })
  await page.getByLabel('Plan a route').selectOption('Custom')
  await page
    .getByLabel('From', { exact: true })
    .selectOption({ label: 'Amelion Tomb' })
  await page
    .getByLabel('To', { exact: true })
    .selectOption({ label: 'Weynon Priory' })
  await expect(page.locator('.travelLine').first()).toBeAttached()
  await page.getByRole('button', { name: 'Guide', exact: true }).click()
  await page.getByLabel('Search locations and loot').fill('Brusef')
  await page.locator('.directoryRow').first().click()
  await expect(page.locator('.expedition')).toContainText('1,000 gold')
  await page.getByLabel("Check Brusef Amelion's Helmet").check()
  await expect(page.locator('.inlineNotice')).toContainText('Saved')
  await expect(page.getByLabel('Discovered', { exact: true })).not.toBeChecked()
  await page.locator('.planFrame').scrollIntoViewIfNeeded()
  await page.screenshot({ path: 'test-results/tomb.png' })
  await page.getByRole('button', { name: '2. Sarcophagus Chamber' }).click()
  await expect(page.locator('.markerList')).toContainText('Greaves')
  await page.screenshot({ path: 'test-results/chamber.png' })
  await page.keyboard.press('Escape')
  await page.locator('.directoryRow').first().click()
  await expect(page.getByLabel("Check Brusef Amelion's Helmet")).toBeChecked()
  await page.setViewportSize({ width: 360, height: 800 })
  await expect
    .poll(() =>
      page.locator('dialog').evaluate((el) => el.scrollWidth - el.clientWidth),
    )
    .toBeLessThanOrEqual(1)
  await page.keyboard.press('Escape')
  for (const hash of ['overview', 'spells', 'locations', 'character/notes']) {
    await page.goto('/#' + hash)
    await page.waitForTimeout(250)
    expect(
      await page.evaluate(() => document.documentElement.scrollWidth),
      hash,
    ).toBeLessThanOrEqual(360)
    await page.screenshot({
      path: 'test-results/mobile-' + hash.split('/')[0] + '.png',
    })
  }
  await page.goto('/#overview')
  await page.getByLabel('Edit character').click()
  await page.getByRole('button', { name: 'Delete profile' }).click()
  await page
    .getByLabel('Type DEMO Cartographer to confirm')
    .fill('DEMO Cartographer')
  await page.getByRole('button', { name: 'Confirm deletion' }).click()
  await expect(page.getByRole('dialog')).toHaveCount(0)
  expect(
    (await (await request.get('/api/v1/characters')).json()).some(
      (x: any) => x.id === id,
    ),
  ).toBe(false)
  expect(errors).toEqual([])
})
