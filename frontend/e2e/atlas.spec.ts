import { test, expect } from '@playwright/test'
test('classic local journal, isolated profile and responsive layout', async ({
  page,
  request,
}) => {
  const x = await (await request.get('/api/v1/health')).json()
  expect(
    x.test_mode,
    'Only run against the disposable browser-test server',
  ).toBe(true)
  const res = await request.post('/api/v1/characters', {
    headers: { 'x-atlas-token': x.token },
    data: { name: 'DEMO' },
  })
  const id = (await res.json()).id
  await page.addInitScript((id) => localStorage.setItem('character', id), id)
  const errors: string[] = [],
    external: string[] = []
  page.on('pageerror', (e) => errors.push(e.stack || e.message))
  await page.route('**/*', (r) => {
    if (!r.request().url().startsWith('http://127.0.0.1:8767/')) {
      external.push(r.request().url())
      return r.abort()
    }
    return r.continue()
  })
  await page.goto('/')
  await expect(page.getByText('Progress overview')).toBeVisible()
  for (const [width, height] of [
    [1920, 1080],
    [1280, 800],
    [360, 800],
  ]) {
    await page.setViewportSize({ width, height })
    await page.evaluate(() => document.fonts.ready)
    await page.waitForTimeout(200)
    await page.screenshot({ path: 'test-results/overview-' + width + '.png' })
    for (const hash of [
      'quests',
      'quests/Main%20Quest',
      'items',
      'quest/MQ02',
      'locations',
      'character',
      'settings',
      'settings/appearance',
      'settings/backups',
      'overview',
    ]) {
      await page.goto('/#' + hash)
      await page.waitForTimeout(180)
      expect(
        await page.evaluate(() => document.documentElement.scrollWidth),
        hash,
      ).toBeLessThanOrEqual(width)
    }
  }
  await page.setViewportSize({ width: 1280, height: 800 })
  await page.keyboard.press('Control+k')
  const input = page.getByLabel('Global search')
  await expect(input).toBeFocused()
  await input.fill('MQ01')
  await expect(page.locator('#hit-0')).toBeVisible()
  await input.press('Enter')
  await expect(page.getByLabel('Quest status')).toBeVisible()
  await page.getByLabel('Quest status').selectOption('in_progress')
  await expect(page.locator('.toast')).toBeVisible()
  await page.locator('.journalTable input').first().check()
  await expect(page.locator('.journalTable input').first()).toBeChecked()
  await page.keyboard.press('Escape')
  await page.goto('/#quests/Main%20Quest')
  const first = page.getByRole('checkbox').first()
  await expect(first).toBeEnabled()
  await first.click()
  await expect(first).toBeChecked()
  await expect(page.locator('.toast')).toBeVisible()
  await page.getByRole('button', { name: 'Undo' }).click()
  await expect(first).not.toBeChecked()
  await expect(first).toBeEnabled()
  await first.click()
  await expect(page.locator('.toast')).toContainText('Saved')
  await page.reload()
  await expect(first).toBeChecked()
  await page.goto('/#items')
  await expect(page.getByLabel('Source plugin')).toHaveCount(0)
  await expect(page.locator('.itemSheet tbody tr')).toHaveCount(36)
  await expect(page.locator('.itemLink').first()).toContainText('Fur Helmet')
  await page.getByLabel('Material', { exact: true }).selectOption('Fur')
  await expect(page.locator('.itemSheet tbody tr')).toHaveCount(6)
  await page.locator('.pair input').first().check()
  await page.getByRole('button', { name: 'Heavy armor' }).click()
  await expect(page.locator('.itemLink').first()).toContainText('Iron Helmet')
  await page.locator('.pair input').first().check()
  await page.getByRole('button', { name: 'Compare 2', exact: true }).click()
  await expect(page.getByRole('dialog')).toContainText('Fur Helmet')
  await expect(page.getByRole('dialog')).toContainText('Iron Helmet')
  await page.keyboard.press('Escape')
  await page.getByRole('button', { name: 'All items', exact: true }).click()
  await page.getByRole('button', { name: 'Leveled', exact: true }).click()
  await expect(page.locator('.itemLink').first()).toContainText('variants')
  await page.locator('.itemLink').first().click()
  await expect(page.locator('.tiers')).toBeVisible()
  await expect(page.getByText('My inventory', { exact: true })).toHaveCount(0)
  await expect(page.getByText('Ever acquired', { exact: true })).toHaveCount(0)
  await page.getByLabel('Item level').selectOption({ index: 1 })
  await expect(page.locator('.tiers tbody tr').nth(1)).toHaveClass(
    /currentTier/,
  )
  await page.keyboard.press('Escape')
  await page.goto('/#character')
  await expect(page.getByRole('button', { name: 'Inventory' })).toHaveCount(0)
  await page.goto('/#locations')
  await expect(page.locator('.pin').first()).toBeVisible()
  await page
    .getByRole('button', { name: 'Shivering Isles', exact: true })
    .click()
  await expect(page.locator('.pin').first()).toBeVisible()
  await page.getByRole('button', { name: 'List', exact: true }).click()
  await page.locator('.entrybody').first().click()
  await page.getByLabel('Discovered', { exact: true }).check()
  await expect(page.locator('.inlineNotice')).toContainText('Saved')
  await page.keyboard.press('Escape')
  await page.goto('/#quests')
  await expect(page.locator('nav a[href="#people"]')).toHaveCount(1)
  await expect(page.locator('.category')).toHaveCount(23)
  await expect(page.locator('.category.featured')).toContainText('Main Quest')
  await expect(page.locator('.category [role="progressbar"]')).toHaveCount(23)
  const gallery = await (await request.get('/api/v1/art/journal')).json()
  await expect(page.locator('img.painting')).toHaveCount(gallery.length)
  if (gallery.length) {
    const images = await page
      .locator('img.painting')
      .evaluateAll(async (nodes) =>
        Promise.all(
          nodes.map(async (node) => {
            const img = node as HTMLImageElement
            img.loading = 'eager'
            await img.decode()
            return {
              src: img.src,
              width: img.naturalWidth,
              category: img.closest('a')?.querySelector('strong')?.textContent,
            }
          }),
        ),
      )
    expect(new Set(images.map((i) => i.src)).size).toBe(gallery.length)
    for (const img of images) {
      expect(img.src).toContain(
        '/api/v1/art/journal/' + encodeURIComponent(img.category!),
      )
      expect(img.width).toBeGreaterThanOrEqual(
        img.category === 'Main Quest' ? 1920 : 1200,
      )
    }
  }
  await page.locator('.featured').click()
  await expect(
    page.getByRole('heading', { name: 'Main Quest', exact: true }),
  ).toBeVisible()
  if (gallery.includes('Main Quest'))
    await expect(page.locator('img.groupPicture')).toHaveAttribute(
      'src',
      '/api/v1/art/journal/Main%20Quest',
    )
  await page.locator('a.back[href="#quests"]').click()
  await page.getByLabel('Search quests and walkthroughs').fill('Jauffre')
  await expect(page.locator('.finder a[href="#quest/MQ02"]')).toBeVisible()
  await page.getByLabel('Search quests and walkthroughs').fill('MQ02')
  await page.getByLabel('Search quests and walkthroughs').press('Enter')
  await expect(page).toHaveURL(/#quest\/MQ02$/)
  await page.locator('.summaryText').getByText('Jauffre').click()
  await expect(page.locator('.personSheet h1')).toHaveText('Jauffre')
  await expect(page.locator('dialog[open]')).toHaveCount(0)
  await page.goBack()
  await expect(page.locator('.summaryText')).toBeVisible()
  const metadata = await (await request.get('/api/v1/reference/index')).json()
  if (metadata.available) {
    await page.locator('.bookButton').first().click()
    await expect
      .poll(() =>
        page
          .locator('.paperView img')
          .evaluate((i: HTMLImageElement) => i.naturalWidth),
      )
      .toBeGreaterThan(800)
    await page.getByRole('button', { name: 'Next page' }).click()
    await expect(page.locator('.paperView img')).toHaveAttribute(
      'alt',
      'Prima guide page 80',
    )
    await page.keyboard.press('Escape')
  }
  await page.locator('.summaryText').getByText('Weynon Priory').click()
  await expect(page.locator('.selectedPlace')).toBeVisible()
  await page.getByLabel('Map layer').selectOption('Parchment')
  await expect
    .poll(() =>
      page
        .locator('.leaflet-image-layer')
        .evaluate((i: HTMLImageElement) => i.naturalWidth),
    )
    .toBe(2048)
  await page.getByText('Hide pins').click()
  await expect(page.locator('.pin')).toHaveCount(0)
  await page.goto('/#items')
  await page.getByRole('button', { name: 'All items', exact: true }).click()
  await page.getByRole('button', { name: 'Weapons', exact: true }).click()
  await page.getByLabel('Find an item').fill('WeapIronDagger')
  const itemRow = page.locator('.itemSheet tbody tr').first()
  await expect(itemRow).toContainText('Iron Dagger')
  await expect(itemRow.locator('td').nth(3)).toHaveText('5')
  await expect(page.locator('main [role=progressbar]')).toHaveCount(0)
  await page.getByRole('button', { name: 'Reset filters' }).click()
  await page.getByRole('button', { name: 'Armor', exact: true }).click()
  await page.getByRole('button', { name: 'Sort by Armor' }).click()
  await expect(
    page.getByRole('columnheader', { name: 'Sort by Armor' }),
  ).toHaveAttribute('aria-sort', 'descending')
  await page.setViewportSize({ width: 360, height: 800 })
  await page.getByRole('button', { name: 'Weapons', exact: true }).click()
  await page.locator('.pair input').first().check()
  await page.locator('.pair input').nth(1).check()
  await page.getByRole('button', { name: 'Compare 2', exact: true }).click()
  await expect(page.locator('.comparePage')).toContainText('Fine Iron Dagger')
  await page.keyboard.press('Escape')
  await page.setViewportSize({ width: 1280, height: 800 })
  await page.goto('/#quests/Main%20Quest')
  await page.route('**/characters/*/quests/*', (r) => r.abort())
  const second = page.getByRole('checkbox').nth(1)
  await second.click()
  await expect(page.getByRole('button', { name: 'Retry' })).toBeVisible()
  await expect(second).not.toBeChecked()
  expect(errors).toEqual([])
  expect(external).toEqual([])
})
