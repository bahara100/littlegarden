import Phaser from 'phaser';
import { has, loadArt, lookOf, partsOf, pic, prepareArt, smooth, stride, stripsOf } from './art';
import { DAYTIME, type Guest, type Pose } from './day';
import { cellsOf, facing, frontsOf, sizeOf, spot, type Item, type Kind, type Turn } from './facilities';
import { randomFrom } from './guests';
import type { Game } from './game';
import { bridgeBlocked, channelBlocked, useAt } from './inn';
import { cell, cellX, cellZ, GRID, hasRoad, heightAt, HILL, inMap, landOf, PLOT, plotKey, plotOf, ROAD, SIZE, SNOWMAN, SPRING, type Dir } from './map';
import { joins } from './water';

type Image = Phaser.GameObjects.Image;
export const ZOOMS = [.25, .5, 1, 2] as const;
/** The colour that lies over everything at a given hour: 0 is day, 1 is night. */
const duskOf = (n: number) => [0x80, 0x94, 0xd0].reduce((c, v) => c * 256 + Math.round(255 - (255 - v) * n * .78), 0);
/** Map point to world pixels; h is the height above the inn's floor. */
export const at = (x: number, z: number, h = 0): [number, number] => [(x - z) * 32, (x + z) * 16 - h];
const STAND = 100;                                                                        // depth of standing things is this plus x + z
/** Under the roof of the gate nobody can be seen. */
const underGate = (c: number) => cellZ(c) > ROAD.z0 - 6 && cellX(c) < ROAD.x1 + 1;
const GOLD = 0xffd84a, GREEN = 0x55d08a, RED = 0xf0605a, WHITE = 0xffffff;
interface View { body: Image; bubble: Image; ripple: Image; moved: number; x: number; y: number }
interface Walker { look: string; x: number; z: number; dir: Dir; path: { x: number; z: number }[]; wait: number; /** Standing behind the desk, which is no walking floor. */ atDesk: boolean; view: View }

export class InnScene extends Phaser.Scene {
  /** Called after every drawn frame, for the labels that lie over the map. */
  onFrame: () => void = () => {};
  onReady: () => void = () => {};
  level = 2; cx = 0; cy = 0; hover: { x: number; z: number } | null = null; hoverItem: Item | null = null; hoverGuest: Guest | null = null;
  private land: Image[] = []; private built: Image[] = []; private glows: Image[] = []; private ghost: Image[] = []; private ghostKey = ''; private tags: Image[] = []; private steam: { img: Image; x: number; y: number; t: number }[] = [];
  private originals = new Map<number, Image[]>(); private parts = new Map<number, { item: Item; names: string[]; top: number }>();
  private under!: Phaser.GameObjects.Graphics; private over!: Phaser.GameObjects.Graphics; private grid!: Phaser.GameObjects.Graphics;
  private views = new Map<Guest, View>(); private pops: { img: Image; t: number; x: number; y: number }[] = []; private ring!: Image;
  private version = -1; private landKey = ''; private gridKey = ''; private dayRef: unknown = null; private ludmilla: Walker | null = null; private mica: Walker | null = null; private rnd = randomFrom(11);
  private drag: { x: number; y: number; cx: number; cy: number; moved: boolean; pan: boolean; brush: boolean; last: [number, number] | null } | null = null; private pinch: { far: number; x: number; y: number } | null = null;
  constructor(private readonly game_: Game) { super('inn'); }

  preload() { loadArt(this); }
  create() {
    prepareArt(this);
    this.cameras.main.setBackgroundColor('#dfe9f6');
    this.under = this.add.graphics().setDepth(60); this.over = this.add.graphics().setDepth(960); this.grid = this.add.graphics().setDepth(40); this.ring = this.image('spot').setDepth(70).setVisible(false);
    this.level = this.scale.width < 900 ? 1 : 2; [this.cx, this.cy] = at(35.6, 25.4);
    this.setLevel(this.level); this.controls(); this.scale.on('resize', () => this.look());
    this.onReady();
  }

  // ---------- camera ----------
  get zoom() { return ZOOMS[this.level]; }
  setLevel(level: number, px = this.scale.width / 2, py = this.scale.height / 2) {
    const before = this.zoom, w = this.scale.width, h = this.scale.height; this.level = Math.max(0, Math.min(ZOOMS.length - 1, level));
    // The point under the pointer stays where it is.
    this.cx += (px - w / 2) * (1 / before - 1 / this.zoom); this.cy += (py - h / 2) * (1 / before - 1 / this.zoom);
    smooth(this, this.zoom < 1); this.look();
  }
  look(cx = this.cx, cy = this.cy) {
    const z = this.zoom, w = this.scale.width, h = this.scale.height, snap = (v: number, size: number) => (Math.round(v * z - size / 2) + size / 2) / z;
    this.cx = Math.max(-SIZE * 32, Math.min(SIZE * 32, cx)); this.cy = Math.max(-HILL, Math.min(SIZE * 32, cy));
    this.cameras.main.setZoom(z).setScroll(snap(this.cx, w) - w / 2, snap(this.cy, h) - h / 2);
  }
  screenOf(x: number, z: number, h = 0): [number, number] {
    const [wx, wy] = at(x, z, h), k = this.zoom, w = this.scale.width, hh = this.scale.height;
    return [Math.round(wx * k - Math.round(this.cx * k - w / 2)), Math.round(wy * k - Math.round(this.cy * k - hh / 2))];
  }
  private worldOf(px: number, py: number): [number, number] { return [this.cx + (px - this.scale.width / 2) / this.zoom, this.cy + (py - this.scale.height / 2) / this.zoom]; }
  /** The tile under a world point; the mountain side lies higher, with its cliff in front. */
  private tileOf(wx: number, wy: number) {
    for (const h of [HILL, 0]) { const s = wx / 32, t = (wy + h) / 16, x = Math.floor((t + s) / 2), z = Math.floor((t - s) / 2); if (h ? z < PLOT : z >= PLOT) return inMap(x, z) ? { x, z } : null; }
    return null;
  }

  // ---------- pointer ----------
  private controls() {
    this.input.addPointer(2); this.input.mouse?.disableContextMenu();
    const g = this.game_, brush = () => g.phase === 'edit' && (g.tool.kind === 'channel' || g.tool.kind === 'lift');
    this.input.on('pointerdown', (p: Phaser.Input.Pointer) => {
      if (this.two()) { this.drag = null; g.endStroke(); return; }
      this.point(p); const pan = p.rightButtonDown() || p.middleButtonDown();
      this.drag = { x: p.x, y: p.y, cx: this.cx, cy: this.cy, moved: false, pan, brush: !pan && brush(), last: null };
      if (this.drag.brush && this.hover) { g.brush(this.hover.x, this.hover.z, true); this.drag.last = [this.hover.x, this.hover.z]; }
    });
    this.input.on('pointermove', (p: Phaser.Input.Pointer) => {
      const two = this.two();
      if (two) {
        const [a, b] = two, far = Math.hypot(a.x - b.x, a.y - b.y), x = (a.x + b.x) / 2, y = (a.y + b.y) / 2;
        if (!this.pinch) { this.pinch = { far, x, y }; return; }
        this.look(this.cx - (x - this.pinch.x) / this.zoom, this.cy - (y - this.pinch.y) / this.zoom); this.pinch.x = x; this.pinch.y = y;
        if (far > this.pinch.far * 1.45 || far < this.pinch.far / 1.45) { this.setLevel(this.level + (far > this.pinch.far ? 1 : -1), x, y); this.pinch.far = far; }
        return;
      }
      this.point(p); const d = this.drag; if (!d || !p.isDown) return;
      if (d.brush) { if (this.hover && d.last) this.stroke(d.last, [this.hover.x, this.hover.z]); if (this.hover) d.last = [this.hover.x, this.hover.z]; return; }
      if (!d.moved && Math.hypot(p.x - d.x, p.y - d.y) > 6) d.moved = true;
      if (d.moved) this.look(d.cx - (p.x - d.x) / this.zoom, d.cy - (p.y - d.y) / this.zoom);
    });
    const up = (p: Phaser.Input.Pointer) => { const d = this.drag; this.drag = null; this.pinch = null; g.endStroke(); if (d && !d.moved && !d.pan && !d.brush) { this.point(p); this.click(p.wasTouch); } };
    this.input.on('pointerup', up); this.input.on('pointerupoutside', () => { this.drag = null; this.pinch = null; g.endStroke(); });
    this.input.on('wheel', (p: Phaser.Input.Pointer, _o: unknown, _x: number, dy: number) => { if (dy) this.setLevel(this.level + (dy < 0 ? 1 : -1), p.x, p.y); });
  }
  private two() { const down = [this.input.pointer1, this.input.pointer2].filter(p => p?.isDown); return down.length === 2 ? down : null; }
  private point(p: Phaser.Input.Pointer) {
    const [wx, wy] = this.worldOf(p.x, p.y), g = this.game_; this.hover = this.tileOf(wx, wy); this.hoverItem = null; this.hoverGuest = null;
    if (g.phase === 'day') {
      let best = -Infinity;
      for (const [guest, v] of this.views) if (v.body.visible && v.body.depth > best && Math.abs(wx - v.x) < 24 && wy < v.y + 6 && wy > v.y - (guest.pose === 'soak' ? 52 : 92) && g.day!.canGuide(guest)) { best = v.body.depth; this.hoverGuest = guest; }
    }
    if (g.tool.kind === 'look' || g.phase !== 'edit') this.hoverItem = this.itemAt(wx, wy);
    if (g.tool.kind === 'carry' && this.hover && !p.wasTouch && !(this.drag?.moved)) g.carryTo(this.hover.x, this.hover.z);
  }
  /** The frontmost facility whose drawing covers this point. */
  private itemAt(wx: number, wy: number) {
    let best: Item | null = null, depth = -Infinity;
    for (const { item, names, top } of this.parts.values()) {
      const [ox, oy] = at(item.x, item.z);
      if (top > depth && names.some(n => { const f = pic(n), x = Math.floor(wx - ox - f.dx), y = Math.floor(wy - oy - f.dy); return x >= 0 && y >= 0 && x < f.w && y < f.h && this.textures.getPixelAlpha(x, y, f.key, f.frame) > 0; })) { best = item; depth = top; }
    }
    return best;
  }
  /** Fills in the tiles between two pointer positions, one step at a time. */
  private stroke(a: [number, number], b: [number, number]) {
    let [x, z] = a; for (let n = 0; n < 200 && (x !== b[0] || z !== b[1]); n++) { if (Math.abs(b[0] - x) >= Math.abs(b[1] - z)) x += Math.sign(b[0] - x); else z += Math.sign(b[1] - z); this.game_.brush(x, z, false); }
  }
  private click(touch: boolean) {
    const g = this.game_, t = this.hover;
    if (g.phase === 'edit') {
      if (g.tool.kind === 'carry') { if (!t) return; const was = JSON.stringify(g.tool.at); g.carryTo(t.x, t.z); if (!touch || was === JSON.stringify(g.tool.at)) g.putDown(); }
      else if (g.tool.kind === 'bridge') { if (t) { g.brush(t.x, t.z, true); g.endStroke(); } }
      else if (g.tool.kind === 'land') g.plot = t ? plotKey(...plotOf(t.x, t.z)) : null;
      else g.item = this.hoverItem === g.item ? null : this.hoverItem;
    } else if (g.phase === 'day') {
      if (this.hoverGuest && this.hoverGuest !== g.guest) g.choose(this.hoverGuest);
      else if (g.guest) { if (this.hoverItem) g.send(this.hoverItem); else g.guest = null; }
      else g.item = this.hoverItem === g.item ? null : this.hoverItem;
    }
  }

  // ---------- building the picture ----------
  private image(name: string, x = 0, z = 0, h = 0, depth = 0) { const p = pic(name), [px, py] = at(x, z, h); return this.add.image(px + p.dx, py + p.dy, p.key, p.frame).setOrigin(0).setDepth(depth); }
  private standing(name: string, x: number, z: number, h = 0, extra = 0, keep: (d: number) => boolean = () => true) {
    const [px, py] = at(x, z, h); return stripsOf(name).filter(s => keep(s.depth)).map(s => this.add.image(px + s.dx, py + s.dy, s.key, s.frame).setOrigin(0).setDepth(STAND + x + z + s.depth + extra));
  }
  private buildLand() {
    const { inn } = this.game_, use = (c: number, r: number) => inn.plots.get(plotKey(c, r)), rnd = randomFrom(5), out = this.land; out.forEach(i => i.destroy()); out.length = 0; this.glows = [];
    for (let r = -2; r < GRID + 2; r++) for (let c = -2; c < GRID + 2; c++) {
      const x = c * PLOT, z = r * PLOT, h = r < 1 ? HILL : 0, mine = use(c, r);
      out.push(this.image(mine === 'in' ? 'floor' : `snow-${Math.abs(c * 5 + r * 3) % 3}`, x, z, h, 0));
      if (r >= GRID && c === 2 || hasRoad(plotKey(c, r))) out.push(this.image('road', ROAD.x0, z, h, .4));
      if (r === 1 && !(mine === 'in' && c !== 3)) out.push(...this.standing('cliff', x, z));
      if (mine === 'in') {
        if (use(c - 1, r) !== 'in') out.push(...this.standing('wall-x', x, z));
        if (use(c, r - 1) !== 'in' && !(r === 1 && c === 3)) out.push(...this.standing('wall-z', x, z));
        if (use(c + 1, r) !== 'in') out.push(...this.standing('stub-x', x + PLOT, z, 0, -.05));
        if (use(c, r + 1) !== 'in') { const door = plotKey(c, r) === '2,2'; out.push(...this.standing('stub-z', x, z + PLOT, 0, -.05, d => !door || d < ROAD.x0 - x || d > ROAD.x1 - x)); }
      }
      // Trees stand on land that is not open, but never right in front of the house.
      const wood = r < 0 || c < 0 || c >= GRID || r >= GRID ? .62 : landOf(c, r) === 'wood' ? .72 : landOf(c, r) === 'hill' ? .5 : .34;
      for (let j = 0; j < 4; j++) for (let i = 0; i < 4; i++) {
        const tx = x + i * 3 + .6 + rnd() * 1.8, tz = z + j * 3 + .6 + rnd() * 1.8, p = rnd(), q = rnd(), n = Math.floor(rnd() * 5);
        if (mine || p > wood || (tx > ROAD.x0 - 1.5 && tx < ROAD.x1 + 1.5 && tz > ROAD.z0)) continue;
        // Nor so close behind a wall that its branches would reach through.
        if (use(Math.floor((tx + 2.3) / PLOT), Math.floor(tz / PLOT)) === 'in' || use(Math.floor(tx / PLOT), Math.floor((tz + 2.3) / PLOT)) === 'in') continue;
        if ([1, 2, 3, 4, 5, 6].some(k => { const a = Math.floor((tx - k) / PLOT), b = Math.floor((tz - k) / PLOT); return use(a, b) === 'in' || use(a, b) === 'hill'; })) continue;
        out.push(this.image(q < .8 ? `pine-${n}` : q < .9 ? `bare-${n % 3}` : q < .96 ? `bamboo-${n % 2}` : `rock-${n % 2}`, tx, tz, h, STAND + tx + tz));
      }
    }
    const thing = (name: string, x: number, z: number, h = 0) => out.push(this.image(name, x, z, h, STAND + x + z)), glow = (x: number, z: number, size = 1) => { const i = this.image('glow', x, z, 0, 55).setBlendMode(Phaser.BlendModes.ADD); i.setScale(size); i.x = at(x, z)[0] - 128 * size; i.y = at(x, z)[1] - 64 * size; out.push(i); this.glows.push(i); };
    out.push(...this.standing('gate', ROAD.x0, ROAD.z0, 0, .05), ...this.standing('spring', SPRING.x, SPRING.z, HILL));
    for (const [x, z, n] of [[37.4, 1.6, 'pine-1'], [39, .8, 'pine-3'], [46.8, 1.3, 'pine-2'], [44.5, .6, 'bare-1'], [37, 5.2, 'bare-0'], [47, 5.6, 'rock-1'], [36.9, 8.6, 'rock-0']] as const) thing(n, x, z, HILL);
    for (let z = 38.5; z < SIZE; z += 6) for (const x of [ROAD.x0 - .9, ROAD.x1 + .9]) { thing('stone-lantern', x, z); glow(x, z, .8); }
    glow(31, 37.4, 1.4); thing('snowman', SNOWMAN.x, SNOWMAN.z); thing('rock-1', 34.6, 43.6);
    this.steam = this.steam.filter(s => { s.img.destroy(); return false; });
  }
  private buildThings() {
    const { inn, survey: s } = this.game_, out = this.built; out.forEach(i => i.destroy()); out.length = 0; this.tags.forEach(i => i.destroy()); this.tags = []; this.parts.clear(); this.originals.clear(); this.steam.forEach(p => p.img.destroy()); this.steam = [];
    const tubs = new Set<number>(), wet = new Set<number>(); let rooms = 0;
    for (const i of inn.items) {
      const look = i.kind === 'tub' ? s.of.get(i.id)!.heat === null ? 'dry' : null : i.kind === 'room' && rooms++ % 2 ? 'second' : null, names = partsOf(i.kind, i.turn, look), mine: Image[] = []; let top = 0;
      for (const n of names) { if (stripsOf(n).length) { const parts = this.standing(n, i.x, i.z); mine.push(...parts); top = Math.max(top, ...parts.map(p => p.depth)); } else mine.push(this.image(n, i.x, i.z, 0, 1 + i.id * .001)); }
      out.push(...mine); this.originals.set(i.id, mine); this.parts.set(i.id, { item: i, names, top: top || STAND + i.x + i.z });
      if (i.kind === 'tub') {
        for (const c of cellsOf(i)) tubs.add(c); const size = sizeOf(i.kind, i.turn);
        for (let z = i.z - 1; z <= i.z + size.d; z++) for (let x = i.x - 1; x <= i.x + size.w; x++) if (useAt(inn, x, z) === 'in' && !wet.has(cell(x, z))) { wet.add(cell(x, z)); out.push(this.image(`slate-${(x * 3 + z * 5) % 8}`, x, z, 0, .5)); }
        if (look !== 'dry') for (let k = 0; k < 4; k++) { const p = spot(i, 1.1 + k * .95, 1 + k % 2 * 1.4); this.puff(...at(p.x, p.z, 24), k / 4); }
      }
    }
    for (let k = 0; k < 4; k++) this.puff(...at(SPRING.x + 1.2 + k * .9, SPRING.z + 1 + k % 2 * 1.5, HILL + 6), k / 4 + .1);
    for (const c of inn.channels) {
      const x = cellX(c), z = cellZ(c), h = heightAt(z), t = s.flow.tiles.get(c);
      out.push(this.image(`${t === undefined ? 'dry' : 'wet'}-${joins(c, inn.channels, tubs)}`, x, z, h, 2 + (x + z) * .001));
      if (z === PLOT && inn.channels.has(cell(x, z - 1)) && t !== undefined) out.push(...this.standing('falls', x, z, 0, .03));
      if (t !== undefined && t % 1 === 0) this.tags.push(this.image(`t-${Math.max(20, t)}`, x + .5, z + .5, h + 4, 935));
    }
    for (const c of inn.bridges) { const x = cellX(c), z = cellZ(c), along = inn.channels.has(cell(x - 1, z)) || inn.channels.has(cell(x + 1, z)); out.push(this.image(along && !(inn.channels.has(cell(x, z - 1)) || inn.channels.has(cell(x, z + 1))) ? 'bridge-z' : 'bridge-x', x, z, heightAt(z), 3 + (x + z) * .001)); }
    // Standing lamps along the far walls, wherever nothing is in their way.
    const taken = new Set(inn.items.flatMap(cellsOf)), open = (x: number, z: number) => useAt(inn, x, z) === 'in' && !taken.has(cell(x, z)) && ![[0, 0], [1, 0], [-1, 0], [0, 1]].some(([a, b]) => inn.channels.has(cell(x + a, z + b)));
    this.lamps.forEach(i => i.destroy()); this.lamps = [];
    for (const [key, u] of inn.plots) if (u === 'in') {
      const [c, r] = key.split(',').map(Number);
      for (const k of [1, 5, 9]) for (const [x, z, far] of [[c * PLOT, r * PLOT + k, inn.plots.get(plotKey(c - 1, r)) !== 'in'], [c * PLOT + k + 1, r * PLOT, inn.plots.get(plotKey(c, r - 1)) !== 'in']] as [number, number, boolean][]) if (far && open(x, z)) {
        this.lamps.push(this.image('lantern', x + .4, z + .4, 0, STAND + x + z + .8)); const g = this.image('glow', x + .4, z + .4, 0, 55).setBlendMode(Phaser.BlendModes.ADD); this.lamps.push(g); g.setData('glow', true);
      }
    }
  }
  private lamps: Image[] = [];
  /** Windows, lanterns and fires keep their own light: their bright pixels lie once more over the picture, without the colour of the night. */
  private shining: Image[] = []; private dusk = -1;
  private shine() {
    this.shining.forEach(i => i.destroy()); this.shining = []; this.dusk = -1;
    for (const i of [...this.land, ...this.built, ...this.lamps]) if (this.textures.get('atlas').has(`lit-${i.frame.name}`)) this.shining.push(this.add.image(i.x, i.y, 'atlas', `lit-${i.frame.name}`).setOrigin(0).setDepth(i.depth + .0005));
  }
  private nightfall() {
    const n = Math.round(this.night * 40) / 40; if (n === this.dusk) return; this.dusk = n; const c = duskOf(n);
    for (const i of [...this.land, ...this.built, ...this.lamps, ...this.steam.map(s => s.img)]) if (i.blendMode !== Phaser.BlendModes.ADD) i.setTint(c);
    for (const i of this.shining) i.setVisible(n > 0).setAlpha(n);
  }
  private puff(x: number, y: number, t: number) { this.steam.push({ img: this.add.image(x, y, 'atlas', 'puff').setDepth(930).setAlpha(0), x, y, t }); }

  // ---------- every frame ----------
  update(_t: number, ms: number) {
    const g = this.game_, dt = Math.min(ms, 250) / 1000; g.tick(ms / 1000);
    if (this.version !== g.version) {
      const key = [...g.inn.plots].join('|'); if (key !== this.landKey) { this.landKey = key; this.buildLand(); }
      this.version = g.version; this.buildThings(); this.shine(); this.ghostKey = 'old'; this.placeManagers();
    }
    if (this.dayRef !== g.day) { this.dayRef = g.day; for (const v of this.views.values()) this.drop(v); this.views.clear(); this.pops.forEach(p => p.img.destroy()); this.pops = []; }
    this.nightfall(); const night = this.night; for (const i of this.glows) i.setAlpha(.08 + night * .5); for (const i of this.lamps) if (i.getData('glow')) i.setAlpha(.2 + night * .75);
    for (const s of this.steam) { s.t = (s.t + dt * .22) % 1; s.img.setPosition(Math.round(s.x + Math.sin(s.t * 6 + s.x) * 5), Math.round(s.y - s.t * 46)).setScale(1 + s.t).setAlpha(Math.sin(s.t * Math.PI) * .5); }
    if (g.day) for (const guest of g.day.guests) this.person(guest);
    this.popUp(dt); this.wander(dt); this.marks(); this.showGhost(); this.showGrid();
    const big = this.zoom >= 1, show = big || (g.phase === 'edit' && g.tool.kind !== 'land' && g.tool.kind !== 'look'); for (const t of this.tags) t.setVisible(show && this.zoom > .3);
    if (this.hoverGuest && !g.day?.canGuide(this.hoverGuest)) this.hoverGuest = null;
    this.input.setDefaultCursor(this.drag?.moved ? 'grabbing' : this.hoverGuest || (this.hoverItem && (g.phase === 'edit' || g.guest || this.hoverItem.kind === 'tub')) ? 'pointer' : g.tool.kind === 'look' || g.phase !== 'edit' ? 'grab' : 'crosshair');
    this.onFrame();
  }
  /** 0 by day, 1 in the evening and at night. */
  get night() { const g = this.game_; return g.phase === 'night' ? 1 : g.phase === 'day' ? Math.max(0, Math.min(1, (g.day!.time - DAYTIME + 12) / 20)) : 0; }

  private makeView(look: string): View { return { body: this.image(`${look}-idle-se`), bubble: this.image('say-dots').setVisible(false), ripple: this.image('ripple').setVisible(false), moved: 0, x: 0, y: 0 }; }
  private drop(v: View) { v.body.destroy(); v.bubble.destroy(); v.ripple.destroy(); }
  private setPic(img: Image, name: string, px: number, py: number, flip = false, scale = 1) {
    const p = pic(name); if (img.texture.key !== p.key || img.frame.name !== p.frame) img.setTexture(p.key, p.frame);
    img.setFlipX(flip).setScale(scale).setPosition(flip ? px - (p.dx + p.w) * scale : px + p.dx * scale, py + p.dy * scale);
  }
  private pose(v: View, look: string, pose: Pose, dir: Dir, x: number, z: number, lift: number) {
    const [wx, wy] = at(x, z, lift), px = Math.round(wx), py = Math.round(wy); if (pose === 'walk') v.moved += Math.hypot(px - v.x, py - v.y); v.x = px; v.y = py;
    const side = dir === 'ne' || dir === 'nw' ? 'ne' : 'se', flip = dir === 'sw' || dir === 'nw', step = Math.floor(v.moved / stride(look)) % 4;
    let name = `${look}-idle-${side}`, up = 0;
    if (pose === 'soak' || pose === 'sleep') name = `${look}-head`; else if (pose === 'sit') name = `${look}-sit-${side}`;
    else if (pose === 'walk') { if (has(`${look}-walk-${side}-${step}`)) name = `${look}-walk-${side}-${step}`; else up = step % 2; }
    this.setPic(v.body, name, px, py - up, flip); v.body.setTint(duskOf(this.night)); return [px, py] as const;
  }
  private person(g: Guest) {
    let v = this.views.get(g); const shown = g.state !== 'coming' && g.state !== 'gone';
    if (!v) { if (!shown) return; v = this.makeView(lookOf(g.who)); this.views.set(g, v); }
    v.body.setVisible(shown); if (!shown) { v.bubble.setVisible(false); v.ripple.setVisible(false); return; }
    const [px, py] = this.pose(v, lookOf(g.who), g.pose, g.dir, g.x, g.z, g.lift);
    let depth = STAND + g.x + g.z;
    if (g.within?.kind === 'tub') { const s = g.x - g.z; depth = Math.max(...partsOf('tub', g.within.turn).flatMap(n => stripsOf(n).filter(p => Math.abs((p.dx + 16) / 32 + g.within!.x - g.within!.z - s) < 1.6).map(p => p.depth))) + STAND + g.within.x + g.within.z + .05 + (g.x + g.z) * .001; }
    v.body.setDepth(depth); v.ripple.setVisible(g.pose === 'soak'); if (g.pose === 'soak') { this.setPic(v.ripple, 'ripple', px, py); v.ripple.setDepth(depth + .001).setTint(duskOf(this.night)); }
    const wish = g.ordering ? 'say-dots' : g.state !== 'free' || !g.wish ? null : g.wish === 'bath' ? `want-${g.who.want}` : `want-${g.who.foodIcon}${g.who.portions > 1 ? g.who.portions : ''}`;
    v.bubble.setVisible(!!wish && this.zoom > .3 && !(this.game_.phase === 'night'));
    if (wish) { const k = this.zoom < 1 ? 1 / this.zoom : 1; this.setPic(v.bubble, wish, px, py - 96, false, k); v.bubble.setDepth(940 + (g.x + g.z) * .01); }
  }
  private popUp(dt: number) {
    const day = this.game_.day; if (day) for (const p of day.pops.splice(0)) { const [x, y] = at(p.x, p.z, p.lift); const same = this.pops.filter(o => Math.abs(o.x - x) < 40 && o.t < 1).length; this.pops.push({ img: this.image(`say-${p.icon}`).setDepth(950), t: 0, x: x + same * 44, y: y - 90 }); }
    this.pops = this.pops.filter(p => { p.t += dt; if (p.t > 1.8) { p.img.destroy(); return false; } const k = this.zoom < 1 ? 1 / this.zoom : 1; this.setPic(p.img, p.img.frame.name, Math.round(p.x), Math.round(p.y - Math.min(1, p.t * 2) * 14), false, k); p.img.setAlpha(Math.min(1, (1.8 - p.t) * 3)); return true; });
  }

  // ---------- the two who run the inn ----------
  /** Behind the desk: where Ludmilla stands, the way she looks, and the free tile she steps out to, past either end (the key shelf closes the back). */
  private post() {
    const { inn, survey: s } = this.game_, desk = inn.items.find(i => i.kind === 'desk'); if (!desk) return null;
    const doors = ([[5.5, .68], [-.5, .68]] as const).map(([u, v]) => spot(desk, u, v)).filter(p => s.walk.reach.has(cell(Math.floor(p.x), Math.floor(p.z))) && useAt(inn, Math.floor(p.x), Math.floor(p.z)) === 'in');
    return { ...spot(desk, 2.5, .68), dir: facing(desk.turn), door: doors[0] ?? null };
  }
  private floorCells: number[] = [];
  /** After every change of the inn: nobody is left standing inside something. */
  private placeManagers() {
    const { inn, survey: s } = this.game_, post = this.post(); this.floorCells = [...s.walk.free].filter(c => useAt(inn, cellX(c), cellZ(c)) === 'in');
    this.ludmilla ??= { look: 'ludmilla', x: 30.5, z: 29.7, dir: 'sw', path: [], wait: 3, atDesk: true, view: this.makeView('ludmilla') };
    if (!this.floorCells.length) return;
    this.mica ??= { look: 'mica', x: 34.5, z: 30.5, dir: 'se', path: [], wait: 1, atDesk: false, view: this.makeView('mica') };
    for (const m of [this.ludmilla, this.mica]) {
      m.path = []; if (m.atDesk && post) continue;
      m.atDesk = false; if (s.walk.free.has(this.cellUnder(m))) continue;
      if (m === this.ludmilla && post) { m.atDesk = true; continue; }
      const c = this.floorCells[Math.floor(this.floorCells.length / 2)]; m.x = cellX(c) + .5; m.z = cellZ(c) + .5;
    }
  }
  private cellUnder(m: { x: number; z: number }) { return cell(Math.floor(m.x), Math.floor(m.z)); }
  private way(from: { x: number; z: number }, to: number) { return (this.game_.survey.walk.route(this.cellUnder(from), to, 3) ?? []).map(c => ({ x: cellX(c) + .5, z: cellZ(c) + .5 })); }
  private wander(dt: number) {
    const g = this.game_, t = dt * (g.phase === 'day' ? g.speed : 1);
    if (this.ludmilla) this.keepDesk(this.ludmilla, t);
    const m = this.mica; if (!m) return;
    if (!m.path.length && (m.wait -= t) < 0 && this.floorCells.length) { m.path = this.way(m, this.floorCells[Math.floor(this.rnd() * this.floorCells.length)]); m.wait = 2 + this.rnd() * 4; }
    this.walkOn(m, 1.5 * t);
  }
  /** While the gate is open Ludmilla hands out keys at the desk; in the morning and at night she looks around near it. */
  private keepDesk(m: Walker, t: number) {
    const post = this.post(), open = this.game_.phase === 'day';
    if (m.atDesk && post) { m.x = post.x; m.z = post.z; m.dir = post.dir; }
    if (!m.path.length) {
      if (post && !m.atDesk && Math.abs(m.x - post.x) + Math.abs(m.z - post.z) < .05) { m.atDesk = true; m.wait = 4 + this.rnd() * 4; }
      else if (open) {
        if (post && !m.atDesk) { const way = post.door && this.way(m, this.cellUnder(post.door)); if (way && (way.length || this.cellUnder(m) === this.cellUnder(post.door!))) m.path = [...way, post.door!, post]; else m.atDesk = true; }
      } else if ((m.wait -= t) < 0) {
        m.wait = 2 + this.rnd() * 4; const from = m.atDesk ? post?.door : m;
        const near = this.floorCells.filter(c => !underGate(c)).filter(c => !post || Math.abs(cellX(c) + .5 - post.x) + Math.abs(cellZ(c) + .5 - post.z) < 9), to = near[Math.floor(this.rnd() * near.length)];
        if (from && to !== undefined) { const way = !m.atDesk && post?.door && this.rnd() < .45 ? [...this.way(m, this.cellUnder(post.door)), post.door, post] : this.way(from, to); if (way.length) { m.path = m.atDesk && post?.door ? [post.door, ...way] : way; m.atDesk = false; } }
      }
    } else if (open && !this.homeward(m, post)) m.path = [];                              // the gate opened while she was out: she turns back
    this.walkOn(m, (open ? 1.9 : 1.5) * t);
  }
  private homeward(m: Walker, post: { x: number; z: number } | null) { const end = m.path[m.path.length - 1]; return !!post && end.x === post.x && end.z === post.z; }
  private walkOn(m: Walker, go: number) {
    const walking = m.path.length > 0;
    while (go > 0 && m.path.length) { const dx = m.path[0].x - m.x, dz = m.path[0].z - m.z, far = Math.abs(dx) + Math.abs(dz); if (far > .03) m.dir = Math.abs(dx) > Math.abs(dz) ? dx > 0 ? 'se' : 'nw' : dz > 0 ? 'sw' : 'ne'; if (far <= go) { m.x += dx; m.z += dz; go -= far; m.path.shift(); } else { m.x += dx / far * go; m.z += dz / far * go; go = 0; } }
    this.pose(m.view, m.look, walking && m.path.length ? 'walk' : 'stand', m.dir, m.x, m.z, 0); m.view.body.setDepth(STAND + m.x + m.z);
  }
  /** Where the names of the two belong, for the labels. */
  staff() { return [{ name: '루드밀라', who: this.ludmilla }, { name: '미카', who: this.mica }].flatMap(({ name, who }) => who ? [{ name, x: who.x, z: who.z }] : []); }

  // ---------- marks while building and guiding ----------
  private area(g: Phaser.GameObjects.Graphics, x0: number, z0: number, x1: number, z1: number, h: number, color: number, fill: number, line = 0, alpha = 1) {
    const p = [at(x0, z0, h), at(x1, z0, h), at(x1, z1, h), at(x0, z1, h)].map(([x, y]) => new Phaser.Math.Vector2(x, y));
    if (fill) g.fillStyle(color, fill).fillPoints(p, true); if (line) g.lineStyle(line, color, alpha).strokePoints(p, true, true);
  }
  private around(g: Phaser.GameObjects.Graphics, i: Item, color: number, out = .16) { const s = sizeOf(i.kind, i.turn), w = Math.max(3, 3 / this.zoom); this.area(g, i.x - out, i.z - out, i.x + s.w + out, i.z + s.d + out, 0, color, .12, w); }
  private marks() {
    const g = this.game_, u = this.under.clear(), o = this.over.clear(), w = Math.max(2, 2 / this.zoom); this.ring.setVisible(false);
    if (g.phase === 'edit') {
      const t = g.tool, h = this.hover;
      if (t.kind === 'look') { if (this.hoverItem && this.hoverItem !== g.item) this.around(u, this.hoverItem, WHITE, .08); if (g.item) this.around(u, g.item, GOLD); }
      else if (t.kind === 'carry' && t.at) {
        const s = sizeOf(t.part, t.turn), p = g.preview(), c = !p || p.why ? RED : p.usable ? GREEN : GOLD, y = heightAt(t.at.z);
        this.area(o, t.at.x, t.at.z, t.at.x + s.w, t.at.z + s.d, y, c, .22, w + 1);
        for (const f of frontsOf({ kind: t.part, ...t.at, turn: t.turn })) if (inMap(f.x, f.z)) this.area(o, f.x + .12, f.z + .12, f.x + .88, f.z + .88, heightAt(f.z), p?.path ? GREEN : RED, .5, w);
      } else if (h && (t.kind === 'channel' || t.kind === 'bridge' || t.kind === 'lift')) {
        if (t.kind === 'bridge') for (const c of g.bridgeable()) this.area(u, cellX(c), cellZ(c), cellX(c) + 1, cellZ(c) + 1, heightAt(cellZ(c)) + 6, GOLD, .25);
        const bad = t.kind === 'channel' ? channelBlocked(g.inn, h.x, h.z) : t.kind === 'bridge' ? bridgeBlocked(g.inn, h.x, h.z) : g.channelAt(h.x, h.z) ? null : 'none';
        this.area(o, h.x, h.z, h.x + 1, h.z + 1, heightAt(h.z) + (g.channelAt(h.x, h.z) ? 6 : 0), bad ? RED : t.kind === 'lift' ? GOLD : GREEN, .35, w);
      }
    } else if (g.phase === 'day') {
      if (g.guest) {
        for (const i of g.inn.items) if ((i.kind === 'tub' || i.kind === 'dining') && !g.day!.guideBlocked(g.guest, i)) this.around(u, i, i === this.hoverItem ? WHITE : GOLD);
        const v = this.views.get(g.guest); if (v) { this.setPic(this.ring, 'spot', v.x, v.y, false, 1.6); this.ring.setVisible(true); }
      } else if (g.item) this.around(u, g.item, GOLD);
      if (this.hoverGuest && this.hoverGuest !== g.guest) { const v = this.views.get(this.hoverGuest); if (v && !g.guest) { this.setPic(this.ring, 'spot', v.x, v.y, false, 1.4); this.ring.setVisible(true); } }
    }
  }
  private showGhost() {
    const t = this.game_.tool, on = this.game_.phase === 'edit' && t.kind === 'carry' && !!t.at, key = on ? `${t.part}-${t.turn}-${t.id}-${t.at!.x},${t.at!.z}-${this.version}` : '';
    if (key === this.ghostKey) return; this.ghostKey = key; this.ghost.forEach(i => i.destroy()); this.ghost = [];
    for (const [id, list] of this.originals) for (const i of list) i.setAlpha(on && t.id === id ? .18 : 1);
    if (!on) return; const p = this.game_.preview(), { x, z } = t.at!, h = heightAt(z);
    (partsOf(t.part as Kind, t.turn as Turn, t.part === 'tub' && !p?.heat ? 'dry' : null)).forEach((n, k) => this.ghost.push(...(stripsOf(n).length ? this.standing(n, x, z, h) : [this.image(n, x, z, h, 899 + k * .01)])));
    for (const i of this.ghost) { if (i.depth < 899) i.setDepth(900 + (i.depth - STAND) * .1); i.setAlpha(.82); if (p?.why) i.setTint(0xff9a90); }
  }
  private showGrid() {
    const g = this.game_, on = g.phase === 'edit' && g.tool.kind !== 'look', key = on ? `${this.version}-${g.tool.kind}-${g.plot}-${this.level}` : ''; if (key === this.gridKey) return; this.gridKey = key; const q = this.grid.clear().setDepth(g.tool.kind === 'land' ? 955 : 40); if (!on) return;
    if (g.tool.kind === 'land') {
      const w = 2 / this.zoom;
      for (let r = 0; r < GRID; r++) for (let c = 0; c < GRID; c++) {
        const k = plotKey(c, r), x = c * PLOT, z = r * PLOT, use = g.inn.plots.get(k), sale = !use && landOf(c, r) === 'inn' && [[c + 1, r], [c - 1, r], [c, r + 1], [c, r - 1]].some(([a, b]) => g.inn.plots.has(plotKey(a, b)));
        this.area(q, x + .15, z + .15, x + PLOT - .15, z + PLOT - .15, heightAt(z), use ? use === 'in' ? 0xf0a24a : 0xf4f8ff : sale ? GOLD : 0x2c3a66, use ? .12 : sale ? .34 : .34, k === g.plot ? w * 3 : w, k === g.plot || sale ? 1 : .45);
      }
      return;
    }
    q.lineStyle(1 / Math.min(1, this.zoom), 0x2c2030, .16);
    for (const [k, use] of g.inn.plots) { if (use === 'yard') continue; const [c, r] = k.split(',').map(Number), h = heightAt(r * PLOT); for (let i = 0; i <= PLOT; i++) { q.lineBetween(...at(c * PLOT + i, r * PLOT, h), ...at(c * PLOT + i, (r + 1) * PLOT, h)); q.lineBetween(...at(c * PLOT, r * PLOT + i, h), ...at((c + 1) * PLOT, r * PLOT + i, h)); } }
  }
}
