import { Day, earnings, NEXT_STAGE, type Bath, type Guest, type Result } from './day';
import { FACILITIES, PRICE, sizeOf, type Item, type Kind, type Turn } from './facilities';
import { bookings, EVERYONE, likes, type Booking, type Regular } from './guests';
import { addBridge, addChannel, blockedBecause, bridgeBlocked, cannotTake, channelBlocked, copyInn, firstInn, History, lift, move, openPlot, place, putAway, survey, switchPlot, turned, type Inn, type Part, type Survey } from './inn';
import { cell } from './map';
import { heatOf } from './water';

export type Phase = 'edit' | 'day' | 'night';
/** What a click on the map does while building. */
export type Tool =
  | { kind: 'look' } | { kind: 'channel' } | { kind: 'bridge' } | { kind: 'lift' } | { kind: 'land' }
  /** Carrying a facility: a new one, or (with id) one that stands already. */
  | { kind: 'carry'; part: Kind; id?: number; turn: Turn; at: { x: number; z: number } | null };
export interface Settlement { results: Result[]; nights: number; days: number; stars: number; total: number; reached: boolean }
export interface Preview { why: string | null; heat: number | null; path: boolean; usable: boolean }

/** The whole test version without drawing: building in the morning, the running day, the settlement at night. */
export class Game {
  inn = firstInn(); survey: Survey = survey(this.inn); readonly history = new History();
  phase: Phase = 'edit'; date = 1; stars = 0; crowd = EVERYONE; booked: Booking[] = []; day: Day | null = null; settlement: Settlement | null = null;
  tool: Tool = { kind: 'look' };
  /** 0 paused, 1 normal, 3 fast. */
  speed = 1;
  /** The guest being shown the way. */
  guest: Guest | null = null;
  /** A facility with its menu open, and a plot with its menu open. */
  item: Item | null = null; plot: string | null = null;
  /** Asked once before opening with something missing. */
  asking = false;
  flash: { text: string; bad: boolean; until: number } | null = null;
  /** Counts changes of the inn, so drawings know when to start over. */
  version = 0;
  private stroke: Inn | null = null;
  constructor() { this.book(); }

  say(text: string, bad = true) { this.flash = { text, bad, until: performance.now() + 2600 }; }
  private book() { this.booked = bookings(this.date, this.crowd); }
  private changed() { this.survey = survey(this.inn); this.version++; this.item = this.item && (this.inn.items.find(i => i.id === this.item!.id) ?? null); }
  /** Runs one change and remembers the inn from before it. */
  private edit(change: () => boolean) {
    const before = copyInn(this.inn);
    if (!change()) return false;
    this.history.push(before); this.changed(); return true;
  }

  // ---------- building ----------
  use(tool: Tool) { if (this.phase !== 'edit') return; this.endStroke(); this.tool = tool; this.item = null; this.plot = null; this.flash = null; }
  build(part: Part) {
    const why = cannotTake(this.inn, part);
    if (why) { this.say(why); return; }
    this.use(part === 'channel' || part === 'bridge' ? { kind: part } : { kind: 'carry', part, turn: 0, at: null });
  }
  pick(item: Item) { this.use({ kind: 'carry', part: item.kind, id: item.id, turn: item.turn, at: { x: item.x, z: item.z } }); }
  rotate() {
    const t = this.tool;
    if (t.kind === 'carry') { const was = sizeOf(t.part, t.turn); t.turn = (t.turn + 1) % 4 as Turn; const now = sizeOf(t.part, t.turn); if (t.at) t.at = { x: t.at.x + Math.round((was.w - now.w) / 2), z: t.at.z + Math.round((was.d - now.d) / 2) }; return; }
    const item = this.item; if (!item || this.phase !== 'edit') return;
    const to = turned(this.inn, item.id);
    if (!to) { this.say('돌릴 자리가 모자라요'); return; }
    this.edit(() => move(this.inn, item.id, to));
  }
  /** Where a carried facility would stand with its middle on this tile. */
  carryTo(x: number, z: number) { const t = this.tool; if (t.kind !== 'carry') return; const s = sizeOf(t.part, t.turn); t.at = { x: x - Math.floor((s.w - 1) / 2), z: z - Math.floor((s.d - 1) / 2) }; }
  private previewKey = ''; private previewed: Preview | null = null;
  /** What the carried facility would be like here. */
  preview(): Preview | null {
    const t = this.tool; if (t.kind !== 'carry' || !t.at) return null;
    const key = `${this.version}|${t.part}|${t.id}|${t.turn}|${t.at.x},${t.at.z}`;
    if (key === this.previewKey) return this.previewed;
    const why = blockedBecause(this.inn, { kind: t.part, ...t.at, turn: t.turn }, t.id); this.previewKey = key;
    if (why) return this.previewed = { why, heat: null, path: false, usable: false };
    const trial = copyInn(this.inn); let id = t.id ?? -1;
    if (t.id === undefined) id = place(trial, { kind: t.part, ...t.at, turn: t.turn })?.id ?? -1; else move(trial, t.id, { ...t.at, turn: t.turn });
    const s = survey(trial).of.get(id);
    return this.previewed = { why: null, heat: s?.heat ?? null, path: !!s?.path, usable: !!s?.usable };
  }
  putDown() {
    const t = this.tool; if (t.kind !== 'carry' || !t.at) return;
    const at = t.at, why = blockedBecause(this.inn, { kind: t.part, ...at, turn: t.turn }, t.id);
    if (why) { this.say(why); return; }
    this.edit(() => t.id === undefined ? !!place(this.inn, { kind: t.part, ...at, turn: t.turn }) : move(this.inn, t.id, { ...at, turn: t.turn }));
    this.tool = { kind: 'look' };
  }
  putAway() { const item = this.item; if (item && this.edit(() => { putAway(this.inn, item.id); return true; })) { this.item = null; this.say(`${FACILITIES[item.kind].name}, 창고에 넣었어요. 다시 놓을 때는 공짜예요`, false); } }
  /** Channels and taking up work tile by tile under one stroke, which is one step to undo. */
  brush(x: number, z: number, first: boolean) {
    const t = this.tool.kind; if (t !== 'channel' && t !== 'lift' && t !== 'bridge') return;
    this.stroke ??= copyInn(this.inn);
    const part = t === 'lift' ? null : t, why = part === 'channel' ? channelBlocked(this.inn, x, z) : part === 'bridge' ? bridgeBlocked(this.inn, x, z) : null;
    if (part && !why && cannotTake(this.inn, part)) { this.say(cannotTake(this.inn, part)!); return; }
    const done = t === 'channel' ? addChannel(this.inn, x, z) : t === 'bridge' ? addBridge(this.inn, x, z) : lift(this.inn, x, z);
    if (done) this.changed(); else if (first) this.say(why ?? '걷어낼 물길이나 다리가 없어요');
  }
  endStroke() { const s = this.stroke; this.stroke = null; if (s && (s.channels.size !== this.inn.channels.size || s.bridges.size !== this.inn.bridges.size)) this.history.push(s); }
  undo(forward = false) {
    if (this.phase !== 'edit') return; this.endStroke();
    const inn = forward ? this.history.redo(this.inn) : this.history.undo(this.inn); if (!inn) return;
    this.inn = inn; this.item = null; this.plot = null; if (this.tool.kind === 'carry') this.tool = { kind: 'look' }; this.changed();
  }
  open(key: string, use: 'in' | 'yard') {
    if (this.inn.money < PRICE.plot) { this.say('송이가 모자라요'); return; }
    if (this.edit(() => openPlot(this.inn, key, use))) { this.plot = null; this.say(use === 'in' ? '여관 안이 넓어졌어요' : '마당이 넓어졌어요', false); }
  }
  switchUse(key: string) { if (this.edit(() => switchPlot(this.inn, key))) this.plot = null; }

  // ---------- the day ----------
  /** Opens the gate; with something missing it asks first. */
  openGate(sure = false) {
    if (this.phase !== 'edit') return;
    this.use({ kind: 'look' });
    if (!this.survey.canOpen) { this.say('접수대까지 가는 길이 있어야 문을 열 수 있어요'); return; }
    if (this.survey.warnings.length && !sure) { this.asking = true; return; }
    this.asking = false; this.history.clear(); this.day = new Day(this.inn, this.survey, this.booked, this.date * 31 + 5); this.phase = 'day'; this.speed ||= 1;
  }
  tick(seconds: number) {
    if (this.phase !== 'day' || !this.day || !this.speed) return;
    // Small steps keep fast time exactly like normal time.
    for (let left = Math.min(seconds, .25) * this.speed; left > 0 && !this.day.over; left -= 1 / 30) this.day.update(Math.min(left, 1 / 30));
    if (this.guest && (!this.day.canGuide(this.guest))) this.guest = null;
    if (this.day.over) this.settle();
  }
  /** For trying things out: the rest of the day at once. */
  skip() { if (!this.day || this.phase !== 'day') return; while (!this.day.over) this.day.update(1 / 20); this.day.pops.length = 0; this.settle(); }
  private settle() {
    const results = this.day!.results(), e = earnings(results), before = this.stars;
    this.stars += e.stars; this.inn.money += e.total; this.settlement = { results, ...e, reached: before < NEXT_STAGE && this.stars >= NEXT_STAGE };
    this.phase = 'night'; this.guest = null; this.item = null;
  }
  nextMorning() { if (this.phase !== 'night') return; this.date++; this.day = null; this.settlement = null; this.phase = 'edit'; this.tool = { kind: 'look' }; this.book(); this.changed(); }
  choose(g: Guest | null) {
    if (g && !this.day?.canGuide(g)) { this.say(g.state === 'soak' || g.state === 'table' ? '지금은 쉬는 중이에요' : '아직 안내할 수 없어요'); return; }
    this.guest = g; this.item = null; this.flash = null;
  }
  send(item: Item) {
    const g = this.guest; if (!g || !this.day) return;
    const why = this.day.guideBlocked(g, item);
    if (why) { this.say(why); return; }
    if (this.day.guide(g, item)) { this.guest = null; this.flash = null; }
  }
  bathOf(item: Item): Bath | undefined { return this.day?.baths.find(b => b.item.id === item.id); }

  /** Is the inn ready for this request? Shown on the guest's card. */
  ready(r: Regular): { ok: boolean; text: string } {
    const heats = this.inn.items.filter(i => i.kind === 'tub').map(i => this.survey.of.get(i.id)!).filter(s => s.usable).map(s => s.heat!);
    if (r.ask === 'bath46') return heats.includes(46) ? { ok: true, text: '46도 탕이 있어요' } : { ok: false, text: '46도 탕이 아직 없어요' };
    if (r.ask === 'alone') return heats.some(h => likes(r.want, heatOf(h))) ? { ok: true, text: '따뜻한 탕이 있어요' } : { ok: false, text: '40~43도 탕이 아직 없어요' };
    const left = this.day && this.phase === 'day' ? this.day.kitchenLeft : 7;
    return left >= 3 ? { ok: true, text: `재료가 ${left}인분 있어요` } : { ok: false, text: `재료가 ${left}인분뿐이에요` };
  }

  // ---------- for trying things out ----------
  setCrowd(n: number) { this.crowd = n; if (this.phase === 'edit') this.book(); }
  gift(n: number) { this.inn.money += n; this.history.clear(); }
  restart() { this.inn = firstInn(); this.history.clear(); Object.assign(this, { date: 1, stars: 0, phase: 'edit', day: null, settlement: null, guest: null, item: null, plot: null, asking: false, tool: { kind: 'look' } }); this.book(); this.changed(); }
  /** The tiles a bridge could go on, for the marks while that tool is in hand. */
  bridgeable() { return [...this.inn.channels].filter(c => !this.inn.bridges.has(c)); }
  channelAt(x: number, z: number) { return this.inn.channels.has(cell(x, z)); }
}
