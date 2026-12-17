import { test, expect } from '@playwright/test'
import { readFile } from 'node:fs/promises'

test('profile conditions, location stories and the source report', async ({
  page,
  request,
}) => {
  const health = await (await request.get('/api/v1/health')).json()
  expect(health.test_mode).toBe(true)
  const index = await request.get('/atlas-people/index.json')
  test.skip(!index.ok(), 'Local directory required')
  const data = await index.json()
  test.skip(!data.coverage, 'Rebuild local directory for background checks')
  const headers = { 'x-atlas-token': health.token }
  const name = 'DEMO Source Check'
  const created = await request.post('/api/v1/characters', {
    headers,
    data: { name },
  })
  expect(created.ok()).toBe(true)
  const { id } = await created.json()
  const errors: string[] = []
  page.on('pageerror', (e) => errors.push(e.message))
  try {
    await page.addInitScript(
      (cid) => localStorage.setItem('character', cid),
      id,
    )
    await page.goto('/#people')
    const status = page.getByLabel('Essential status', { exact: true })
    await status.selectOption('Essential')
    await expect(
      page.locator('.personTile .actorStatus.protected'),
    ).toHaveCount(24)
    await status.selectOption('Nonessential')
    await expect(
      page.locator('.personTile .actorStatus.protected'),
    ).toHaveCount(0)
    await status.selectOption('conditional')
    await page.getByLabel('Find a person').fill('Ormil')
    await page
      .locator('.personTile')
      .filter({ hasText: 'Ormil' })
      .first()
      .click()
    await expect(page.locator('.actorRole')).toContainText(
      'Initially nonessential',
    )
    await expect(page.locator('.actorCondition')).toContainText(
      'An Unexpected Voyage',
    )
    await page.goBack()
    await expect(status).toHaveValue('conditional')
    await page.getByRole('button', { name: 'Clear filters' }).click()
    await expect(status).toHaveValue('')
    await page.getByRole('button', { name: /Sources & coverage/ }).click()
    const download = page.waitForEvent('download')
    await page
      .getByRole('button', { name: 'Download all background checks' })
      .click()
    const body = await readFile(await (await download).path(), 'utf-8')
    expect(body).not.toContain(name)
    expect(body).not.toContain(id)
    const report = JSON.parse(body)
    expect(report.people).toHaveLength(data.people.length)
    expect(report.places).toHaveLength(Object.keys(data.placeStories).length)
    for (const list of [report.people, report.places]) {
      expect(
        list.every(
          (r: any) =>
            r.id === r.story.id &&
            r.story.blurb &&
            /^[a-f0-9]{64}$/.test(r.story.checksum),
        ),
      ).toBe(true)
    }
    await page.goto('/#people/Agata')
    await expect(page.locator('.profileLead')).toContainText('Dagail')
    await page.getByRole('button', { name: 'Sources', exact: true }).click()
    await expect(page.locator('.storyEvidence')).toContainText(
      'Leyawiin Recommendation (p. 538)',
    )
    await page.locator('.storyHashes summary').click()
    await expect(page.locator('.storyHashes')).toContainText(
      'UESP essential list SHA-256',
    )
    await page.setViewportSize({ width: 360, height: 800 })
    expect(
      await page.evaluate(() => document.documentElement.scrollWidth),
    ).toBeLessThanOrEqual(360)
    await page.goto('/#places/classic:oblivion.esm:0158BC')
    await expect(page.locator('.placeLead')).toContainText('Amelion')
    await page.locator('.expedition > .checks > summary').click()
    await expect(page.locator('.storyEvidence')).toContainText(
      'Shared references',
    )
    await page.locator('.storyHashes summary').click()
    await expect(page.locator('.storyHashes')).toContainText(
      'Prima PDF SHA-256',
    )
    expect(
      await page
        .locator('.expedition')
        .evaluate((e) => e.scrollWidth - e.clientWidth),
    ).toBeLessThanOrEqual(1)
    expect(errors).toEqual([])
  } finally {
    const cleanup = await request.delete('/api/v1/characters/' + id, {
      headers,
      data: { confirm_name: name },
    })
    expect(cleanup.ok()).toBe(true)
  }
})
