import { expect, test } from './coverage.fixture'

const PHONE = { width: 390, height: 780 }

test.use({ viewport: PHONE })

test('the open menu covers the whole phone screen and closes on navigation', async ({
	page,
}) => {
	await page.goto('/dashboard/sites')

	const sidebar = page.locator('aside')
	await page.getByRole('button', { name: 'Open menu' }).click()

	await expect
		.poll(() => sidebar.boundingBox())
		.toEqual({ x: 0, y: 0, ...PHONE })

	await sidebar.getByRole('link', { name: 'Benches' }).click()

	await expect(page).toHaveURL(/\/dashboard\/groups/)
	await expect(page.getByRole('button', { name: 'Open menu' })).toBeVisible()
})
