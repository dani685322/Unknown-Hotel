// Things that somebody misses. They lie in drawers on the way to the Lost Property office, each with a luggage tag.
// Mister Lost swaps and does not sell: one thing from his counter is on the house, and one more for every lost thing you bring. Pure.
//
// Drawers belong to every player alone, as they always have: all find the same things in the same places, each for themselves.
import { createRoomPlan, createSeededRng } from '../world/legacyRoomGeneration.js';
import { floorOfRun, placeOf } from '../world/floors.js';
import { DRAWERS, fillDrawers } from './closeUp.js';

/** How many lie on a floor. With the one on the house, five are just enough for the six places on the counter. */
const ON_FLOOR = { 1: 5, 2: 3 };
export const ON_THE_HOUSE = 1;
const DRESSERS = 2; // in every hall
const LIT = ['standard', 'locked', 'dupe']; // halls where the lamps burn: nobody has to find a tag in the dark

/** What can be lost. The names are those of the models that already lie in the drawers. */
export const LOST = {
  glove: { name: 'A left glove', found: 'A left glove, with a luggage tag. Somebody misses it.', thanks: '“Oh, she has been asking for that for years. Take something.”' },
  watch: { name: 'A pocket watch', found: 'A pocket watch, with a luggage tag. It stopped when nobody wound it any more.', thanks: '“He was late for everything after that. Take something.”' },
  comb: { name: 'A comb', found: 'A comb, with a luggage tag. Somebody has had untidy hair ever since.', thanks: '“You should have seen his hair without it. Take something.”' },
  photo: { name: 'A photograph', found: 'A photograph, with a luggage tag. Two people are waving at you.', thanks: '“They still send me a card every winter. Take something.”' },
  letters: { name: 'A bundle of letters', found: 'A bundle of letters, with a luggage tag. None of them was ever opened.', thanks: '“At last! I shall forward them tomorrow. Take something.”' },
};
export const MISTER_LOST = {
  welcome: '“I do not sell, I swap. One thing is on the house, and one more for everything you bring me.”',
  bare: '“You have had your present. Bring me something that somebody misses, and you may choose again.”',
  gone: 'That place on the counter is empty.',
  choose: (left) => (left === 1 ? 'You may take one thing.' : `You may take ${left} things.`),
};

/** The room of the shop, or null on a floor that has none. */
export function shopRoom(seed) {
  const room = placeOf('lostproperty', seed);
  return room > 0 ? room : null;
}

/** What lies in the drawers of a hall anyway, worked out exactly as the game does it (fitDrawers in closeUpMethods.js). */
const drawersOf = (seed, { roomNum, roomType }, dresser) => fillDrawers(createSeededRng((seed ^ 0x51ed270b) + roomNum * 7919 + dresser * 104729), roomType === 'locked' && dresser === roomNum % DRESSERS ? roomNum + 1 : null);

/** A drawer for a lost thing: an empty one, and never the one with the key, or the next door would stay shut for ever. */
function chooseDrawer(seed, hall, roll) {
  const all = Array.from({ length: DRESSERS }, (_, dresser) => drawersOf(seed, hall, dresser).map(({ find }, drawer) => ({ dresser, drawer, find }))).flat();
  const empty = all.filter(({ find }) => !find || find.kind === 'receipt'); // as empty as before there were receipts, so that no lost thing moves
  const options = empty.length ? empty : all.filter(({ find }) => find.kind !== 'roomkey');
  const { dresser, drawer } = options[Math.floor(roll * options.length)];
  return { dresser, drawer, drawerIndex: dresser * DRAWERS.length + drawer };
}

/**
 * The halls they lie in. The way to the shop is cut into equal stretches of doors, and each has one, so whoever starts to look late
 * still finds some. A stretch without a fitting hall borrows the nearest one that is left.
 */
function chooseHalls(halls, doors, count, rng) {
  const left = [...halls];
  return Array.from({ length: Math.min(count, halls.length) }, (_, i) => {
    const roll = rng();
    const from = 1 + (i * doors) / count;
    const to = 1 + ((i + 1) * doors) / count;
    const own = left.filter(({ roomNum }) => roomNum >= from && roomNum < to);
    const away = ({ roomNum }) => Math.abs(roomNum - (from + to - 1) / 2);
    const hall = own.length ? own[Math.floor(roll * own.length)] : left.reduce((best, one) => (away(one) < away(best) ? one : best));
    left.splice(left.indexOf(hall), 1);
    return hall;
  }).sort((a, b) => a.roomNum - b.roomNum);
}

const known = new Map();
/** All lost things of a run, in the order of the doors: [{ id, room, dresser, drawer, drawerIndex }]. */
export function lostThings(seed) {
  if (known.has(seed)) return known.get(seed);
  const doors = (shopRoom(seed) ?? 1) - 1;
  const count = ON_FLOOR[floorOfRun(seed)] ?? 0;
  const rng = createSeededRng((seed ^ 0x1f83d9ab) >>> 0);
  const plans = count ? Array.from({ length: doors }, (_, i) => createRoomPlan(i + 1, seed)) : [];
  const lit = plans.filter(({ roomType }) => LIT.includes(roomType));
  const halls = lit.length >= count ? lit : plans.filter(({ roomType }) => [...LIT, 'dark'].includes(roomType));
  const kinds = Object.keys(LOST);
  const list = chooseHalls(halls, doors, count, rng).map((hall) => {
    const [id] = kinds.splice(Math.floor(rng() * kinds.length), 1);
    return { id, room: hall.roomNum, ...chooseDrawer(seed, hall, rng()) };
  });
  known.set(seed, list);
  if (known.size > 8) known.delete(known.keys().next().value);
  return list;
}
/** The lost thing in a drawer, or null. `drawerIndex` counts from 0 to 7 over both dressers of a hall. */
export const thingIn = (seed, room, drawerIndex) => lostThings(seed).find((thing) => thing.room === room && thing.drawerIndex === drawerIndex) ?? null;

// ---------------------------------------------------------------- finding, bringing, swapping
/** What a player has: found things in the bag, things given to Mister Lost, and the wares taken for them. */
export const createLostBag = () => ({ found: [], brought: [], taken: [] });

/** Puts a lost thing into the bag. Returns its words, or null if it is not lost in this run or has been found before. */
export function findThing(bag, seed, id) {
  if (bag.found.includes(id) || bag.brought.includes(id) || !lostThings(seed).some((thing) => thing.id === id)) return null;
  bag.found.push(id);
  return LOST[id].found;
}

/** Hands everything over the counter. Returns the things in order, each with what Mister Lost says about it. */
export function handOver(bag) {
  const list = bag.found.splice(0);
  bag.brought.push(...list);
  return list.map((id) => ({ id, name: LOST[id].name, says: LOST[id].thanks }));
}

/** How many wares you may still take. Gold plays no part in it. */
export const creditsOf = ({ brought, taken }) => Math.max(0, ON_THE_HOUSE + brought.length - taken.length);

/** Takes a ware from the counter: { ok: true, left } or { ok: false, why }. Whether you can use it is for the shop to ask first. */
export function takeWare(bag, ware) {
  if (bag.taken.includes(ware)) return { ok: false, why: MISTER_LOST.gone };
  if (creditsOf(bag) <= 0) return { ok: false, bare: true, why: MISTER_LOST.bare };
  bag.taken.push(ware);
  return { ok: true, left: creditsOf(bag) };
}

export const lostState = ({ found, brought, taken }) => ({ found: [...found], brought: [...brought], taken: [...taken] });

/**
 * Whatever a save or another page says, as a clean bag. Only things that are lost in this run count, each once, and only from rooms
 * the player has reached (`room`). `wares` are the ids on the counter. Never more is taken than was earned.
 */
export function readLostBag(state, seed, { room = Infinity, wares = [] } = {}) {
  const real = lostThings(seed).filter((thing) => thing.room <= room).map(({ id }) => id);
  const clean = (list, allowed) => [...new Set(Array.isArray(list) ? list : [])].filter((id) => allowed.includes(id));
  const shop = shopRoom(seed);
  const brought = shop !== null && room >= shop ? clean(state?.brought, real) : [];
  const found = clean(state?.found, real).filter((id) => !brought.includes(id));
  const taken = shop !== null && room >= shop ? clean(state?.taken, wares).slice(0, ON_THE_HOUSE + brought.length) : [];
  return { found, brought, taken };
}
