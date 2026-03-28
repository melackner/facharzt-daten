import { test, expect } from '@playwright/test';

test.beforeEach(async ({ page }) => {
  await page.goto('/');
  // Wait for KPI value to be populated (indicates JS ran)
  await page.waitForSelector('#kpi-total-value', { state: 'visible' });
  await expect(page.locator('#kpi-total-value')).not.toHaveText('—', { timeout: 5000 });
});

test('dashboard lädt und zeigt KPI-Kacheln', async ({ page }) => {
  await expect(page.locator('.site-title')).toContainText('Ärztekammer Baden-Württemberg');
  await expect(page.locator('#kpi-total-value')).not.toHaveText('—');
  await expect(page.locator('#kpi-count-value')).not.toHaveText('—');
  await expect(page.locator('#mini-bars .mini-bar-row')).toHaveCount(3);
  await expect(page.locator('#chamber-bars .chamber-col')).toHaveCount(4);
});

test('Tab-Wechsel: Zusatzbezeichnungen lädt andere Daten', async ({ page }) => {
  const totalBefore = await page.locator('#kpi-total-value').textContent();
  await page.locator('#tab-zusatz').click();
  await page.waitForTimeout(200);
  const totalAfter = await page.locator('#kpi-total-value').textContent();
  expect(totalBefore).not.toBe(totalAfter);
  await expect(page.locator('#tab-zusatz')).toHaveClass(/active/);
  await expect(page.locator('#tab-facharzt')).not.toHaveClass(/active/);
});

test('Suchfeld filtert Tabelle', async ({ page }) => {
  const rowsBefore = await page.locator('#table-body tr').count();
  await page.locator('#search-input').fill('Allgemeinmedizin');
  await page.waitForTimeout(400); // debounce
  const rowsAfter = await page.locator('#table-body tr').count();
  expect(rowsAfter).toBeLessThan(rowsBefore);
  const texts = await page.locator('#table-body tr td:first-child').allTextContents();
  for (const t of texts) {
    expect(t.toLowerCase()).toContain('allgemein');
  }
});

test('Kammer-Dropdown filtert Ergebnisse', async ({ page }) => {
  await page.locator('#chamber-select').selectOption('NW');
  await page.waitForTimeout(100);
  const chamberCells = await page.locator('#table-body tr td:nth-child(2)').allTextContents();
  for (const c of chamberCells) {
    expect(c).toBe('NW');
  }
});

test('Jahres-Dropdown aktualisiert KPI-Anzeige', async ({ page }) => {
  const total2024 = await page.locator('#kpi-total-value').textContent();
  await page.locator('#year-select').selectOption('2019');
  await page.waitForTimeout(100);
  const total2019 = await page.locator('#kpi-total-value').textContent();
  expect(total2024).not.toBe(total2019);
  await expect(page.locator('#kpi-year-label')).toHaveText('2019');
});

test('CSV-Export lädt Datei herunter', async ({ page }) => {
  const [download] = await Promise.all([
    page.waitForEvent('download'),
    page.locator('#btn-export').click(),
  ]);
  expect(download.suggestedFilename()).toMatch(/facharztdaten_facharzt_\d{4}\.csv/);
});

test('Tabellensortierung wechselt bei Klick auf Spaltenheader', async ({ page }) => {
  await page.locator('#table-head th[data-col="name"]').click();
  await page.waitForTimeout(100);
  const firstRow = await page.locator('#table-body tr:first-child td:first-child').textContent();
  await page.locator('#table-head th[data-col="name"]').click();
  await page.waitForTimeout(100);
  const firstRowDesc = await page.locator('#table-body tr:first-child td:first-child').textContent();
  expect(firstRow).not.toBe(firstRowDesc);
});

test('Trendpfeile werden korrekt angezeigt', async ({ page }) => {
  const trendCells = await page.locator('#table-body .trend-up, #table-body .trend-down').count();
  expect(trendCells).toBeGreaterThan(0);
  const upCells = await page.locator('#table-body .trend-up').allTextContents();
  for (const t of upCells) expect(t).toBe('▲');
  const downCells = await page.locator('#table-body .trend-down').allTextContents();
  for (const t of downCells) expect(t).toBe('▼');
});

test('Paginierung: zweite Seite zeigt andere Einträge', async ({ page }) => {
  const paginationVisible = await page.locator('#pagination .page-btn').count();
  if (paginationVisible === 0) {
    test.skip();
    return;
  }
  const firstRowPage1 = await page.locator('#table-body tr:first-child td:first-child').textContent();
  await page.locator('#pagination .page-btn[data-page="2"]').first().click();
  await page.waitForTimeout(100);
  const firstRowPage2 = await page.locator('#table-body tr:first-child td:first-child').textContent();
  expect(firstRowPage1).not.toBe(firstRowPage2);
});

test('Chart-Canvas wird gerendert', async ({ page }) => {
  await expect(page.locator('#trend-chart')).toBeVisible();
  const width = await page.locator('#trend-chart').getAttribute('width');
  expect(parseInt(width ?? '0')).toBeGreaterThan(0);
});
