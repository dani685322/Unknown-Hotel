// The Runner: the red and gold carpet of the grand stair, on its way to be put away. It lies down the middle of a hall like any runner, a little
// short of both doors. When somebody walks onto its far end it rolls itself up from there, toward the door they came in by, and whoever is still
// standing on it is put away with it. Pure numbers, no page and no picture.
//   lies    flat, and does nothing to whoever keeps to the floor beside it
//   stirs   somebody stands on it within six metres of its far end: the tassels there stir. Step off it: to the side, to a door, into a wardrobe
//   rolls   a slow half turn, then on at 5.76 m/s, a little slower than a walk. It takes whoever it reaches on the carpet and carries them along
//   rests   rolled up, with its tongue out, a little before the door you came in by: put away. Whoever is inside rocks out, or a friend unrolls it
//   flat    it has let go of everybody, and is only a short rug now
// All places are { x, z } in the world: rooms lie end to end along -z, as hotelLayout.js gives them, and the carpet lies along x = 0.
// Where the roll is depends on the time alone, so a party that shares the moment it stirred sees the same roll. Each game decides for its own
// player whether it is caught, and tells the others; whoever is inside is told by their own game, as with every other hit.
// It lies only in the hotel: below, Clatter's rails run down the middle of every hall it would suit. In which halls, and how often, stands in the
// table of the newcomers (world/newcomers.js). Its constants are STAIR_RUNNER, because graphics/wallpaper.js already gives the hall's own rug the name RUNNER.
import { createRoomPlan, createSeededRng } from '../world/legacyRoomGeneration.js';
import { floorOfRun, floorRecord } from '../world/floors.js';
import { NEWCOMERS } from '../world/newcomers.js';
import { readSeconds } from './coverRules.js';
import { keyRunRoom } from './keyRun.js';

/** Where the seed lays it: from which door to which, in which share of the halls that suit it, how many doors at least between two, and on which floors. */
const LAID = NEWCOMERS.runner;

export const STAIR_RUNNER = {
  half: 0.95, // half the width of the carpet
  off: 1.2, foot: 0.25, // whoever stands farther than this from its middle line, or this far beyond an end, has both feet on the floor
  ends: 1.6, // metres of bare floor between the carpet and each end wall: the doorways stay free
  wide: 1.09, // half the width of the roll with its tassels: so much free floor it needs beside its middle line
  springs: 6, // somebody on the carpet within this many metres of its far end wakes it
  warning: 2, least: 0.7, // seconds the tassels stir, and the smallest part of them that any difficulty leaves
  curls: 0.8, // seconds of its first slow half turn before it runs
  turn: 1.728, creep: 1.08, chase: 5.76, // metres of floor for one turn of the roll; creep is one turn in 1.6 s, chase two in 0.6 s
  radius: 0.275, tuck: 0.45, tongue: 1.78, // the roll; where somebody stands when it takes them, and the tip of its tongue, from the middle of the roll
  shuts: 0.52, // seconds into the tuck when the tongue has come down over them
  behind: 2.65, // free floor its unrolling needs behind it
  bite: 20, squeeze: 4, holds: 6, rocks: 8, // what the tuck costs, what every second costs while it lies still with you inside, how long it keeps you then, and how many rocks free you
  unrolls: 1.2, reach: 2.6, // seconds a friend keeps still with E to unroll it, and from how far
  from: LAID.doors[0], // the first door it lies behind
  clips: { creep: 1.6, chase: 0.6, tuck: 0.7, unroll: 1.2 }, // seconds of each clip in runner.glb
};

const NOBODY = [];
const MODES = ['lies', 'stirs', 'rolls', 'rests', 'flat'];
const HALLWAYS = ['standard', 'dark', 'locked', 'dupe'];
const between = (value, low, high) => Math.max(low, Math.min(high, value));
/** How much of a warning is left: `factor` is the warning of the difficulty, `least` the smallest part that any of them leaves. No number counts as 1. */
const partLeft = (factor, least) => Math.max(least, Number(factor) || 1);
const isName = (id) => typeof id === 'string' && id.length > 0 && id.length <= 40;
const isPlace = (one) => Boolean(one) && Number.isFinite(one.x) && Number.isFinite(one.z);

// ---------------------------------------------------------------- where it lies
/** A hallway with a free middle from door to door: not a sitting room, where a billiard table or a rug stands in the way. Never a big room or a landmark. */
export const runnerFits = ({ roomType, variation } = {}) => HALLWAYS.includes(roomType) && variation !== 'salon';

const placed = new Map();
/**
 * The halls of a run it lies in, the same for everybody who shares the seed: Set(room numbers). From Door 010, never two within five doors, only in the hotel.
 * No visitor comes into such a hall: chooseEntityEncounter names nobody there. It is a trap and no visitor, so it leaves no quiet doors behind either.
 */
export function runnerRooms(seed) {
  const key = Number(seed) || 0;
  if (placed.has(key)) return placed.get(key);
  const rooms = new Set();
  const floor = floorOfRun(key);
  if (LAID.floors.includes(floor)) {
    const rng = createSeededRng((((key % 2 ** 32) ^ 0x7a3c1e55) + floor * 0x9e3779b1) >>> 0);
    let before = -Infinity;
    for (let room = 1; room < floorRecord(key).rooms; room++) {
      const roll = rng(); // one number for every door, so that one room does not change all that follow
      if (room < LAID.doors[0] || room > LAID.doors[1] || room - before < LAID.apart || roll >= LAID.often || (floor === 1 && keyRunRoom(room)) || !runnerFits(createRoomPlan(room, key))) continue; // none on the Key Run
      rooms.add(room);
      before = room;
    }
  }
  placed.set(key, rooms);
  if (placed.size > 8) placed.delete(placed.keys().next().value);
  return rooms;
}

/** The carpet of a hall: the z of its near end (by the door you came in by) and of its far end, its length, and how far the roll comes before it rests. */
export function runnerStrip({ originZ, endZ }) {
  const near = originZ - STAIR_RUNNER.ends;
  const far = endZ + STAIR_RUNNER.ends;
  return { near, far, length: near - far, last: Math.max(0, near - far - STAIR_RUNNER.tongue) };
}
/** Whether somebody stands on the carpet, rather than on the floor beside it or before a door. Nobody in a wardrobe does. */
export const onRunner = ({ far, length }, { x, z, hiding = false }) => !hiding && Math.abs(x) < STAIR_RUNNER.off && z - far >= -STAIR_RUNNER.foot && z - far <= length + STAIR_RUNNER.foot;
const wakes = (state, guest) => isPlace(guest) && onRunner(state, guest) && guest.z - state.far <= STAIR_RUNNER.springs;

// ---------------------------------------------------------------- the carpet
/** Seconds the tassels stir before it rolls. `factor` is the warning of the difficulty. */
export const runnerWarning = (factor = 1) => STAIR_RUNNER.warning * partLeft(factor, STAIR_RUNNER.least);

/** It lies down the middle of a hall from `originZ` (the door you come in by) to `endZ`. `untold`: what a message has changed and nobody has been told yet. */
export const createRunner = ({ originZ, endZ, factor = 1 }) => ({
  mode: 'lies', time: 0, known: 0, warning: runnerWarning(factor), ...runnerStrip({ originZ, endZ }), swept: null, caught: false, held: [], untold: [],
});

/** How far the middle of the roll has come from the far end, `time` seconds after the tassels began to stir. Only the time counts. */
export function rolledAt({ warning, last }, time) {
  const rolling = time - warning;
  if (!(rolling > 0)) return 0;
  return Math.min(last, STAIR_RUNNER.creep * Math.min(rolling, STAIR_RUNNER.curls) + STAIR_RUNNER.chase * Math.max(0, rolling - STAIR_RUNNER.curls));
}
/** Seconds after the first stir when it comes to rest. */
export const restsAt = ({ warning, last }) => warning + (last <= STAIR_RUNNER.creep * STAIR_RUNNER.curls ? last / STAIR_RUNNER.creep : STAIR_RUNNER.curls + (last - STAIR_RUNNER.creep * STAIR_RUNNER.curls) / STAIR_RUNNER.chase);

/** What to draw: the mode, the middle of the roll (z, and metres from the far end), how fast it goes, the clip that fits, and how far the stir has grown (0 to 1). */
export function runnerAt(state) {
  const { mode, time, warning, far } = state;
  const along = mode === 'lies' ? 0 : rolledAt(state, time);
  const clip = mode !== 'rolls' ? null : time - warning < STAIR_RUNNER.curls ? 'creep' : 'chase';
  return { mode, along, z: far + along, speed: clip ? STAIR_RUNNER[clip] : 0, clip, stir: mode === 'lies' ? 0 : Math.min(1, time / state.warning) };
}

/** Whether it asks something of whoever is in its hall now: from the first stir until it rests. Then the small ones keep still, and it is an announced danger. */
export const runnerDanger = ({ mode }) => mode === 'stirs' || mode === 'rolls';
/** Whether it holds somebody: then it must not be cleared, and it stays an announced danger too. */
export const runnerHolds = ({ held }) => held.length > 0;

/** Wakes it at once, whoever stands where: for an administrator, and for the tests. */
export function springRunner(state) {
  if (state.mode !== 'lies') return false;
  Object.assign(state, { mode: 'stirs', time: 0, known: 0 });
  return true;
}

/**
 * One step. `guests` are all who may wake it: only the game that leads the room gives them, the others hear from it. While `danger` is true,
 * because something else is about, it does not wake. Returns 'stirs', 'rolls' and 'rests' as they happen; state.swept says how far the roll came.
 */
export function stepRunner(state, dt, { guests = NOBODY, danger = false } = {}) {
  const events = state.untold.splice(0); // the leader's word may have come a moment before our own clock
  state.swept = null;
  if (!(dt > 0)) return events;
  if (state.mode === 'lies') {
    if (!danger && guests.some((guest) => wakes(state, guest)) && springRunner(state)) events.push('stirs');
    return events;
  }
  if (state.mode !== 'stirs' && state.mode !== 'rolls') return events;
  const from = rolledAt(state, state.time);
  state.time += dt;
  state.known += dt;
  if (state.mode === 'stirs' && state.time >= state.warning) { state.mode = 'rolls'; events.push('rolls'); }
  if (state.mode !== 'rolls') return events;
  const to = rolledAt(state, state.time);
  state.swept = { from, to }; // the whole stretch of this step, so that a slow screen cannot make it roll over anybody unseen
  if (to >= state.last) { state.mode = 'rests'; events.push('rests'); }
  return events;
}

/**
 * Whether it takes a player in this step: somebody on the carpet whom the roll has reached, from just behind its middle to the tuck before it.
 * Never in a wardrobe, never twice, and never before this game has known for a whole warning that it stirs: nobody is taken by what they could not hear.
 */
export function runnerCatches(state, player) {
  const { swept } = state;
  if (!swept || state.caught || !isPlace(player) || player.hiding || state.known < state.warning - 1e-9) return false;
  const along = player.z - state.far;
  if (!onRunner(state, player) || along < swept.from - STAIR_RUNNER.radius || along > swept.to + STAIR_RUNNER.tuck) return false;
  state.caught = true;
  return true;
}

// ---------------------------------------------------------------- who is inside
const lieFlat = (state) => { Object.assign(state, { mode: 'flat', held: [], swept: null }); return 'unrolls'; };
/** Somebody's game says they have been caught: they are inside it now. Returns whether that is news. */
export function holdGuest(state, id) {
  if (!isName(id) || state.held.includes(id) || !['stirs', 'rolls', 'rests'].includes(state.mode)) return false; // their roll may be a moment ahead of ours
  state.held.push(id);
  return true;
}
/** Somebody is out again, or has fallen. When it lies still and the last one is out, it unrolls: returns 'unrolls', otherwise null. */
export function freeGuest(state, id) {
  const at = state.held.indexOf(id);
  if (at < 0) return null;
  state.held.splice(at, 1);
  return state.mode === 'rests' && !state.held.length ? lieFlat(state) : null;
}
/**
 * A friend has unrolled it: everybody inside is out. Only while it lies still; with `anywhere` (a Do Not Disturb sign) also while it rolls.
 * Returns 'unrolls' or null. Its unrolling runs back roomBehind() metres at most: where that is less than STAIR_RUNNER.behind, let it only lie still.
 */
export function unrollRunner(state, anywhere = false) {
  if (!(state.mode === 'rests' || (anywhere && (state.mode === 'rolls' || state.mode === 'stirs')))) return null;
  return lieFlat(state);
}
/** Free floor behind the middle of the roll, toward the far wall, where it is now. */
export const roomBehind = (state) => rolledAt(state, state.time) + STAIR_RUNNER.ends;

/** Where somebody comes out beside the roll, on `side` (-1 or 1) if there is room: nothing closer than 0.45 m, and not against a side wall. */
export function freedAt(state, { colliders = NOBODY, width = 10.5 } = {}, side = 1) {
  const z = state.far + rolledAt(state, state.time);
  const way = side < 0 ? -1 : 1;
  const room = (x, at) => Math.abs(x) <= width / 2 - 0.9 && !colliders.some((box) => Math.hypot(x - between(x, box.minX, box.maxX), at - between(at, box.minZ, box.maxZ)) < 0.45);
  for (const aside of [1.5, 1.9, 2.3, 2.7, 3.1]) for (const sign of [way, -way]) for (const dz of [0, 0.5, -0.5, 1, -1]) if (room(sign * aside, z + dz)) return { x: sign * aside, z: z + dz };
  return { x: way * 1.5, z };
}

/** Your own time inside. `rocks` counts, `last` is the way of the last rock, `still` the seconds it has lain still with you in it. */
export const createCaptive = () => ({ mode: 'inside', time: 0, still: 0, rocks: 0, last: 0, squeezes: 0, why: null });

/**
 * One step inside. `resting`: whether the roll has come to rest. While it rolls you are only carried. Once it lies still it squeezes once a second,
 * the first time a second after it stopped, and after STAIR_RUNNER.holds seconds it lets go. Returns 'squeezes' (each costs STAIR_RUNNER.squeeze) and 'out'.
 */
export function stepCaptive(captive, dt, resting) {
  if (captive.mode !== 'inside' || !(dt > 0)) return [];
  captive.time += dt;
  if (!resting) return [];
  const before = captive.still;
  captive.still = Math.min(STAIR_RUNNER.holds, captive.still + dt);
  const events = [];
  // Every whole second that has gone by in this step, however long it was; the one that falls together with letting go does not come.
  for (let second = Math.floor(before + 1e-9) + 1; second <= Math.min(captive.still, STAIR_RUNNER.holds - 0.5) + 1e-9; second++) { captive.squeezes += 1; events.push('squeezes'); }
  if (captive.still >= STAIR_RUNNER.holds - 1e-9) { Object.assign(captive, { mode: 'out', why: 'let go' }); events.push('out'); }
  return events;
}
/** A press of A (-1) or D (1) inside. Only once it lies still, and only a press the other way from the last one rocks it. Returns 'rocks', 'out' or null. */
export function rockCaptive(captive, side, resting) {
  if (captive.mode !== 'inside' || !resting || (side !== -1 && side !== 1) || side === captive.last) return null;
  captive.last = side;
  captive.rocks += 1;
  if (captive.rocks < STAIR_RUNNER.rocks) return 'rocks';
  Object.assign(captive, { mode: 'out', why: 'rocked' });
  return 'out';
}
/** A friend has unrolled the carpet you are in. Returns 'out' or null. */
export function unrollCaptive(captive) {
  if (captive.mode !== 'inside') return null;
  Object.assign(captive, { mode: 'out', why: 'unrolled' });
  return 'out';
}
/** One step of unrolling it for a friend: you stay close and keep still, as when you help somebody up. Returns 'unrolling', 'done' or 'stopped'. */
export function stepUnroll(help, dt, { distance, moving = false, resting = false, someoneInside = false }) {
  if (!resting || !someoneInside || moving || !(distance <= STAIR_RUNNER.reach + 0.4)) return 'stopped';
  help.time = (help.time ?? 0) + dt;
  return help.time >= STAIR_RUNNER.unrolls ? 'done' : 'unrolling';
}

// ---------------------------------------------------------------- the party
/** What the others have to know. The leader sends it when it stirs, when it rests, and to whoever comes in later. */
export const runnerState = ({ mode, time, held }) => ({ mode, time: Math.round(time * 1000) / 1000, held: [...held] });

/** Whatever comes over the network or out of a save, or null if it makes no sense. */
export function readRunner(message) {
  if (!message || typeof message !== 'object' || !MODES.includes(message.mode)) return null;
  const time = readSeconds(message.time);
  if (time === null || time > 600 || (message.held !== undefined && !Array.isArray(message.held))) return null;
  return { mode: message.mode, time, held: [...new Set((message.held ?? []).filter(isName))].slice(0, 16) };
}

/**
 * Joins what the leader knows to our own. Only the leader says when it stirs, and it never goes back. Whoever hears of the stir starts their own
 * full warning then; whoever comes in while it rolls already sees it where it is, but is not taken until they have known of it for a whole warning.
 * What it has changed is told by the next stepRunner. Returns whether the message made sense.
 */
export function mergeRunner(state, message, fromLeader = false) {
  const theirs = readRunner(message);
  if (!theirs) return false;
  if (!fromLeader) return true; // who is inside, and who unrolls it, are told as words of their own
  const ours = MODES.indexOf(state.mode);
  if (MODES.indexOf(theirs.mode) <= ours) return true; // it never goes back
  if (theirs.mode === 'stirs') {
    Object.assign(state, { mode: 'stirs', time: 0, known: 0 });
    state.untold.push('stirs');
    return true;
  }
  const unheard = state.mode === 'lies';
  // Our own clock started when we heard it stir, a moment after the leader's: it gets there by itself. Only a long way behind is it put forward.
  if (theirs.mode !== 'flat' && !unheard && theirs.time - state.time < 1) return true;
  if (unheard) Object.assign(state, { known: 0, held: theirs.held });
  if (theirs.mode === 'rolls') {
    Object.assign(state, { mode: 'rolls', time: Math.max(state.time, theirs.time, state.warning) });
    state.untold.push(...(unheard ? ['stirs'] : []), ...(ours < MODES.indexOf('rolls') ? ['rolls'] : []));
    return true;
  }
  state.time = Math.max(state.time, restsAt(state));
  if (!unheard && state.mode !== 'rests') state.untold.push('rests'); // whoever comes in afterwards is told nothing: it is over
  state.mode = 'rests';
  if (theirs.mode === 'flat') { const unrolls = lieFlat(state); if (!unheard) state.untold.push(unrolls); }
  return true;
}

// ---------------------------------------------------------------- what players read
export const RUNNER_WORDS = {
  warning: 'The carpet down the middle is stirring. Step off it, to the side!',
  caught: 'Rolled up in the carpet! When it lies still, rock out: A and D in turn.',
  rock: (left) => (left === 1 ? 'Once more!' : `Rock! ${left} more.`),
  held: (name) => `${name} is rolled up in the carpet. Unroll it [E]!`,
  prompt: 'Unroll the carpet',
  promptDesc: 'Keep still for a moment',
  rocked: 'You have rocked yourself free.',
  unrolled: (name) => `${name} has unrolled the carpet. You are free!`,
  done: 'You have unrolled the carpet.',
  letGo: 'The carpet lets go of you and lies down flat.',
  rests: 'The carpet has rolled itself up and lies still.',
  killer: 'The Runner',
  tip: 'When a carpet down the middle of a hall stirs, step off it: to the side, to a door, or into a wardrobe. Better still, walk beside it.',
  hint: 'A carpet down the middle that stops short of both doors is the Runner. Walk beside it, not on it.',
};
