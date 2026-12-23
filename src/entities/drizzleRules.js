// The Drizzle: seven umbrellas that nobody came back for, hung by their crooks from a cord under the ceiling. Pure numbers, no page and no picture.
// Now and then they open, one after another, and it rains in their hall. It stays dry in three places: right under them (an umbrella is still
// an umbrella), in the strip before either end wall, where the guests used to shake their umbrellas out, and in a wardrobe.
// The rain puts out an open flame. A light held up at them sends them flying, but nobody needs one: the dry places are always near enough.
// All places are { x, z } in the world, as in coverRules.js: rooms lie end to end along -z. Heights are y above the floor.
// Behind which doors it hangs, and how often, stands in the table of the newcomers (world/newcomers.js): in the evening, Doors 010 to 049.
import { createSeededRng } from '../world/legacyRoomGeneration.js';
import { NEWCOMERS } from '../world/newcomers.js';
import { baysOf } from '../world/hallway.js';
import { readSeconds } from './coverRules.js';
import { lineClear } from './pathing.js';

const between = (value, low, high) => Math.max(low, Math.min(high, value));
/** How much of a warning is left: `factor` is the warning of the difficulty, `least` the smallest part that any of them leaves. No number counts as 1. */
const partLeft = (factor, least) => Math.max(least, Number(factor) || 1);
/** A hall has its own random numbers for it, the same for everybody who shares the seed. */
const rngFor = (seed, roomNum) => createSeededRng(((Number(seed) || 0) % 2 ** 32) + (Number(roomNum) || 0) * 7919 + 0x51d7a3);
const round3 = (value) => Math.round(value * 1000) / 1000;

export const DRIZZLE = {
  from: NEWCOMERS.drizzle.doors[0], to: NEWCOMERS.drizzle.doors[1], // the first and the last door behind which it may hang: the evening, when the guests came in out of the rain
  model: { down: 1.07, closed: 2.4, open: 3.0 }, // drizzle.glb: how far it reaches below the ceiling, and how wide it is along its cord, closed and open
  under: { half: 1.2, deep: 0.45 }, // the dry floor under the open canopies, from its middle: along the cord and across it. Four guests stand there side by side
  ends: 1.4, // metres before both end walls where no rain falls: whoever waits at a door, even a shut one, stays dry
  fromEnd: 4.5, // it hangs at least so far from the end walls, so that its own dry place and theirs are two
  apart: 1.6, // metres between its cord and a lamp that hangs in the middle of the hall
  beam: 0.7, // and between its cord and a beam of the ceiling: it hangs from the middle of a coffer
  first: 2.5, // seconds from the moment it is called until its cord trembles for the first time
  shiver: 2.6, least: 0.7, // seconds the cord trembles before they open, and the smallest part of them that any difficulty leaves.
  // Measured over 498 halls of the hotel and the Cellars: the farthest anybody stands from a dry place is 9.8 m, among the columns, 2.2 s at a walk.
  opens: 0.8, closes: 0.9, flies: 1.0, // as long as its clips: they open one after another, they close, they fly apart
  rains: 4, // seconds it rains: the rain clip twice
  dry: 7, spread: 0.25, // seconds between two rains, a quarter more or less each time
  quench: 0.15, soaks: 0.3, // seconds of rain that put out a flame, and that soak you to the skin
  mercy: 1.5, // seconds in which the rain does not soak somebody who has only just come in
  chill: 10, // what a soaking costs on Normal; the game's difficulty scales it like every other hit
  dries: 15, // seconds until a wet lighter strikes again. A torch does not mind the rain
  light: { miss: 1.2, holds: 0.5, middle: 0.7 }, // how near the middle of the canopies a beam must pass, for how long, and how far below the ceiling that middle is
  step: 0.25, // a longer step is taken in pieces, so that no slow picture lets anybody through a rain unseen
};
/** How far each light reaches up to them, in metres. */
export const LIGHTS = { lighter: 5, flashlight: 9 };

/** How often it rains: twice on Easy, three times on Normal and Hard, four times on Extreme and Hell. */
export const roundsFor = (factor = 1) => { const part = partLeft(factor, DRIZZLE.least); return part >= 1.15 ? 2 : part >= 0.85 ? 3 : 4; };

// ---------------------------------------------------------------- where it hangs, and where it is dry
/**
 * Where it hangs: over the way from door to door, as near the middle of the hall as it can, over free floor that four guests can stand on, and never
 * by a lamp that hangs from the ceiling. `hanging` are those lamps as { x, z }. Its cord runs across the hall. It would rather move along the hall
 * than aside, toward a wall. Returns null if a hall has no such place.
 */
export function drizzleSpot({ originZ = 0, endZ, width, entranceX = 0, exitX = 0, roomType }, colliders = [], hanging = []) {
  const length = originZ - endZ;
  if (!(length > 2 * DRIZZLE.fromEnd) || !(width > 0)) return null;
  const { under, model, fromEnd, apart } = DRIZZLE;
  const exit = roomType === 'dupe' ? 0 : exitX; // before two doors it does not hang nearer to one of them
  const lane = (z) => entranceX + (exit - entranceX) * ((originZ - z) / length);
  const side = Math.max(0, width / 2 - model.open / 2 - 0.3); // the open umbrellas keep clear of the walls
  const body = 0.4;
  const free = (x, z) => !colliders.some((box) => x + under.half + body > box.minX && x - under.half - body < box.maxX && z + under.deep + body > box.minZ && z - under.deep - body < box.maxZ);
  const lampsClear = (x, z) => hanging.every((lamp) => Math.abs(lamp.z - z) >= apart || Math.abs(lamp.x - x) >= model.open / 2 + apart);
  const beams = baysOf(length).pilasters.map((z) => originZ + z); // the ceiling beams cross the hall above the pilasters
  const middle = originZ - length / 2;
  for (const shift of [0, 0.6, -0.6, 1.2, -1.2, 1.8, -1.8, 2.4, -2.4, 3, -3]) {
    for (let step = 0; step <= length / 2; step += 0.25) {
      for (const z of step ? [middle - step, middle + step] : [middle]) {
        if (z > originZ - fromEnd || z < endZ + fromEnd || beams.some((beam) => Math.abs(beam - z) < DRIZZLE.beam)) continue;
        const x = between(lane(z) + shift, -side, side);
        if (free(x, z) && lampsClear(x, z)) return { x: round3(x), z: round3(z), rotY: 0 };
      }
    }
  }
  return null;
}

/** Everything about a hall that says where it rains. Worked out once, when it is called. */
export const dryPlaces = ({ originZ, endZ }, spot) => ({ originZ, endZ, spot });

/** What keeps a player dry: 'wardrobe', 'umbrellas', 'end' (the strip before an end wall), 'elsewhere' (outside its hall), or null: out in the rain. */
export function shelterOf({ x, z, hiding = false }, { originZ, endZ, spot }) {
  if (hiding) return 'wardrobe';
  if (!(z < originZ && z > endZ)) return 'elsewhere';
  if (z >= originZ - DRIZZLE.ends || z <= endZ + DRIZZLE.ends) return 'end';
  return spot && Math.abs(x - spot.x) <= DRIZZLE.under.half && Math.abs(z - spot.z) <= DRIZZLE.under.deep ? 'umbrellas' : null;
}

// ---------------------------------------------------------------- its clock
const PHASES = ['shivers', 'opens', 'rains', 'closes'];
const FLIES = 1e6; // the last two have numbers after every round
const lengthOf = (state, i) => [state.shiver, DRIZZLE.opens, DRIZZLE.rains, DRIZZLE.closes][i];

/** One for every hall it is called into. The seed says how long it stays quiet between two rains, the difficulty how long it warns and how often it rains. */
export function createDrizzle({ seed = 0, roomNum = 0, factor = 1 } = {}) {
  const part = partLeft(factor, DRIZZLE.least);
  const shiver = DRIZZLE.shiver * part;
  const rng = rngFor(seed, roomNum);
  const starts = [DRIZZLE.first];
  for (let i = 1; i < roundsFor(factor); i++) {
    const quiet = DRIZZLE.dry * part * (1 - DRIZZLE.spread + 2 * DRIZZLE.spread * rng());
    starts.push(round3(starts[i - 1] + shiver + DRIZZLE.opens + DRIZZLE.rains + DRIZZLE.closes + quiet));
  }
  // told: the last part of its round that this game has heard about. wet, soakedIn, dousedIn, shone: the player whose game this is.
  return { time: 0, shiver, starts, scattered: null, told: -1, wet: 0, wetIn: null, soakedIn: null, dousedIn: null, shone: 0 };
}

/**
 * What it does so many seconds after it was called: { mode, round, left }. mode is 'hangs', 'shivers', 'opens', 'rains', 'closes', 'flies' or 'gone',
 * round counts its rains from 0 (-1 before the first), left is how long this lasts. Only the time counts, so a party that shares it sees the same.
 * While it flies away, `why` says 'light' (somebody held a light up at them) or 'done' (it has rained often enough).
 */
export function drizzleAt(state, time = state.time) {
  const { starts, scattered } = state;
  const roundAt = (at) => { let round = -1; while (round + 1 < starts.length && at >= starts[round + 1]) round += 1; return round; };
  if (scattered !== null && time >= scattered) {
    const round = roundAt(scattered);
    return time < scattered + DRIZZLE.flies ? { mode: 'flies', round, left: scattered + DRIZZLE.flies - time, why: 'light' } : { mode: 'gone', round, left: 0, why: 'light' };
  }
  const round = roundAt(time);
  if (round < 0) return { mode: 'hangs', round, left: starts[0] - time };
  let at = starts[round];
  for (let i = 0; i < PHASES.length; i++) {
    const end = at + lengthOf(state, i);
    if (time < end) return { mode: PHASES[i], round, left: end - time };
    at = end;
  }
  if (round < starts.length - 1) return { mode: 'hangs', round, left: starts[round + 1] - time };
  return time < at + DRIZZLE.flies ? { mode: 'flies', round, left: at + DRIZZLE.flies - time, why: 'done' } : { mode: 'gone', round, left: 0, why: 'done' };
}

/** Whether something has to be done now: from the first tremble of the cord until the rain stops. The Lodger keeps still meanwhile. */
export const drizzleDanger = (state) => ['shivers', 'opens', 'rains'].includes(drizzleAt(state).mode);

/** When the rain of a round begins and ends, cut short where a light has sent them flying. */
const rainOf = (state, round) => {
  const from = state.starts[round] + state.shiver + DRIZZLE.opens;
  return { from, to: Math.min(from + DRIZZLE.rains, state.scattered ?? Infinity) };
};
/** The seconds in which it rains, round by round. A round whose rain a light has stopped before it began is left out. */
export const rainsOf = (state) => state.starts.map((_, round) => rainOf(state, round)).filter(({ from, to }) => to > from);

/** How long it rains between two moments, and in which round. Asked in every step, so it makes no lists. */
const wetting = { seconds: 0, round: null };
function rainBetween(state, from, to) {
  wetting.seconds = 0;
  wetting.round = null;
  const stop = state.scattered ?? Infinity;
  for (let round = 0; round < state.starts.length; round++) {
    const begins = state.starts[round] + state.shiver + DRIZZLE.opens;
    const wet = Math.min(begins + DRIZZLE.rains, stop, to) - Math.max(begins, from);
    if (wet > 0) { wetting.seconds += wet; wetting.round = round; }
  }
  return wetting;
}

/** The number of a part of its life, so that every game tells each one once, however its clock jumps. */
const ordinalOf = ({ mode, round }) => (mode === 'flies' ? FLIES : mode === 'gone' ? FLIES + 1 : mode === 'hangs' ? round * 5 + 4 : round * 5 + PHASES.indexOf(mode));

/**
 * Tells what has begun since the last time. Whoever has missed the tremble of the cord while it is still to rain hears it all the same, together
 * with what came after it in that round. A rain that is over already is not told again: then only that they close, or nothing while they hang.
 */
function tell(state, now, events) {
  const ordinal = ordinalOf(now);
  if (ordinal <= state.told) return;
  const first = now.round * 5;
  if (ordinal >= FLIES) {
    if (state.told < FLIES) events.push('flies');
    if (now.mode === 'gone') events.push('gone');
  } else if (ordinal - first <= 2) {
    for (let k = Math.max(state.told + 1, first); k <= ordinal; k++) events.push(PHASES[k - first]);
  } else if (now.mode === 'closes' || (state.told >= first && state.told < first + 3)) events.push('closes'); // a game that saw this rain begin sees it end
  state.told = ordinal;
}

/**
 * One step. `player` is the one whose game this is: `shelter` what shelterOf says about them, `since` seconds since they came into this hall,
 * `flame` whether a lit lighter burns in their hand. Returns 'shivers', 'opens', 'rains', 'closes', 'flies' and 'gone' as they begin,
 * and 'douses' (the flame goes out) and 'soaks' (wet to the skin) at most once in each rain.
 */
export function stepDrizzle(state, dt, player = {}) {
  if (!(dt > 0) || !Number.isFinite(dt)) return [];
  if (dt > DRIZZLE.step) {
    const all = [];
    for (let left = Math.min(dt, 600); left > 1e-9; left -= DRIZZLE.step) all.push(...stepDrizzle(state, Math.min(DRIZZLE.step, left), player));
    return all;
  }
  const events = [];
  const from = state.time;
  state.time += dt;
  tell(state, drizzleAt(state), events);
  const { shelter = null, since = Infinity, flame = false } = player;
  const { seconds, round } = rainBetween(state, from, state.time);
  if (!seconds || shelter || !(since >= DRIZZLE.mercy)) return events;
  if (state.wetIn !== round) Object.assign(state, { wetIn: round, wet: 0 });
  state.wet += seconds;
  if (flame && state.dousedIn !== round && state.wet >= DRIZZLE.quench) { state.dousedIn = round; events.push('douses'); }
  if (state.soakedIn !== round && state.wet >= DRIZZLE.soaks) { state.soakedIn = round; events.push('soaks'); }
  return events;
}

// ---------------------------------------------------------------- a light held up at them
/** The middle of the canopies, where a light has to reach. `ceiling` is the height of the ceiling it hangs from. */
export const canopyOf = (spot, ceiling) => ({ x: spot.x, y: ceiling - DRIZZLE.light.middle, z: spot.z });

/**
 * Whether a light in somebody's hand reaches them: `kind` is 'lighter' or 'flashlight', `eyes` { x, y, z } where it is held, `look` the way it
 * points (any length). It reaches as far as LIGHTS says, its beam has to pass near the middle of the canopies, and no light goes through an inner wall.
 */
export function lightReaches({ kind, eyes, look }, canopy, walls = []) {
  const reach = Object.hasOwn(LIGHTS, kind ?? '') ? LIGHTS[kind] : 0;
  const length = look ? Math.hypot(look.x, look.y, look.z) : 0;
  if (!reach || !(length > 0) || ![eyes?.x, eyes?.y, eyes?.z].every(Number.isFinite)) return false;
  const [dx, dy, dz] = [canopy.x - eyes.x, canopy.y - eyes.y, canopy.z - eyes.z];
  const away = Math.hypot(dx, dy, dz);
  const along = (dx * look.x + dy * look.y + dz * look.z) / length;
  if (!(along > 0) || away > reach) return false;
  return Math.sqrt(Math.max(0, away * away - along * along)) <= DRIZZLE.light.miss && lineClear(walls, eyes, canopy);
}

/** Sends them flying: 'scatters', or null if they are flying or gone already. The next stepDrizzle tells 'flies' to this game; tell the others with drizzleState. */
export function scatterDrizzle(state) {
  const { mode } = drizzleAt(state);
  if (mode === 'flies' || mode === 'gone') return null;
  state.scattered = state.time;
  return 'scatters';
}

/** One step of the light of the player whose game this is. `reaches` is what lightReaches says. Held on them long enough, it sends them flying. */
export function shineOn(state, dt, reaches) {
  if (!reaches) state.shone = 0;
  else if (dt > 0) state.shone += dt;
  return state.shone >= DRIZZLE.light.holds ? scatterDrizzle(state) : null;
}

// ---------------------------------------------------------------- what the others see
/** What the others have to know: its clock, and whether somebody's light has sent it flying. Whose rain falls on whom stays with each game. */
export const drizzleState = ({ time, scattered }) => ({ time: round3(time), scattered: scattered === null ? null : round3(scattered) });

/** Whatever comes over the network, or null if it makes no sense. */
export function readDrizzle(raw) {
  if (!raw || typeof raw !== 'object') return null;
  const time = readSeconds(raw.time);
  if (time === null) return null;
  if (raw.scattered === null || raw.scattered === undefined) return { time, scattered: null };
  const scattered = readSeconds(raw.scattered);
  return scattered === null || scattered > time ? null : { time, scattered };
}

/**
 * Joins what somebody else knows to our own. Umbrellas that anybody has sent flying stay gone, and nothing brings them back; the clock is the leader's.
 * The word of the leader often comes a moment before or after our own clock gets there. What it has changed is told by the next stepDrizzle.
 */
export function mergeDrizzle(state, raw, fromLeader = false) {
  const theirs = readDrizzle(raw);
  if (!theirs) return false;
  if (state.told >= FLIES || state.scattered !== null) return true; // it does not come back, and once on its way no clock calls it back
  if (fromLeader && Math.abs(theirs.time - state.time) > 0.1) state.time = theirs.time;
  if (theirs.scattered !== null && state.scattered === null) state.scattered = between(state.time - (theirs.time - theirs.scattered), 0, state.time);
  return true;
}

// ---------------------------------------------------------------- what it looks like
/** How brightly the lamps of its hall burn, from 0 to 1: they sink while it rains, and slowly enough that nothing ever flickers. */
export function lampsAt(state, time = state.time) {
  let wet = 0;
  for (let round = 0; round < state.starts.length; round++) {
    const { from, to } = rainOf(state, round);
    if (to <= from) continue;
    const coming = between((time - (from - DRIZZLE.opens)) / DRIZZLE.opens, 0, 1);
    const going = between(1 - (time - to) / DRIZZLE.closes, 0, 1);
    wet = Math.max(wet, Math.min(coming, going));
  }
  return 1 - 0.4 * wet * wet * (3 - 2 * wet);
}

/**
 * When to fade them out while they fly apart, in seconds of their last clip: { from, to }. They fly 4 m in that second, fastest at first.
 * Where a side wall is nearer than that, they have faded before they would reach it.
 */
export function fadeOf({ width }, spot) {
  const room = width / 2 - Math.abs(spot.x) - DRIZZLE.model.open / 2 - 0.3;
  if (room >= 4) return { from: 0.65, to: DRIZZLE.flies };
  const to = Math.max(0.04, 1 - Math.sqrt(1 - Math.max(0, room) / 4)) * DRIZZLE.flies;
  return { from: Math.max(0, to - 0.35), to };
}

/** What players read. `tip` stands on the page after a fall. */
export const DRIZZLE_WORDS = {
  warning: 'The umbrellas are opening! Get under them, to a door, or into a wardrobe.',
  soaked: 'Soaked to the skin.',
  wet: 'Soaked to the skin, and so is your lighter. It will not strike until it has dried.',
  doused: 'The rain has put your lighter out. It will not strike again until it has dried.',
  damp: 'It will not strike. The lighter is still wet.',
  dried: 'Your lighter has dried.',
  scattered: 'The umbrellas fly apart in the light. The Drizzle is gone.',
  done: 'The umbrellas close for the last time and fly away down the hall.',
  tip: 'When the umbrellas open, it rains in the hall. Right under them it stays dry: an umbrella is still an umbrella.',
};
