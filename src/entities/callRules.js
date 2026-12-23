// The midnight round of the Concierge in the Long Corridor: he calls a room, and you have to stand at its door before he rings again.
// Pure rules. The round is the same for the whole party: the leader picks the rooms, and everybody counts down on their own.
import { createSeededRng } from '../world/legacyRoomGeneration.js';

export const CALLS = {
  seconds: [7, 6, 5, 4.2], // until his second stroke, for each of the four calls
  near: 14, far: [24, 24, 22, 18], // metres from you to the door; the shorter the time, the nearer the door
  lamps: [1, 1, 2, 2], // how many lamps burn
  stand: 2, reach: 1.3, // you stand so far from the middle of the carpet, and so near to that place it counts
  starts: 8, // metres into the corridor before he begins; later he calls whoever is inside, or nobody who waits at one of the first doors would be called again
  rests: 2.6, // seconds between two calls: time to get your breath back
  damage: 45,
  reacts: 0.6, turns: 0.8, tired: 5, walks: 6.25, // what he expects of a guest: seconds, and metres per second
  apart: 3, // metres between the two lamps at least
};

export const CALL_WORDS = {
  call: (number) => `“Number ${number}, if you please.”`,
  first: 'A lamp burns over the door he has called. Stand there before he rings again!',
  two: 'Two lamps! Only one has the number he called.',
  right: 'He bows. That is the right door.',
  wrong: '“I called another room.”',
  again: 'Nobody came to the door. He will call again.',
  wait: '“One moment.” The Concierge has not finished his round.',
  done: '“Good night.” The Concierge has finished his round.',
  killer: 'The Concierge',
  tip: 'When the Concierge calls a number, stand at that door before he rings again.',
};

/** From the hinge to the middle of a door, for the four sizes of doors: the corridor gets smaller toward its end. */
const HALF_DOOR = { leaf_1: 0.472, leaf_2: 0.454, leaf_3: 0.434, leaf_4: 0.416 };

/** The guest doors of the corridor with their numbers for this night: odd ones on one side, even ones on the other, rising toward the exit. */
export function guestDoors({ placements, size }, seed) {
  const roll = createSeededRng((seed * 13 + 4242) >>> 0);
  const first = 1 + 2 * Math.floor(roll() * 28); // so that the last one still has two digits
  const oddSide = roll() < 0.5 ? -1 : 1;
  const doors = placements.filter(({ piece }) => Object.hasOwn(HALF_DOOR, piece)).map(({ piece, x, z, rotY }) => {
    const side = Math.sign(x);
    const middle = z - Math.sin(rotY) * HALF_DOOR[piece];
    return { x: x + Math.cos(rotY) * HALF_DOOR[piece], z: middle, rotY, side, spot: { x: side * CALLS.stand, z: middle } };
  }).sort((a, b) => b.z - a.z);
  for (const side of [-1, 1]) {
    doors.filter((door) => door.side === side).forEach((door, i) => { door.number = first + 2 * i + (side === oddSide ? 0 : 1); });
  }
  return { doors, length: size.length, seed };
}

const away = (a, b) => Math.hypot(a.x - b.x, a.z - b.z);
/** 36 and 63 are not lit together: some guests mix them up, and that would not be fair. */
export const looksAlike = (a, b) => a === b || String(a).padStart(2, '0') === [...String(b).padStart(2, '0')].reverse().join('');
const isIn = ({ length }, { x, z, out }) => !out && Number.isFinite(x) && z <= 0 && z >= -length;
/** Whether a door lies behind somebody's back. `look` is -1 for whoever looks toward the exit and 1 toward the entrance. */
const behind = (person, spot) => Boolean(person.look) && (spot.z - person.z) * person.look < 0;

/** Seconds that even a tired guest needs to a door, with the moment to understand and to turn round. */
const needs = (person, spot) => CALLS.reacts + (behind(person, spot) ? CALLS.turns : 0) + Math.max(0, away(person, spot) - CALLS.reach) / CALLS.tired + 0.2;
/** Seconds for whoever walks to the wrong lamp first, reads its number there, and then goes to the right one. */
const detour = (person, wrong, right) => CALLS.reacts + (behind(person, wrong) ? CALLS.turns : 0) + 0.3 + Math.max(0, away(person, wrong) + away(wrong, right) - CALLS.reach) / CALLS.walks;
/** Whether somebody on the way to `far` comes past `near` and can read its number there. */
const passes = ({ z }, near, far) => (near.z - z) * (far.z - z) > 0 && Math.abs(near.z - z) < Math.abs(far.z - z);

/**
 * Chooses the door for a call, and a second lamp for the late ones. `n` counts the calls of this night, `level` is 0 to 3.
 * Everybody who is in the corridor can get there at a walk; if the party is far apart, there is more time.
 */
export function pickCall(hall, n, level, people) {
  const roll = createSeededRng((hall.seed * 7 + n * 7919) >>> 0);
  const shuffled = (list) => list.map((one) => [roll(), one]).sort((a, b) => a[0] - b[0]).map(([, one]) => one);
  const farthest = ({ spot }) => Math.max(...people.map((person) => away(person, spot)));
  const nearest = ({ spot }) => Math.min(...people.map((person) => away(person, spot)));
  let right = shuffled(hall.doors.filter((door) => nearest(door) >= CALLS.near && farthest(door) <= CALLS.far[level]));
  // A party that is spread out: then the door that is fairest to the last of them, but never one where somebody stands already.
  if (!right.length) right = hall.doors.filter((door) => nearest(door) >= 4).sort((a, b) => farthest(a) - farthest(b)).slice(0, 3);
  if (!right.length) right = [...hall.doors].sort((a, b) => nearest(b) - nearest(a)).slice(0, 1);
  const time = (door) => Math.max(CALLS.seconds[level], ...people.map((person) => needs(person, door.spot)));
  const call = (door, other = null) => ({ door: hall.doors.indexOf(door), other: other && hall.doors.indexOf(other), seconds: Math.round(time(door) * 100) / 100 });
  if (CALLS.lamps[level] < 2) return call(right[0]);
  const fair = (door, other) => !looksAlike(other.number, door.number) && away(other.spot, door.spot) >= CALLS.apart
    && people.every((person) => away(person, other.spot) > CALLS.reach * 2 && (passes(person, door.spot, other.spot) || detour(person, other.spot, door.spot) <= time(door)));
  const pairs = right.flatMap((door) => shuffled(hall.doors.filter((other) => fair(door, other))).map((other) => [door, other]));
  // Nothing but the number may give the wrong lamp away: it burns about as far from you as the right one, and a toss says which is nearer.
  const alike = pairs.filter(([, other]) => nearest(other) >= CALLS.near - 1 && farthest(other) <= CALLS.far[level] + 3);
  const nearer = roll() < 0.5;
  const chosen = alike.find(([door, other]) => away(people[0], other.spot) < away(people[0], door.spot) === nearer) ?? alike[0] ?? pairs[0];
  return chosen ? call(...chosen) : call(right[0]);
}

/**
 * `mode`: 'waits' (nobody is deep enough in the corridor), 'calls', 'rests' or 'done'. `n` counts the calls, `answered` the ones where somebody came.
 * `door` and `other` are places in hall.doors, `left` are seconds, `who` are the ids of everybody he has called.
 */
export const createRound = () => ({ mode: 'waits', n: 0, answered: 0, door: null, other: null, left: 0, seconds: 0, who: [], final: false });
export const exitOpen = (round) => round.mode === 'done';
export const standsAt = (hall, index, person) => Boolean(hall.doors[index]) && away(person, hall.doors[index].spot) <= CALLS.reach;

/**
 * One step. `people` are { id, x, z, out, look } in room coordinates. Only the one who `leads` picks doors; the others count down and wait for word.
 * Returns what has happened: [{ type: 'calls', number, door, other, seconds } | { type: 'right' | 'wrong', id } | { type: 'again' } | { type: 'done' }].
 * A call that nobody has answered does not count, so standing still and healing leads nowhere.
 */
export function callStep(hall, round, dt, { people = [], leads = true }) {
  if (round.mode === 'done') return [];
  const here = people.filter((person) => isIn(hall, person));
  if (round.mode !== 'waits') round.left = Math.max(0, round.left - dt);
  if (round.mode === 'calls') {
    if (round.left > 0) return [];
    // Only whoever was there when he called: nobody is blamed for coming through the door a moment before he rings.
    const events = here.filter(({ id }) => round.who.includes(id)).map((person) => ({ type: standsAt(hall, round.door, person) ? 'right' : 'wrong', id: person.id }));
    if (events.some(({ type }) => type === 'right')) round.answered += 1;
    else if (events.length) events.push({ type: 'again' });
    round.mode = 'rests';
    round.left = CALLS.rests;
    if (round.final || leads && round.answered >= CALLS.seconds.length) { round.mode = 'done'; events.push({ type: 'done' }); }
    return events;
  }
  if (!leads || round.left > 0) return [];
  if (!here.some(({ z }) => -z >= (round.n ? 0 : CALLS.starts))) { round.mode = 'waits'; return []; }
  round.n += 1;
  Object.assign(round, pickCall(hall, round.n, Math.min(round.answered, CALLS.seconds.length - 1), here), { mode: 'calls', who: here.map(({ id }) => id) });
  round.left = round.seconds;
  return [callEvent(hall, round)];
}
const callEvent = (hall, { door, other, seconds }) => ({ type: 'calls', number: hall.doors[door].number, door, other, seconds });

/** What the others have to know. The leader sends it whenever callStep has told something. */
export const roundState = ({ mode, n, answered, door, other, left, seconds, who }) => ({ mode, n, answered, door, other, left: Math.round(left * 100) / 100, seconds, who: [...who] });

/** Whatever comes over the network, or null if it makes no sense. */
export function readRound(hall, state) {
  if (!state || typeof state !== 'object' || !['waits', 'calls', 'rests', 'done'].includes(state.mode)) return null;
  const whole = (value, most) => Number.isInteger(value) && value >= 0 && value <= most;
  const isDoor = (value) => whole(value, hall.doors.length - 1);
  const { mode, n, answered, left, seconds } = state;
  if (!whole(n, 999) || !whole(answered, CALLS.seconds.length) || mode === 'done' && answered < CALLS.seconds.length) return null;
  if (![left, seconds].every((value) => Number.isFinite(value) && value >= 0 && value <= 60) || left > Math.max(seconds, CALLS.rests)) return null;
  if (mode === 'calls' && (!isDoor(state.door) || state.other === state.door)) return null;
  const who = (Array.isArray(state.who) ? state.who : []).filter((id) => typeof id === 'string' && id.length > 0 && id.length <= 40).slice(0, 16);
  return { mode, n, answered, door: isDoor(state.door) ? state.door : null, other: isDoor(state.other) ? state.other : null, left, seconds, who };
}

/** Takes over what the leader says. Returns the events to show for it: a new call, or that he is done. Nonsense and old news change nothing. */
export function mergeRound(hall, round, state) {
  const theirs = readRound(hall, state);
  if (!theirs || theirs.n < round.n || round.mode === 'done') return [];
  if (theirs.n === round.n && round.mode === 'calls') { // our own clock has not run out yet: we are judged first
    if (theirs.mode === 'done') round.final = true;
    return [];
  }
  const isNew = theirs.n > round.n;
  Object.assign(round, theirs);
  if (round.mode === 'done') return [{ type: 'done' }];
  return isNew && round.mode === 'calls' ? [callEvent(hall, round)] : [];
}
