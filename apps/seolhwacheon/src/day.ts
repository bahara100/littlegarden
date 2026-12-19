import { BEDS, CUSHIONS, facing, PORTIONS, SOAKS, spot, type Item } from './facilities';
import { likes, randomFrom, WANT_NAME, type Booking } from './guests';
import type { Inn, Survey } from './inn';
import { BESIDE_SNOWMAN, cell, cellX, cellZ, neighbours, ROAD, SNOWMAN, VILLAGE, type Dir } from './map';
import { heatOf } from './water';

/** Seconds; chapter 3 of the plan. */
export const DAYTIME = 90, EVENING = 90, FULL_DAY = DAYTIME + EVENING;
const SPEED = 1.9, KEY_TIME = 1.1, UNPACK = 4, COOK = 4, HOP = .45;
/** How long a guest with a request waits for you before looking around alone. */
export const PATIENCE = 30;
const LAST_BATH = FULL_DAY - 26;
/** Stars for the second stage. */
export const NEXT_STAGE = 35;

export type Pose = 'stand' | 'walk' | 'sit' | 'soak' | 'sleep';
export type State = 'coming' | 'line' | 'room' | 'free' | 'going' | 'soak' | 'play' | 'table' | 'bed' | 'leaving' | 'gone';
export interface Guest {
  who: Booking; night: boolean;
  /** Wanted a bed but there was none. */
  noBed: boolean;
  x: number; z: number; lift: number; dir: Dir; pose: Pose; state: State;
  /** Inside this facility, for the drawing order. */
  within: Item | null;
  stars: { bath: boolean; food: boolean; ask: boolean }; misses: { bath?: string; food?: string; ask?: string };
  bathed: boolean; ate: boolean;
  /** What the guest is waiting for right now. */
  wish: 'bath' | 'food' | null;
  /** Portions on the table. */
  served: number; ordering: boolean;
  /** Seconds spent waiting for you. */
  freeFor: number;
  // Inner workings.
  path: number[]; hop: { fx: number; fz: number; fl: number; tx: number; tz: number; tl: number; t: number; pose: Pose } | null;
  then: (() => void) | null; wait: number; bath: Bath | null; seat: number; alone: boolean; target: number; sx: number; sz: number; seed: number; bed: { room: Item; i: number } | null;
}
export interface Bath {
  item: Item; heat: number | null; usable: boolean; why: string | null; front: number; seats: (Guest | null)[];
  /** The "reserved" sign: guests stay out unless you send them. */
  sign: boolean;
}
export interface Pop { icon: 'star' | 'key-room' | 'key-shoe' | 'miss'; x: number; z: number; lift: number }
export interface Result { guest: Guest; stars: number; most: number; notes: string[] }

/** One day at the inn: guests arrive, get a key, bathe, eat and sleep. No drawing in here, so whole days can be tested in a moment. */
export class Day {
  time = 0; over = false; kitchenLeft = PORTIONS;
  readonly guests: Guest[]; readonly baths: Bath[]; readonly cushions: (Guest | null)[] = CUSHIONS.map(() => null);
  readonly line: Guest[] = [];
  /** Things to show over heads; whoever draws the day empties this. */
  readonly pops: Pop[] = [];
  readonly desk?: Item; readonly kitchen?: Item; readonly dining?: Item;
  private readonly rnd: () => number; private readonly lobby: number[]; private readonly queue: number[];

  constructor(inn: Inn, readonly survey: Survey, booked: readonly Booking[], seed = 1) {
    this.rnd = randomFrom(seed);
    const usable = (kind: Item['kind']) => inn.items.filter(i => i.kind === kind && survey.of.get(i.id)!.usable);
    this.desk = usable('desk')[0]; this.kitchen = usable('kitchen')[0]; this.dining = usable('dining')[0];
    this.baths = inn.items.filter(i => i.kind === 'tub').map(item => {
      const s = survey.of.get(item.id)!;
      return { item, heat: s.heat, usable: s.usable, why: s.why, front: s.front ?? -1, seats: SOAKS.map(() => null), sign: false };
    });
    this.guests = [...booked].sort((a, b) => a.arrives - b.arrives).map((who, i): Guest => ({
      who, night: false, noBed: false, x: cellX(VILLAGE) + .5, z: cellZ(VILLAGE) + .5, lift: 0, dir: 'ne', pose: 'walk', state: 'coming', within: null,
      stars: { bath: false, food: false, ask: false }, misses: {}, bathed: false, ate: !who.eats, wish: null, served: 0, ordering: false, freeFor: 0,
      path: [], hop: null, then: null, wait: 0, bath: null, seat: -1, alone: true, target: VILLAGE, sx: (i * .37 % 1 - .5) * .34, sz: (i * .61 % 1 - .5) * .34, seed: i + 1, bed: null,
    }));
    // Beds go to the guests with a request first.
    const beds = usable('room').flatMap(room => BEDS.map((_, i) => ({ room, i })));
    for (const g of [...this.guests].sort((a, b) => Number(!!b.who.regular) - Number(!!a.who.regular))) if (g.who.night) {
      const bed = beds.shift();
      if (bed) { g.bed = bed; g.night = true; } else g.noBed = true;
    }
    const front = this.desk ? survey.of.get(this.desk.id)!.front! : VILLAGE;
    this.queue = [front, ...(survey.walk.route(front, VILLAGE) ?? [])];
    // Places to wait: open floor, not a doorway or a bridge, and not under the gate's roof where nobody could see them.
    const fronts = new Set([...survey.of.values()].map(s => s.front));
    const roomy = [...survey.walk.reach].filter(c => cellZ(c) < ROAD.z0 && !(cellZ(c) > ROAD.z0 - 6 && cellX(c) < ROAD.x1 + 1) && !inn.bridges.has(c) && !fronts.has(c) && !this.queue.slice(0, 5).includes(c) && neighbours(c).every(n => survey.walk.free.has(n)));
    this.lobby = roomy.length ? roomy : [front];
  }
  get evening() { return this.time >= DAYTIME; }
  get progress() { return Math.min(1, this.time / FULL_DAY); }
  get soldOut() { return this.kitchenLeft <= 0; }
  /** Nobody left who still does something. */
  get quiet() { return this.guests.every(g => g.state === 'gone' || g.state === 'bed'); }

  update(dt: number) {
    if (this.over) return;
    this.time += dt;
    for (const g of this.guests) this.step(g, dt);
    this.serveLine();
    for (const b of this.baths) { const inside = b.seats.filter(g => g?.state === 'soak'); if (inside.length > 1) for (const g of inside) g!.alone = false; }
    if (this.time >= FULL_DAY || (this.evening && this.quiet)) this.close();
  }
  /** Night: whoever stays is in bed, everyone else has gone home. */
  private close() {
    this.over = true;
    for (const g of this.guests) {
      this.finishMeal(g); if (g.state === 'soak') this.finishBath(g);
      if (!g.bathed) g.misses.bath ??= g.who.plays ? '마당에서 놀 시간이 없었어요' : '탕에 들어갈 시간이 없었어요';
      if (!g.ate) g.misses.food ??= '저녁을 먹을 시간이 없었어요';
      if (g.bed) this.lie(g); else g.state = 'gone';
      g.wish = null; g.ordering = false;
    }
  }

  // ---------- moving ----------
  private step(g: Guest, dt: number) {
    if (g.state === 'gone' || g.state === 'bed') return;
    if (g.state === 'coming') { if (this.time >= g.who.arrives) { g.state = 'line'; g.target = -1; this.line.push(g); } return; }
    if (g.hop) {
      const h = g.hop, e = h.t = Math.min(1, h.t + dt / HOP);
      g.x = h.fx + (h.tx - h.fx) * e; g.z = h.fz + (h.tz - h.fz) * e; g.lift = h.fl + (h.tl - h.fl) * e + Math.sin(e * Math.PI) * 8;
      if (e < 1) return;
      g.lift = h.tl; g.pose = h.pose; g.hop = null; this.arrived(g);
    } else if (g.path.length) {
      let go = SPEED * dt;
      while (go > 0 && g.path.length) {
        const c = g.path[0], dx = cellX(c) + .5 + g.sx - g.x, dz = cellZ(c) + .5 + g.sz - g.z, far = Math.abs(dx) + Math.abs(dz);
        if (far > .05) g.dir = Math.abs(dx) > Math.abs(dz) ? dx > 0 ? 'se' : 'nw' : dz > 0 ? 'sw' : 'ne';
        if (far <= go) { g.x += dx; g.z += dz; go -= far; g.path.shift(); } else { g.x += dx / far * go; g.z += dz / far * go; go = 0; }
      }
      if (!g.path.length) { g.pose = 'stand'; this.arrived(g); }
    } else if (g.wait > 0) { g.wait -= dt; if (g.wait <= 0) this.arrived(g); } else if (g.state === 'free') this.look(g, dt);
  }
  private arrived(g: Guest) { const then = g.then; g.then = null; then?.(); }
  private cellOf(g: Guest) { const c = cell(Math.floor(g.x), Math.floor(g.z)); return this.survey.walk.free.has(c) ? c : g.target; }
  private walkTo(g: Guest, to: number, then: () => void) {
    const way = this.survey.walk.route(g.target < 0 ? VILLAGE : this.cellOf(g), to, g.seed);
    g.target = to; g.hop = null; g.wait = 0;
    if (way?.length) { g.path = way; g.pose = 'walk'; g.then = then; } else { g.path = []; g.pose = 'stand'; g.then = null; then(); }
  }
  private hopTo(g: Guest, x: number, z: number, lift: number, pose: Pose, then: () => void, during: Pose = 'stand') {
    this.face(g, { x, z }); g.hop = { fx: g.x, fz: g.z, fl: g.lift, tx: x, tz: z, tl: lift, t: 0, pose }; g.pose = during; g.then = then;
  }
  private pause(g: Guest, seconds: number, then: () => void) { g.wait = seconds; g.then = then; }
  private pop(g: Guest, icon: Pop['icon']) { this.pops.push({ icon, x: g.x, z: g.z, lift: g.lift }); }
  private face(g: Guest, to: { x: number; z: number }) { const dx = to.x - g.x, dz = to.z - g.z; g.dir = Math.abs(dx) > Math.abs(dz) ? dx > 0 ? 'se' : 'nw' : dz > 0 ? 'sw' : 'ne'; }

  // ---------- desk and room ----------
  private serveLine() {
    this.line.forEach((g, i) => {
      const slot = this.queue[Math.min(i < 8 ? i * 2 : 8 + i, this.queue.length - 1)];
      if (g.target !== slot && g.wait <= 0) this.walkTo(g, slot, () => { if (this.desk) this.face(g, spot(this.desk, 2.5, 1)); });
      else if (i === 0 && !g.path.length && g.wait <= 0 && !g.then) this.pause(g, KEY_TIME, () => {
        this.line.splice(this.line.indexOf(g), 1); this.pop(g, g.night ? 'key-room' : 'key-shoe');
        if (g.bed) this.toRoom(g); else this.release(g);
      });
    });
  }
  private toRoom(g: Guest) {
    const { room, i } = g.bed!; g.state = 'room';
    this.walkTo(g, this.survey.of.get(room.id)!.front!, () => {
      const p = spot(room, i ? 2.9 : 2.1, 4.3); g.within = room;
      this.hopTo(g, p.x, p.z, 10, 'stand', () => this.pause(g, UNPACK, () => this.outOf(g, room, () => this.release(g))));
    });
  }
  /** Back out to the tile in front of a facility. */
  private outOf(g: Guest, item: Item, then: () => void) {
    const c = this.survey.of.get(item.id)!.front!; g.target = c;
    this.hopTo(g, cellX(c) + .5 + g.sx, cellZ(c) + .5 + g.sz, 0, 'stand', () => { g.within = null; then(); });
  }
  private lie(g: Guest) {
    const { room, i } = g.bed!, p = spot(room, BEDS[i].u, BEDS[i].v);
    Object.assign(g, { x: p.x, z: p.z, lift: 17, pose: 'sleep', state: 'bed', within: room, path: [], hop: null, then: null, wait: 0, dir: 'se' });
  }

  // ---------- deciding ----------
  private release(g: Guest) { g.state = 'free'; g.freeFor = 0; g.bath = null; g.seat = -1; g.target = this.cellOf(g); if (g.who.plays) { this.play(g); return; } this.setWish(g); if (!this.evening || g.wish) this.stroll(g); }
  private setWish(g: Guest) {
    if (!g.bathed && this.time > LAST_BATH) { g.bathed = true; g.misses.bath = '탕에 들어갈 시간이 없었어요'; }
    g.wish = this.evening && !g.ate ? 'food' : !g.bathed ? 'bath' : null;
  }
  /** Waits somewhere roomy nearby instead of standing in a doorway. */
  private stroll(g: Guest) {
    const at = this.cellOf(g), used = new Set(this.guests.filter(o => o !== g && o.state === 'free').map(o => o.target));
    let best = -1, score = Infinity;
    for (let i = 0; i < 24; i++) {
      const c = this.lobby[Math.floor(this.rnd() * this.lobby.length)], off = Math.abs(Math.abs(cellX(c) - cellX(at)) + Math.abs(cellZ(c) - cellZ(at)) - 5);
      if (!used.has(c) && off < score) { best = c; score = off; }
    }
    if (best >= 0) this.walkTo(g, best, () => { g.dir = this.rnd() < .5 ? 'se' : 'sw'; });
  }
  private look(g: Guest, dt: number) {
    const before = g.wish; this.setWish(g);
    if (g.wish !== before) g.freeFor = 0;
    g.freeFor += dt;
    if (!g.wish) {
      if (!g.ate || (!this.evening && g.night)) return;                                    // waits for the evening meal, or for bedtime
      if (g.freeFor > 2) { if (g.bed) this.toBed(g); else this.leave(g); }
      return;
    }
    const patience = g.who.regular ? PATIENCE : g.wish === 'food' ? 2 + g.seed * 2.3 % 14 : 2.5;
    if (g.freeFor < patience) return;
    if (g.wish === 'bath') this.findBath(g, g.freeFor - patience); else this.eat(g);
  }
  private findBath(g: Guest, late: number) {
    const quiet = g.who.regular?.ask === 'alone', usable = this.baths.filter(b => b.usable), right = usable.filter(b => likes(g.who.want, heatOf(b.heat!)));
    const free = (list: Bath[]) => list.filter(b => b.seats.some(s => !s) && (!b.sign || quiet)).sort((a, b) => (quiet ? Number(b.sign) - Number(a.sign) : 0) || a.seats.filter(Boolean).length - b.seats.filter(Boolean).length);
    let pick: Bath | undefined = free(right)[0];
    if (pick && quiet && pick.seats.some(Boolean) && late < 14) return;                    // hopes for an empty one a little longer
    if (!pick && !right.length) { pick = free(usable)[0]; if (pick && late < 5) return; }  // no such bath here: takes what there is
    if (pick) this.bathe(g, pick);
    else if (!usable.length) { g.bathed = true; g.misses.bath = '들어갈 수 있는 탕이 없었어요'; this.pop(g, 'miss'); }
    else if (this.time > LAST_BATH - 3) { g.bathed = true; g.misses.bath = `${WANT_NAME[g.who.want]}에 빈자리가 없었어요`; this.pop(g, 'miss'); }
  }

  // ---------- bath ----------
  private bathe(g: Guest, bath: Bath) {
    this.drop(g);
    const open = bath.seats.map((s, i) => s ? -1 : i).filter(i => i >= 0);
    if (!open.length) return false;
    const i = open[Math.floor(this.rnd() * open.length)];
    bath.seats[i] = g; g.bath = bath; g.seat = i; g.state = 'going'; g.wish = 'bath';
    this.walkTo(g, bath.front, () => {
      const p = spot(bath.item, SOAKS[i].u, SOAKS[i].v); g.within = bath.item;
      this.hopTo(g, p.x, p.z, 19, 'soak', () => {
        g.state = 'soak'; g.wish = null; g.alone = true; g.dir = i % 2 ? 'sw' : 'se';
        this.pause(g, g.who.regular?.soak ?? 14 + g.seed % 5, () => { this.finishBath(g); this.outOf(g, bath.item, () => { bath.seats[i] = null; this.release(g); }); });
      });
    });
    return true;
  }
  private finishBath(g: Guest) {
    if (!g.bath || g.bathed) return;
    const heat = g.bath.heat!, ask = g.who.regular?.ask; g.bathed = true;
    if (likes(g.who.want, heatOf(heat))) { g.stars.bath = true; this.pop(g, 'star'); } else { g.misses.bath = `${WANT_NAME[g.who.want]}을 바랐는데 ${heat}도였어요`; this.pop(g, 'miss'); }
    if (ask === 'bath46') { if (heat === 46) { g.stars.ask = true; this.pop(g, 'star'); } else g.misses.ask = `들어간 탕은 ${heat}도였어요`; }
    if (ask === 'alone') { if (g.alone) { g.stars.ask = true; this.pop(g, 'star'); } else g.misses.ask = '다른 손님이 들어와서 북적였어요'; }
  }

  // ---------- the yard ----------
  /** Momo and Lulu never bathe: they chase each other around the snowman until dusk, which is their first star. */
  private play(g: Guest) {
    const STEPS = 8, first = g.who.cast === 'momo', point = (n: number) => { const a = (n % STEPS + (first ? 0 : .5)) / STEPS * Math.PI * 2; return [SNOWMAN.x + Math.cos(a) * 1.5, SNOWMAN.z + Math.sin(a) * 1.5] as const; };
    const run = (n: number) => {
      if (n && n % (STEPS * 3) === 0) { cheer(n, 2); return; }
      const [x, z] = point(n); this.hopTo(g, x, z, 0, 'stand', () => run(n + 1), 'walk');
    };
    /** After three laps: two jumps on the spot and a short rest. */
    const cheer = (n: number, left: number) => {
      const dir: Dir = first ? 'se' : 'sw';
      if (left) { this.hopTo(g, g.x, g.z, 0, 'stand', () => cheer(n, left - 1)); g.dir = dir; return; }
      if (!g.bathed) { g.bathed = true; g.stars.bath = true; this.pop(g, 'star'); }
      if (this.time > DAYTIME - 8) { this.hopTo(g, cellX(BESIDE_SNOWMAN) + .5 + g.sx, cellZ(BESIDE_SNOWMAN) + .5 + g.sz, 0, 'stand', () => this.leave(g)); return; }
      this.pause(g, 1.2 + this.rnd() * 2.5, () => { const [x, z] = point(n); this.hopTo(g, x, z, 0, 'stand', () => run(n + 1), 'walk'); });
    };
    g.state = 'going'; this.walkTo(g, BESIDE_SNOWMAN, () => { g.state = 'play'; run(0); });
  }

  // ---------- meal ----------
  private hungry(g: Guest, why: string) { g.ate = true; g.misses.food = why; if (g.who.regular?.ask === 'three') g.misses.ask = why; this.pop(g, 'miss'); }
  private eat(g: Guest) {
    const { kitchen, dining } = this;
    if (!kitchen || !dining) { this.hungry(g, kitchen ? '식사 자리로 가는 길이 없었어요' : '주방으로 가는 길이 없었어요'); return false; }
    if (this.soldOut) { this.hungry(g, '재료가 다 떨어졌어요'); return false; }
    this.drop(g);
    const open = this.cushions.map((s, i) => s ? -1 : i).filter(i => i >= 0);
    if (!open.length) return false;
    const i = open[Math.floor(this.rnd() * open.length)];
    this.cushions[i] = g; g.seat = i; g.state = 'going'; g.wish = 'food';
    this.walkTo(g, this.survey.of.get(dining.id)!.front!, () => {
      const c = CUSHIONS[i], p = spot(dining, c.u, c.v); g.within = dining;
      this.hopTo(g, p.x, p.z, 14, 'sit', () => {
        g.state = 'table'; g.wish = null; g.dir = facing(dining.turn, c.back);
        const done = () => this.outOf(g, dining, () => { this.cushions[i] = null; this.release(g); });
        const got = Math.min(g.who.portions, this.kitchenLeft); this.kitchenLeft -= got;
        if (!got) { this.hungry(g, '재료가 다 떨어졌어요'); this.pause(g, 2.5, done); return; }
        g.ordering = true;
        this.pause(g, COOK, () => { g.served = got; g.ordering = false; this.pause(g, g.who.regular?.eat ?? 8, () => { this.finishMeal(g); done(); }); });
      });
    });
    return true;
  }
  private finishMeal(g: Guest) {
    if (!g.served) return;
    g.ate = true; g.stars.food = true; this.pop(g, 'star');
    if (g.who.regular?.ask === 'three') { if (g.served >= 3) { g.stars.ask = true; this.pop(g, 'star'); } else g.misses.ask = `${g.served}인분밖에 남지 않았어요`; }
    g.served = 0;
  }

  // ---------- going home ----------
  private toBed(g: Guest) { g.state = 'leaving'; this.walkTo(g, this.survey.of.get(g.bed!.room.id)!.front!, () => this.lie(g)); }
  private leave(g: Guest) { g.state = 'leaving'; this.walkTo(g, VILLAGE, () => { g.state = 'gone'; }); }
  /** Gives up a place the guest was on the way to. */
  private drop(g: Guest) {
    if (g.bath && g.bath.seats[g.seat] === g) g.bath.seats[g.seat] = null;
    for (let i = 0; i < this.cushions.length; i++) if (this.cushions[i] === g) this.cushions[i] = null;
    g.bath = null; g.seat = -1;
  }

  // ---------- what the player does ----------
  /** Guests can be sent somewhere while they wait, or while they are still on their way. */
  canGuide(g: Guest) { return !g.hop && !g.within && (g.state === 'free' || g.state === 'going') && !!g.wish; }
  /** Why this guest cannot go there now, or null. */
  guideBlocked(g: Guest, item: Item): string | null {
    if (item.kind === 'tub') {
      const b = this.baths.find(x => x.item.id === item.id)!;
      return !b.usable ? b.why : g.bathed ? '이미 탕에 다녀왔어요' : b.seats.every(s => s && s !== g) ? '탕이 꽉 찼어요' : null;
    }
    if (item.kind === 'dining' || item.kind === 'kitchen') {
      if (g.ate) return g.who.eats ? '이미 저녁을 먹었어요' : '탕만 즐기는 손님이에요';
      if (!this.evening) return '식사는 저녁부터 할 수 있어요';
      if (!this.kitchen) return '주방으로 가는 길이 끊겼어요';
      if (!this.dining) return '식사 자리로 가는 길이 끊겼어요';
      if (this.soldOut) return '오늘은 재료가 다 떨어졌어요';
      return this.cushions.every(s => s && s !== g) ? '자리가 꽉 찼어요' : null;
    }
    return '탕이나 식사 자리로 안내할 수 있어요';
  }
  guide(g: Guest, item: Item): boolean {
    if (!this.canGuide(g) || this.guideBlocked(g, item)) return false;
    return item.kind === 'tub' ? this.bathe(g, this.baths.find(b => b.item.id === item.id)!) : this.eat(g);
  }
  results(): Result[] {
    return this.guests.map(g => ({
      guest: g, stars: Number(g.stars.bath) + Number(g.stars.food) + Number(g.stars.ask), most: g.who.regular ? 3 : g.who.eats ? 2 : 1,
      notes: [g.noBed ? '빈방이 없어서 묵지 못했어요' : '', g.misses.bath ?? '', g.misses.food ?? '', g.misses.ask ? `부탁: ${g.misses.ask}` : ''].filter(Boolean),
    }));
  }
}
/** Chapter 8: a night 40, a day visit 15, every star 10. */
export function earnings(results: readonly Result[]) {
  const nights = results.filter(r => r.guest.night).length, days = results.length - nights, stars = results.reduce((n, r) => n + r.stars, 0);
  return { nights, days, stars, total: nights * 40 + days * 15 + stars * 10 };
}
