import { test, expect } from '@playwright/test'

test('room loot links open the item guide and keep your place in the dungeon', async ({
  page,
  request,
}) => {
  const health = await (await request.get('/api/v1/health')).json()
  expect(health.test_mode).toBe(true)
  test.skip(
    !(await request.get('/atlas-loot/sha256.txt')).ok(),
    'Local Classic loot supplement required',
  )
  const headers = { 'x-atlas-token': health.token }
  const name = 'DEMO Treasure Hunter'
  const response = await request.post('/api/v1/characters', {
    headers,
    data: { name },
  })
  expect(response.ok()).toBe(true)
  const { id } = await response.json()
  try {
    await page.addInitScript(
      (cid) => localStorage.setItem('character', cid),
      id,
    )
    const location = '/#places/classic:oblivion.esm:0158BC'
    await page.goto(location)
    await page.getByRole('button', { name: /^Loot by room/ }).click()
    await expect(page.locator('.lootTitle h3')).toBeFocused()
    const room = page
      .locator('.lootZone')
      .filter({ hasText: 'Sarcophagus Chamber' })
    await room
      .getByRole('button', { name: 'View map of Sarcophagus Chamber' })
      .click()
    const activeMap = page.locator('.zoneTabs [aria-pressed="true"]')
    await expect(activeMap).toContainText('Sarcophagus Chamber')
    await page.getByRole('button', { name: 'Room loot', exact: true }).click()
    await expect(room.locator('h4')).toBeFocused()

    const item = "Brusef Amelion's Greaves"
    const link = room.getByRole('link', { name: item, exact: true })
    const href = '#items/' + encodeURIComponent('classic:oblivion.esm:12DD18')
    await expect(link).toHaveAttribute('href', href)
    await link.focus()
    await link.press('Enter')
    const sheet = page.locator('dialog:has(.itemEntry)')
    await expect(sheet.locator('h2.name')).toHaveText(item)
    await expect(sheet.locator('.numericFacts')).toContainText('Weight')
    await page.keyboard.press('Escape')
    await expect(link).toBeFocused()
    await expect(page).toHaveURL(location)
    await expect(activeMap).toContainText('Sarcophagus Chamber')

    await page.setViewportSize({ width: 360, height: 800 })
    await expect
      .poll(() =>
        page
          .locator('.locationLoot')
          .evaluate((el) => el.scrollWidth - el.clientWidth),
      )
      .toBeLessThanOrEqual(1)
    await page.goto('/' + href)
    await expect(sheet.locator('h2.name')).toHaveText(item)
    await sheet.getByRole('button', { name: 'Close', exact: true }).click()
    await expect(page).toHaveURL('/#items')
    await expect(
      page.getByRole('heading', { name: 'Item guide' }),
    ).toBeVisible()
  } finally {
    const cleanup = await request.delete('/api/v1/characters/' + id, {
      headers,
      data: { confirm_name: name },
    })
    expect(cleanup.ok()).toBe(true)
  }
})
