import { LayoutEditor } from './editor';
import { PICNIC_RUG_ID, onPicnicRug } from './layout';
import { CATALOG, EQUIPMENT_SCALE, GARDEN, HALF, ZOOM, PROP_ART_BASE, SEAT_LIFT, SIGN, bridgeLift, cloneLayout, footprint, onFloor, type ItemKind, type Layout, type PlacedItem, type Point } from './layout';
import { paintPicnicRug } from './picnicRug';
import { friendRearSitArt } from './friendSittingArt';
import { PARK_PROPS, isParkProp, parkPropUrl, type ParkPropKind } from './parkProps';
import { naturalGroundDetails, naturalPaths, groundGrid } from './groundTexture';
import { loadGroundMaterials } from './groundMaterials';
import { SEESAW, seesawFrames, seesawFrame, seesawOffset } from './seesaw';
import { picnicTabletop, picnicGridArt, picnicRiderOffset, picnicBenchFront } from './picnicTable';
import { benchFrontArt, benchSeatShift } from './benchArt';
import { makeSwingArt, SWING, swingPose as swingArtPose, swingSeatShift, type SwingCell, type SwingArt, type SwingMotion } from './swingArt';
import { fountainFrames, fountainFrame } from './fountainWater';
import { drinkingWaterFrames, drinkingWaterFrame } from './drinkingWater';
import { LifeSimulation, type AvatarId, type EquipmentId, type Avatar, type Seat } from './simulation';
import { CharacterBubbles } from './characterBubbles';
import { Weather } from './weather';
import { paintPond, type Point3 } from './pondArt';
import { loadPondArt, paintPondSprite, paintPondFish, paintPondBanks } from './pondSprite';
import { waterBankArt, bridgeFrontArt } from './raisedWaterArt';
import { loadPixelAtlas } from './pixelAtlas';
import { project, unproject } from './isometric';
import { sceneOrder, walkerDepth } from './drawOrder';
import { scarletDirection } from './scarletDirections';
import { FRIEND_BODY, FRIEND_IDS, FRIEND_DIRECTIONS, FRIEND_SPEED, FriendWalkCycle, friendArt, type FriendId } from './friendBodyArt';
import { SCARLET2 as SCARLET_SD, SCARLET2_DIRECTIONS as SCARLET_SD_DIRECTIONS, SCARLET2_SPEED as SCARLET_SD_SPEED, Scarlet2WalkCycle as ScarletWalkCycle } from './scarlet2';
import { SCARLET2_SIT, scarlet2Sitting } from './scarlet2';
import { SNOW_WHITE, SNOW_WHITE_SIT } from './snowWhite';
import { STANDING, STANDING_ART, STANDING_IDS, StandingWalkCycles, WALKING_ART, WALKING_IDS, isStanding, type StandingId } from './standingFriends';
import { SCARLET_FISHING, isScarletFishing, fishingMarks, fishingBindingMarks, type FishingArt } from './scarletFishing';
import { DEFAULT_REGION, region, type RegionId } from './regions';
import { DEFAULT_SEASON, seasonGround, type SeasonId } from './seasons';

export type Selection = AvatarId | EquipmentId;
type Callbacks = { select(id: Selection): void; zoom(value: number): void; error(): void; notice(message: string): void; pet(id: AvatarId): void };
/** Two taps on the same friend within this many ms pat them. */
const DOUBLE_TAP_MS = 400;
type Sprite = { image: HTMLCanvasElement; width: number; height: number };
type Hit = { id: string; x: number; y: number; w: number; h: number; image?: HTMLCanvasElement; frame?: number };

/** Canvas-only presentation. Navigation, editor validation and saves stay renderer independent. */
export class PixelGarden {
  readonly life = new LifeSimulation(Math.random, { character: SCARLET_SD_SPEED, peach: FRIEND_SPEED, lilac: FRIEND_SPEED, snow: SCARLET_SD_SPEED, rapi: SCARLET_SD_SPEED, anis: SCARLET_SD_SPEED, neon: SCARLET_SD_SPEED });
  readonly editor = new LayoutEditor();
  scarletModel: 'loading' | 'ready' | 'fallback' = 'loading';
  selectedAvatar: AvatarId = 'character';
  selection: Selection = 'character';
  private canvas = document.createElement('canvas');
  private ctx: CanvasRenderingContext2D;
  private bubbles: CharacterBubbles;
  readonly weather: Weather;
  private resizeObserver: ResizeObserver;
  private walkCycle = new ScarletWalkCycle();
  private snowWalkCycle = new ScarletWalkCycle();
  private standingWalks = new StandingWalkCycles();
  private friendCycles = { peach: new FriendWalkCycle(), lilac: new FriendWalkCycle() };
  private friendArt = new Map<FriendId, Map<'se' | 'ne', { idle: HTMLImageElement; walk: HTMLImageElement }>>();
  private approvedArt = new Map<'se' | 'ne', { idle: HTMLImageElement; walk: HTMLImageElement; sit: HTMLImageElement }>();
  private snowArt = new Map<'se' | 'ne', { idle: HTMLImageElement; walk: HTMLImageElement; sit: HTMLImageElement }>();
  /** Standing drawings of the friends who have no sitting drawings yet, and the walks of those who have one (standingFriends.ts). */
  private standingArt = new Map<StandingId, Map<'se' | 'ne', HTMLImageElement>>();
  private walkingArt = new Map<StandingId, Map<'se' | 'ne', HTMLImageElement>>();
  private fishingArt = new Map<'se'|'ne',HTMLImageElement>();
  private friendsSit?: { se: HTMLCanvasElement; sw: HTMLCanvasElement };
  private friendsSitRear = new Map<FriendId, HTMLImageElement>();
  private props: Sprite[] = [];
  private parkProps = new Map<ParkPropKind, Sprite>();
  private seesawArt: HTMLCanvasElement[] = [];
  private picnicTop?: HTMLCanvasElement;
  private picnicFront?: HTMLCanvasElement;
  private benchFronts: HTMLCanvasElement[] = [];
  private swingArt = new Map<SwingCell, SwingArt>();
  private swingMotion = new Map<string, SwingMotion>();
  private fountainArt: HTMLCanvasElement[] = [];
  private drinkingArt: HTMLCanvasElement[] = [];
  private streamBanks?: HTMLCanvasElement;
  private bridgeFront?: HTMLCanvasElement;
  private hits: Hit[] = [];
  zoom = 1;
  private pan = { x: 0, y: 0 };
  /** Which region's ground colours are drawn (regions.ts). */
  region: RegionId = DEFAULT_REGION;
  season: SeasonId = DEFAULT_SEASON;
  /** The ground colours for the current region and season. */
  get groundTheme() { return seasonGround(region(this.region).ground, this.season); }
  private frame = 0;
  private last = performance.now();
  private disposed = false;
  focus: AvatarId | null = null;
  private drag: { x: number; y: number; sx: number; sy: number; moved: boolean; id: number } | null = null;
  private reduced = matchMedia('(prefers-reduced-motion: reduce)');

  constructor(private host: HTMLElement, private callbacks: Callbacks, private fishingProfile:FishingArt=SCARLET_FISHING) {
    const ctx = this.canvas.getContext('2d'); if (!ctx) throw new Error('Canvas 2D unavailable'); this.ctx = ctx;
    this.canvas.setAttribute('aria-label', '도트 놀이터');
    host.append(this.canvas);
    this.bubbles = new CharacterBubbles(host);
    this.weather = new Weather(host);
    this.resizeObserver = new ResizeObserver(() => this.resize()); this.resizeObserver.observe(host);
    this.canvas.addEventListener('pointerdown', this.pointerDown);
    this.canvas.addEventListener('pointermove', this.pointerMove);
    this.canvas.addEventListener('pointerup', this.pointerUp);
    this.canvas.addEventListener('pointercancel', this.pointerCancel);
    this.canvas.addEventListener('wheel', this.wheel, { passive: false });
    this.canvas.addEventListener('contextmenu', this.contextMenu);
    this.resize(); this.reset(); this.animate();
    void this.loadArt();
  }
  private async loadArt() {
    try {
      await Promise.all([loadGroundMaterials(), loadPondArt()]);
      const park = await Promise.all((Object.keys(PARK_PROPS) as ParkPropKind[]).map(async kind => {
        const image = await this.loadImage(parkPropUrl(kind));
        const canvas = document.createElement('canvas'); canvas.width = canvas.height = 128;
        canvas.getContext('2d')!.drawImage(image, 0, 0, 128, 128);
        const data = canvas.getContext('2d')!.getImageData(0, 0, 128, 128).data;
        let left = 128, right = 0;
        for (let y = 0; y < 128; y++) for (let x = 0; x < 128; x++) if (data[(y * 128 + x) * 4 + 3] >= 180) { left = Math.min(left, x); right = Math.max(right, x); }
        if (kind === 'picnicTable') this.picnicTop = picnicGridArt(picnicTabletop(canvas));
        if (kind === 'picnicTable') this.picnicFront = picnicBenchFront(picnicGridArt(canvas));
        return [kind, { image: kind === 'picnicTable' ? picnicGridArt(canvas) : canvas, width: right - left + 1, height: 124 }] as const;
      }));
      if (this.disposed) return;
      park.forEach(([kind, art]) => this.parkProps.set(kind, art));
      this.seesawArt = seesawFrames(this.parkProps.get('seesaw')!.image);
      this.fountainArt = fountainFrames(this.parkProps.get('fountain')!.image);
      this.drinkingArt = drinkingWaterFrames(this.parkProps.get('drinkingFountain')!.image);
      this.streamBanks = waterBankArt(this.parkProps.get('stream')!.image);
      this.bridgeFront = bridgeFrontArt(this.parkProps.get('bridge')!.image);
      const [friends, friendsSw, image, approved, dressed, rearSit, snow, standing, walking] = await Promise.all([
        loadPixelAtlas('sprites/garden/garden-friends-sit-v1.png'), loadPixelAtlas('sprites/garden/garden-friends-sit-sw-v1.png'), this.loadImage('sprites/garden/playground-props-v1.png'),
        Promise.all((['se', 'ne'] as const).map(async source => {
          const art = SCARLET_SD.sources[source];
          const [idle, walk, sit] = await Promise.all([this.loadImage(art.idle), this.loadImage(art.walk), this.loadImage(art.sit)]);
          return [source, { idle, walk, sit }] as const;
        })),
        Promise.all(FRIEND_IDS.map(async id => {
          const sources = await Promise.all((['se', 'ne'] as const).map(async source => {
            const art = friendArt(id, source);
            const [idle, walk] = await Promise.all([this.loadImage(art.idle), this.loadImage(art.walk)]);
            return [source, { idle, walk }] as const;
          }));
          return [id, new Map(sources)] as const;
        })),
        Promise.all(FRIEND_IDS.map(async id => [id, await this.loadImage(friendRearSitArt(id))] as const)),
        Promise.all((['se', 'ne'] as const).map(async source => {
          const art = SNOW_WHITE.sources[source];
          const [idle, walk, sit] = await Promise.all([this.loadImage(art.idle), this.loadImage(art.walk), this.loadImage(art.sit)]);
          return [source, { idle, walk, sit }] as const;
        })),
        Promise.all(STANDING_IDS.map(async id => [id, new Map(await Promise.all((['se', 'ne'] as const).map(async source => [source, await this.loadImage(STANDING_ART[id][source])] as const)))] as const)),
        Promise.all(WALKING_IDS.map(async id => [id, new Map(await Promise.all((['se', 'ne'] as const).map(async source => [source, await this.loadImage(WALKING_ART[id]![source])] as const)))] as const)),
      ]);
      if (this.disposed) return;
      approved.forEach(([source, art]) => this.approvedArt.set(source, art));
      snow.forEach(([source, art]) => this.snowArt.set(source, art));
      standing.forEach(([id, art]) => this.standingArt.set(id, art));
      walking.forEach(([id, art]) => this.walkingArt.set(id, art));
      dressed.forEach(([id, sources]) => this.friendArt.set(id, sources));
      this.friendsSit = { se: friends, sw: friendsSw };
      rearSit.forEach(([id, art]) => this.friendsSitRear.set(id, art));
      // Trim each independent cell, retaining alpha for both drawing and selection.
      const w = image.naturalWidth / 4, h = image.naturalHeight / 2;
      for (let n = 0; n < 8; n++) {
        const cell = document.createElement('canvas'); cell.width = Math.ceil(w); cell.height = Math.ceil(h);
        const c = cell.getContext('2d')!; c.drawImage(image, n % 4 * w, Math.floor(n / 4) * h, w, h, 0, 0, w, h);
        const pixels = c.getImageData(0, 0, cell.width, cell.height);
        let left = cell.width, top = cell.height, right = 0, bottom = 0;
        for (let y = 0; y < cell.height; y++) for (let x = 0; x < cell.width; x++) {
          const i = (y * cell.width + x) * 4;
          if (pixels.data[i + 3] < 180) pixels.data[i + 3] = 0;
          else { left = Math.min(left, x); right = Math.max(right, x); top = Math.min(top, y); bottom = Math.max(bottom, y); }
        }
        c.putImageData(pixels, 0, 0);
        const trimmed = document.createElement('canvas'); trimmed.width = 128; trimmed.height = 128;
        const tc = trimmed.getContext('2d')!; tc.imageSmoothingEnabled = false;
        const sw = right - left + 1, sh = bottom - top + 1, scale = 124 / Math.max(sw, sh);
        const dw = Math.round(sw * scale), dh = Math.round(sh * scale);
        tc.drawImage(cell, left, top, sw, sh, (128 - dw) / 2, 128 - dh, dw, dh);
        this.props.push({ image: trimmed, width: dw, height: dh });
        if (n < 2) this.benchFronts[n] = benchFrontArt(trimmed, n as 0 | 1);
      }
      this.swingArt = makeSwingArt(await this.loadImage('sprites/garden/playground-swing-v1.png'));
      await Promise.all((['se','ne'] as const).map(async d=>this.fishingArt.set(d,await this.loadImage(this.fishingProfile.sources[d]))));
      this.scarletModel = 'ready'; this.callbacks.notice('도트 놀이터에 오신 걸 환영해요. 바닥을 눌러 걸어보세요.');
    } catch (error) { this.scarletModel = 'fallback'; this.callbacks.error(); console.error('Pixel art load failed', error); }
  }
  private async loadImage(path: string) { const image = new Image(); image.src = `${import.meta.env.BASE_URL}${path}`; await image.decode(); return image; }
  private resize() {
    // A logical pixel is two screen pixels; nearest-neighbour CSS preserves crisp edges.
    this.canvas.width = Math.max(160, Math.round(this.host.clientWidth / 2));
    this.canvas.height = Math.max(160, Math.round(this.host.clientHeight / 2));
    this.ctx.imageSmoothingEnabled = false;
  }
  private get unit() { return Math.min(this.canvas.width / (2 * GARDEN + 3), this.canvas.height / (GARDEN * 1.5)) * this.zoom; }
  private get origin() {
    const a = this.focus && this.life.avatars.get(this.focus);
    const p = a ? project(a, this.unit) : { x: 0, y: 0 };
    return { x: this.canvas.width / 2 + this.pan.x - p.x, y: this.canvas.height * .56 + this.pan.y - p.y };
  }
  private screen(p: Point) { const q = project(p, this.unit), o = this.origin; return { x: Math.round(q.x + o.x), y: Math.round(q.y + o.y) }; }
  private ground(x: number, y: number) { const o = this.origin; return unproject(x - o.x, y - o.y, this.unit); }
  private polygon(points: { x: number; y: number }[], color: string, outline?: string) {
    const c = this.ctx; c.beginPath(); points.forEach((p, i) => i ? c.lineTo(Math.round(p.x), Math.round(p.y)) : c.moveTo(Math.round(p.x), Math.round(p.y))); c.closePath();
    c.fillStyle = color; c.fill(); if (outline) { c.strokeStyle = outline; c.lineWidth = 1; c.stroke(); }
  }
  /** A polygon of ground points with height (tiles), for the pond's banks, water and stones. */
  private polygon3(pts: Point3[], color: string, line?: string) { this.polygon(pts.map(p => { const s = this.screen(p); return { x: s.x, y: s.y - p.h * this.unit }; }), color, line); }
  private tile(p: Point, w: number, d: number, color: string, line?: string) {
    const points = [[-w / 2, -d / 2], [w / 2, -d / 2], [w / 2, d / 2], [-w / 2, d / 2]].map(([x, z]) => this.screen({ x: p.x + x, z: p.z + z }));
    this.polygon(points, color, line);
  }
  private drawGround(items: PlacedItem[]) {
    const c = this.ctx, g = this.groundTheme;
    const corners = [{ x: -HALF, z: -HALF }, { x: HALF, z: -HALF }, { x: HALF, z: HALF }, { x: -HALF, z: HALF }].map(p => this.screen(p));
    for (const [a, b, color] of [[corners[1], corners[2], g.edges[0]], [corners[2], corners[3], g.edges[1]]] as const)
      this.polygon([a, b, { x: b.x, y: b.y + 9 }, { x: a.x, y: a.y + 9 }], color, g.edgeLine);
    this.tile({ x: 0, z: 0 }, GARDEN, GARDEN, g.tiles[0]);
    naturalGroundDetails(c, g, p => this.screen(p), items, this.unit, this.region === 'garden');
    naturalPaths(c, g, p => this.screen(p), items, this.unit, this.region === 'garden');
    if (this.editor.active) groundGrid(c, g, p => this.screen(p));
    for (const item of items.filter(i => i.kind === 'pond')) this.paintLake(item);
    for (const item of items.filter(i => i.kind === 'stream')) this.drawItem(item);
    // Match the two fixed navigation obstacles: a picnic rug and a garden sign.
    paintPicnicRug(c, p => this.screen(p), this.unit);
    const sign = this.screen(SIGN);
    c.fillStyle = '#766454'; c.fillRect(sign.x - 1, sign.y - 14, 2, 14); c.fillStyle = '#f8e8bd'; c.fillRect(sign.x - 9, sign.y - 20, 18, 9); c.fillStyle = '#b6b989'; c.fillRect(sign.x - 6, sign.y - 17, 10, 2);
  }
  private paintLake(item: PlacedItem) {
    if (!paintPondSprite(this.ctx, item, p => this.screen(p), this.unit)) paintPond(item, (pts, color, line) => this.polygon3(pts, color, line));
    paintPondFish(this.ctx, item, p => this.screen(p), this.unit, this.last / 1000, this.reduced.matches || this.editor.active);
  }
  private drawItem(item: PlacedItem, ghost = false) {
    const c = this.ctx, p = this.screen(item), unit = this.unit;
    const odd = item.turn % 2;
    const index = item.kind === 'bench' ? 1 - odd : item.kind === 'swing' ? 3 - odd : item.kind === 'tree' ? 4 : item.kind === 'flower' ? 5 : 6 + odd;
    const kind = item.kind, park = isParkProp(kind);
    const swing = item.kind === 'swing' && !ghost ? this.swingArt.get(index as SwingCell) : undefined;
    const art = park ? this.parkProps.get(kind) : swing ? { image: swing.back, width: swing.width, height: 124 } : this.props[index]; if (!art) return;
    const width = (park ? PARK_PROPS[kind].width : ({ bench: 5.4 * EQUIPMENT_SCALE.bench, swing: 6.1 * EQUIPMENT_SCALE.swing, tree: 3.9, flower: 3, fence: 3, path: 1, pond: 5 })[kind]) * unit;
    const size = Math.round(width * 128 / art.width), x = Math.round(p.x - size / 2), y = Math.round(p.y - size + unit * PROP_ART_BASE[item.kind]);
    if (ghost) c.globalAlpha = .65;
    c.save();
    const flip = park ? item.turn % 2 === 1 : item.turn >= 2;
    if (flip) { c.translate(p.x * 2, 0); c.scale(-1, 1); }
    const frame = item.kind === 'seesaw' && !ghost ? this.seesawArt[SEESAW.poses + seesawFrame(this.life.seesawTilt(item.id), this.reduced.matches || this.editor.active)] : undefined;
    if (frame) { const pad = size * SEESAW.pad / 128; c.drawImage(frame, x - pad, y - pad, size + pad * 2, size + pad * 2); }
    else if (item.kind === 'fountain' && !ghost && this.fountainArt.length) c.drawImage(this.fountainArt[fountainFrame(this.last / 1000, this.reduced.matches || this.editor.active)], x, y, size, size);
    else if (item.kind === 'drinkingFountain' && !ghost && this.drinkingArt.length) c.drawImage(this.drinkingArt[drinkingWaterFrame(this.last / 1000, this.reduced.matches || this.editor.active)], x, y, size, size);
    else c.drawImage(art.image, x, y, size, size);
    c.restore(); c.globalAlpha = 1;
    if (!ghost) this.hits.push({ id: item.id, x, y, w: size, h: size, image: art.image, frame: flip ? -1 : undefined });
    if (ghost || (this.editor.active && this.editor.selected === item.id)) {
      const f = footprint(item); c.globalAlpha = .45; this.tile(item, f.w, f.d, ghost && this.editor.error ? '#d07880' : '#fff4bc', '#66547b'); c.globalAlpha = 1;
    }
  }
  private swingPose(item: PlacedItem) {
    const art = this.swingArt.get((3 - item.turn % 2) as SwingCell)!;
    return swingArtPose(art, item.turn, this.reduced.matches || this.editor.active ? undefined : this.swingMotion.get(item.id), this.unit);
  }
  private drawSwingLayer(item: PlacedItem, layer: 'hang' | 'ropes' | 'bar' | 'near') {
    const art = this.swingArt.get((3 - item.turn % 2) as SwingCell); if (!art) return;
    const pose = this.swingPose(item), padded = layer === 'hang' || layer === 'ropes';
    const source = layer === 'hang' ? art.hang[pose.frame] : layer === 'ropes' ? art.ropes[pose.frame] : art[layer];
    const c = this.ctx, p = this.screen(item), size = Math.round(6.1 * EQUIPMENT_SCALE.swing * this.unit * 128 / art.width), pad = padded ? size * SWING.pad / 128 : 0;
    const x = Math.round(p.x - size / 2) - pad, y = Math.round(p.y - size + this.unit * PROP_ART_BASE.swing) - pad, drawn = size + pad * 2, flip = item.turn >= 2;
    c.save(); if (flip) { c.translate(p.x * 2, 0); c.scale(-1, 1); }
    c.drawImage(source, x, y, drawn, drawn); c.restore();
    this.hits.push({ id: item.id, x, y, w: drawn, h: drawn, image: source, frame: flip ? -1 : undefined });
  }
  private drawBenchFront(item: PlacedItem) {
    const index = 1 - item.turn % 2, art = this.props[index], source = this.benchFronts[index]; if (!art || !source) return;
    const c = this.ctx, p = this.screen(item), size = Math.round(5.4 * EQUIPMENT_SCALE.bench * this.unit * 128 / art.width);
    const x = Math.round(p.x - size / 2), y = Math.round(p.y - size + this.unit * PROP_ART_BASE.bench), flip = item.turn >= 2;
    c.save(); if (flip) { c.translate(p.x * 2, 0); c.scale(-1, 1); }
    c.drawImage(source, x, y, size, size); c.restore();
    this.hits.push({ id: item.id, x, y, w: size, h: size, image: source, frame: flip ? -1 : undefined });
  }
  private drawPicnicTop(item: PlacedItem, front=false) {
    const art = this.parkProps.get('picnicTable'),source=front?this.picnicFront:this.picnicTop; if (!art || !source) return;
    const c = this.ctx, p = this.screen(item), size = Math.round(PARK_PROPS.picnicTable.width * this.unit * 128 / art.width);
    const x = Math.round(p.x - size / 2), y = Math.round(p.y - size + this.unit * PROP_ART_BASE.picnicTable), flip = !!(item.turn % 2);
    c.save(); if (flip) { c.translate(p.x * 2, 0); c.scale(-1, 1); }
    c.drawImage(source, x, y, size, size); c.restore();
    this.hits.push({ id: item.id, x, y, w: size, h: size, image: source, frame: flip ? -1 : undefined });
  }
  private drawRaisedWater(item: PlacedItem) {
    if (item.kind === 'pond') { paintPondBanks(this.ctx, item, p => this.screen(p), this.unit); return; }
    const kind = item.kind as 'bridge' | 'stream', art = this.parkProps.get(kind), source = kind === 'bridge' ? this.bridgeFront : this.streamBanks;
    if (!art || !source) return;
    const c = this.ctx, p = this.screen(item), size = Math.round(PARK_PROPS[kind].width * this.unit * 128 / art.width);
    c.save(); if (item.turn % 2) { c.translate(p.x * 2, 0); c.scale(-1, 1); }
    c.drawImage(source, Math.round(p.x - size / 2), Math.round(p.y - size + this.unit * PROP_ART_BASE[kind]), size, size); c.restore();
  }
  private drawAvatar(a: Avatar) {
    const c = this.ctx, p = this.screen(a), u = this.unit, seat = this.life.seatOf(a);
    const seated = seat && ['boarding', 'seated', 'swinging', 'leaving'].includes(a.phase) ? a.progress : 0;
    const moving = a.phase === 'walking', still = this.reduced.matches;
    const turn = seat ? this.life.layout.find(i => i.id === seat.equipment)?.turn ?? 0 : 0;
    if (seat?.kind === 'bench') p.x += benchSeatShift(turn, seated) * u;
    const equipment = seat?.kind === 'swing' && this.life.layout.find(i => i.id === seat.equipment);
    const swing = equipment && seated && this.swingArt.size ? this.swingPose(equipment) : { x: 0, y: 0 };
    if (seat?.kind === 'swing') p.x += swing.x + swingSeatShift(turn, seated) * u;
    const facing = seat?.kind === 'seesaw' || seat?.kind === 'picnicTable' || seat?.kind === 'picnicRug' ? scarletDirection(seat.yaw) : turn === 0 || turn === 3 ? 'sw' : 'se';
    const standingOnSeat = (a.phase === 'boarding' || a.phase === 'leaving') && seated < .45;
    // Scarlet2 and Snow White share the 128px canvas, the walking speed and the chair sitting rules. Rapi, Anis and
    // Neon share the canvas too but have no sitting drawings (standingFriends.ts): lifted onto seats standing.
    const standing = isStanding(a.id), tall = a.id === 'character' || a.id === 'snow' || standing;
    const scarletSit = tall && !standing && scarlet2Sitting(seat?.kind, seated, a.phase);
    const drawnSit = scarletSit || (!tall && !!this.friendsSit && seated > 0 && !standingOnSeat);
    const chairTransition = tall && !standing && !!seat && seat.kind !== 'picnicRug';
    const lift = drawnSit ? seated * SEAT_LIFT.drawn[seat!.kind] : (!tall || chairTransition) && standingOnSeat ? 0 : seated * SEAT_LIFT.standing[seat?.kind ?? 'bench'];
    const seesaw = seat?.kind === 'seesaw' && seated ? seesawOffset(seat.side!, seesawFrame(this.life.seesawTilt(seat.equipment), still)) * u * seated : 0;
    const sitOrigin = a.id === 'snow' ? SNOW_WHITE_SIT.originY : SCARLET2_SIT.originY;
    const tableItem = seat?.kind === 'picnicTable' && this.life.layout.find(i => i.id === seat.equipment);
    const table = tableItem && seat && drawnSit ? picnicRiderOffset(tableItem,seat,
      {character:a.id,facing,frameSize:tall?128:96,worldSize:tall?SCARLET_SD.worldSize:FRIEND_BODY.worldSize,originY:tall?sitOrigin:.97},seated,this.parkProps.get('picnicTable')?.width,SEAT_LIFT.drawn.picnicTable) : {x:0,y:0};
    p.x += table.x * u;
    const base = p.y - u * (lift + bridgeLift(a, this.life.layout)) + swing.y + seesaw + table.y * u;
    if (this.selectedAvatar === a.id) { c.strokeStyle = '#fff4bd'; c.lineWidth = 1; c.beginPath(); c.ellipse(p.x, p.y, u * .7, u * .32, 0, 0, Math.PI * 2); c.stroke(); }
    const size = Math.round(u * (tall ? SCARLET_SD.worldSize : FRIEND_BODY.worldSize)), x = Math.round(p.x - size / 2), y = Math.round(base - size * (tall ? scarletSit ? sitOrigin : SCARLET_SD.originY : drawnSit ? .97 : FRIEND_BODY.originY));
    if (standing && this.standingArt.has(a.id as StandingId)) {
      const { source, flipX } = SCARLET_SD_DIRECTIONS[seated ? facing : scarletDirection(a.yaw)];
      c.save(); c.translate(x + (flipX ? size : 0), y); c.scale(flipX ? -1 : 1, 1);
      const step = moving && !still ? this.standingWalks.frame(a.id as StandingId) : null;
      if (step !== null) c.drawImage(this.walkingArt.get(a.id as StandingId)!.get(source)!, step * STANDING.frameSize, 0, STANDING.frameSize, STANDING.frameSize, 0, 0, size, size);
      else c.drawImage(this.standingArt.get(a.id as StandingId)!.get(source)!, 0, 0, size, size);
      c.restore();
    } else if (tall && !standing && (a.id === 'snow' ? this.snowArt.size : this.approvedArt.size)) {
      const { source, flipX } = SCARLET_SD_DIRECTIONS[seated ? facing : scarletDirection(a.yaw)];
      const art = a.id === 'snow' ? this.snowArt.get(source)! : this.approvedArt.get(source)!, cycle = a.id === 'snow' ? this.snowWalkCycle : this.walkCycle;
      c.save(); c.translate(x + (flipX ? size : 0), y); c.scale(flipX ? -1 : 1, 1);
      if (isScarletFishing(a) && this.fishingArt.has(source)) c.drawImage(this.fishingArt.get(source)!,0,0,size,size);
      else if (scarletSit) c.drawImage(art.sit, 0, 0, size, size);
      else if (moving && !still) c.drawImage(art.walk, cycle.frame * SCARLET_SD.frameSize, 0, SCARLET_SD.frameSize, SCARLET_SD.frameSize, 0, 0, size, size);
      else c.drawImage(art.idle, 0, 0, size, size);
      c.restore();
    } else if (drawnSit && !tall) {
      const frame = a.id === 'peach' ? 0 : 4;
      if (facing === 'ne' || facing === 'nw') {
        c.save(); c.translate(x + (facing === 'nw' ? size : 0), y); c.scale(facing === 'nw' ? -1 : 1, 1);
        c.drawImage(this.friendsSitRear.get(a.id as FriendId)!, 0, 0, size, size); c.restore();
      } else c.drawImage(this.friendsSit![facing], 0, frame / 4 * 96, 96, 96, x, y, size, size);
    } else if (!tall && this.friendArt.has(a.id as FriendId)) {
      const { source, flipX } = FRIEND_DIRECTIONS[seated ? facing : scarletDirection(a.yaw)], id = a.id as FriendId;
      const art = this.friendArt.get(id)!.get(source)!;
      c.save(); c.translate(x + (flipX ? size : 0), y); c.scale(flipX ? -1 : 1, 1);
      if (moving && !still) c.drawImage(art.walk, this.friendCycles[id].frame * 96, 0, 96, 96, 0, 0, size, size);
      else c.drawImage(art.idle, 0, 0, size, size);
      c.restore();
    } else {
      // Original placeholder friends, drawn on the same logical pixel grid.
      c.save(); c.translate(p.x, Math.round(base));
      const scale = Math.max(1, Math.round(u / 10)); c.scale(scale, scale);
      const peach = a.id === 'peach', bob = moving && !still ? Math.floor(Math.sin(this.life.time * 12) * 1.2) : 0;
      c.translate(0, bob);
      const rect = (x: number, y: number, w: number, h: number, color: string) => { c.fillStyle = color; c.fillRect(x, y, w, h); };
      rect(-5, -28, 11, 3, '#58465e'); rect(-8, -25, 16, 13, '#58465e'); rect(-7, -25, 14, 11, peach ? '#b27d68' : '#a496bd');
      rect(-5, -21, 12, 9, '#ffe2bf'); rect(-6, -24, 11, 5, peach ? '#be8e73' : '#b3a3cf');
      rect(0, -19, 2, 3, '#58465e'); rect(5, -18, 1, 2, '#58465e'); rect(3, -14, 2, 1, '#cd8e87');
      rect(-5, -12, 12, 9, '#58465e'); rect(-4, -12, 10, 8, peach ? '#ecb5a4' : '#c4b1df'); rect(-2, -11, 5, 4, '#fff1d2');
      rect(-5, -3, 4, 3, '#77616a'); rect(3, -3 + bob, 4, 3, '#77616a');
      rect(-7, -12, 3, 6, '#ffe2bf'); rect(6, -12, 3, 6, '#ffe2bf');
      rect(-5, -26, 4, 3, peach ? '#f9d68f' : '#e6d8a3'); c.restore();
    }
    for(const mark of fishingBindingMarks(a,q=>this.screen(q),u,this.fishingProfile)){
      c.fillStyle=mark.color;c.fillRect(mark.x,mark.y,mark.w,mark.h);
    }
    this.hits.push({ id: a.id, x: p.x - size * .28, y: base - size * .8, w: size * .56, h: size * .8 });
    this.bubbles.update(a, this.life.time, p.x * this.host.clientWidth / this.canvas.width,
      y * this.host.clientHeight / this.canvas.height, seated ? seat?.kind : undefined);
  }
  private animate = () => {
    if (this.disposed) return;
    const now = performance.now(), dt = Math.min(.1, (now - this.last) / 1000); this.last = now;
    if (!document.hidden) {
      const before = this.life.avatars.get('character')!, previous = { x: before.x, z: before.z };
      const snow = this.life.avatars.get('snow')!, snowBefore = { x: snow.x, z: snow.z };
      const previousFriends = FRIEND_IDS.map(id => { const a = this.life.avatars.get(id)!; return { id, x: a.x, z: a.z }; });
      if (!this.editor.active) this.life.update(dt);
      const swingIds = new Set<string>();
      for (const item of this.life.layout) if (item.kind === 'swing') {
        swingIds.add(item.id);
        const m = this.swingMotion.get(item.id) ?? { phase: 0, amp: 0 };
        const riding = [...this.life.avatars.values()].some(a => a.phase === 'swinging' && this.life.seatOf(a)?.equipment === item.id);
        m.amp = this.reduced.matches ? 0 : riding && !this.editor.active ? Math.min(1, m.amp + dt / 1.5) : Math.max(0, m.amp - dt / .6);
        m.phase = m.amp ? m.phase + dt * Math.PI * 2 / SWING.period : 0;
        this.swingMotion.set(item.id, m);
      }
      for (const id of this.swingMotion.keys()) if (!swingIds.has(id)) this.swingMotion.delete(id);
      const scarlet = this.life.avatars.get('character')!;
      this.walkCycle.advance(Math.hypot(scarlet.x - previous.x, scarlet.z - previous.z), !this.editor.active && scarlet.phase === 'walking');
      this.snowWalkCycle.advance(Math.hypot(snow.x - snowBefore.x, snow.z - snowBefore.z), !this.editor.active && snow.phase === 'walking');
      this.standingWalks.advance(this.life.avatars, this.editor.active);
      for (const before of previousFriends) {
        const a = this.life.avatars.get(before.id)!;
        this.friendCycles[before.id].advance(Math.hypot(a.x - before.x, a.z - before.z), !this.editor.active && a.phase === 'walking');
      }
      this.bubbles.begin(this.host.clientWidth, this.host.clientHeight, this.editor.active, this.unit * this.host.clientWidth / this.canvas.width);
      this.weather.frame(this.host.clientWidth, this.host.clientHeight, this.editor.active, this.unit * this.host.clientWidth / this.canvas.width, this.season);
      const c = this.ctx; c.fillStyle = this.groundTheme.background; c.fillRect(0, 0, this.canvas.width, this.canvas.height); this.hits = [];
      const items = this.editor.active ? this.editor.draft.items.filter(i => i.id !== this.editor.pending?.id) : this.life.layout;
      this.drawGround(items);
      // Back to front by ground boxes (drawOrder.ts); a friend on a seat is drawn just after that seat.
      const friends = this.editor.active ? [] : [...this.life.avatars.values()];
      const order = sceneOrder(items, friends.filter(a => !this.life.riding(a) || this.life.seatOf(a)?.kind === 'picnicRug').map(a => ({ id: `avatar:${a.id}`, x: a.x, z: a.z })));
      const layers = items.filter(i => !onFloor(i.kind)).map(i => ({ depth: order.get(i.id)!, draw: () => this.drawItem(i) }));
      if(!this.editor.active&&isScarletFishing(scarlet)){
        const pond=this.life.pondAt(scarlet.lookAt!);
        if(pond)layers.push({depth:Math.max(walkerDepth({...scarlet,id:'avatar:character'},items,order)-.01,(order.get(pond.id)??0)+.01),draw:()=>{
          c.save();for(const m of fishingMarks(scarlet,pond,p=>this.screen(p),this.unit,this.life.time,this.reduced.matches,this.fishingProfile)){c.globalAlpha=m.alpha;c.fillStyle=m.color;c.fillRect(m.x,m.y,m.w,m.h)}c.restore();
        }});
      }
      for (const item of items) if (item.kind === 'bench') layers.push({ depth: order.get(item.id)! + .4, draw: () => this.drawBenchFront(item) });
      for (const item of items) if (item.kind === 'swing' && this.swingArt.size) {
        const rank = order.get(item.id)!, pose = this.swingPose(item);
        for (const [part, depth] of [['hang',.3],['bar',pose.frame < SWING.poses ? .4 : .32],['ropes',.38],['near',.4]] as const)
          layers.push({ depth: rank + depth, draw: () => this.drawSwingLayer(item, part) });
      }
      for (const item of items) if (item.kind === 'picnicTable') layers.push({ depth: order.get(item.id)! + .2, draw: () => this.drawPicnicTop(item) });
      for (const item of items) if (item.kind === 'picnicTable') layers.push({ depth: order.get(item.id)! + .4, draw: () => this.drawPicnicTop(item,true) });
      for (const item of items) if (['pond', 'stream', 'bridge'].includes(item.kind)) layers.push({ depth: order.get(item.id)! + (item.kind === 'bridge' ? .2 : 0), draw: () => this.drawRaisedWater(item) });
      for (const a of friends) { const seat = this.life.riding(a) && this.life.seatOf(a); layers.push({ depth: seat && seat.kind !== 'picnicRug' ? (order.get(seat.equipment) ?? 0) + (seat.kind === 'picnicTable' && seat.bench === 'far' ? .12 : .35) : walkerDepth({ ...a, id: `avatar:${a.id}` }, items, order), draw: () => this.drawAvatar(a) }); }
      layers.sort((a, b) => a.depth - b.depth).forEach(layer => layer.draw());
      if (this.editor.pending) {
        if (this.editor.pending.kind === 'path') this.tile(this.editor.pending, 1, 1, this.editor.error ? '#d07880' : '#fff4bc', '#66547b');
        else if (this.editor.pending.kind === 'pond') {
          const pond = this.editor.pending, f = footprint(pond);
          c.globalAlpha = .75; this.paintLake(pond);
          c.globalAlpha = .45; this.tile(pond, f.w, f.d, this.editor.error ? '#d07880' : '#fff4bc', '#66547b'); c.globalAlpha = 1;
        }
        else this.drawItem(this.editor.pending, true);
      }
    }
    this.frame = requestAnimationFrame(this.animate);
  };
  private coords(e: PointerEvent) { const r = this.canvas.getBoundingClientRect(); return { x: (e.clientX - r.left) * this.canvas.width / r.width, y: (e.clientY - r.top) * this.canvas.height / r.height }; }
  private pick(x: number, y: number) {
    for (const hit of [...this.hits].reverse()) {
      if (x < hit.x || x >= hit.x + hit.w || y < hit.y || y >= hit.y + hit.h) continue;
      if (!this.editor.active && !this.life.avatars.has(hit.id as AvatarId) && !this.life.layout.some(i => i.id === hit.id && ['bench', 'swing', 'seesaw', 'picnicTable', 'fountain'].includes(i.kind))) continue;
      if (hit.image) {
        let px = Math.floor((x - hit.x) / hit.w * 128); if (hit.frame === -1) px = 127 - px;
        const py = Math.floor((y - hit.y) / hit.h * 128);
        if (!hit.image.getContext('2d')!.getImageData(px, py, 1, 1).data[3]) continue;
      }
      return hit.id;
    }
    if (!this.editor.active && onPicnicRug(this.ground(x, y))) return PICNIC_RUG_ID;
    // Floor items remain selectable in the editor even though they are drawn first.
    if (this.editor.active) {
      const p = this.ground(x, y);
      return [...this.editor.draft.items].reverse().find(i => { const f = footprint(i); return Math.abs(p.x - i.x) <= f.w / 2 && Math.abs(p.z - i.z) <= f.d / 2; })?.id;
    }
  }
  /** Fingers on the canvas (for pinch zoom) and the last tap (two taps on a friend pat them). */
  private touches = new Map<number, { x: number; y: number }>();
  private pinch: { distance: number; zoom: number } | null = null;
  private lastTap: { id: string; at: number } | null = null;
  private pointerDown = (e: PointerEvent) => {
    if (e.button !== 0 && e.button !== 2) return;
    this.canvas.setPointerCapture(e.pointerId);
    this.touches.set(e.pointerId, { x: e.clientX, y: e.clientY });
    if (this.drag) { this.drag.moved = true; return; }  // a second finger: pinch, never a click
    this.drag = { x: e.clientX, y: e.clientY, sx: this.pan.x, sy: this.pan.y, moved: false, id: e.pointerId };
  };
  private pointerMove = (e: PointerEvent) => {
    if (this.touches.has(e.pointerId)) this.touches.set(e.pointerId, { x: e.clientX, y: e.clientY });
    if (this.touches.size >= 2) {
      const [a, b] = [...this.touches.values()], distance = Math.hypot(a.x - b.x, a.y - b.y);
      if (!this.pinch) this.pinch = { distance, zoom: this.zoom };
      else if (this.pinch.distance > 0) this.zoomBy(this.pinch.zoom * distance / this.pinch.distance / this.zoom);
      return;
    }
    const d = this.drag;
    if (d) {
      const dx = e.clientX - d.x, dy = e.clientY - d.y;
      if (Math.hypot(dx, dy) > 6) d.moved = true;
      if (d.moved) { this.canvas.style.cursor = 'grabbing'; this.focus = null; const r = this.canvas.getBoundingClientRect(); this.pan = { x: d.sx + dx * this.canvas.width / r.width, y: d.sy + dy * this.canvas.height / r.height }; }
      return;
    }
    const p = this.coords(e);
    this.canvas.style.cursor = this.pick(p.x, p.y) ? 'pointer' : 'crosshair';
    if (this.editor.active && this.editor.pending) { const target = this.ground(p.x, p.y); this.editor.followPointer(target.x, target.z); }
  };
  private pointerUp = (e: PointerEvent) => {
    this.touches.delete(e.pointerId);
    if (this.canvas.hasPointerCapture(e.pointerId)) this.canvas.releasePointerCapture(e.pointerId);
    if (this.pinch) { if (!this.touches.size) { this.pinch = null; this.drag = null; } return; }
    const d = this.drag; this.drag = null;
    if (!d || d.moved || e.button === 2) return;
    const p = this.coords(e), target = this.ground(p.x, p.y);
    if (this.editor.active) {
      if (this.editor.pending) { this.editor.position(target.x, target.z); this.callbacks.notice(this.editor.error ?? '위치를 고정했어요. «여기에 놓기»를 눌러주세요.'); }
      else { this.editor.selected = this.pick(p.x, p.y) ?? null; this.callbacks.notice(this.editor.selectedName); }
      return;
    }
    const id = this.pick(p.x, p.y);
    if (id && this.life.avatars.has(id as AvatarId)) {
      const now = performance.now(), again = this.lastTap?.id === id && now - this.lastTap.at < DOUBLE_TAP_MS;
      this.lastTap = again ? null : { id, at: now };
      this.select(id); if (again) this.callbacks.pet(id as AvatarId);
    } else if (id) { this.select(id); this.commandUse(id); }
    else { const error = this.life.moveTo(this.selectedAvatar, target); this.callbacks.notice(error ?? `${this.life.avatars.get(this.selectedAvatar)!.name}에게 이동을 부탁했어요.`); }
  };
  private pointerCancel = (e: PointerEvent) => { this.touches.delete(e.pointerId); this.drag = null; this.pinch = null; };
  private wheel = (e: WheelEvent) => { e.preventDefault(); this.zoomBy(Math.exp(-e.deltaY * .001)); };
  private contextMenu = (e: Event) => e.preventDefault();
  select(id: Selection) { this.selection = id; if (this.life.avatars.has(id as AvatarId)) this.selectedAvatar = id as AvatarId; this.callbacks.select(id); }
  commandUse(id: EquipmentId) { const error = this.life.use(this.selectedAvatar, id); this.callbacks.notice(error ?? '친구가 기구로 가요.'); }
  commandKind(kind: Seat['kind']) {
    for (const seat of this.life.seats.filter(s => s.kind === kind && !this.life.reservations.has(s.id))) if (!this.life.use(this.selectedAvatar, seat.equipment)) { this.callbacks.notice('친구가 빈자리로 가요.'); return; }
    this.callbacks.notice('빈자리가 없거나 먼저 기구에서 내려와야 해요.');
  }
  leaveSeat() { this.life.leave(this.selectedAvatar); }
  resume() { this.life.resume(this.selectedAvatar); this.callbacks.notice('자유롭게 놀도록 했어요.'); }
  wave() { const error = this.life.wave(this.selectedAvatar); this.callbacks.notice(error ?? '반가워요! ♡'); }
  zoomBy(factor: number) { this.zoom = Math.max(ZOOM.min, Math.min(ZOOM.max, this.zoom * factor)); this.callbacks.zoom(Math.round(this.zoom * 100)); }
  reset() { this.focus = null; this.pan = { x: 0, y: 0 }; this.zoom = 1; this.callbacks.zoom(100); }
  focusFriend() { this.focus = this.selectedAvatar; this.pan = { x: 0, y: 0 }; this.zoom = ZOOM.friend; this.callbacks.zoom(Math.round(ZOOM.friend * 100)); }
  /** Frame a world point in isolated placement reviews without changing saved layouts. */
  centerOn(point:Point) { this.focus=null;const p=project(point,this.unit);this.pan={x:-p.x,y:-p.y}; }
  setRegion(id: RegionId) { this.region = id; }
  setSeason(id: SeasonId) { this.season = id; }
  /** Decorating starts on the whole map (no friend close-up, centred) at the zoom the player chose. */
  enterEdit() { this.focus = null; this.pan = { x: 0, y: 0 }; this.editor.enter(); }
  cancelEdit() { this.editor.cancel(); this.select(this.selectedAvatar); }
  applyEdit() { const error = this.editor.apply(); if (error) return error; this.life.applyLayout(this.editor.committed.items); this.select(this.selectedAvatar); return null; }
  restoreLayout(layout: Layout) { this.editor.committed = cloneLayout(layout); this.editor.enter(); return this.applyEdit(); }
  beginPlacement(kind: ItemKind) { return this.editor.begin(kind); }
  moveItem() { if (this.editor.selected) this.editor.move(this.editor.selected); }
  rotateItem() { this.editor.rotate(); }
  placeItem() { return this.editor.place(); }
  cancelPlacement() { this.editor.cancelPlacement(); }
  storeItem() { return this.editor.store(); }
  restoreItem(id: string) { this.editor.restore(id); }
  positionItem(x: number, z: number) { this.editor.position(x, z); }
  dispose() {
    this.disposed = true; cancelAnimationFrame(this.frame); this.resizeObserver.disconnect();
    this.bubbles.dispose(); this.weather.dispose();
    this.canvas.removeEventListener('pointerdown', this.pointerDown); this.canvas.removeEventListener('pointermove', this.pointerMove); this.canvas.removeEventListener('pointerup', this.pointerUp);
    this.canvas.removeEventListener('pointercancel', this.pointerCancel); this.canvas.removeEventListener('wheel', this.wheel); this.canvas.removeEventListener('contextmenu', this.contextMenu); this.canvas.remove();
  }
}


