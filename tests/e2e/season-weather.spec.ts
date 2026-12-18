import { test, expect, type Page } from '@playwright/test';

const ready = async (page: Page) => { await page.goto('/'); await expect(page.locator('#loading')).toBeHidden(); };
/** Pixels drawn on the petal/snow layer right now. */
const weatherPixels = (page: Page) => page.locator('canvas.weather').evaluate((c: HTMLCanvasElement) => {
  const d = c.getContext('2d')!.getImageData(0, 0, c.width, c.height).data; let n = 0;
  for (let i = 3; i < d.length; i += 4) if (d[i]) n++;
  return n;
});
const pick = async (page: Page, button: string, item: string) => { await page.click(button); await page.click(item); };

// The page's words follow the region and the season; petals fall in spring and snow in winter, with a switch to stop them.
test('page text follows the region and season, and petals or snow fall', async ({ page }) => {
  await ready(page);
  await expect(page.locator('#page-eyebrow')).toHaveText('A SMALL WORLD, A SOFT SPRING DAY');
  await expect(page.locator('#page-tagline')).toHaveText('꽃잎이 날리는 날, 작은 친구와 함께 쉬어가요.');
  await expect.poll(() => weatherPixels(page)).toBeGreaterThan(0);          // spring petals

  await pick(page, '#season-button', '[data-season=summer]');
  await expect(page.locator('#page-tagline')).toHaveText('햇살 가득한 날, 나무 그늘 아래서 쉬어가요.');
  await expect.poll(() => weatherPixels(page)).toBe(0);                    // nothing falls in summer

  await pick(page, '#season-button', '[data-season=winter]');
  await pick(page, '#region-button', '[data-region=onsen]');
  await expect(page.locator('#brand-sub')).toHaveText('LITTLE ONSEN');
  await expect(page.locator('#page-heading')).toHaveText('우리만의 작은 온천.');
  await expect(page.locator('#garden-title')).toHaveText('김이 오르는 온천 마을');
  await expect(page.locator('#page-eyebrow')).toHaveText('A SMALL WORLD, A QUIET WINTER DAY');
  await expect.poll(() => weatherPixels(page)).toBeGreaterThan(0);          // winter snow

  await page.click('.display-panel summary');
  await page.locator('label:has(#weather-toggle)').click();
  await expect.poll(() => weatherPixels(page)).toBe(0);
  await page.reload(); await expect(page.locator('#loading')).toBeHidden();
  await expect(page.locator('#weather-toggle')).not.toBeChecked();          // the switch is remembered
  await expect(page.locator('#garden-title')).toHaveText('김이 오르는 온천 마을');
  await expect.poll(() => weatherPixels(page)).toBe(0);

  await page.click('.display-panel summary');
  await page.locator('label:has(#weather-toggle)').click();
  await expect.poll(() => weatherPixels(page)).toBeGreaterThan(0);
  await page.click('#edit-mode');                                          // nothing falls while decorating
  await expect.poll(() => weatherPixels(page)).toBe(0);
});
