// How the residents of Unknown Halls come through the halls, and where you are safe from them. Pure numbers, no page and no picture.
//   the Rosace     tears along the ceiling: stand where something holds it up, in a door frame, under an arch, in a wardrobe
//   Clatter        cannot leave its rails: stand beside them
//   the Girandole  flies from one mirror to the other, by way of the place where you stand: step off its way, and turn both to the wall
//   the Gazelier   turns four beams of light over the floor: walk with the dark between them
// All places are { x, z } in the world. Rooms lie end to end along -z, as hotelLayout.js gives them.
import { createSeededRng } from '../world/legacyRoomGeneration.js';
import { DUPE_DOOR_X } from '../world/hotelLayout.js';
import { measureRoute, placeAlong } from './chase.js';
import { lineClear } from './pathing.js';

const between = (value, low, high) => Math.max(low, Math.min(high, value));
/** A room has its own random numbers for each resident, the same for everybody who shares the seed. */
const rngFor = (seed, roomNum, salt) => createSeededRng(((Number(seed) || 0) % 2 ** 32) + roomNum * 7919 + salt);
/** How much of a warning is left: `factor` is the warning of the difficulty, `least` the smallest part that any of them leaves. No number counts as 1. */
const partLeft = (factor, least) => Math.max(least, Number(factor) || 1);

/** How near a point is to a line from measureRoute, or only to the part of it between two distances along it. */
export function awayFrom({ marks, total }, { x, z }, from = 0, to = total) {
  let least = Infinity;
  for (let i = 1; i < marks.length; i++) {
    const [a, b] = [marks[i - 1], marks[i]];
    const long = b.along - a.along;
    if (!long || b.along < from || a.along > to) continue;
    const share = between(((x - a.x) * (b.x - a.x) + (z - a.z) * (b.z - a.z)) / (long * long), Math.max(0, (from - a.along) / long), Math.min(1, (to - a.along) / long));
    least = Math.min(least, Math.hypot(x - a.x - (b.x - a.x) * share, z - a.z - (b.z - a.z) * share));
  }
  return least;
}

/** Seconds that somebody else's game has counted, or null if they make no sense. Two clocks go by this: the timetable of the rails and the turning of the Gazelier. */
export const readSeconds = (value) => (Number.isFinite(value) && value >= 0 && value <= 36000 ? value : null);

// ---------------------------------------------------------------- the Rosace
export const ROSACE = {
  warning: 3, least: 0.7, // seconds of cracking plaster, and the smallest part of them that any difficulty leaves
  roomy: 29.25, // a room longer than this gives more time, as much as it is longer
  speed: 18, reach: 1.2, damage: 70, // metres per second; how far before and behind it the plaster comes down
  frame: { deep: 1.4, half: 1.2 }, // how far from the wall and from the middle of the door a frame still covers you
  arch: 0.5, // metres before and behind an arch
};

/** The door frames of a room: the one you came in by, and all in the far wall. The Miscount hangs two there, and both hold the ceiling. */
export const framesOf = ({ roomType, originZ, endZ, entranceX = 0, exitX = 0 }) => [
  { x: entranceX, z: originZ },
  ...(roomType === 'dupe' ? [-DUPE_DOOR_X, DUPE_DOOR_X] : [exitX]).map((x) => ({ x, z: endZ })),
];

/** The arches in the walls that divide a room: a gap between two of them in one row. A screen that leaves only one side open is no arch. */
export function archesOf(innerWalls = []) {
  const rows = [];
  for (const wall of innerWalls) {
    const z = (wall.minZ + wall.maxZ) / 2;
    const row = rows.find((one) => Math.abs(one.z - z) < 0.3);
    if (row) row.walls.push(wall); else rows.push({ z, walls: [wall] });
  }
  return rows.flatMap(({ z, walls }) => {
    walls.sort((a, b) => a.minX - b.minX);
    return walls.slice(1).map((right, i) => {
      const left = walls[i];
      return { x: (left.maxX + right.minX) / 2, z, half: (right.minX - left.maxX) / 2, deep: (left.maxZ - left.minZ) / 2 + ROSACE.arch };
    }).filter(({ half }) => half > 0.5 && half < 3);
  });
}

/** Everything in a room that holds the ceiling up. Worked out once, when the plaster begins to crack. */
export const coverOf = (room, innerWalls = []) => ({ frames: framesOf(room), arches: archesOf(innerWalls) });

/** What covers a player: 'wardrobe', 'frame', 'arch' or null. */
export function underCover({ x, z, hiding = false }, { frames, arches }) {
  if (hiding) return 'wardrobe';
  if (frames.some((door) => Math.abs(z - door.z) <= ROSACE.frame.deep && Math.abs(x - door.x) <= ROSACE.frame.half)) return 'frame';
  return arches.some((arch) => Math.abs(z - arch.z) <= arch.deep && Math.abs(x - arch.x) <= arch.half) ? 'arch' : null;
}

/** Seconds from the first crack until it comes. `factor` is the warning of the difficulty. */
export const rosaceWarning = (factor = 1, length = 0) => ROSACE.warning * partLeft(factor, ROSACE.least) * Math.max(1, length / ROSACE.roomy);

/** It comes from startZ, behind you, and leaves at endZ. */
export const createRosace = ({ startZ, endZ, length = 0, factor = 1 }) => ({ mode: 'cracks', time: 0, warning: rosaceWarning(factor, length), at: startZ, endZ, hit: false });

/** One step. `cover` is what underCover says about the player whose game this is. Returns 'comes', 'hits' and 'gone' as they happen. */
export function stepRosace(state, dt, { z, cover }) {
  const events = [];
  if (state.mode === 'gone') return events;
  state.time += dt;
  let flown = dt;
  if (state.mode === 'cracks') {
    flown = state.time - state.warning;
    if (flown < 0) return events;
    state.mode = 'flies';
    events.push('comes');
  }
  const before = state.at;
  state.at = Math.max(state.endZ, state.at - ROSACE.speed * flown);
  if (!state.hit && !cover && z <= before + ROSACE.reach && z >= state.at - ROSACE.reach) { state.hit = true; events.push('hits'); }
  if (state.at <= state.endZ) { state.mode = 'gone'; events.push('gone'); }
  return events;
}

// ---------------------------------------------------------------- Clatter
export const CLATTER = {
  hum: 2.5, least: 0.7, // seconds the rails hum, and the smallest part of them that any difficulty leaves
  speed: 21, safe: 1.7, damage: 70, // metres per second; metres from the middle of the track where it cannot touch you
  every: 14, // seconds from one train to the next, where it runs by the timetable
  mercy: 2.5, // seconds in which it does not touch somebody who has only just come in and has not heard it hum
  step: 0.4, // a longer step is taken in pieces, or a whole train could go by between two pictures and nobody would have heard it
};

/** Clatter needs a free track: a chamber has something standing in the middle. */
export const hasRails = ({ roomType, variation }) => ['standard', 'dark', 'locked', 'dupe'].includes(roomType) && variation !== 'salon';

/**
 * The track of a hall. Before two doors it ends in the middle between them, because the rails must not tell which is the right one.
 * Once that door stands open the points are thrown, and they lead through it.
 */
export const railsOf = ({ roomType, originZ, endZ, entranceX = 0, exitX = 0 }, open = false) => measureRoute([
  { x: entranceX, z: originZ }, { x: roomType === 'dupe' && !open ? 0 : exitX, z: endZ },
]);
/** The track through several halls in a row with open doors between them. The last one is still shut. */
export const railsThrough = (rooms) => measureRoute(rooms.flatMap((room, i) => railsOf(room, i < rooms.length - 1).marks.slice(i ? 1 : 0)));

export const offTheRails = (player, line) => awayFrom(line, player) >= CLATTER.safe;

/** One train through a hall, or with `timetable` one every 14 seconds for as long as you are in the room. Then it comes from the far end, with its lamp toward you. */
export function createClatter(line, { factor = 1, timetable = false } = {}) {
  const hum = CLATTER.hum * partLeft(factor, CLATTER.least);
  const runs = line.total / CLATTER.speed;
  return { line, hum, runs, every: timetable ? Math.max(CLATTER.every, hum + runs + 4) : null, time: 0, heardIn: null, hitIn: null };
}

/** Where the train is so many seconds after the start. Only the time counts, so a party that shares it sees the same train. */
export function clatterAt({ line, hum, runs, every }, time) {
  const round = every ? Math.floor(time / every) : 0;
  const quiet = every ? every - hum - runs : 0;
  const now = time - round * (every ?? 0) - quiet;
  if (now < 0) return { mode: 'quiet', round, gone: 0 };
  if (now < hum) return { mode: 'hums', round, gone: 0 };
  if (!every && now >= hum + runs) return { mode: 'gone', round, gone: line.total };
  return { mode: 'runs', round, gone: (now - hum) * CLATTER.speed };
}
/** The place of its front on the track. */
export const trainPlace = ({ line, every }, { gone }) => placeAlong(line, every ? line.total - gone : gone);

/**
 * One step. player.since: seconds since they came into this room. Give it where the timetable runs, because a party does not come in all at once.
 * Returns 'hums', 'comes', 'hits', 'passed' and 'gone' as they happen.
 */
export function stepClatter(state, dt, player) {
  if (dt > CLATTER.step) {
    const all = [];
    for (let left = dt; left > 1e-9; left -= CLATTER.step) all.push(...stepClatter(state, Math.min(CLATTER.step, left), player));
    return all;
  }
  const before = clatterAt(state, state.time);
  state.time += dt;
  const now = clatterAt(state, state.time);
  const events = [];
  if (now.mode === 'hums' && state.heardIn !== now.round) { state.heardIn = now.round; events.push('hums'); }
  if (now.mode === 'runs' && before.mode !== 'runs') events.push('comes');
  const { total } = state.line;
  // The whole piece of track it has passed in this step, so that a slow screen cannot make it jump over anybody.
  const from = before.mode === 'runs' ? before.gone : 0;
  const to = now.mode === 'runs' && now.round === before.round ? now.gone : before.mode === 'runs' || now.mode === 'gone' ? total : null;
  if (to !== null && !player.hiding && (player.since ?? CLATTER.mercy) >= CLATTER.mercy && state.hitIn !== before.round) {
    const [low, high] = state.every ? [total - to, total - from] : [from, to];
    if (awayFrom(state.line, player, low, high) < CLATTER.safe) { state.hitIn = before.round; events.push('hits'); }
  }
  if (before.mode === 'runs' && now.mode === 'quiet') events.push('passed');
  if (before.mode !== 'gone' && now.mode === 'gone') events.push('gone');
  return events;
}

// ---------------------------------------------------------------- the Girandole
export const GIRANDOLE = {
  candles: 4, // it comes out four times at most, and one candle goes out each time
  waits: 2.4, least: 0.7, // seconds it rings in a mirror, and the smallest part of them that any difficulty leaves
  aims: 1, // so long before it comes out, candle light on the floor shows the way it will take. The same on every difficulty
  // ... and longer where screens or narrow walls make the way off the light longer: up to 7.6 m round a screen, measured over 498 halls
  aimsAmong: { screens: 1.5, narrow: 1.5 },
  speed: 16, reach: 1.5, damage: 55,
  out: 12, // metres it comes out when it has no second mirror to go to
  mirror: { aside: [1.7, 1.3, 1], wide: 0.45, deep: 0.3, fromDoor: 4, apart: 7 }, // aside: metres from the middle of the hall, less where the hall is narrow
};

/** Where the two mirrors stand: one near the way in, one near the way out, where there is room for them. rotY: they look at each other. */
export function mirrorSpots({ originZ, endZ }, colliders = []) {
  const { aside, wide, deep, fromDoor, apart } = GIRANDOLE.mirror;
  const free = (x, z) => !colliders.some((box) => x + wide + 0.5 > box.minX && x - wide - 0.5 < box.maxX && z + deep + 0.5 > box.minZ && z - deep - 0.5 < box.maxZ);
  const most = Math.max(fromDoor, (originZ - endZ - apart) / 2);
  return [{ wall: originZ, way: -1, side: 1, rotY: Math.PI }, { wall: endZ, way: 1, side: -1, rotY: 0 }].map(({ wall, way, side, rotY }) => {
    for (let far = fromDoor; far <= most; far += 0.5) for (const x of aside.flatMap((one) => [side * one, -side * one])) if (free(x, wall + way * far)) return { x, z: wall + way * far, rotY };
    return { x: side * aside.at(-1), z: wall + way * fromDoor, rotY };
  });
}

/** How long the candle light shows before it comes, in a hall of this kind (the `variation` of its room plan). */
export const aimsIn = (variation) => GIRANDOLE.aimsAmong[variation] ?? GIRANDOLE.aims;

/** The seed says in which of the two mirrors it starts. `untold`: what a message has changed and nobody has been told yet. */
export const createGirandole = ({ mirrors, originZ, endZ, seed = 0, roomNum = 0, factor = 1, variation = null }) => ({
  mode: 'waits', at: rngFor(seed, roomNum, 0x3f1c9d)() < 0.5 ? 0 : 1, time: 0, waits: GIRANDOLE.waits * partLeft(factor, GIRANDOLE.least), aims: aimsIn(variation), candles: GIRANDOLE.candles, turned: [false, false],
  aim: null, path: null, far: 0, along: 0, back: false, hit: null, swept: null, untold: [], mirrors, originZ, endZ,
});

/** Which of its flights this is about, counted by the candles that burn before it comes out: 4, 3, 2, 1. */
const flightOf = ({ mode, candles }) => candles + (mode === 'flies' ? 1 : 0);

/** Its way: from its mirror over the place it has seen to the other mirror. */
const layPath = (state) => {
  const { x, z } = state.mirrors[state.at];
  const other = state.mirrors[1 - state.at];
  state.path = measureRoute([{ x, z }, ...(state.aim ? [state.aim] : []), { x: other.x, z: other.z }]);
};

/** A mirror sees in straight lines. It finds the nearest player in its hall who is not in a wardrobe and not behind an inner wall. */
function lookOut({ mirrors, at, originZ, endZ }, players, walls) {
  const glass = mirrors[at];
  const seen = players.filter((one) => !one.hiding && Number.isFinite(one.x) && one.z < originZ && one.z > endZ && lineClear(walls, glass, one) && lineClear(walls, one, mirrors[1 - at]));
  const away = (one) => Math.hypot(one.x - glass.x, one.z - glass.z);
  const nearest = seen.reduce((best, one) => (!best || away(one) < away(best) ? one : best), null);
  return nearest && { x: nearest.x, z: nearest.z };
}

const vanish = (state, why) => { Object.assign(state, { mode: 'gone', why }); return 'gone'; };

/**
 * One step. `players` are all who may be seen; whoever follows a leader gives none and gets the aim with mergeMirrors.
 * Returns 'aims', 'comes', 'arrives', 'returns' and 'gone' as they happen. state.why then says 'turned' or 'burnt'.
 */
export function mirrorStep(state, dt, { players = [], walls = [] } = {}) {
  const events = state.untold.splice(0); // the leader's word may have come a moment before our own clock
  state.swept = null;
  if (state.mode === 'gone') return events;
  if (state.turned[0] && state.turned[1]) return [...events, vanish(state, 'turned')];
  state.time += dt;
  let flown = dt;
  if (state.mode === 'waits') {
    if (!state.path && state.time >= state.waits - (state.aims ?? GIRANDOLE.aims)) {
      state.aim = lookOut(state, players, walls);
      layPath(state);
      events.push('aims');
    }
    flown = state.time - state.waits;
    if (flown < 0) return events;
    const alone = state.turned[1 - state.at];
    Object.assign(state, { mode: 'flies', candles: state.candles - 1, along: 0, back: false, far: alone ? Math.min(GIRANDOLE.out, state.path.total) : state.path.total });
    events.push('comes');
  }
  const arrive = (mirror) => {
    Object.assign(state, { mode: 'waits', at: mirror, time: 0, aim: null, path: null, along: 0, back: false });
    events.push(state.candles > 0 ? 'arrives' : vanish(state, 'burnt'));
  };
  const { path } = state;
  const flight = flightOf(state);
  let way = GIRANDOLE.speed * flown;
  const from = state.along;
  if (!state.back) {
    const on = Math.min(way, state.far - state.along);
    state.along += on;
    way -= on;
    state.swept = { path, flight, from, to: state.along };
    if (state.along < state.far) return events;
    if (!state.turned[1 - state.at]) { arrive(1 - state.at); return events; }
    state.back = true; // the glass over there is turned away, or it never meant to go so far: back by the same way
    events.push('returns');
  }
  const top = state.along;
  state.along = Math.max(0, state.along - way);
  state.swept = { path, flight, from: Math.min(from, state.along), to: top };
  if (state.along <= 0) arrive(state.at);
  return events;
}

/** Whether it touches a player in this step. Once each time it comes out, and never in a wardrobe. */
export function mirrorHits(state, player) {
  if (!state.swept || state.hit === state.swept.flight || player.hiding || awayFrom(state.swept.path, player, state.swept.from, state.swept.to) >= GIRANDOLE.reach) return false;
  state.hit = state.swept.flight;
  return true;
}

/** Turns a mirror to the wall: 'turned', 'gone' if that was the last one, 'hot' while it waits inside, or null if there is nothing to turn. */
export function turnMirror(state, mirror) {
  if (state.mode === 'gone' || (mirror !== 0 && mirror !== 1) || state.turned[mirror]) return null;
  if (state.mode === 'waits' && state.at === mirror) return 'hot';
  state.turned[mirror] = true;
  return state.turned[1 - mirror] ? vanish(state, 'turned') : 'turned';
}

/** What the others have to know. */
export const mirrorState = ({ mode, at, time, candles, turned, aim, along, back }) => ({ mode, at, time: Math.round(time * 1000) / 1000, candles, turned: [...turned], aim: aim && { ...aim }, along, back });

/** Whatever comes over the network, or null if it makes no sense. */
export function readMirrors(state) {
  if (!state || typeof state !== 'object' || !['waits', 'flies', 'gone'].includes(state.mode) || (state.at !== 0 && state.at !== 1)) return null;
  const { mode, at, turned, aim } = state;
  const inside = (value, low, high) => Number.isFinite(value) && value >= low && value <= high;
  if (!Array.isArray(turned) || turned.length !== 2 || !inside(state.time, 0, 60) || !inside(state.along, 0, 300)) return null;
  if (!Number.isInteger(state.candles) || !inside(state.candles, 0, GIRANDOLE.candles)) return null;
  const place = aim && typeof aim === 'object' && inside(aim.x, -30, 30) && inside(aim.z, -6000, 0) ? { x: aim.x, z: aim.z } : null;
  return { mode, at, time: state.time, candles: state.candles, turned: turned.map((one) => one === true), aim: place, along: state.along, back: state.back === true };
}

/**
 * Joins what somebody else knows to our own. A mirror that anybody has turned stays turned; where it flies is what the leader says.
 * The word of the leader often comes a moment before our own clock gets there. What it has changed is told by the next mirrorStep.
 */
export function mergeMirrors(state, message, fromLeader = false) {
  const theirs = readMirrors(message);
  if (!theirs) return false;
  if (state.mode === 'gone') return true; // it does not come back
  const turned = state.turned.map((one, i) => one || theirs.turned[i]);
  state.turned = turned;
  if (turned[0] && turned[1]) { state.untold.push(vanish(state, 'turned')); return true; }
  if (!fromLeader) return true;
  const { mode, at, time, candles, aim, along, back } = theirs;
  if (mode === 'gone') { state.untold.push(vanish(state, 'burnt')); return true; }
  const same = flightOf(theirs) === flightOf(state);
  const [knew, flew] = [same && state.path !== null, same && state.mode === 'flies'];
  Object.assign(state, { mode, at, time, candles, aim, back, path: null });
  if (mode === 'flies' || time >= state.waits - (state.aims ?? GIRANDOLE.aims)) layPath(state);
  if (state.path) state.far = turned[1 - at] ? Math.min(GIRANDOLE.out, state.path.total) : state.path.total;
  state.along = mode === 'flies' ? Math.min(along, state.path.total) : 0;
  if (state.path && !knew) state.untold.push('aims');
  if (mode === 'flies' && !flew) state.untold.push('comes');
  return true;
}

// ---------------------------------------------------------------- the Gazelier
export const GAZELIER = {
  beams: 4, reach: 5.5, half: 0.24, // how far they lie over the floor, and half their width as an angle
  under: 1, // right under the shade it is dark: a place to stand and look
  turns: 0.5, every: 6, hiss: 0.8, // angle per second; seconds until it hisses, and how long it stands still then
  lights: 1, // seconds after it has come down before it burns anybody
  damage: 20, // per second in a beam
};
const QUARTER = (Math.PI * 2) / GAZELIER.beams;

/** Where it hangs in a hall: a little past the middle, over free floor, so that nobody comes in into a beam. */
export function gazelierSpot({ originZ, endZ }, colliders = []) {
  const length = originZ - endZ;
  const room = GAZELIER.under + 0.4;
  const free = (z) => !colliders.some((box) => Math.hypot(between(0, box.minX, box.maxX), between(z, box.minZ, box.maxZ) - z) < room);
  const usual = originZ - length * 0.55;
  for (let step = 0; step <= length / 2; step += 0.5) for (const z of [usual - step, usual + step]) if (z <= originZ - GAZELIER.reach - 1 && z >= endZ + 3 && free(z)) return { x: 0, z };
  return { x: 0, z: usual };
}

/** The seed says how its beams stand at first and which way they turn. */
export function createGazelier({ seed = 0, roomNum = 0 } = {}) {
  const rng = rngFor(seed, roomNum, 0x6b2e11);
  return { age: 0, start: rng() * QUARTER, way: rng() < 0.5 ? -1 : 1 };
}

/** How it stands after so many seconds. `turning` is -1, 0 or 1. Only the age counts, so a party that shares it sees the same beams. */
export function gazelierAt({ age, start, way }) {
  const time = age - GAZELIER.lights;
  if (time < 0) return { angle: start, turning: 0, hissing: false, lit: false };
  const round = Math.floor(time / (GAZELIER.every + GAZELIER.hiss));
  const now = time - round * (GAZELIER.every + GAZELIER.hiss);
  const swing = Math.min(now, GAZELIER.every) * GAZELIER.turns;
  const there = round % 2 === 0;
  const hissing = now >= GAZELIER.every;
  return { angle: start + way * (there ? swing : GAZELIER.every * GAZELIER.turns - swing), turning: hissing ? 0 : there ? way : -way, hissing, lit: true };
}

/** One step. Returns 'lights', 'hisses' and 'turns' as they happen. */
export function stepGazelier(state, dt) {
  const before = gazelierAt(state);
  state.age += dt;
  const now = gazelierAt(state);
  const events = [];
  if (!before.lit && now.lit) events.push('lights');
  if (!before.hissing && now.hissing) events.push('hisses');
  if (before.hissing && !now.hissing) events.push('turns');
  return events;
}

/** Whether a place on the floor lies in a beam. x and z are counted from the middle under it; at angle 0 the first beam points to +z. */
export function beamsHit(angle, x, z) {
  const away = Math.hypot(x, z);
  if (away < GAZELIER.under || away > GAZELIER.reach) return false;
  const off = (((Math.atan2(x, z) - angle) % QUARTER) + QUARTER) % QUARTER;
  return Math.min(off, QUARTER - off) <= GAZELIER.half;
}

/** Whether it burns a player now. Light does not go through walls, and not into wardrobes. */
export function gazelierBurns(state, player, spot, walls = []) {
  const { angle, lit } = gazelierAt(state);
  return lit && !player.hiding && beamsHit(angle, player.x - spot.x, player.z - spot.z) && lineClear(walls, spot, player);
}

/** What players read. `tip` stands on the page after a fall. */
export const COVER_WORDS = {
  rosace: {
    warning: 'The plaster is cracking. Into a door frame, under an arch or into a wardrobe!',
    gone: 'The ceiling holds again.',
    tip: 'When plaster falls, stand where something holds the ceiling: a door frame, an arch, a wardrobe.',
  },
  clatter: {
    warning: 'The rails are humming. Get off the track!',
    gone: 'The rails are quiet again.',
    tip: 'Clatter cannot leave the rails. When they hum, stand against the wall.',
  },
  girandole: {
    warning: 'Two mirrors that were not here before. Turn them to the wall [E]!',
    aims: 'Candle light on the floor! Step off it.',
    hot: 'The glass burns. Wait until it has come out.',
    turned: 'It has nowhere left to come from. The Girandole is gone.',
    burnt: 'Its last candle is out. The Girandole is gone.',
    tip: 'Candle light on the floor shows where the Girandole will fly. Step off it, then turn both mirrors to the wall.',
  },
  gazelier: {
    warning: 'The Gazelier has come down. Walk with the dark between its beams!',
    tip: 'Its light burns, its shadow does not. When it hisses, it turns the other way.',
  },
};
