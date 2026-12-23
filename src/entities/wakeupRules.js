// The Wake-Up Call: a dented brass alarm clock that hops from door to door in the small hours, looking for the guest who asked to be woken at seven.
// Once it has found somebody it strikes seven, hops after them, and its spring runs down. Press the stop on its head before it rings, or the ring
// carries through the house and brings the Rosace down the hall (Clatter along the rails in the Cellars). A clock of the hall that it is led past,
// or the tower clock striking the hour, shows it that it is not seven yet, and it goes back to sleep. It hurts nobody itself.
// Pure numbers, no page and no picture. All places are the hall's own metres: the door you came in by is at 0, 0 and the hall lies along -z,
// as in core/errandRooms.js. The game takes room.origin off whatever it hands in, and puts it back on for drawing.
// Where and how often it comes stands in the table of the newcomers, world/newcomers.js, together with the other three who came last.
import { createSeededRng } from '../world/legacyRoomGeneration.js';
import { NEWCOMERS, newcomerFits, wakeupWeight } from '../world/newcomers.js';
import { footOf } from '../world/furnishings.js';
import { createWalkGrid, findPath, lineClear, walkPath } from './pathing.js';

const between = (value, low, high) => Math.max(low, Math.min(high, value));
const apart = (a, b) => Math.hypot(a.x - b.x, a.z - b.z);
const round3 = (value) => Math.round(value * 1000) / 1000;
/** How much of a warning is left: `factor` is the warning of the difficulty, `least` the smallest part that any of them leaves. No number counts as 1. */
const partLeft = (factor, least) => Math.max(least, Number(factor) || 1);

export const WAKEUP = {
  from: NEWCOMERS.wakeup.doors[0], // the first door it may come to: one in the morning, six hours before seven. In the Cellars C59: it keeps the hotel's time by itself
  hop: { seconds: 0.7, up: 0.175, down: 0.496, far: 0.5, clang: 0.5 }, // the clip: in the air from `up` to `down`, half a metre a hop, the clang as it lands
  listens: 1.4, // seconds it stands at each door of its round
  notices: 6, // metres: it finds whoever comes so near in plain sight
  waits: 14, // seconds with somebody in its hall: then it comes for them wherever they are, by ear
  fuse: 5, least: 0.7, // seconds from finding somebody until it rings, and the smallest part of them that any difficulty leaves
  needs: { react: 1.4, walks: 4.5 }, // but never less than a tired guest needs to it: a moment to understand and turn round, and metres a second
  whirrs: 1, // the last second before the ring: the spring is let go, and it hops no more
  carries: 1.6, // seconds of ringing until the house has heard it: until then the stop still helps
  late: 0.35, // the ring goes on so much longer, so that a teammate's word that it was stopped in time can still come in
  lost: 3, // whoever does not lead lets it burst after so long without word from the leader
  reach: 1.6, // metres on the floor from the middle of the clock to whoever presses the stop
  snooze: 2, // seconds after its seven in which a press still earns the Snooze badge: it finds a guest long before they can reach it
  sees: 2, // metres from a clock of the hall at which it reads the true time
  feet: 0.9, // it hops no nearer than this to whoever it has found
  clearance: 0.3, // metres between it and the furniture
  settles: 0.8, bursts: 0.9, // the clips after which it is asleep, or gone
  piece: 1 / 30, // a longer step is taken in pieces, so that every picture rate tells the same story
};
const HOP = WAKEUP.hop;
// It never comes to a big room, a landmark or anything with a puzzle of its own: only to the ordinary hallways.

/**
 * Where it may come: an ordinary hallway, in the hotel or in the Cellars, and there only where the rails run, because down there its ring calls Clatter.
 * Not on the Back Stairs: they have their own clocks, and the Livery is enough. The table of the newcomers says so.
 */
export const wakeupFits = ({ roomType, variation, floor = 1 }) => newcomerFits('wakeup', { roomType, variation }, floor);

/** How often it comes behind a door, next to the weights of the others (`floor` is 1, 2 or 3): never before one in the morning, more often every hour nearer to seven. */
export { wakeupWeight };

/** What its ring calls: the one who comes through these halls. castOf turns it into Clatter in the Cellars. */
export const WAKEUP_CALLS = 'rush';

// ---------------------------------------------------------------- the hall
/** The doors along the side walls, by the names of their pieces in hallway.js, in the hotel, behind the scenes and in the Cellars. */
const DOOR_PIECES = new Set(['guestdoor_a', 'guestdoor_b', 'guestdoor_open', 'staffdoor_a', 'staffdoor_b', 'door_a', 'door_b', 'door_open']);
/** Whatever tells the time: the long-case clocks are props, the others hang on the wall. */
const CLOCK_PIECES = new Set(['wall_clock', 'timeclock']);
const IN_FRONT = 0.8; // metres between a door and where it stands to listen at it

/** The walls that divide a hall from side to side, as LegacyEntitySystem.innerWalls finds them. It cannot see through them. */
const innerWallsOf = (variation, colliders) => (['arches', 'screens'].includes(variation) ? colliders.filter(({ minX, maxX, minZ, maxZ }) => maxX - minX > 2.5 && maxZ - minZ > 0.45 && maxZ - minZ < 0.8) : []);

/** Whether it can stand at a place. */
function openAt({ grid }, { x, z }) {
  const col = Math.round((x - grid.minX) / 0.4);
  const row = Math.round((z - grid.minZ) / 0.4);
  if (col < 0 || row < 0 || col >= grid.cols || row >= grid.rows) return false;
  return grid.open[row * grid.cols + col] === 1 && Math.hypot(grid.minX + col * 0.4 - x, grid.minZ + row * 0.4 - z) < 0.3;
}

/**
 * What it has to know of a hall: `room` is { width, length, roomType, variation, entranceX, exitX } and `hall` what planHallway has made of it
 * (placements, props, colliders, wardrobes, dressers, furniture), all room-local. Returns where it can hop, what it cannot see through, the doors
 * of its round from the far end to the near one, and the clocks that tell the time.
 */
export function wakeupHall({ width, length, roomType = 'standard', variation = 'straight', entranceX = 0, exitX = 0 }, { placements = [], props = [], colliders = [], wardrobes = [], dressers = [], furniture = [] } = {}) {
  const solid = [
    ...colliders,
    ...wardrobes.map(({ x, z }) => ({ minX: x - 0.72, maxX: x + 0.72, minZ: z - 1.02, maxZ: z + 1.02 })),
    ...dressers.map(({ x, z }) => ({ minX: x - 0.6, maxX: x + 0.6, minZ: z - 1.16, maxZ: z + 1.16 })),
    ...furniture.map(footOf), // the newer pieces that stand about (world/furnishings.js): it hops round them too
  ];
  const hall = { width, length, roomType, variation, entranceX, exitX, solid, walls: innerWallsOf(variation, colliders), grid: createWalkGrid({ origin: { x: 0, z: 0 }, width, length, colliders: solid }, WAKEUP.clearance) };
  const doors = placements.filter(({ piece }) => DOOR_PIECES.has(piece)).map(({ x, z }) => {
    const side = Math.sign(x) || 1;
    return { x: round3(side * (width / 2 - IN_FRONT)), z: round3(z), rotY: side * (Math.PI / 2) }; // it looks at the door
  }).filter((door) => openAt(hall, door) && door.z < -1.2 && door.z > -length + 1.2);
  // Where the walls have fewer than two doors, the far door is one of its round, as if it had just come out of the next room.
  const far = { x: roomType === 'dupe' ? 0 : exitX, z: round3(-length + 1.1), rotY: Math.PI };
  if (doors.length < 2 && (openAt(hall, far) || !doors.length) && !doors.some((door) => apart(door, far) < 1.5)) doors.push(far);
  hall.doors = doors.sort((a, b) => a.z - b.z);
  hall.clocks = [...props.filter(({ kind }) => kind === 'clock'), ...placements.filter(({ piece }) => CLOCK_PIECES.has(piece))].map(({ x, z }) => ({ x: round3(x), z: round3(z) }));
  return hall;
}

/** Keeps a place inside the hall, where it can stand: whoever it is after may stand in a doorway. */
const intoHall = ({ width, length }, { x, z }) => ({ x: between(x, -width / 2 + WAKEUP.clearance + 0.1, width / 2 - WAKEUP.clearance - 0.1), z: between(z, -length + WAKEUP.clearance + 0.1, -WAKEUP.clearance - 0.1) });
const inHall = ({ width, length }, { x, z }) => Number.isFinite(x) && Number.isFinite(z) && z < 0 && z > -length && Math.abs(x) < width / 2;

// ---------------------------------------------------------------- one clock
const rngFor = (seed, roomNum, salt) => createSeededRng(((Number(seed) || 0) % 2 ** 32) + roomNum * 7919 + salt);

/**
 * It starts at a door in the far half of the hall that the seed chooses, the same for everybody who shares it, and does its round toward you.
 * `factor` is the warning of the difficulty. `start` picks the door instead of the seed. state.door is always the door it goes to next.
 */
export function createWakeup({ hall, seed = 0, roomNum = 0, factor = 1, start = null }) {
  const { doors } = hall;
  const far = doors.map((_, i) => i).filter((i) => doors[i].z < -hall.length / 2);
  const choices = far.length ? far : doors.map((_, i) => i);
  const first = Number.isInteger(start) && doors[start] ? start : choices[Math.floor(rngFor(seed, roomNum, 0x7a3c19)() * choices.length)];
  const way = doors[first + 1] || !doors[first - 1] ? 1 : -1; // toward the entrance, unless it starts at the nearest door
  const part = partLeft(factor, WAKEUP.least);
  return {
    mode: 'round', time: 0, at: { x: doors[first].x, z: doors[first].z }, face: doors[first].rotY, hop: null, hops: 0,
    door: doors[first + way] ? first + way : first, way, listen: WAKEUP.listens, inside: 0,
    fuse: WAKEUP.fuse * part, carries: WAKEUP.carries * part, spring: null, left: null, rang: 0, whirred: false,
    after: null, seen: null, why: null, by: null, untold: [], hall,
  };
}

/** Where it is on the floor now: in the air it goes from one place to the next, on the ground it stands. */
export function wakeupAt({ at, hop }) {
  if (!hop) return { x: at.x, z: at.z };
  const share = between((hop.time - HOP.up) / (HOP.down - HOP.up), 0, 1);
  return { x: hop.from.x + (hop.to.x - hop.from.x) * share, z: hop.from.z + (hop.to.z - hop.from.z) * share };
}

/** A hop toward `goal`, of half a metre at most, round the furniture and never nearer than `short`. Returns whether it hops. */
function startHop(state, goal, short = 0) {
  const { at, hall } = state;
  const away = apart(at, goal);
  if (away <= short + 0.05) return false;
  const path = lineClear(hall.solid, at, goal, WAKEUP.clearance) ? [{ x: goal.x, z: goal.z }] : findPath(hall.grid, at, goal);
  const to = { x: at.x, z: at.z };
  walkPath(to, path, Math.min(HOP.far, away - short));
  if (apart(to, at) < 0.05) return false;
  state.hop = { from: { x: at.x, z: at.z }, to: { x: round3(to.x), z: round3(to.z) }, time: 0 };
  state.face = Math.atan2(to.x - at.x, to.z - at.z);
  state.hops += 1;
  return true;
}

/** Moves a hop on. The clang comes as it lands. */
function hopOn(state, dt, events) {
  const { hop } = state;
  if (!hop) return;
  const before = hop.time;
  hop.time = Math.min(HOP.seconds, hop.time + dt);
  if (before < HOP.clang && hop.time >= HOP.clang) events.push('lands');
  if (hop.time >= HOP.seconds) { state.at = { ...hop.to }; state.hop = null; }
}

/** Who it can find: whoever is in its hall and not in a wardrobe or down on the floor. */
const findable = (state, guests) => guests.filter((one) => !one.hiding && !one.down && inHall(state.hall, one));
const nearestOf = (state, guests) => guests.reduce((best, one) => (!best || apart(one, state.at) < apart(best, state.at) ? one : best), null);

/** Metres it has to hop to a place, round the furniture. */
export function wayTo({ hall, at }, place) {
  const path = lineClear(hall.solid, at, place, WAKEUP.clearance) ? [] : findPath(hall.grid, at, place);
  let from = at;
  let long = 0;
  for (const point of path) { long += apart(from, point); from = point; }
  return long + apart(from, place);
}
/** Its spring for whoever it has found: as the difficulty says, and never less than they need to get to it at a tired walk. */
export const springFor = (state, place) => Math.max(state.fuse, WAKEUP.needs.react + wayTo(state, place) / WAKEUP.needs.walks);

function wake(state, guest, events) {
  const seen = intoHall(state.hall, guest);
  const spring = round3(springFor(state, seen));
  Object.assign(state, { mode: 'comes', time: 0, spring, left: spring, whirred: false, after: guest.id ?? null, seen, listen: 0 });
  events.push('wakes');
}

/** It comes down where it is, if it was in the air. */
const land = (state) => { if (state.hop) { const { x, z } = wakeupAt(state); state.at = { x: round3(x), z: round3(z) }; state.hop = null; } };
/** It goes back to sleep. */
function settle(state, why, by = null) {
  land(state);
  Object.assign(state, { mode: 'settles', time: 0, why, by: by ?? null });
}
function burst(state, events) {
  land(state);
  Object.assign(state, { mode: 'burst', time: 0, why: 'rang' });
  events.push('bursts');
}

/** One piece of a step, never longer than WAKEUP.piece. While `danger`, something else is about: then it finds nobody, for nobody can do both. */
function stepPiece(state, dt, guests, leads, danger, events) {
  const { hall } = state;
  state.time += dt;
  if (state.mode === 'settles') { if (state.time >= WAKEUP.settles) { state.mode = 'asleep'; events.push('asleep'); } return; }
  if (state.mode === 'burst') { if (state.time >= WAKEUP.bursts) { state.mode = 'gone'; events.push('gone'); } return; }
  if (state.mode === 'rings') {
    state.rang += dt;
    if (state.rang >= state.carries + (leads ? WAKEUP.late : WAKEUP.lost)) burst(state, events);
    return;
  }
  if (state.mode === 'round') {
    if (leads && !danger) {
      const here = findable(state, guests);
      const seen = here.filter((one) => apart(one, state.at) <= WAKEUP.notices && lineClear(hall.walls, state.at, one));
      if (here.length) state.inside += dt;
      const found = nearestOf(state, seen) ?? (state.inside >= WAKEUP.waits ? nearestOf(state, here) : null);
      if (found) { wake(state, found, events); hopOn(state, dt, events); return; }
    }
    if (!state.hop && state.listen > 0) state.listen = Math.max(0, state.listen - dt);
    else if (!state.hop && leads) {
      const door = hall.doors[state.door];
      if (startHop(state, door)) events.push('hops');
      else { // it is at the door: it looks at it and listens, and the next one is the one after it, back again at the last
        state.face = door.rotY;
        state.listen = WAKEUP.listens;
        if (!hall.doors[state.door + state.way]) state.way = -state.way;
        if (hall.doors[state.door + state.way]) state.door += state.way;
      }
    }
    hopOn(state, dt, events);
    return;
  }
  // It has found somebody: its spring runs down.
  state.left -= dt;
  if (!state.whirred && state.left <= WAKEUP.whirrs) { state.whirred = true; events.push('whirrs'); }
  if (state.left <= 0 && !state.hop) {
    Object.assign(state, { mode: 'rings', time: 0, rang: -state.left });
    events.push('rings');
    return;
  }
  if (!state.hop && leads) {
    const clock = hall.clocks.find((one) => apart(one, state.at) <= WAKEUP.sees && lineClear(hall.walls, state.at, one));
    if (clock) { settle(state, 'told'); events.push('told'); return; }
    const target = nearestOf(state, findable(state, guests));
    if (target) { state.after = target.id ?? null; state.seen = intoHall(hall, target); }
    if (state.left > WAKEUP.whirrs && state.seen && startHop(state, state.seen, WAKEUP.feet)) events.push('hops');
  }
  hopOn(state, dt, events);
}

/**
 * One step. `guests` are { id, x, z, hiding, down } in the hall's metres: everybody it might find. Only the game that `leads` decides where it goes
 * and when the house has heard it; the others are told (mergeWakeup) and count its spring down meanwhile. While `danger` is true, because something
 * else is about, it keeps to its round and finds nobody; a spring that runs already runs on.
 * Returns 'wakes', 'hops', 'lands', 'whirrs', 'rings', 'told', 'bursts', 'asleep', 'gone', and 'stopped' when a friend has pressed it, as they happen.
 * After 'bursts' the leader calls WAKEUP_CALLS. state.after says whom it has found, state.why why it sleeps, state.by who pressed the stop.
 */
export function stepWakeup(state, dt, { guests = [], leads = true, danger = false } = {}) {
  const events = state.untold.splice(0); // what a message has changed, and nobody has been told yet
  if (!(dt > 0)) return events;
  for (let left = dt; left > 1e-9 && state.mode !== 'asleep' && state.mode !== 'gone'; left -= WAKEUP.piece) stepPiece(state, Math.min(WAKEUP.piece, left), guests, leads, danger, events);
  return events;
}

/** Whether it can still do anything. */
export const wakeupAbout = ({ mode }) => mode === 'round' || mode === 'comes' || mode === 'rings';
/** Whether it asks something of whoever is in its hall now: from the moment it strikes seven until the house has heard it, or it sleeps. Then it is an announced danger, and the small ones keep still. */
export const wakeupDanger = ({ mode }) => mode === 'comes' || mode === 'rings';

/**
 * Somebody presses E: 'stopped', or 'far' (not near enough), 'late' (it has rung too long: the house has heard it), or null if there is nothing to stop.
 * It can be pressed before it has found anybody, too. `who` is { id, x, z } in the hall's metres.
 */
export function pressStop(state, who) {
  if (!wakeupAbout(state)) return null;
  if (state.mode === 'rings' && state.rang >= state.carries) return 'late';
  if (!(apart(who, wakeupAt(state)) <= WAKEUP.reach)) return 'far';
  settle(state, 'stopped', who.id);
  return 'stopped';
}

/** Whether E would press it from here: for the prompt. */
export const canPress = (state, who) => wakeupAbout(state) && !(state.mode === 'rings' && state.rang >= state.carries) && apart(who, wakeupAt(state)) <= WAKEUP.reach;

/** The tower clock strikes the hour while it is about: it hears that it is not seven, and goes back to sleep. Returns 'told', or null. */
export function tellTime(state) {
  if (!wakeupAbout(state) || (state.mode === 'rings' && state.rang >= state.carries)) return null;
  settle(state, 'struck');
  return 'told';
}

// ---------------------------------------------------------------- how it looks and sounds
/** The clip of wakeup.glb that belongs to now. null: it stands, with the hop clip held at its first picture. */
export function clipOf({ mode, hop }) {
  if (mode === 'rings') return 'ring';
  if (mode === 'settles' || mode === 'asleep') return 'settle';
  if (mode === 'burst' || mode === 'gone') return 'burst';
  return hop ? 'hop' : null;
}

/** Seconds from one tick to the next: slow on its round and in its sleep, faster and faster while its spring runs down, none while it whirrs and rings. */
export function tickGap({ mode, left, spring, whirred }) {
  if (mode === 'round' || mode === 'asleep') return 0.5;
  if (mode !== 'comes' || whirred) return null;
  return 0.14 + 0.36 * between((left - WAKEUP.whirrs) / (spring - WAKEUP.whirrs), 0, 1);
}

/**
 * How brightly its dial glows, from 0 to 1, as an emissive tint of its paper: faint on its round, so that it can be found in the dark, brighter while its
 * spring runs down, steady while it rings, dim in its sleep, out when it has burst. It never blinks: it only rises, holds or sinks.
 */
export function dialGlow({ mode, time, left, spring }) {
  if (mode === 'round') return 0.25;
  if (mode === 'comes') return 0.25 + 0.6 * (1 - between(left / spring, 0, 1));
  if (mode === 'rings') return 1;
  if (mode === 'settles') return 0.25 - 0.13 * between(time / WAKEUP.settles, 0, 1);
  if (mode === 'asleep') return 0.12;
  return mode === 'burst' ? 1 - between(time / 0.25, 0, 1) : 0;
}

// ---------------------------------------------------------------- the party
const MODES = ['round', 'comes', 'rings', 'settles', 'asleep', 'burst', 'gone'];
const WHYS = [null, 'stopped', 'told', 'struck', 'rang'];
const isName = (value) => typeof value === 'string' && value.length > 0 && value.length <= 40;

/** What the others have to know. The leader sends it at every 'wakes', 'hops', 'rings' and 'bursts'; whoever presses the stop sends it too. */
export function wakeupState({ mode, time, at, face, hop, hops, door, way, listen, inside, spring, left, rang, whirred, after, seen, why, by }) {
  const place = ({ x, z }) => ({ x: round3(x), z: round3(z) });
  const seconds = (value) => (value === null ? null : round3(value));
  return {
    mode, time: round3(time), at: place(at), face: round3(face), hop: hop && { from: place(hop.from), to: place(hop.to), time: round3(hop.time) }, hops, door, way, listen: round3(listen),
    inside: round3(inside), spring: seconds(spring), left: seconds(left), rang: round3(rang), whirred, after, seen: seen && place(seen), why, by,
  };
}

/** Whatever comes over the network, or null if it makes no sense in this hall. */
export function readWakeup(message, hall) {
  if (!message || typeof message !== 'object' || !MODES.includes(message.mode) || !WHYS.includes(message.why ?? null)) return null;
  const number = (value, low, high) => Number.isFinite(value) && value >= low && value <= high;
  const isPlace = (place) => Boolean(place) && typeof place === 'object' && number(place.x, -hall.width / 2, hall.width / 2) && number(place.z, -hall.length, 0);
  const { mode, time, at, face, hop, hops, door, way, listen, inside, spring, left, rang } = message;
  if (!number(time, 0, 36000) || !isPlace(at) || !number(face, -7, 7) || !Number.isInteger(hops) || hops < 0 || hops > 100000) return null;
  if (!Number.isInteger(door) || !hall.doors[door] || (way !== 1 && way !== -1) || !number(listen, 0, WAKEUP.listens) || !number(inside, 0, 36000)) return null;
  const counting = mode === 'comes' || mode === 'rings';
  if (!number(rang, 0, 60) || !(left === null || number(left, -60, 60)) || !(spring === null || number(spring, 0.5, 60)) || (counting && (left === null || spring === null || left > spring))) return null;
  if (hop !== null && hop !== undefined && !(typeof hop === 'object' && isPlace(hop.from) && isPlace(hop.to) && number(hop.time, 0, HOP.seconds) && apart(hop.from, hop.to) <= HOP.far + 0.01)) return null;
  return {
    mode, time, at: { x: at.x, z: at.z }, face, hop: hop ? { from: { x: hop.from.x, z: hop.from.z }, to: { x: hop.to.x, z: hop.to.z }, time: hop.time } : null, hops, door, way, listen, inside, spring, left, rang,
    whirred: message.whirred === true, after: isName(message.after) ? message.after : null, seen: isPlace(message.seen) ? { x: message.seen.x, z: message.seen.z } : null,
    why: message.why ?? null, by: isName(message.by) ? message.by : null,
  };
}

/**
 * Joins what somebody else knows to our own. A stop that anybody has pressed counts, as long as it has not burst on our screen; where it hops and when it
 * rings is what the leader says, and so is how it ended: a stop that reached the leader too late does not undo the burst. What a message has changed
 * is told by the next stepWakeup.
 */
export function mergeWakeup(state, message, fromLeader = false) {
  const theirs = readWakeup(message, state.hall);
  if (!theirs) return false;
  if (state.mode === 'burst' || state.mode === 'gone') return true; // it does not come back
  if (theirs.mode === 'settles' || theirs.mode === 'asleep') {
    // Whoever pressed the stop, and whoever heard the tower clock strike, has sent it to sleep. What a clock of the hall showed it, the leader says.
    if (!wakeupAbout(state) || !(theirs.why === 'stopped' || theirs.why === 'struck' || fromLeader)) return true;
    settle(state, theirs.why ?? 'stopped', theirs.by);
    state.untold.push(theirs.why === 'stopped' ? 'stopped' : 'told');
    return true;
  }
  if (!fromLeader) return true;
  if (theirs.mode === 'burst' || theirs.mode === 'gone') {
    burst(state, state.untold);
    return true;
  }
  if (!wakeupAbout(state)) return true; // asleep on our screen: our word is on its way to the leader
  if (state.mode === 'rings' && theirs.mode === 'comes' && theirs.left < 0.25) return true; // a word only a moment behind our own clock
  const before = { mode: state.mode, hops: state.hops, whirred: state.whirred };
  Object.assign(state, theirs);
  state.whirred = before.whirred || theirs.whirred; // its whirr is heard once
  if (before.mode === 'round' && theirs.mode !== 'round') state.untold.push('wakes');
  if (theirs.hop && theirs.hops > before.hops) state.untold.push('hops');
  if (!before.whirred && theirs.whirred) state.untold.push('whirrs');
  if (before.mode !== 'rings' && theirs.mode === 'rings') state.untold.push('rings');
  return true;
}

// ---------------------------------------------------------------- what players read
/** `name` is whoever pressed it, as the party knows them, or null for yourself. */
export const WAKEUP_WORDS = {
  round: 'Tick, tock. A brass alarm clock is going from door to door, looking for its guest.',
  wakes: '“Seven o\'clock!” The Wake-Up Call has found a guest. Press the stop on its head [E] before it rings!',
  whirrs: 'Its spring is running down!',
  rings: 'It rings! Press the stop [E], quickly, before the whole house hears it!',
  stopped: (name) => (name ? `${name} pressed the stop. The Wake-Up Call goes back to sleep.` : 'You press the stop. The Wake-Up Call goes back to sleep.'),
  told: 'It has seen a clock. It is not seven yet, so it goes back to sleep.',
  struck: 'It hears the clock strike. It is not seven yet, so it goes back to sleep.',
  bursts: 'The ring carries through the house, and the clock rings itself to pieces. Something has heard it!',
  late: 'Too late: the ring has carried.',
  far: 'Closer: the stop is on its head.',
  prompt: 'Press the stop',
  tip: 'When the Wake-Up Call strikes seven, go to it and press the stop on its head [E] before it rings. Its ring calls whoever comes through these halls.',
};
