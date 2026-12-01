import { expect, test } from '@playwright/test';
import { fileURLToPath } from 'node:url';

test.use({ locale: 'zh-TW', viewport: { width: 320, height: 740 } });

const encrypted = fileURLToPath(new URL('../../../tests/fixtures/encrypted.pdf', import.meta.url));

test('browser default, live help and settings, localized sample, and saved preference', async ({ page }) => {
  await page.goto('./');
  const language = page.locator('select.language');
  await expect(language).toHaveValue('zh');
  await expect(page.locator('html')).toHaveAttribute('lang', 'zh-CN');
  expect(await page.evaluate(() => localStorage.getItem('printflow-language'))).toBeNull();
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(320);
  await page.getByRole('button', { name: '帮助', exact: true }).click();
  await expect(page.getByRole('heading', { name: 'PrintFlow 快速入门' })).toBeVisible();
  await page.getByRole('button', { name: '载入示例课件' }).click();
  const image = page.getByRole('img', { name: '处理效果', exact: true });
  await expect(image).toBeVisible();
  const firstSheet = await image.getAttribute('src');
  await page.getByRole('button', { name: '下一张纸' }).click();
  await expect(image).not.toHaveAttribute('src', firstSheet!);
  await expect(image).toBeVisible();
  const preview = await image.getAttribute('src');

  await language.selectOption('en');
  await expect(page.locator('html')).toHaveAttribute('lang', 'en');
  await expect(page.getByRole('heading', { name: 'PrintFlow quick start' })).toBeVisible();
  await expect(page.getByText('Heat transfer.pdf', { exact: false })).toBeVisible();
  await expect(page.getByRole('spinbutton', { name: 'Sheet number' })).toHaveValue('2');
  await expect(page.getByRole('img', { name: 'Processed', exact: true })).toHaveAttribute('src', preview!);
  await expect(page.getByRole('button', { name: 'Download PDF' })).toBeEnabled();
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(320);

  await page.reload();
  await expect(language).toHaveValue('en');
  await page.locator('input[type=file]').setInputFiles(encrypted);
  await expect(page.getByRole('alert')).toContainText('encrypted');
  await language.selectOption('zh');
  await expect(page.getByRole('alert')).toContainText('已加密');
  await page.reload();
  await expect(language).toHaveValue('zh');
});
