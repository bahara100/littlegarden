import { emoteScale } from './characterBubbles';
import type { SeasonId } from './seasons';

/**
 * Falling petals (spring) and snow (winter) over the map. A screen-space layer shared by both renderers, like the
 * head bubbles: they call `frame()` once per drawn frame with the size of one floor tile on screen. The bits are tiny
 * pixel shapes drawn in whole screen pixels (two at least) that grow with the map in the emotion icons' steps (up to 3x),
 * so they stay sharp. The night tint (#day-tint) is above this layer, so the bits darken with the evening too.
 */
export type WeatherKind = 'petals' | 'snow';
export const SEASON_WEATHER: Readonly<Partial<Record<SeasonId, WeatherKind>>> = { spring: 'petals', winter: 'snow' };
/** Screen area (CSS px²) per bit: snow is denser than petals. */
const AREA_PER = { petals: 12000, snow: 6000 } as const;

// Pixel shapes, one row per string: '#' main colour, 'o' second colour. A petal tumbles through its three shapes.
const PETAL = [['.##', '#o.'], ['#.', '#o', '.o'], ['##o']] as const;
const PETAL_COLOURS = [['#f5bccb', '#de8aa2'], ['#f9d0da', '#e8a0b4'], ['#f0a9bd', '#d27891']] as const;
// Snow keeps a pale blue-grey shade pixel so it still shows over the light winter ground.
const SNOW_SMALL = ['##', 'oo'] as const, SNOW_BIG = ['.#.', '###', '.o.'] as const;
const SNOW_COLOURS = [['#ffffff', '#c8d6e4'], ['#fbfdff', '#d3dfea']] as const;

interface Bit { x: number; y: number; vy: number; drift: number; sway: number; phase: number; size: 1 | 2; tone: number; spin: number }

export class Weather {
  private canvas = document.createElement('canvas');
  private ctx: CanvasRenderingContext2D;
  private bits: Bit[] = [];
  private kind: WeatherKind | null = null;
  private last = 0;
  private drawn = false;
  /** The player's switch (and reduced motion): off clears the layer. */
  enabled = true;

  constructor(host: HTMLElement) {
    this.canvas.className = 'weather';
    this.canvas.setAttribute('aria-hidden', 'true');
    this.ctx = this.canvas.getContext('2d')!;
    host.after(this.canvas);  // beside the map, not in it: the map's own canvas stays the only one inside, and the night tint (next) stays on top
  }

  /** How many bits are falling now (for tests and the FPS readout). */
  get count() { return this.drawn ? this.bits.length : 0; }

  frame(width: number, height: number, hidden: boolean, tile: number, season: SeasonId, now = performance.now()) {
    const kind = this.enabled && !hidden ? SEASON_WEATHER[season] ?? null : null;
    const w = Math.max(1, Math.round(width)), h = Math.max(1, Math.round(height));
    const dt = this.last ? Math.min(.1, (now - this.last) / 1000) : 0; this.last = now;
    if (this.canvas.width !== w || this.canvas.height !== h) {
      for (const b of this.bits) { b.x *= w / this.canvas.width; b.y *= h / this.canvas.height; }
      this.canvas.width = w; this.canvas.height = h; this.drawn = true;  // resizing cleared it
    }
    if (!kind) { if (this.drawn) { this.ctx.clearRect(0, 0, w, h); this.drawn = false; } this.kind = null; return; }
    if (kind !== this.kind) { this.kind = kind; this.bits = []; }
    const want = Math.round(w * h / AREA_PER[kind]);
    while (this.bits.length < want) this.bits.push(this.spawn(kind, w, h, true));
    this.bits.length = Math.min(this.bits.length, want);
    const unit = Math.max(2, emoteScale(tile));  // two screen pixels at least: one-pixel bits vanish at the whole-map view
    const c = this.ctx; c.clearRect(0, 0, w, h); this.drawn = true;
    for (let i = 0; i < this.bits.length; i++) {
      const b = this.bits[i];
      b.y += b.vy * dt * h; b.x += b.drift * dt * w; b.phase += dt;
      const x = b.x + Math.sin(b.phase * b.spin + b.tone) * b.sway * unit * 6;
      if (b.y > h + 8 * unit || x < -16 * unit || x > w + 16 * unit) { this.bits[i] = this.spawn(kind, w, h, false); continue; }
      const px = unit * b.size;
      if (kind === 'petals') {
        const shape = PETAL[Math.floor(b.phase * b.spin * 1.6) % PETAL.length], [main, edge] = PETAL_COLOURS[b.tone % PETAL_COLOURS.length];
        this.stamp(shape, x, b.y, px, main, edge);
      } else {
        const [main, edge] = SNOW_COLOURS[b.tone % SNOW_COLOURS.length];
        this.stamp(b.size === 2 ? SNOW_BIG : SNOW_SMALL, x, b.y, unit, main, edge);
      }
    }
  }

  private stamp(shape: readonly string[], x: number, y: number, px: number, main: string, edge: string) {
    const c = this.ctx, left = Math.round(x / px) * px, top = Math.round(y / px) * px;
    shape.forEach((row, r) => { for (let k = 0; k < row.length; k++) {
      if (row[k] === '.') continue;
      c.fillStyle = row[k] === '#' ? main : edge; c.fillRect(left + k * px, top + r * px, px, px);
    } });
  }

  /** A new bit: anywhere on screen at the start, else just above the top edge. Speeds are parts of the screen a second. */
  private spawn(kind: WeatherKind, w: number, h: number, anywhere: boolean): Bit {
    const near = Math.random() < (kind === 'snow' ? .3 : .25);
    const bit: Bit = kind === 'petals'
      ? { x: 0, y: 0, vy: .045 + Math.random() * .04, drift: .012 + Math.random() * .02, sway: 1 + Math.random(), phase: Math.random() * 10, size: near ? 2 : 1, tone: Math.floor(Math.random() * 6), spin: 1.2 + Math.random() * 1.2 }
      : { x: 0, y: 0, vy: (near ? .09 : .05) + Math.random() * .04, drift: .004 + Math.random() * .006, sway: .4 + Math.random() * .6, phase: Math.random() * 10, size: near ? 2 : 1, tone: Math.floor(Math.random() * 4), spin: .8 + Math.random() };
    bit.x = Math.random() * (w + 40) - 40;  // a little left of the screen too: they drift right
    bit.y = anywhere ? Math.random() * h : -8 - Math.random() * 30;
    return bit;
  }

  dispose() { this.canvas.remove(); }
}
