import { expect, test } from './coverage.fixture'

const APP = {
	name: 'erpnext',
	title: 'ERPNext',
	description: 'Accounting and stock',
	image: '',
	total_installs: 1,
}

test('the app list on the sign-up page can be searched', async ({ page }) => {
	await page.route('**/api/method/press.api.client.get', async (route) => {
		const response = await route.fetch()
		const body = await response.json()
		if (body.message?.doctype === 'Team') {
			body.message.onboarding = { complete: false, site_created: false }
		}
		await route.fulfill({ response, json: body })
	})
	await page.route('**/*get_marketplace_apps_for_onboarding*', (route) =>
		route.fulfill({
			json: { message: [APP, { ...APP, name: 'lms', title: 'Learning' }] },
		}),
	)
	await page.goto('/dashboard/create-site/app-selector')
	await page.getByLabel('Search apps').fill('learn')

	await expect(page.getByRole('button', { name: /Learning/ })).toBeVisible()
	await expect(page.getByRole('button', { name: /ERPNext/ })).toBeHidden()
})
