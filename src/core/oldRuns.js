// A run that an older building saved goes on in this one: on the same floor, behind the same door, with what was carried. Pure, so it can be tested.
// The saves that players have come from the live game (1.0.2.3 to 1.1.9.5, which never wrote a `building`) and from earlier copies of this one (building 1 and 2).
// The live game counted rooms from 0 to 100 on both floors and put Cellars seeds from 2 ** 32 on (src/world/floors.js there), as this one does,
// so room N stays room N: hotel Door 037 is Door 037 here, and its Cellars Door 137 (room 37) is C37.
// What happened in the room itself is not taken over: its puzzle starts afresh, and the player stands at its entrance.
import { MOST_OF_A_KIND, isStacked } from './runRules.js';
import { CELLAR_SEED, FLOORS, doorName, floorOfRun, lastRoomOf, seedForFloor } from '../world/floors.js';
import { ITEM_NAMES, itemName } from '../data/itemNames.js';
import { DIFFICULTIES, readRules } from '../data/houseRules.js';

/** Everything a bag can hold here. A room key is left out on purpose: it belongs to the puzzle of its room, which starts afresh. */
export const KEPT = Object.keys(ITEM_NAMES).filter((id) => id !== 'key');
const LAMPS = ['lighter', 'flashlight'];
const ICONS = { lighter: '🔥', flashlight: '🔦', vitamins: '☕', lockpick: '📌', crucifix: '🔕', receipt: '🧾' };
/**
 * What the Cloakroom of the live game asked for one of each thing (1.1.9.5: one torch 90, two lockpicks 45, so 23 each, rounded up; two vitamins 40, one crucifix 140).
 * Today this building has all of them. If one is ever taken out of the game, an old save is paid this for each one it carries.
 */
export const OLD_PRICES = { flashlight: 90, lockpick: 23, vitamins: 20, crucifix: 140 };
/** For a thing that none of our shops ever sold: the least the Cloakroom asks for one thing. */
export const SOME_PRICE = 20;
const BAG = 6;

const whole = (value, low, high) => Math.max(low, Math.min(high, Math.floor(Number(value) || 0)));

/** How the live game wrote a door: three digits, the Cellars counted on from 101 (Door 137 is room 37 below). */
export const liveDoorName = (room, seed) => String(Number(room) + (Number(seed) >= CELLAR_SEED ? 100 : 0)).padStart(3, '0');

/** Which floor a saved run is on, and its seed here; null if this building has no such floor, or keeps no saves of it. */
function placeOf(run, building) {
  const seed = Number(run.sessionSeed);
  if (!Number.isSafeInteger(seed) || seed <= 0) return null;
  if (run.building === undefined) { // the live game: the hotel, and the Cellars from 2 ** 32 on
    const floor = seed >= CELLAR_SEED ? 2 : 1;
    return { floor, seed: seedForFloor(seed % CELLAR_SEED, floor) };
  }
  if (!Number.isInteger(run.building) || run.building < 1 || run.building >= building) return null; // a newer building, or none we know
  const floor = floorOfRun(seed);
  return FLOORS[floor]?.saves ? { floor, seed } : null;
}

/**
 * The bag of an old save, as this building has it: own names, stacks of up to fifty, lamps with their fuel.
 * A thing this building has not got (`kept` says what it has) is paid at its old price instead. A key, or anything used up, is not taken over.
 */
export function carryBag(list, kept = KEPT) {
  const bag = [];
  const sold = [];
  for (const item of Array.isArray(list) ? list.slice(0, BAG) : []) {
    if (!item || typeof item !== 'object') continue;
    const id = String(item.id ?? '').slice(0, 32);
    if (!id || id === 'key') continue;
    const lamp = LAMPS.includes(id);
    const pieces = lamp ? 1 : isStacked(id) ? whole(item.charges, 0, MOST_OF_A_KIND) : Number(item.charges) > 0 ? 1 : 0;
    if (!pieces) continue; // used up
    if (!kept.includes(id)) {
      const name = itemName(id, String(item.name || 'thing').slice(0, 32));
      sold.push({ id, name, pieces, gold: pieces * (Object.hasOwn(OLD_PRICES, id) ? OLD_PRICES[id] : SOME_PRICE) });
      continue;
    }
    const fuel = Math.max(0, Math.min(100, Number(item.charges) || 0));
    const count = whole(item.charges, 1, MOST_OF_A_KIND);
    const thing = lamp ? { charges: fuel, maxCharges: 100 }
      : isStacked(id) ? { charges: pieces, maxCharges: MOST_OF_A_KIND }
      : { charges: count, maxCharges: Math.max(count, whole(item.maxCharges, 1, MOST_OF_A_KIND)) };
    const same = bag.find((held) => held.id === id);
    if (same && lamp) same.charges = Math.max(same.charges, thing.charges); // one lamp of a kind: the fuller one
    else if (same) same.charges = Math.min(same.maxCharges, same.charges + thing.charges);
    else bag.push({ id, name: itemName(id), icon: ICONS[id] ?? '•', ...thing });
  }
  return { bag, sold };
}

/**
 * Turns a run saved by an older building (`run`, as it lay in the save) into one of this building (`building`).
 * Returns { run, floor, door, was, sold } or null if it cannot be understood (or is of this building already). `door` is the name of its door here,
 * `was` the one it had then, `sold` what was paid in gold for things this building has not got. `kept`: what a bag can hold here.
 */
export function carryRun(run, building, kept = KEPT) {
  if (!run || typeof run !== 'object' || run.mode !== 'legacy') return null;
  const place = placeOf(run, building);
  const room = Number(run.currentRoomNum);
  if (!place || !Number.isInteger(room) || room < 0 || room > lastRoomOf(place.seed)) return null;
  const { bag, sold } = carryBag(run.inventory, kept);
  const held = Array.isArray(run.inventory) ? run.inventory[Number(run.selectedSlot)]?.id : undefined;
  const revives = Number(run.revivesLeft ?? 1);
  const lastEntityRoom = Number(run.lastEntityRoom);
  const carried = {
    mode: 'legacy',
    building,
    ...(typeof run.runId === 'string' && run.runId ? { runId: run.runId.slice(0, 64) } : {}), // the oldest saves had none: the run gets one when it goes on
    sessionSeed: place.seed,
    currentRoomNum: room,
    hp: Math.max(1, Math.min(100, Number(run.hp) || 100)),
    gold: whole(run.gold, 0, Number.MAX_SAFE_INTEGER) + sold.reduce((sum, { gold }) => sum + gold, 0),
    inventory: bag,
    selectedSlot: Math.max(0, bag.findIndex((item) => item.id === held)),
    itemLightOn: run.itemLightOn !== false,
    revivesLeft: Number.isFinite(revives) ? whole(revives, 0, 3) : 1,
    goldBanked: whole(run.goldBanked, 0, Number.MAX_SAFE_INTEGER),
    bankedSpent: whole(run.bankedSpent, 0, Number.MAX_SAFE_INTEGER),
    ...(Number.isFinite(lastEntityRoom) ? { lastEntityRoom: Math.min(room, lastEntityRoom) } : {}),
    ...(Number.isInteger(run.lampsLit) ? { lampsLit: run.lampsLit } : {}),
    ...(run.building >= 3 && run.lost && typeof run.lost === 'object' ? { lost: run.lost } : {}), // lost things found so far (cleaned on reading)
    ...(room === 50 ? { libraryMet: false } : {}), // Door 050 was the Concierge's corridor then: the library's entrance is still to come
    difficulty: DIFFICULTIES.includes(run.difficulty) ? run.difficulty : 'Normal',
    rules: readRules(run.rules),
    assisted: run.assisted === true,
    fell: run.fell === true,
    unhurtDoors: whole(run.unhurtDoors, 0, Number.MAX_SAFE_INTEGER),
  };
  const was = run.building === undefined ? liveDoorName(room, run.sessionSeed) : doorName(room, place.seed);
  return { run: carried, floor: place.floor, door: doorName(room, place.seed), was, sold };
}

const listed = (names) => (names.length < 2 ? names.join('') : `${names.slice(0, -1).join(', ')} and ${names[names.length - 1]}`);

/** What the title screen tells about it, once, in plain words. */
export function carriedWords({ floor, door, was, sold = [] }) {
  const where = floor === 2 ? 'The Cellars have' : 'The hotel has';
  const before = was && was !== door ? `, which was Door ${was}` : '';
  const gold = sold.reduce((sum, thing) => sum + thing.gold, 0);
  const paid = sold.length ? ` Your ${listed(sold.map(({ name }) => name))} ${sold.length === 1 ? 'is' : 'are'} not made any more, so you have ${sold.length === 1 ? 'its' : 'their'} price instead: ${gold} gold.` : '';
  return `${where} been rebuilt since your last visit. Your run goes on at Door ${door}${before}.${paid}`;
}
