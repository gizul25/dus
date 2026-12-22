import { expect, test, type Page } from '@playwright/test';

const hostname = (process.env.PLAYWRIGHT_BASE_URL ?? 'http://nginx:8080').replace(/\/$/, '');

async function login(page: Page) {
	await page.goto(`${hostname}/login`);
	await expect(page.getByRole('textbox', { name: 'Email' })).toBeVisible();
	await page.getByRole('textbox', { name: 'Email' }).fill('user@example.com');
	await page.getByRole('textbox', { name: 'Password' }).fill('test123');

	const sessionResponse = page.waitForResponse((response) =>
		response.url().includes('/api/desk-sessions/user/')
	);
	await page.getByRole('button', { name: 'Log In' }).click();
	await sessionResponse;

	await expect(page).toHaveURL(`${hostname}/dashboard`);
	await expect(page.getByText('My Session')).toBeVisible();
}

async function ensureCheckedIn(page: Page) {
	const noActiveSession = page.getByText('No active session');
	if (await noActiveSession.isVisible()) {
		await page.getByRole('button', { name: 'Check in', exact: true }).click();

		const dialog = page.getByRole('dialog');
		await expect(dialog).toBeVisible();
		const checkInButton = dialog.getByRole('button', { name: 'Check in', exact: true }).first();
		await expect(checkInButton).toBeVisible();
		await checkInButton.click();
	}

	await expect(page.getByText('Checked in at')).toBeVisible();
}

test('heightControlUpdatesTargetHeightFromSlider', async ({ page }) => {
	await login(page);
	await ensureCheckedIn(page);

	const heightControlCard = page.locator('[data-slot="card"]').filter({ hasText: 'Desk Height' });
	await expect(heightControlCard).toBeVisible();

	const targetValue = heightControlCard
		.getByText('Target', { exact: true })
		.locator('..')
		.locator('p')
		.nth(1);
	await expect(targetValue).toContainText(' cm');

	const initialTargetText = await targetValue.textContent();
	expect(initialTargetText).not.toBeNull();
	const initialTarget = Number(initialTargetText!.replace(' cm', ''));

	const slider = heightControlCard.getByRole('slider');
	await expect(slider).toBeVisible();
	const maximumTarget = Number(await slider.getAttribute('aria-valuemax'));
	const key = initialTarget < maximumTarget ? 'ArrowRight' : 'ArrowLeft';

	await slider.press(key);
	await expect(targetValue).not.toHaveText(initialTargetText!);

	const updatedTargetText = await targetValue.textContent();
	expect(updatedTargetText).not.toBeNull();
	const updatedTarget = Number(updatedTargetText!.replace(' cm', ''));
	expect(updatedTarget).toBeGreaterThan(0);

	const setHeightResponse = page.waitForResponse(
		(response) =>
			response.url().includes('/api/desks/') &&
			response.url().endsWith('/desired_desk_height') &&
			response.request().method() === 'PUT'
	);
	await heightControlCard.getByRole('button', { name: 'Set Height' }).click();
	const response = await setHeightResponse;

	expect(response.status()).toBe(204);
	expect(response.request().postData()).toBe(String(updatedTarget * 10));
});
