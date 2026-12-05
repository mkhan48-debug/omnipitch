import { expect, test } from '@playwright/test';

test('analyst can inspect, save, assign and export a synthetic evidence moment', async ({ page }) => {
  await page.goto('/');
  await expect(page.getByText('OMNIPITCH', { exact: false }).first()).toBeVisible();
  await expect(page.getByText('Central progression under pressure')).toBeVisible();
  await page.getByRole('button', { name: 'Simulate' }).click();
  await expect(page.getByText('Assumption laboratory')).toBeVisible();
  const passSpeed = page.getByLabel('Pass speed');
  await passSpeed.evaluate((input: HTMLInputElement) => {
    input.value = '24';
    input.dispatchEvent(new Event('change', { bubbles: true }));
  });
  await page.getByRole('button', { name: 'Assign moment' }).click();
  await page.getByRole('button', { name: 'Coaching' }).click();
  await expect(page.getByText('Which supported option best balances progression and transition risk?')).toBeVisible();
  await page.getByRole('button', { name: 'Reports' }).click();
  await expect(page.getByText('1 saved evidence moments.')).toBeVisible();
  await expect(page.getByRole('button', { name: 'Export CSV' })).toBeEnabled();
});

test('unsupported pose output is an explicit abstention', async ({ page }) => {
  await page.goto('/');
  await page.getByRole('button', { name: 'Perception' }).click();
  await expect(page.getByText('Pose-driven visibility unavailable')).toBeVisible();
  await expect(page.getByText('ABSTAIN')).toBeVisible();
});
