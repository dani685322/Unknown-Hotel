// The Latchkey: a brass ring of room keys that wakes when somebody takes the master key, and rolls along the hall. Pure rules.
// Its place is never added up step by step: it follows from the seconds since it woke and from the bolts that were thrown.
// So all players of a party, late joiners and whoever takes over the lead see it in the same place from the same few numbers.
import { distanceAlong, measureRoute, placeAlong } from './chase.js';

export const RING = {
  gathers: 3.2, // seconds in which the keys fly past you and thread themselves on; nobody is held and nobody is hurt meanwhile
  keys: 40,
  straight: 20, bend: 12.5, // metres per second
  look: 6, gentle: 20, sharp: 50, // it looks so many metres back and ahead; up to 20 degrees is straight on, from 50 it is a bend
  holds: [4.5, 4, 3.5], // seconds it tries its keys at the first, second and third bolted door
  stops: 1.3, // metres in front of a bolted door
  dazed: 3, // seconds it lies against the wall after running into it, at every bend
  hit: 0.2, back: 0.5, // seconds to get to the wall, and to get back on its way before it rolls on
  reach: 1.5, damage: 100,
  past: 0.5, arm: 2.6, // you stand at least this far past a door to bolt it, and at most so far away
  radius: 1.1, // of the ring, to turn it by as much as it rolls
};
/** The three doors across the hall and the board with the master key, until the room itself lists them. Room coordinates. */
export const CROSS_DOORS = [{ x: 10.2, z: -21.9, rotY: 0 }, { x: -10.2, z: -39.1, rotY: 0 }, { x: -5.1, z: -47, rotY: -1.0821 }];
export const KEY_BOARD = { x: -2.46, y: 1.5, z: -8.9, rotY: 1.5 };

export const RING_WORDS = {
  taken: 'The master key. Behind you, the others begin to move.',
  bolt: 'Bolt the door',
  bolted: 'Bolted. It is trying its keys.',
  opens: 'One of the keys fits. It is rolling again!',
  crashes: 'It has run into the wall! Run!',
  friend: 'Wait! Somebody is still behind this door.',
  late: 'Too late for this door. Run!',
  used: 'This bolt is bent. It will not hold again.',
  knock: 'Knock, so that the bolt is drawn',
  away: 'The door shuts. None of its keys fits this lock.',
  killer: 'The Latchkey',
  tip: 'It is fast on the straight and helpless at a bolted door. Shut the doors behind you.',
};

const STEP = 0.25; // metres between two entries of the timetable
const LONGEST = 600; // seconds; no chase lasts that long
const FIRST_WORD = 1; // seconds: older than this the news of the taken key cannot be, unless it comes from the leader

/** How sharply the way turns at a place, in degrees. The little curves round the furniture hardly count. */
function turnAt(route, along) {
  if (along < RING.look || along > route.total - RING.look) return 0;
  const [a, b, c] = [-RING.look, 0, RING.look].map((more) => placeAlong(route, along + more));
  const turn = Math.atan2(c.x - b.x, c.z - b.z) - Math.atan2(b.x - a.x, b.z - a.z);
  return Math.abs(Math.atan2(Math.sin(turn), Math.cos(turn))) * (180 / Math.PI);
}
/** Metres per second at a place on the way. */
export function ringSpeed(route, along) {
  const bend = Math.max(0, Math.min(1, (turnAt(route, along) - RING.gentle) / (RING.sharp - RING.gentle)));
  return RING.straight + (RING.bend - RING.straight) * bend;
}

/**
 * The walls it runs into: at every bend, where the way turns most sharply, it rolls on straight until the wall stops it.
 * { along, into: { x, z } }: how far along the way, and where against the wall it lies. `plan` says what is solid, if it can.
 */
function wallsOf(route, plan) {
  const bends = [];
  let sharpest = null;
  for (let along = RING.look; along <= route.total - RING.look; along += STEP) {
    const turn = turnAt(route, along);
    if (turn >= RING.sharp) { if (!sharpest || turn > sharpest.turn) sharpest = { along, turn }; } else if (sharpest) { bends.push(sharpest); sharpest = null; }
  }
  if (sharpest) bends.push(sharpest);
  const { size, colliders = [] } = plan;
  const solid = (x, z) => Math.abs(x) > size.width / 2 - 0.3 || z < -size.length + 0.3 || z > -0.3 || colliders.some((c) => x > c.minX && x < c.maxX && z > c.minZ && z < c.maxZ);
  return bends.map(({ along }) => {
    const [at, from, to] = [0, -6, -2].map((more) => placeAlong(route, along + more));
    const length = Math.hypot(to.x - from.x, to.z - from.z) || 1;
    const [dx, dz] = [(to.x - from.x) / length, (to.z - from.z) / length];
    let far = 0;
    while (size && far < 3.6 && !solid(at.x + dx * far, at.z + dz * far)) far += 0.1;
    const reach = size ? Math.max(0, far - RING.radius) : 1.2;
    return { along, into: { x: at.x + dx * reach, z: at.z + dz * reach } };
  });
}

/** Measures the hall once per chase: the way, the doors and walls on it, and how many seconds of rolling it is to every place. */
export function measureHall(plan) {
  const { route: points, crossdoors, keyboard } = plan;
  const route = measureRoute(points);
  const listed = Array.isArray(crossdoors) && crossdoors.length === RING.holds.length ? crossdoors : CROSS_DOORS;
  const doors = listed.map(({ x, z, rotY = 0 }) => ({ x, z, rotY, along: distanceAlong(route, { x, z }) }))
    .sort((a, b) => a.along - b.along).map((door, i) => ({ ...door, hold: RING.holds[i] }));
  const seconds = [0];
  while (seconds.length * STEP < route.total + STEP) seconds.push(seconds.at(-1) + STEP / ringSpeed(route, (seconds.length - 0.5) * STEP));
  const walls = wallsOf(route, plan);
  // Its way in order: where a bolted door can stop it, and where a wall does.
  const stops = [...doors.map((door, i) => ({ along: door.along - RING.stops, door: i })), ...walls.map((wall, i) => ({ along: wall.along, wall: i }))].sort((a, b) => a.along - b.along);
  return { route, doors, walls, stops, seconds, board: keyboard ?? KEY_BOARD };
}
const secondsTo = ({ seconds }, along) => {
  const at = Math.max(0, Math.min(seconds.length - 1.001, along / STEP));
  const i = Math.floor(at);
  return seconds[i] + (seconds[i + 1] - seconds[i]) * (at - i);
};
function metresAfter({ seconds, route }, time) {
  let low = 0; let high = seconds.length - 1;
  while (high - low > 1) { const middle = (low + high) >> 1; if (seconds[middle] <= time) low = middle; else high = middle; }
  return Math.max(0, Math.min(route.total, (low + (time - seconds[low]) / (seconds[high] - seconds[low])) * STEP));
}

/** `time` is null until the master key is taken. `bolts` and `knocks` say when: { door: seconds }. `caught` and `seen` (how far it was at the last step) are only our own memory. */
export const createRing = () => ({ time: null, bolts: {}, knocks: {}, shut: null, caught: {}, seen: null });
export const isAwake = (ring) => Boolean(ring) && ring.time !== null && ring.shut === null;
/** Somebody takes the master key. True only the first time. */
export function wakeRing(ring) {
  if (ring.time !== null) return false;
  ring.time = 0;
  return true;
}

const written = new WeakMap(); // ring → its last timetable, because it is read several times in every frame
/** Everything that happens in this chase, in order, as far as is known by now: [{ at, type, door, along }]. Only a bolt or a knock changes it. */
export function timetable(hall, ring) {
  const kept = written.get(ring);
  if (kept?.hall === hall && hall.doors.every((_, i) => kept.bolts[i] === ring.bolts[i] && kept.knocks[i] === ring.knocks[i])) return kept.list;
  const list = writeTimetable(hall, ring);
  written.set(ring, { hall, bolts: { ...ring.bolts }, knocks: { ...ring.knocks }, list });
  return list;
}
function writeTimetable(hall, ring) {
  const list = [{ at: RING.gathers, type: 'rolls', along: 0 }];
  let [clock, from] = [RING.gathers, 0];
  for (const { along: stop, door: i, wall } of hall.stops) {
    const arrives = clock + secondsTo(hall, stop) - secondsTo(hall, from);
    if (wall !== undefined) {
      list.push({ at: arrives, type: 'crashes', wall, along: stop }, { at: arrives + RING.dazed, type: 'recovers', along: stop });
      [clock, from] = [arrives + RING.dazed, stop];
      continue;
    }
    const bolt = ring.bolts[i];
    const knock = ring.knocks[i] ?? -1;
    if (bolt === undefined || bolt <= knock && knock <= arrives || bolt > arrives) continue; // it stands open
    const leaves = knock > bolt ? Math.max(arrives, Math.min(arrives + hall.doors[i].hold, knock)) : arrives + hall.doors[i].hold;
    list.push({ at: arrives, type: 'rattles', door: i, along: stop }, { at: leaves, type: 'opens', door: i, along: stop });
    [clock, from] = [leaves, stop];
  }
  list.push({ at: clock + secondsTo(hall, hall.route.total) - secondsTo(hall, from), type: 'ends', along: hall.route.total });
  return list;
}

const MODES = { rolls: 'rolls', rattles: 'rattles', opens: 'rolls', crashes: 'dazed', recovers: 'rolls', ends: 'lies' };
/** Where it is: { mode, along, door }. Modes: 'sleeps', 'gathers', 'rolls', 'rattles' (at a bolted door), 'dazed' (against a wall, with `wall` and `since`), 'lies' (at the end), 'shut' (you are away). */
export function ringAt(hall, ring, time = ring.time) {
  if (time === null) return { mode: 'sleeps', along: 0 };
  if (ring.shut !== null && time >= ring.shut) return { ...ringAt(hall, { ...ring, shut: null }, ring.shut), mode: 'shut' };
  let last = null;
  for (const entry of timetable(hall, ring)) if (entry.at <= time) last = entry;
  if (!last) return { mode: 'gathers', along: 0 };
  const mode = MODES[last.type];
  const along = mode === 'rolls' ? metresAfter(hall, secondsTo(hall, last.along) + time - last.at) : last.along;
  return mode === 'dazed' ? { mode, door: undefined, along, wall: last.wall, since: time - last.at } : { mode, door: mode === 'rattles' ? last.door : undefined, along };
}

/** For drawing it: the place, the way it faces, how far it has turned, and how many keys hang on it already. */
export function ringPose(hall, ring) {
  const { along, mode, door, wall, since } = ringAt(hall, ring);
  const [at, next] = [placeAlong(hall.route, along), placeAlong(hall.route, Math.min(hall.route.total, along + 1.5))];
  const back = placeAlong(hall.route, Math.max(0, along - 1.5));
  const share = ring.time === null ? 0 : Math.min(1, ring.time / RING.gathers);
  let [x, z] = [at.x, at.z];
  if (mode === 'dazed') { // it runs on into the wall, lies against it, and finds its way again
    const { into } = hall.walls[wall];
    const gone = Math.max(0, Math.min(1, since / RING.hit, (RING.dazed - since) / RING.back));
    x += (into.x - x) * gone;
    z += (into.z - z) * gone;
  }
  return { mode, door, x, z, yaw: Math.atan2(next.x - back.x, next.z - back.z), turned: along / RING.radius, keys: Math.floor(RING.keys * share + 1e-9) };
}

/** Whether a door is shut at this moment. A shut door needs its collider from wall to wall. */
export function isShut(hall, ring, i) {
  if (ring.time === null || ring.bolts[i] === undefined || ring.bolts[i] <= (ring.knocks[i] ?? -1)) return false;
  const opens = timetable(hall, ring).find(({ type, door }) => type === 'opens' && door === i);
  return Boolean(opens) && ring.time < opens.at;
}

/**
 * Whether somebody may bolt a door now: null for yes, or why not: 'asleep', 'used', 'late', 'far', 'friend'.
 * `me` and `people` are { id, along, out }: how far along the way they stand; `out` is for whoever is down or already away.
 */
export function boltProblem(hall, ring, i, me, people = []) {
  const door = hall.doors[i];
  if (!door || !isAwake(ring)) return 'asleep'; // nobody shuts the doors in peace before the key is taken
  if (ring.bolts[i] !== undefined && ring.bolts[i] > (ring.knocks[i] ?? -1)) return 'used';
  const at = ringAt(hall, ring).along;
  if (at >= door.along - RING.stops) return 'late';
  if (me.along < door.along + RING.past || me.along > door.along + RING.arm) return 'far';
  // Whoever the ring has already passed is safe from it, and need not be waited for.
  if (people.some((one) => one.id !== me.id && !one.out && one.along < door.along + RING.past && one.along > at - RING.reach)) return 'friend';
  return null;
}
export function throwBolt(hall, ring, i, me, people) {
  if (boltProblem(hall, ring, i, me, people)) return false;
  ring.bolts[i] = ring.time;
  return true;
}
/** Messages can cross, so somebody may still stand in front of a bolted door. Their knock opens it again. */
export function knock(hall, ring, i, me) {
  const door = hall.doors[i];
  if (!door || !isShut(hall, ring, i) || me.along >= door.along || me.along < door.along - RING.arm) return false;
  ring.knocks[i] = Math.max(ring.time, ring.bolts[i]);
  return true;
}

/**
 * Counts on, and tells what has happened: [{ type: 'rolls' | 'rattles' | 'opens' | 'ends' | 'catches' | 'shut', door, id }].
 * `people` are { id, along, out, through }; `through` is for whoever has passed the last door. When everybody who can stand is through, it shuts.
 */
export function stepRing(hall, ring, dt, people = []) {
  if (!isAwake(ring) || !(dt > 0)) return [];
  // The leader may have set our clock on since the last step. It has rolled over that piece of the way too, or whoever stands there would be safe.
  const before = Math.min(ring.seen ?? Infinity, ringAt(hall, ring).along);
  const since = ring.time;
  ring.time += dt;
  const events = timetable(hall, ring).filter(({ at }) => at > since && at <= ring.time).map(({ type, door }) => (door === undefined ? { type } : { type, door }));
  const now = ringAt(hall, ring);
  ring.seen = now.along;
  if (now.mode !== 'gathers' && !(now.mode === 'dazed' && before >= now.along)) { // against the wall it catches nobody
    // Everything between its last place and this one counts, or it would jump over people on a slow computer.
    // Only the distance along the way counts: there is no squeezing past it along the wall.
    const wall = now.mode === 'rattles' ? hall.doors[now.door].along : Infinity;
    for (const { id, along, out, through } of people) {
      if (out || through || ring.caught[id] || along > now.along + RING.reach || along < Math.min(before, now.along) - RING.reach || along >= wall) continue;
      ring.caught[id] = true; // once is enough: whoever gets up again lies behind it
      events.push({ type: 'catches', id });
    }
  }
  if (people.some(({ through, out }) => through && !out) && people.every((one) => one.out || one.through || ring.caught[one.id])) {
    ring.shut = ring.time;
    events.push({ type: 'shut' });
  }
  return events;
}

const round = (time) => (time === null ? null : Math.round(time * 100) / 100);
/** What the others have to know. By the longest time it has long been lying at the end, so nothing is lost if the clock stops there. */
export const ringState = ({ time, bolts, knocks, shut }) => ({ time: time === null ? null : round(Math.min(time, LONGEST)), bolts: { ...bolts }, knocks: { ...knocks }, shut: shut === null ? null : round(Math.min(shut, LONGEST)) });

/** Whatever comes over the network, or null if it makes no sense. */
export function readRing(state) {
  if (!state || typeof state !== 'object') return null;
  const isTime = (value, most = LONGEST) => Number.isFinite(value) && value >= 0 && value <= most;
  if (state.time !== null && !isTime(state.time)) return null;
  const times = (list) => (list && typeof list === 'object' && state.time !== null
    ? Object.fromEntries(RING.holds.map((_, i) => [i, Object.hasOwn(list, i) ? list[i] : undefined]).filter(([, at]) => isTime(at, state.time + 0.5))) : {});
  return { time: state.time, bolts: times(state.bolts), knocks: times(state.knocks), shut: state.time !== null && isTime(state.shut, state.time + 0.5) ? state.shut : null };
}

/**
 * Joins what somebody else knows to our own. Bolts and knocks are put together; the clock and the end are the leader's.
 * Anybody can take the key and wake it for all, but only from the beginning: nobody but the leader can say that the chase is nearly over.
 */
export function mergeRing(ring, state, fromLeader = false) {
  const theirs = readRing(state);
  if (!theirs) return false;
  if (theirs.time === null) return true;
  if (fromLeader) ring.time = theirs.time;
  ring.time ??= Math.min(theirs.time, FIRST_WORD);
  for (const list of ['bolts', 'knocks']) {
    for (const [i, at] of Object.entries(theirs[list])) ring[list][i] = Math.max(at, ring[list][i] ?? 0);
  }
  if (fromLeader && theirs.shut !== null) ring.shut = theirs.shut;
  return true;
}
