import type { Heat } from './water';

/** What a guest wants from the bath; 'any' takes every usable one. */
export type Want = 'hot' | 'warm' | 'mild' | 'any';
export const WANT_NAME: Record<Want, string> = { hot: '뜨거운 탕', warm: '따뜻한 탕', mild: '미지근한 탕', any: '아무 탕이나' };
export const likes = (want: Want, heat: Heat) => want === 'any' ? heat === 'hot' || heat === 'warm' || heat === 'mild' : heat === want;
export type AskId = 'bath46' | 'alone' | 'three';
export type RegularId = 'neon' | 'scarlet' | 'snow';
export type FoodIcon = 'noodle' | 'fish' | 'rice';
/** The guests with a request. One line here is one more guest (chapter 6; one request each in the test version). */
export interface Regular { id: RegularId; name: string; want: Want; food: string; /** For the small card. */ short: string; foodIcon: FoodIcon; portions: number; ask: AskId; askText: string; askHint: string; soak: number; eat: number }
export const REGULARS: readonly Regular[] = [
  { id: 'neon', name: '네온', want: 'hot', food: '매운 국수', short: '매운 국수', foodIcon: 'noodle', portions: 1, ask: 'bath46', askText: '46도 탕에 들어가기', askHint: '샘에서 물길 네 칸째가 46도예요', soak: 18, eat: 9 },
  { id: 'scarlet', name: '홍련', want: 'warm', food: '생선구이와 술상', short: '생선구이', foodIcon: 'fish', portions: 1, ask: 'alone', askText: '아무도 없는 조용한 탕', askHint: '탕을 눌러 전세 팻말을 걸어 주세요', soak: 26, eat: 12 },
  { id: 'snow', name: '스노우화이트', want: 'any', food: '무엇이든 3인분', short: '3인분', foodIcon: 'rice', portions: 3, ask: 'three', askText: '3인분을 한꺼번에 받기', askHint: '재료가 3인분 남았을 때 안내해 주세요', soak: 16, eat: 13 },
];
export type CastId = 'blanc' | 'noir' | 'rapi' | 'anis' | 'rapunzel' | 'momo' | 'lulu';
interface Cast { id: CastId; name: string; /** Left out: another wish every day. */ want?: Want; /** Plays in the yard and never bathes. */ plays?: true }
/** Guests with their own drawings who look after themselves: no request until they have a story (chapter 9 of the plan). Anis and Rapunzel like a mild bath, which waits for the second stage. */
export const CAST: readonly Cast[] = [
  { id: 'blanc', name: '블랑' }, { id: 'noir', name: '누아르' }, { id: 'rapi', name: '라피', want: 'warm' }, { id: 'anis', name: '아니스', want: 'any' }, { id: 'rapunzel', name: '라푼젤', want: 'any' },
  { id: 'momo', name: '모모', plays: true }, { id: 'lulu', name: '루루', plays: true },
];
/** Everyone with drawings comes every day in the test version. */
export const EVERYONE = REGULARS.length + CAST.length;
/** Grey stand-ins for guests who have no drawings yet. */
export const STAND_INS = 4;
/** Someone who comes today. */
export interface Booking {
  key: string; name: string; regular: Regular | null; cast: CastId | null; /** Which stand-in drawing. */ look: number; want: Want; portions: number; foodIcon: FoodIcon; food: string;
  /** Wants to stay the night; without a free bed this guest visits for the day instead. */
  night: boolean;
  /** Some of the day guests only bathe. */
  eats: boolean; plays: boolean; arrives: number;
}
export function randomFrom(seed: number) {
  let s = seed >>> 0;
  return () => { s = (s + 0x6d2b79f5) >>> 0; let t = s; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}

const LETTERS = '가나다라마바사아자차카타파하';
/** Today's guests: the three regulars, then the others with drawings, then stand-ins. Ten guests are 4 for the night and 6 for the day; thirty are 12 and 18. */
export function bookings(day: number, count: number, seed = 7): Booking[] {
  const rnd = randomFrom(seed * 1000 + day * 17), out: Booking[] = [];
  for (const r of REGULARS) out.push({ key: r.id, name: r.name, regular: r, cast: null, look: 0, want: r.want, portions: r.portions, foodIcon: r.foodIcon, food: r.food, night: true, eats: true, plays: false, arrives: 0 });
  // The bed and the meal that are left go round from day to day.
  const bathers = CAST.filter(c => !c.plays), turn = (day - 1) % bathers.length, cast = [...bathers.slice(turn), ...bathers.slice(0, turn), ...CAST.filter(c => c.plays)].slice(0, count - out.length);
  const others = count - out.length, rest = others - cast.filter(c => c.plays).length, nights = (count >= 20 ? Math.round(count * .4) : 4) - out.length, eaters = count >= 20 ? nights + Math.ceil((rest - nights) / 2) : 2;
  const double = rnd() < .5 ? Math.floor(rnd() * eaters) : -1;                              // some days one of them is extra hungry
  for (let i = 0, n = 0; i < others; i++) {
    const who = cast[i] ?? null, k = i - CAST.length, plays = !!who?.plays, turnOf = plays ? Infinity : n++, r = rnd(), eats = turnOf < eaters;
    out.push({
      key: who?.id ?? `g${k}`, name: who?.name ?? `손님 ${k < LETTERS.length ? LETTERS[k] : k + 1}`, regular: null, cast: who?.id ?? null, look: who ? 0 : k % STAND_INS, want: who?.want ?? (r < .42 ? 'hot' : r < .88 || day < 3 ? 'warm' : 'mild'),
      portions: turnOf === double ? 2 : 1, foodIcon: 'rice', food: !eats ? '식사 안 함' : turnOf === double ? '주먹밥 곱빼기' : '주먹밥', night: turnOf < nights, eats, plays, arrives: 0,
    });
  }
  for (let i = out.length - 1; i > 0; i--) { const j = Math.floor(rnd() * (i + 1)); [out[i], out[j]] = [out[j], out[i]]; }
  out.forEach((g, i) => { g.arrives = .5 + i * 32 / out.length + rnd() * 2; });
  const momo = out.find(g => g.cast === 'momo'), lulu = out.find(g => g.cast === 'lulu'); if (momo && lulu) lulu.arrives = momo.arrives + .8;   // the twins come together
  return out;
}
