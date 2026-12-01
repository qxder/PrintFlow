import { expect, test } from '@playwright/test';
import { degrees, PDFDocument, PDFName, rgb } from 'pdf-lib';
import { fileURLToPath } from 'node:url';
import { readFile } from 'node:fs/promises';
import { join } from 'node:path';

const lecture = fileURLToPath(new URL('../../../examples/lecture-demo.pdf', import.meta.url));
const encrypted = fileURLToPath(new URL('../../../tests/fixtures/encrypted.pdf', import.meta.url));
const encryptedEmpty = fileURLToPath(new URL('../../../tests/fixtures/encrypted-empty-password.pdf', import.meta.url));
const artifacts = process.env.PRINTFLOW_ARTIFACTS;

test('real upload, live preview and downloadable enhanced handout stay local', async ({ page, context }) => {
  const outbound: string[] = [];
  context.on('request', req => {
    if (/^https?:/.test(req.url()) && (req.method() !== 'GET' || req.postData() !== null ||
        !req.url().startsWith('http://127.0.0.1:4173/PrintFlow/'))) outbound.push(req.url());
  });
  await page.goto('./');
  await page.getByRole('button', { name: 'English' }).click();
  await page.locator('input[type=file]').setInputFiles({
    name: '期末 复习.pdf', mimeType: 'application/pdf', buffer: await readFile(lecture),
  });
  await expect(page.getByText('5 source pages · 2 sheets · A4 Landscape')).toBeVisible();
  const proof = page.getByRole('img', { name: 'Processed', exact: true });
  await expect(proof).toBeVisible({ timeout: 25_000 });
  await expect(page.getByRole('img', { name: 'Original', exact: true })).toBeVisible();
  if (artifacts) await page.screenshot({ path: join(artifacts, 'web-desktop.png'), fullPage: true });
  await page.getByRole('button', { name: 'Next sheet' }).click();
  await expect(page.getByRole('spinbutton', { name: 'Sheet number' })).toHaveValue('2');
  await expect(proof).toBeVisible();
  const download = page.waitForEvent('download');
  await page.getByRole('button', { name: 'Download PDF' }).click();
  const saved = await download;
  expect(saved.suggestedFilename()).toBe('期末 复习-printflow.pdf');
  if (artifacts) await saved.saveAs(join(artifacts, 'lecture-web-enhanced.pdf'));
  const doc = await PDFDocument.load(await readFile((await saved.path())!));
  expect(doc.getPageCount()).toBe(2);
  expect(doc.getPage(0).getWidth()).toBeCloseTo(841.89, 1);
  expect(doc.getPage(0).node.Resources()?.lookup(PDFName.of('XObject'))?.toString()).toContain('/Im3');
  const last = doc.getPage(1).node.Resources()?.lookup(PDFName.of('XObject'))?.toString();
  expect(last).toContain('/Im0');
  expect(last).not.toContain('/Im1');
  expect(outbound).toEqual([]);
});

test('mobile layout, stale proof cancellation, invalid file and cancel export', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto('./');
  await page.getByRole('button', { name: 'English' }).click();
  const file = page.locator('input[type=file]');
  await file.setInputFiles({ name: 'broken.pdf', mimeType: 'application/pdf', buffer: Buffer.from('broken') });
  await expect(page.getByRole('alert')).toContainText('damaged');
  await file.setInputFiles(lecture);
  await expect(page.getByText('5 source pages · 2 sheets · A4 Landscape')).toBeVisible();
  await page.getByRole('button', { name: 'Grayscale', exact: true }).click();
  await page.getByRole('button', { name: 'Enhanced', exact: true }).click();
  await page.getByRole('button', { name: 'Portrait', exact: true }).click();
  await expect(page.getByText('5 source pages · 2 sheets · A4 Portrait')).toBeVisible();
  const proof = page.getByRole('img', { name: 'Processed', exact: true });
  await expect(proof).toBeVisible({ timeout: 25_000 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
  if (artifacts) await page.screenshot({ path: join(artifacts, 'web-mobile.png'), fullPage: true });
  await page.getByLabel('Output resolution').selectOption('600');
  await page.getByRole('button', { name: 'Download PDF' }).click();
  await page.getByRole('button', { name: 'Cancel', exact: true }).click();
  await expect(page.getByRole('status').filter({ hasText: 'Canceled.' })).toBeVisible();
  await expect(page.getByRole('button', { name: 'Download PDF' })).toBeEnabled();
});

test('rotated and cropped original can be previewed and exported as vectors', async ({ page }) => {
  const source = await PDFDocument.create();
  const p = source.addPage([320, 200]);
  p.setCropBox(20, 20, 240, 150);
  p.setRotation(degrees(90));
  p.drawRectangle({ x: 20, y: 20, width: 240, height: 150, color: rgb(1, 0.6, 0.6) });
  p.drawText('Selectable slide', { x: 40, y: 63, size: 17 });
  source.addPage([200, 300]);
  await page.goto('./');
  await page.getByRole('button', { name: 'English' }).click();
  await page.locator('input[type=file]').setInputFiles({
    name: 'rotated.pdf', mimeType: 'application/pdf', buffer: Buffer.from(await source.save()),
  });
  await page.getByRole('button', { name: 'Original', exact: true }).click();
  await expect(page.getByRole('img', { name: 'Original', exact: true })).toBeVisible({ timeout: 25_000 });
  const download = page.waitForEvent('download');
  await page.getByRole('button', { name: 'Download PDF' }).click();
  const saved = await download;
  if (artifacts) await saved.saveAs(join(artifacts, 'rotated-web-original.pdf'));
  const pdf = await PDFDocument.load(await readFile((await saved.path())!));
  expect(pdf.getPageCount()).toBe(1);
  expect(pdf.getPage(0).node.Resources()?.lookup(PDFName.of('XObject'))?.toString()).toContain('/EmbeddedPdfPage');
});

test('encrypted PDFs are rejected and drag-and-drop still works', async ({ page }) => {
  await page.goto('./');
  await page.getByRole('button', { name: 'English' }).click();
  const input = page.locator('input[type=file]');
  for (const source of [encrypted, encryptedEmpty]) {
    await input.setInputFiles(source);
    await expect(page.getByRole('alert')).toContainText('encrypted');
    await expect(page.getByRole('button', { name: 'Download PDF' })).toBeDisabled();
  }
  const bytes = [...await readFile(lecture)];
  const transfer = await page.evaluateHandle(bytes => {
    const data = new DataTransfer();
    data.items.add(new File([Uint8Array.from(bytes)], 'Lecture dropped.pdf', { type: 'application/pdf' }));
    return data;
  }, bytes);
  await page.locator('.drop').dispatchEvent('drop', { dataTransfer: transfer });
  await expect(page.getByText('5 source pages · 2 sheets · A4 Landscape')).toBeVisible();
  await expect(page.getByRole('img', { name: 'Processed', exact: true })).toBeVisible({ timeout: 25_000 });
});

test('600 DPI grayscale export completes across multiple sheets', async ({ page }) => {
  const document = await PDFDocument.create();
  for (let n = 1; n <= 14; n++) {
    const slide = document.addPage([720, 405]);
    slide.drawText(`Lecture slide ${n}`, { x: 45, y: 340, size: 30 });
    slide.drawRectangle({ x: 45, y: 70, width: 590, height: 230, color: rgb(0.84, 0.35, 0.18) });
  }
  await page.goto('./');
  await page.getByRole('button', { name: 'English' }).click();
  await page.getByRole('button', { name: 'Grayscale', exact: true }).click();
  await page.getByLabel('Output resolution').selectOption('600');
  await page.locator('input[type=file]').setInputFiles({
    name: 'Long lecture.pdf', mimeType: 'application/pdf', buffer: Buffer.from(await document.save()),
  });
  await expect(page.getByText('14 source pages · 4 sheets · A4 Landscape')).toBeVisible();
  const download = page.waitForEvent('download', { timeout: 35_000 });
  await page.getByRole('button', { name: 'Download PDF' }).click();
  const saved = await download;
  const pdf = await PDFDocument.load(await readFile((await saved.path())!));
  expect(pdf.getPageCount()).toBe(4);
  const last = pdf.getPage(3).node.Resources()?.lookup(PDFName.of('XObject'))?.toString();
  expect(last).toContain('/Im1');
  expect(last).not.toContain('/Im2');
});
