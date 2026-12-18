import { test, expect, type Page } from '@playwright/test';

const ready = async (page: Page) => { await page.goto('/'); await expect(page.locator('#loading')).toBeHidden(); };
const focusedText = (page: Page) => page.evaluate(() => document.activeElement?.textContent ?? '');

// The region, season and song menus: ↑↓ move between items (round), Home/End go to the ends,
// ↑↓ on a closed menu's button open it, Esc closes and returns to the button; the volume slider keeps its arrows.
test('menus move with the arrow keys, Home and End', async ({ page }) => {
  await ready(page);
  await page.locator('#region-button').focus();
  await page.keyboard.press('ArrowDown');
  await expect(page.locator('#region-menu')).toBeVisible();
  expect(await focusedText(page)).toContain('01');            // opens on the chosen region
  await page.keyboard.press('ArrowDown'); expect(await focusedText(page)).toContain('02');
  await page.keyboard.press('ArrowDown'); expect(await focusedText(page)).toContain('01');   // round
  await page.keyboard.press('ArrowUp'); expect(await focusedText(page)).toContain('02');
  await page.keyboard.press('Home'); expect(await focusedText(page)).toContain('01');
  await page.keyboard.press('End'); expect(await focusedText(page)).toContain('02');
  await page.keyboard.press('Escape');
  await expect(page.locator('#region-menu')).toBeHidden();
  expect(await page.evaluate(() => document.activeElement?.id)).toBe('region-button');

  await page.locator('#season-button').focus();
  await page.keyboard.press('ArrowUp');                       // ↑ opens on the last item
  await expect(page.locator('#season-menu')).toBeVisible();
  expect(await focusedText(page)).toContain('겨울');
  await page.keyboard.press('Home'); expect(await focusedText(page)).toContain('봄');
  await page.keyboard.press('Escape');

  await page.locator('#music-button').click();
  const volume = page.locator('#music-volume');
  const before = Number(await volume.inputValue());
  await volume.focus(); await page.keyboard.press('ArrowDown');
  expect(Number(await volume.inputValue())).toBe(before - 1);
  expect(await page.evaluate(() => document.activeElement?.id)).toBe('music-volume');
});

// Two tabs of one garden: the newer tab owns the save; the older one stops saving and offers to carry on there.
test('an older tab stops saving when the garden opens in another tab', async ({ page }) => {
  await ready(page);
  await expect(page.locator('#tab-dialog')).not.toHaveAttribute('open');
  const second = await page.context().newPage();
  await ready(second);
  await expect(page.locator('#tab-dialog')).toHaveAttribute('open', '');
  await expect(second.locator('#tab-dialog')).not.toHaveAttribute('open');

  // The newer tab still saves; the older one writes nothing.
  const save = () => second.evaluate(() => localStorage.getItem('little-garden.layout.v1'));
  await second.evaluate(() => window.dispatchEvent(new Event('pagehide')));
  const saved = await save();
  expect(saved).not.toBeNull();
  await page.evaluate(() => window.dispatchEvent(new Event('pagehide')));
  await page.waitForTimeout(300);
  expect(await save()).toBe(saved);

  // Carrying on in the older tab reloads it and hands the save over; now the other tab steps back.
  await page.locator('#tab-resume').click();
  await expect(page.locator('#loading')).toBeHidden();
  await expect(page.locator('#tab-dialog')).not.toHaveAttribute('open');
  await expect(second.locator('#tab-dialog')).toHaveAttribute('open', '');
});
