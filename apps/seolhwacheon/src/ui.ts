import { FACES } from './art';
import fishIcon from './art/icon-fish.png';
import noodleIcon from './art/icon-noodle.png';
import riceIcon from './art/icon-rice.png';
import songIcon from './art/icon-song.png';
import starOff from './art/icon-star-off.png';
import starOn from './art/icon-star.png';
import { DAYTIME, NEXT_STAGE, type Guest } from './day';
import { FACILITIES, PORTIONS, PRICE, sizeOf, TUB_SEATS, type Item } from './facilities';
import type { Game } from './game';
import { EVERYONE, WANT_NAME } from './guests';
import { canBeIndoor, cannotTake, plotBlocked, priceOf, switchBlocked, type Part } from './inn';
import { cellX, cellZ, GRID, heightAt, HILL, isRoad, isSpring, landOf, PLOT, plotKey, SIZE, SPRING } from './map';
import { at, type InnScene } from './scene';
import { heatOf } from './water';

const $ = <T extends HTMLElement>(id: string) => document.getElementById(id) as T;
const FOOD = { noodle: noodleIcon, fish: fishIcon, rice: riceIcon };
/** Korean object ending for a guest's name: 네온을, 손님 가를. */
export const object = (word: string) => { const c = word.charCodeAt(word.length - 1); return word + (c >= 0xac00 && c <= 0xd7a3 && (c - 0xac00) % 28 ? '을' : '를'); };
const starRow = (got: boolean[]) => `<span class="stars">${got.map(g => `<img src="${g ? starOn : starOff}" alt="${g ? '별' : '빈 별'}">`).join('')}</span>`;
const BUILD: readonly Part[] = ['tub', 'room', 'desk', 'kitchen', 'dining'];

/** Everything that is not the map itself: panels, buttons, labels over the map, the small map. */
export class Ui {
  private shown = new Map<HTMLElement, string>(); private labels = new Map<string, HTMLElement>(); private building = false; private lastMini = 0;
  constructor(private readonly game: Game, private readonly scene: InnScene) {
    $<HTMLImageElement>('song').src = songIcon; $<HTMLImageElement>('starpic').src = starOn;
    // Buttons are drawn again whenever something changes, so clicks are caught on the panels.
    for (const id of ['tools', 'popup', 'guests', 'ask', 'night', 'lab']) $(id).addEventListener('click', e => { const b = (e.target as HTMLElement).closest<HTMLElement>('[data-do]'); if (b && !(b as HTMLButtonElement).disabled) this.act(b.dataset.do!, b.dataset.with ?? ''); });
    $('ask').addEventListener('close', () => { game.asking = false; }); $('night').addEventListener('cancel', e => e.preventDefault());
    $('lab').querySelector('div')!.innerHTML = `<label><input type="checkbox" id="crowd"> 내일부터 손님 30명</label><button data-do="gift">돈 500송이 받기</button><button data-do="skip">오늘 하루 건너뛰기</button><button data-do="restart">처음부터 다시</button><a href="../park/">작은 쉼표(공원)로 가기</a>`;
    $<HTMLInputElement>('crowd').addEventListener('change', e => game.setCrowd((e.target as HTMLInputElement).checked ? 30 : EVERYONE));
    addEventListener('keydown', e => this.key(e)); this.minimapClicks();
  }
  private act(what: string, arg: string) {
    const g = this.game, s = this.scene;
    switch (what) {
      case 'build-menu': this.building = !this.building; if (this.building) g.use({ kind: 'look' }); return;
      case 'build': this.building = false; g.build(arg as Part); this.carryToMiddle(); return;
      case 'lift': this.building = false; g.use(g.tool.kind === 'lift' ? { kind: 'look' } : { kind: 'lift' }); return;
      case 'channel': case 'bridge': this.building = false; if (g.tool.kind === what) g.use({ kind: 'look' }); else g.build(what); return;
      case 'land': this.building = false; if (g.tool.kind === 'land') { this.leaveLand(); return; } g.use({ kind: 'land' }); this.back = s.level; s.setLevel(s.scale.width < 700 ? 0 : s.scale.width < 1500 ? 0 : 1); s.look(...at(26, 34)); return;
      case 'undo': g.undo(); return; case 'redo': g.undo(true); return;
      case 'rotate': g.rotate(); return; case 'put': g.putDown(); return; case 'cancel': this.leaveLand(); g.use({ kind: 'look' }); return;
      case 'move': if (g.item) g.pick(g.item); return; case 'store': g.putAway(); return; case 'close': g.item = null; g.plot = null; return;
      case 'sign': { const b = g.item && g.bathOf(g.item); if (b) b.sign = !b.sign; return; }
      case 'open-plot': if (g.plot) g.open(g.plot, arg as 'in' | 'yard'); return; case 'switch-plot': if (g.plot) g.switchUse(g.plot); return;
      case 'start': this.building = false; if (g.tool.kind === 'land') this.leaveLand(); g.openGate(arg === 'sure'); if (arg === 'sure') $<HTMLDialogElement>('ask').close(); return;
      case 'fix': $<HTMLDialogElement>('ask').close(); return;
      case 'speed': g.speed = Number(arg); return; case 'gift': g.gift(500); return; case 'skip': g.skip(); return;
      case 'restart': g.restart(); $<HTMLDialogElement>('night').close(); return; case 'morning': $<HTMLDialogElement>('night').close(); g.nextMorning(); return;
      case 'guest': { const guest = g.day?.guests.find(x => x.who.key === arg); if (guest) { if (g.guest === guest) g.choose(null); else { g.choose(guest); this.showPlaces(); } } return; }
    }
  }
  /** Brings the guest and every place they could go into view, unless all of it is there already. */
  private showPlaces() {
    const g = this.game, s = this.scene, x = g.guest; if (!x || !g.day) return;
    const spots: [number, number][] = [at(x.x, x.z, 50), ...g.inn.items.filter(i => (i.kind === 'tub' || i.kind === 'dining') && !g.day!.guideBlocked(x, i)).map(i => { const z = sizeOf(i.kind, i.turn); return at(i.x + z.w / 2, i.z + z.d / 2, 20); })];
    const wide = s.scale.width >= 900, left = wide ? 340 : 40, right = 90, top = wide ? 110 : 250, bottom = 170, w = s.scale.width, h = s.scale.height, zoom = s.zoom;
    const seen = ([a, b]: [number, number]) => { const px = (a - s.cx) * zoom + w / 2, py = (b - s.cy) * zoom + h / 2; return px > left && px < w - right && py > top && py < h - bottom; };
    if (spots.every(seen)) return;
    const mid = (k: 0 | 1) => (Math.min(...spots.map(p => p[k])) + Math.max(...spots.map(p => p[k]))) / 2;
    s.look(mid(0) - (left - right) / 2 / zoom, mid(1) - (top - bottom) / 2 / zoom);
  }
  private back = 2;
  private leaveLand() { if (this.game.tool.kind !== 'land') return; this.game.use({ kind: 'look' }); this.scene.setLevel(this.back); this.scene.look(...at(35.6, 25.4)); }
  /** A new facility starts in the middle of the view, so it can be seen before the pointer moves. */
  private carryToMiddle() { const t = this.game.tool; if (t.kind !== 'carry' || t.at) return; const s = (this.scene.cx / 32 + this.scene.cy / 16) / 2, x = Math.floor(s), z = Math.floor(this.scene.cy / 16 - s); this.game.carryTo(x, z); }
  private key(e: KeyboardEvent) {
    const g = this.game, s = this.scene, step = 90 / s.zoom; if (document.querySelector('dialog[open]') || (e.target as HTMLElement).tagName === 'INPUT') return;
    if ((e.ctrlKey || e.metaKey) && e.code === 'KeyZ') { e.preventDefault(); g.undo(e.shiftKey); return; } if ((e.ctrlKey || e.metaKey) && e.code === 'KeyY') { e.preventDefault(); g.undo(true); return; }
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    switch (e.code) {
      case 'KeyR': g.rotate(); break; case 'Escape': if (g.guest) g.guest = null; else if (g.phase === 'edit') { this.building = false; this.leaveLand(); g.use({ kind: 'look' }); } else g.item = null; break;
      case 'Space': if (g.phase === 'day' && !(e.target as HTMLElement).closest?.('button')) { e.preventDefault(); g.speed = g.speed ? 0 : 1; } break;
      case 'ArrowLeft': case 'KeyA': s.look(s.cx - step); break; case 'ArrowRight': case 'KeyD': s.look(s.cx + step); break; case 'ArrowUp': case 'KeyW': s.look(s.cx, s.cy - step); break; case 'ArrowDown': case 'KeyS': s.look(s.cx, s.cy + step); break;
      case 'Equal': case 'NumpadAdd': s.setLevel(s.level + 1); break; case 'Minus': case 'NumpadSubtract': s.setLevel(s.level - 1); break;
    }
  }

  /** Called after every drawn frame. Panels are only written when their text changes. */
  frame() {
    const g = this.game, s = this.scene, day = g.day;
    this.text($('date'), `${g.date}일째`); this.text($('phase'), g.phase === 'edit' ? '아침' : g.phase === 'night' ? '밤' : day!.evening ? '저녁' : '낮'); $('progress').style.width = `${g.phase === 'edit' ? 0 : (day?.progress ?? 1) * 100}%`;
    this.text($('money'), g.inn.money.toLocaleString('ko')); this.text($('stars'), String(g.stars)); this.text($('goal'), `/ ${NEXT_STAGE}`); $('stage').style.width = `${Math.min(100, g.stars / NEXT_STAGE * 100)}%`; this.text($('stagetext'), g.stars < NEXT_STAGE ? `2단계까지 별 ${NEXT_STAGE - g.stars}개` : '2단계에 올라설 수 있어요');
    this.html($('guests'), this.cards()); this.html($('tools'), this.tools()); this.hint(); this.popup(); this.overMap(); this.dialogs();
    $<HTMLButtonElement>('lab').querySelector<HTMLButtonElement>('[data-do=skip]')!.disabled = g.phase !== 'day';
    const now = performance.now(); if (now - this.lastMini > 250) { this.lastMini = now; this.minimap(); }
  }
  private text(el: HTMLElement, t: string) { if (this.shown.get(el) !== t) { this.shown.set(el, t); el.textContent = t; } }
  private html(el: HTMLElement, t: string) {
    if (this.shown.get(el) === t) return; const held = el.contains(document.activeElement) ? (document.activeElement as HTMLElement).dataset : null;
    this.shown.set(el, t); el.innerHTML = t;
    if (held?.do) [...el.querySelectorAll<HTMLElement>(`[data-do="${held.do}"]`)].find(b => (b.dataset.with ?? '') === (held.with ?? ''))?.focus();
  }

  // ---------- panels ----------
  private stateOf(x: Guest) {
    switch (x.state) {
      case 'coming': return '마을에서 오는 중'; case 'line': return '열쇠를 기다려요'; case 'room': return '방에 짐을 푸는 중'; case 'soak': return '탕에서 쉬는 중'; case 'play': return '마당에서 노는 중'; case 'table': return x.ordering ? '음식을 기다려요' : '식사하는 중';
      case 'bed': return '잠들었어요'; case 'leaving': return x.night ? '방으로 가는 중' : '돌아가는 길'; case 'gone': return '돌아갔어요'; case 'going': return x.wish === 'food' ? '식사하러 가는 중' : '탕으로 가는 중';
      default: return x.wish ? '안내를 기다려요!' : x.ate ? '잠시 쉬고 있어요' : '저녁을 기다려요';
    }
  }
  private cards() {
    const g = this.game, out = ['<h2>오늘의 부탁 손님</h2>'];
    for (const b of g.booked) {
      const r = b.regular; if (!r) continue;
      const x = g.day?.guests.find(q => q.who === b), ready = g.ready(r), wait = !!x && g.phase === 'day' && x.state === 'free' && !!x.wish, can = !!x && g.phase === 'day' && g.day!.canGuide(x), face = { neon: [-45, -28], scarlet: [-41, -25], snow: [-41, -24] }[r.id];
      out.push(`<button class="panel card${wait ? ' wait' : ''}${x && g.guest === x ? ' picked' : ''}" data-do="guest" data-with="${b.key}" ${can ? '' : 'disabled'}><span class="face"><img src="${FACES[r.id]}" alt="" style="left: ${face[0]}px; top: ${face[1]}px"></span><span class="top">${r.name}<span class="chip ${!x || x.night ? 'night' : 'day'}">${!x ? '숙박 희망' : x.night ? '숙박' : '당일'}</span></span><span class="food"><span class="chip ${r.want}">${WANT_NAME[r.want]}</span> <img src="${FOOD[r.foodIcon]}" width="16" height="16" alt="" style="vertical-align:-3px"> ${r.portions > 1 ? `${r.portions}인분` : r.short}</span><span class="ask">${r.askText}</span><span class="state">${x && g.phase !== 'edit' && x.state !== 'coming' ? `<b>${this.stateOf(x)}</b>` : `<b class="${ready.ok ? 'ok' : 'no'}">${ready.ok ? '✓' : '✕'} ${ready.text}</b>`}${starRow(x ? [x.stars.bath, x.stars.food, x.stars.ask] : [false, false, false])}</span></button>`);
    }
    const rest = g.booked.filter(b => !b.regular), day = g.day, of = (f: (x: Guest) => boolean) => day ? day.guests.filter(x => !x.who.regular && f(x)).length : 0;
    out.push(`<div class="panel others"><b>알아서 쉬는 손님 ${rest.length}명</b>${day && g.phase === 'day' ? `탕 ${of(x => x.state === 'soak')} · 마당 ${of(x => x.state === 'play')} · 식사 ${of(x => x.state === 'table')} · 돌아감 ${of(x => x.state === 'gone')}` : `숙박 희망 ${rest.filter(b => b.night).length} · 당일 ${rest.filter(b => !b.night).length}`}</div>`);
    return out.join('');
  }
  private tools() {
    const g = this.game, b = (what: string, label: string, small = '', on = false, off = false, arg = '', cls = '') => `<button data-do="${what}" data-with="${arg}" class="${on ? 'on' : ''} ${cls}" ${off ? 'disabled' : ''}>${label}${small ? `<small>${small}</small>` : ''}</button>`;
    if (g.phase === 'night') return b('none', '밤이 깊었어요', '', false, true);
    if (g.phase === 'day') return b('speed', '❚❚ 멈춤', '', g.speed === 0, false, '0') + b('speed', '▶ 보통', '', g.speed === 1, false, '1') + b('speed', '▶▶ 빠르게', '', g.speed === 3, false, '3');
    const stock = (p: Part) => g.inn.store[p] ? `남은 것 ${g.inn.store[p]}` : `${priceOf(p)}송이`, t = g.tool;
    if (t.kind === 'carry') return b('rotate', '↻ 돌리기', 'R') + b('put', '여기에 놓기', '', false, !t.at || !!g.preview()?.why, '', 'go') + b('cancel', '그만두기', 'Esc');
    if (this.building) return BUILD.filter(p => priceOf(p) || g.inn.store[p]).map(p => { const why = cannotTake(g.inn, p); return b('build', FACILITIES[p as Item['kind']].name, why ?? stock(p), false, !!why, p); }).join('') + b('build-menu', '닫기');
    return b('build-menu', '짓기', '탕·객실') + b('channel', '물길 놓기', stock('channel'), t.kind === 'channel') + b('bridge', '나무 다리', stock('bridge'), t.kind === 'bridge') + b('lift', '걷어내기', '물길·다리', t.kind === 'lift') + b('land', '넓히기', `구역 ${PRICE.plot}송이`, t.kind === 'land')
      + '<span class="gap"></span>' + b('undo', '되돌리기', '', false, !g.history.canUndo) + b('redo', '다시 하기', '', false, !g.history.canRedo) + '<span class="gap"></span>' + b('start', '문 열기', '', false, false, '', 'go');
  }
  private hint() {
    const g = this.game, el = $('hint'), f = g.flash && g.flash.until > performance.now() ? g.flash : null; let t = f?.text ?? '';
    if (!t) {
      if (g.phase === 'edit') {
        const p = g.preview(), k = g.tool;
        if (k.kind === 'carry') t = !p ? '놓을 곳을 눌러 주세요' : p.why ?? [`${FACILITIES[k.part].name}${k.part === 'tub' ? p.heat === null ? ' · 물이 오지 않아요' : ` · 물 ${p.heat}도${p.heat > 46 ? ' (너무 뜨거워요)' : p.heat < 36 ? ' (식었어요)' : ''}` : ''}`, p.path ? '길이 이어져요' : '길이 닿지 않아요'].join(' · ');
        else if (k.kind === 'channel') t = '샘에서부터 끌어서 물길을 이어 주세요. 두 칸마다 1도씩 식어요'; else if (k.kind === 'bridge') t = '물길을 건널 곳을 눌러 주세요'; else if (k.kind === 'lift') t = '걷어낼 물길이나 다리를 눌러 주세요'; else if (k.kind === 'land') t = g.plot ? '' : '노란 구역을 눌러 여관을 넓혀요';
        else if (this.building) t = '무엇을 지을까요?'; else t = g.item ? '' : g.survey.warnings[0] ?? (g.date === 1 && !g.history.canUndo ? '시설을 누르면 옮길 수 있어요. 준비가 되면 문을 열어요' : '준비가 되면 문을 열어요');
      } else if (g.phase === 'day') t = g.guest ? `${object(g.guest.who.name)} 어디로 안내할까요?` : g.speed === 0 ? '잠시 멈췄어요. 멈춘 채로도 안내할 수 있어요' : g.day!.soldOut && g.day!.evening ? '오늘은 재료가 다 떨어졌어요' : g.day!.time > DAYTIME && g.day!.time < DAYTIME + 5 ? '저녁이 되었어요. 주방이 열렸어요' : '';
    }
    this.text(el, t); el.hidden = !t; el.classList.toggle('bad', !!f?.bad || (!f && g.phase === 'edit' && (g.tool.kind === 'look' && !this.building && !g.item && g.survey.warnings.length > 0 || !!g.preview()?.why)));
  }
  private popup() {
    const g = this.game, el = $('popup'); let html = '', where: [number, number] | null = null;
    if (g.item) {
      const i = g.item, s = g.survey.of.get(i.id)!, f = FACILITIES[i.kind]; where = this.scene.screenOf(i.x, i.z, i.kind === 'tub' ? 60 : 78);
      html = `<b>${f.name}${s.heat !== null ? ` <span class="chip ${heatOf(s.heat)}">${s.heat}도</span>` : ''}</b>`;
      if (g.phase === 'edit') html += `<span>${s.why ? `<span class="no">✕ ${s.why}</span>` : f.what}</span><div class="row"><button data-do="move">옮기기</button><button data-do="rotate">돌리기</button><button data-do="store">치우기</button></div>`;
      else if (i.kind === 'tub') { const b = g.bathOf(i); html += s.why ? `<span class="no">✕ ${s.why}</span>` : `<span>${b?.sign ? '전세 팻말을 걸었어요. 안내한 손님만 들어가요' : '전세 팻말을 걸면 안내한 손님만 들어가요'}</span>`; if (b && g.phase === 'day' && !s.why) html += `<div class="row"><button data-do="sign">${b.sign ? '팻말 떼기' : '전세 팻말 걸기'}</button></div>`; }
      else html += `<span>${s.why ? `<span class="no">✕ ${s.why}</span>` : f.what}</span>`;
    } else if (g.plot && g.tool.kind === 'land' && g.phase === 'edit') {
      const key = g.plot, [c, r] = key.split(',').map(Number), use = g.inn.plots.get(key), why = plotBlocked(g.inn, key), poor = g.inn.money < PRICE.plot; where = this.scene.screenOf((c + .5) * PLOT, (r + .5) * PLOT, heightAt(r * PLOT));
      if (!use) html = why ? `<b>${landOf(c, r) === 'hill' ? '산비탈' : landOf(c, r) === 'wood' ? '숲' : '여관 터'}</b><span class="no">${why}</span>` : `<b>새 구역 12×12칸 · ${PRICE.plot}송이</b><span>${poor ? '<span class="no">송이가 모자라요</span>' : canBeIndoor(g.inn, key) ? '무엇으로 쓸까요?' : '여관 건물과 떨어져 있어서 마당만 돼요'}</span><div class="row"><button data-do="open-plot" data-with="in" ${poor || !canBeIndoor(g.inn, key) ? 'disabled' : ''}>실내로</button><button data-do="open-plot" data-with="yard" ${poor ? 'disabled' : ''}>마당으로</button></div>`;
      else { const no = switchBlocked(g.inn, key); html = `<b>${use === 'in' ? '여관 안' : use === 'yard' ? '마당' : '샘이 있는 산비탈'}</b><span>${no ?? (use === 'in' ? '마당으로 바꿀 수 있어요. 공짜예요' : '실내로 바꿀 수 있어요. 공짜예요')}</span>${no ? '' : `<div class="row"><button data-do="switch-plot">${use === 'in' ? '마당으로' : '실내로'} 바꾸기</button></div>`}`; }
    }
    el.hidden = !html; if (!html || !where) return; this.html(el, html);
    const w = el.offsetWidth / 2 + 8, h = el.offsetHeight + 10; el.style.left = `${Math.max(w, Math.min(innerWidth - w, where[0]))}px`; el.style.top = `${Math.max(h, Math.min(innerHeight - 90, where[1]))}px`;
  }

  // ---------- labels over the map ----------
  private label(key: string, cls: string, html: string, p: [number, number]) {
    let el = this.labels.get(key); if (!el) { el = document.createElement('div'); this.labels.set(key, el); $('labels').append(el); }
    el.dataset.used = '1'; if (el.className !== `label ${cls}`) el.className = `label ${cls}`; this.html(el, html); el.style.transform = `translate(${p[0]}px, ${p[1]}px)`;
  }
  private overMap() {
    const g = this.game, s = this.scene; for (const el of this.labels.values()) delete el.dataset.used;
    if (g.phase === 'edit' && g.tool.kind === 'land') {
      for (let r = 1; r < GRID; r++) for (let c = 0; c < 4; c++) { const k = plotKey(c, r); if (!plotBlocked(g.inn, k)) this.label(`p${k}`, 'price', `<b>${PRICE.plot}송이</b>`, s.screenOf((c + .5) * PLOT, (r + .5) * PLOT, 10)); }
      this.label('wood', 'name', '<b>숲 (나중에)</b>', s.screenOf(5.5 * PLOT, 4 * PLOT)); this.label('hill', 'name', '<b>산비탈</b>', s.screenOf(1.5 * PLOT, .5 * PLOT, HILL));
    } else if (s.zoom > .3) {
      for (const i of g.inn.items) {
        const q = g.survey.of.get(i.id)!, z = sizeOf(i.kind, i.turn), carried = g.tool.kind === 'carry' && g.tool.id === i.id; if (carried) continue;
        if (i.kind === 'tub') {
          const b = g.bathOf(i), n = b ? b.seats.filter(x => x?.state === 'soak').length : 0;
          this.label(`i${i.id}`, '', `<span><span class="chip ${q.heat === null ? 'cold' : heatOf(q.heat)}">나무탕${q.heat === null ? ' 물 없음' : ` ${q.heat}°`}</span>${g.phase === 'day' ? `<br><span class="count">${b?.sign ? '전세 · ' : ''}${n} / ${TUB_SEATS}명</span>` : ''}</span>`, s.screenOf(i.x, i.z + z.d * .6, 62));
        } else if (i.kind === 'kitchen' && g.phase === 'day') this.label(`i${i.id}`, '', `<span><span class="count">남은 재료 ${g.day!.kitchenLeft} / ${PORTIONS}</span></span>`, s.screenOf(i.x + z.w / 2, i.z, 70));
        if (!q.path) this.label(`s${i.id}`, 'stop', '<b>길이 끊겼어요</b>', s.screenOf(i.x + z.w / 2, i.z + z.d / 2, 30));
      }
      this.label('spring', '', '<span><span class="chip over">샘 48°</span></span>', s.screenOf(SPRING.x + 2.5, SPRING.z + 2, HILL + 40));
      if (s.zoom >= 1) for (const p of s.staff()) this.label(`n${p.name}`, 'name', `<b>${p.name}</b>`, s.screenOf(p.x, p.z, 92));
    }
    for (const [k, el] of this.labels) if (!el.dataset.used) { el.remove(); this.labels.delete(k); this.shown.delete(el); }
  }

  // ---------- the questions and the settlement ----------
  private dialogs() {
    const g = this.game, ask = $<HTMLDialogElement>('ask'), night = $<HTMLDialogElement>('night');
    if (g.asking && !ask.open) { ask.innerHTML = `<h2>이대로 문을 열까요?</h2><ul>${[...new Set(g.survey.warnings)].map(w => `<li>${w}</li>`).join('')}</ul><div class="row"><button data-do="fix">고치러 가기</button><button class="go" data-do="start" data-with="sure">그래도 열기</button></div>`; ask.showModal(); }
    if (g.phase === 'night' && g.settlement && !night.open) {
      const t = g.settlement;
      night.innerHTML = `<h2>${g.date}일째 밤 · 오늘의 정산</h2><div class="list"><table>${t.results.map(r => `<tr><td><b>${r.guest.who.name}</b> <span class="chip ${r.guest.night ? 'night' : 'day'}">${r.guest.night ? '숙박' : '당일'}</span></td><td>${starRow(Array.from({ length: r.most }, (_, i) => i < r.stars))}</td><td class="notes">${r.notes.length ? r.notes.join('<br>') : r.guest.who.regular ? '부탁까지 모두 들어주었어요' : r.guest.who.plays ? '마당에서 신나게 놀았어요' : '바라던 대로 쉬었어요'}</td></tr>`).join('')}</table></div><div class="sum"><span>숙박 ${t.nights}명 × 40 =<b>${t.nights * 40}</b></span><span>당일 ${t.days}명 × 15 =<b>${t.days * 15}</b></span><span>별 ${t.stars}개 × 10 =<b>${t.stars * 10}</b></span><span style="margin-left:auto">모두<b>${t.total}송이</b></span></div><p class="stage">${t.reached ? `<b>별 ${g.stars}개! 2단계에 올라설 수 있게 되었어요.</b><br>시험판은 여기까지예요. 계속 놀아도 괜찮아요.` : g.stars < NEXT_STAGE ? `모은 별 ${g.stars} / ${NEXT_STAGE}` : `모은 별 ${g.stars}개`}</p><div class="row"><button class="go" data-do="morning">다음 날 아침</button></div>`;
      night.showModal(); night.querySelector<HTMLElement>('.go')!.focus();
    }
  }

  // ---------- small map ----------
  private readonly mk = 1.36; private readonly mo: [number, number] = [118, 9];
  private mini(x: number, z: number): [number, number] { return [this.mo[0] + (x - z) * this.mk, this.mo[1] + (x + z) * this.mk / 2]; }
  private minimap() {
    const g = this.game, c = $<HTMLCanvasElement>('minimap').getContext('2d')!; c.fillStyle = '#2c3a66'; c.fillRect(0, 0, 236, 128);
    const area = (x: number, z: number, w: number, d: number, fill: string) => { c.beginPath(); for (const [a, b] of [[x, z], [x + w, z], [x + w, z + d], [x, z + d]]) c.lineTo(...this.mini(a, b)); c.closePath(); c.fillStyle = fill; c.fill(); };
    for (let r = 0; r < GRID; r++) for (let q = 0; q < GRID; q++) { const use = g.inn.plots.get(plotKey(q, r)); area(q * PLOT, r * PLOT, PLOT, PLOT, use === 'in' ? '#b98256' : use === 'yard' ? '#dfe9f6' : use === 'hill' ? '#a9b8d4' : landOf(q, r) === 'inn' ? '#5a6b98' : landOf(q, r) === 'hill' ? '#4d5b84' : '#2f5149'); }
    for (let z = 0; z < SIZE; z += 2) if (isRoad(30, z)) area(29, z, 4, 2, '#93a0ba'); for (const k of g.inn.channels) area(cellX(k), cellZ(k), 1, 1, '#6cc7e2'); if (isSpring(SPRING.x, SPRING.z)) area(SPRING.x, SPRING.z, SPRING.w, SPRING.d, '#74d2c6');
    const COLORS = { tub: '#4fb9d2', room: '#87a8d4', desk: '#f0c95c', kitchen: '#e8eef2', dining: '#b9c86f' } as const; for (const i of g.inn.items) { const z = sizeOf(i.kind, i.turn); area(i.x, i.z, z.w, z.d, COLORS[i.kind]); }
    if (g.day && g.phase === 'day') for (const x of g.day.guests) if (x.state !== 'coming' && x.state !== 'gone') { const [a, b] = this.mini(x.x, x.z); c.fillStyle = x === g.guest ? '#ffd84a' : x.who.regular ? '#d8503f' : '#4a2f3a'; c.fillRect(Math.round(a) - 1, Math.round(b) - 1, 3, 3); }
    const s = this.scene, k = this.mk / 32, w = s.scale.width / s.zoom * k, h = s.scale.height / s.zoom * k; c.strokeStyle = '#ffd84a'; c.lineWidth = 2; c.strokeRect(this.mo[0] + s.cx * k - w / 2, this.mo[1] + s.cy * k - h / 2, w, h);
  }
  private minimapClicks() {
    const el = $<HTMLCanvasElement>('minimap'), go = (e: PointerEvent) => { const b = el.getBoundingClientRect(), k = this.mk / 32, x = (e.clientX - b.left - 3) / (b.width - 6) * 236, y = (e.clientY - b.top - 3) / (b.height - 6) * 128; this.scene.look((x - this.mo[0]) / k, (y - this.mo[1]) / k); };
    el.addEventListener('pointerdown', e => { el.setPointerCapture(e.pointerId); go(e); }); el.addEventListener('pointermove', e => { if (e.buttons) go(e); });
  }
}
