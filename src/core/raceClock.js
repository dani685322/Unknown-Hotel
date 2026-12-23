// The Back Stairs: who is behind you. One pair of empty coats sets out when the first door opens. Every bell that nobody answers
// sends another pair after it, and more pairs march faster. A wound clock sends one pair back to its shift. Pure.
// The leader's numbers count in a party; everybody works them out in between, so that nothing jerks.

export const RACE = {
  every: 20, most: 5, // seconds between two bells, and pairs at the most
  speeds: [0, 2, 3.4, 5, 6.8, 8.2], // metres per second for 0 to 5 pairs. Walking is 6.25, sprinting 8.8
  windSeconds: 1.5, // how long you stand still to wind a clock
  sign: 2, revive: 3, // pairs that go when you hold up the sign, and when the Night Lamp is lit
  forms: 3, starts: 12, // seconds in which they stand and ring before they march, and how long at the very beginning
  lead: 60, // metres: never further behind the newest room than this
  room: 14, // metres of a head start for somebody who was nearly caught
  crowd: 4, // with so many pairs behind you nobody else comes
  deep: 1.2, reach: 0.9, // metres that a pair takes up, and how far they reach ahead
};
const MOST_NAMES = 40;

export function createRace(difficulty = {}) {
  const factor = Math.max(0.6, Number(difficulty.warning) || 1);
  return { every: Math.round(RACE.every * factor), spent: 0, bells: 0, pairs: 1, sent: {}, z: -0.5, pause: RACE.starts, running: false };
}

/** Counts on and lets them march toward -z. `room` is the newest room: { originZ, endZ }. Returns what has happened: 'bell'. */
export function stepRace(race, dt, { originZ, endZ }) {
  if (!race.running || !(dt > 0)) return [];
  const events = [];
  race.spent += dt;
  while (race.bells < Math.floor(race.spent / race.every)) {
    race.bells += 1;
    if (!race.pairs) race.pause = RACE.forms; // they have to get up first
    race.pairs = Math.min(RACE.most, race.pairs + 1);
    events.push('bell');
  }
  const waits = Math.min(race.pause, dt);
  race.pause -= waits;
  race.z = Math.max(endZ + 1.2, Math.min(originZ + RACE.lead, race.z - RACE.speeds[race.pairs] * (dt - waits))); // a shut door holds them
  return events;
}

/** Pairs that go, under a name. A name counts once, so two players at one clock, or a message that comes twice, send one pair. */
export function sendAway(race, id, pairs = 1) {
  const name = String(id).slice(0, 40);
  if (!name || Object.hasOwn(race.sent, name) || !Number.isInteger(pairs) || pairs < 0 || pairs > RACE.most || Object.keys(race.sent).length >= MOST_NAMES) return false;
  race.sent[name] = pairs;
  race.pairs = Math.max(0, race.pairs - pairs);
  return true;
}
/** Whoever got away from them by a hair gets a head start. */
export const holdBack = (race, z) => { if (Number.isFinite(z)) race.z = Math.max(race.z, Math.min(-0.5, z)); };

/** What the others have to know. `back`: the sender needs a head start from here. */
export const raceState = ({ sent, spent, bells, pairs, z, running }, back = null) => ({ sent: { ...sent }, spent: Math.round(spent * 100) / 100, bells, pairs, z: Math.round(z * 100) / 100, running, back });

const within = (value, low, high) => Number.isFinite(value) && value >= low && value <= high;
/** Whatever comes over the network, or null if it makes no sense. */
export function readRace(state) {
  if (!state || typeof state !== 'object' || !state.sent || typeof state.sent !== 'object' || Array.isArray(state.sent)) return null;
  if (!within(state.spent, 0, 36000) || !within(state.z, -5000, 0) || !Number.isInteger(state.pairs) || !within(state.pairs, 0, RACE.most) || !Number.isInteger(state.bells) || !within(state.bells, 0, 5000)) return null;
  const sent = Object.entries(state.sent).slice(0, MOST_NAMES).filter(([id, pairs]) => id.length > 0 && id.length <= 40 && id !== '__proto__' && Number.isInteger(pairs) && within(pairs, 0, RACE.most));
  return { sent: Object.fromEntries(sent), spent: state.spent, bells: state.bells, pairs: state.pairs, z: state.z, running: state.running === true, back: within(state.back, -5000, 0) ? state.back : null };
}

/** Joins what somebody else knows to our own. New names count for everybody; time, pairs and place are the leader's. */
export function mergeRace(race, state, fromLeader = false) {
  const theirs = readRace(state);
  if (!theirs) return false;
  for (const [id, pairs] of Object.entries(theirs.sent)) sendAway(race, id, pairs);
  if (fromLeader) {
    // Something we have just done ourselves may not have reached the leader yet.
    const unheard = Object.entries(race.sent).filter(([id]) => !Object.hasOwn(theirs.sent, id)).reduce((sum, [, pairs]) => sum + pairs, 0);
    Object.assign(race, { spent: theirs.spent, bells: theirs.bells, pairs: Math.max(0, theirs.pairs - unheard), z: theirs.z, running: race.running || theirs.running });
  }
  if (theirs.back !== null) holdBack(race, theirs.back);
  return true;
}

/** Whether they take somebody who stands at z: everybody from a little in front of the first pair to behind the last one. */
export const isTaken = (z, race) => race.pairs > 0 && race.pause <= 0 && z > race.z - RACE.reach && z < race.z + race.pairs * RACE.deep;

/** 4 coats, as it stands on the doors. */
export const coatsText = (pairs) => (pairs ? `${pairs * 2} coats` : 'Nobody');
/** How long it took: 2:05. */
export const clockText = (seconds) => `${Math.floor(Math.ceil(seconds) / 60)}:${String(Math.ceil(seconds) % 60).padStart(2, '0')}`;
