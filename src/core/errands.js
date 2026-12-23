// Carrying errands: things that lie about, places where they belong, and who has what in their hands. Pure.
// The overdue books, the covered dishes, the shovels and the sacks of coal all work like this, so there is one set of rules for them.
// Every thing has a number `n` that goes up with everything that happens to it. If two players do something in the same moment, both tell
// the others, and everybody keeps the same one of the two: the higher number, and after that the order in `newer`. No leader is needed.

const RANK = { home: 0, down: 1, held: 2, put: 3 }; // where it was at first, on the floor, in somebody's hands, where it belongs
const MOST = 99999;
const JUMP = 20; // no single message may be further ahead of us than this
const MOST_MISTAKES = 99;

/** Whether this can be the name of a player. Names come over the network and become keys of plain objects. */
export const isName = (id) => typeof id === 'string' && id.length > 0 && id.length <= 40 && id !== '__proto__';

/**
 * things: [{ kind, sign, x, y, z, rotY }], places: [{ sign, holds, wrong, x, y, z, rotY, stand: { x, z } }], everything in the room's own metres.
 * A place without a sign takes every thing. `holds`: how many fit in (1). `wrong`: 'falls' (a wrong thing drops to the floor) or 'stays' (you keep it).
 * `bounds`: { minX, maxX, minZ, maxZ }, where a thing may lie on the floor.
 */
export function createErrand({ things, places, bounds }) {
  return { things, places, bounds, now: things.map(() => ({ n: 0, is: 'home', by: null, place: null, x: 0, z: 0 })), mistakes: 0 };
}

export const fits = (errand, thing, place) => Boolean(errand.things[thing] && errand.places[place]) && (errand.places[place].sign ?? errand.things[thing].sign) === errand.things[thing].sign;
/** Which thing somebody carries, or -1. */
export const carriedBy = (errand, who) => errand.now.findIndex(({ is, by }) => is === 'held' && by === who);
export const roomLeft = (errand, place) => (errand.places[place]?.holds ?? 1) - errand.now.filter((it) => it.is === 'put' && it.place === place).length;
export const countDone = (errand) => errand.now.filter(({ is }) => is === 'put').length;
export const isDone = (errand) => countDone(errand) === errand.things.length;

/** Where a thing can be seen: { x, y, z, rotY }, or null while somebody carries it. */
export function whereIs(errand, thing) {
  const it = errand.now[thing];
  if (!it || it.is === 'held') return null;
  const { x, y, z, rotY = 0 } = it.is === 'put' ? errand.places[it.place] : errand.things[thing];
  return it.is === 'down' ? { x: it.x, y: 0, z: it.z, rotY } : { x, y, z, rotY };
}

const change = (errand, thing, next) => { errand.now[thing] = { n: errand.now[thing].n + 1, by: null, place: null, x: 0, z: 0, ...next }; };
const inside = ({ minX, maxX, minZ, maxZ }, at) => Number.isFinite(at?.x) && Number.isFinite(at?.z) && at.x >= minX && at.x <= maxX && at.z >= minZ && at.z <= maxZ;
const withDone = (errand, before, events) => (!before && isDone(errand) ? [...events, { type: 'done' }] : events);

// Everything below tells what has happened as a list of events, which is empty if nothing has.
/** One thing at a time, and only what nobody else has. */
export function take(errand, who, thing) {
  const it = errand.now[thing];
  if (!it || !isName(who) || RANK[it.is] > RANK.down || carriedBy(errand, who) >= 0) return [];
  change(errand, thing, { is: 'held', by: who });
  return [{ type: 'taken', who, thing }];
}

/** Tries what you carry in a place. */
export function put(errand, who, place) {
  const thing = carriedBy(errand, who);
  const at = errand.places[place];
  if (thing < 0 || !at || roomLeft(errand, place) <= 0) return [];
  if (fits(errand, thing, place)) {
    change(errand, thing, { is: 'put', by: who, place });
    return withDone(errand, false, [{ type: 'right', who, thing, place, count: countDone(errand) }]);
  }
  errand.mistakes = Math.min(MOST_MISTAKES, errand.mistakes + 1);
  if (at.wrong !== 'stays') change(errand, thing, { is: 'down', x: at.stand.x, z: at.stand.z });
  return [{ type: 'wrong', who, thing, place, first: errand.mistakes === 1 }];
}

/** Puts down what somebody carries. `at` should be ground that can be walked to. Without a good place it goes back to where it was at first. */
export function putDown(errand, who, at) {
  const thing = carriedBy(errand, who);
  if (thing < 0) return [];
  const good = inside(errand.bounds, at);
  change(errand, thing, good ? { is: 'down', x: at.x, z: at.z } : { is: 'home' });
  return [{ type: good ? 'down' : 'home', who, thing }];
}
export const sendHome = (errand, who) => putDown(errand, who, null);

/** Players who are no longer in the room let go of what they had. `lastSeen`: { name: { x, z } }, as far as somebody saw where. */
export function dropAbsent(errand, present, lastSeen = {}) {
  const gone = new Set(errand.now.filter(({ is, by }) => is === 'held' && !present.includes(by)).map(({ by }) => by));
  return [...gone].flatMap((who) => putDown(errand, who, Object.hasOwn(lastSeen, who) ? lastSeen[who] : null));
}

// ---------------------------------------------------------------- the others, and those who come later
export const errandState = ({ now, mistakes }) => ({ now: now.map((it) => ({ ...it })), mistakes });
/** What the others have to know after something has happened to one thing. */
export const newsOf = (errand, thing) => ({ thing, ...errand.now[thing], mistakes: errand.mistakes });

/** Whether `a` counts and not `b`. The same answer for everybody, whatever arrives first. */
export function newer(a, b) {
  const words = (one, two) => (one === two ? 0 : one < two ? 1 : -1);
  return (a.n - b.n || RANK[a.is] - RANK[b.is] || words(a.by ?? '', b.by ?? '') || (b.place ?? -1) - (a.place ?? -1) || b.x - a.x || b.z - a.z) > 0;
}

/** One thing as it came over the network, or null if it makes no sense. */
function readThing(errand, thing, raw) {
  if (!raw || typeof raw !== 'object' || !Object.hasOwn(RANK, raw.is) || !Number.isInteger(raw.n) || raw.n < 0 || raw.n > MOST) return null;
  const { n, is } = raw;
  const clean = { n, is, by: null, place: null, x: 0, z: 0 };
  if (is === 'home') return clean;
  if (is === 'down') return inside(errand.bounds, raw) ? { ...clean, x: raw.x, z: raw.z } : null;
  if (!isName(raw.by)) return null;
  if (is === 'held') return { ...clean, by: raw.by };
  return Number.isInteger(raw.place) && fits(errand, thing, raw.place) ? { ...clean, by: raw.by, place: raw.place } : null;
}
const readMistakes = (value) => (Number.isInteger(value) && value > 0 ? Math.min(MOST_MISTAKES, value) : 0);

/** A whole errand from the network or a save, or null. Single things that make no sense come out as null and are passed over. */
export function readErrand(errand, raw) {
  if (!raw || typeof raw !== 'object' || !Array.isArray(raw.now) || raw.now.length !== errand.things.length) return null;
  return { now: raw.now.map((it, thing) => readThing(errand, thing, it)), mistakes: readMistakes(raw.mistakes) };
}

/** Nobody has two things, and no place has more than it holds, whatever two players did in the same moment. */
function tidy(errand) {
  const events = [];
  const hands = new Map();
  errand.now.forEach((it, thing) => {
    if (it.is !== 'held') return;
    const other = hands.get(it.by);
    const [kept, back] = other === undefined ? [thing, null] : it.n > errand.now[other].n ? [thing, other] : [other, thing];
    hands.set(it.by, kept);
    if (back === null) return;
    change(errand, back, { is: 'home' });
    events.push({ type: 'home', who: it.by, thing: back });
  });
  errand.places.forEach((place, index) => {
    if (roomLeft(errand, index) >= 0) return;
    const here = errand.now.map((_, thing) => thing).filter((thing) => errand.now[thing].is === 'put' && errand.now[thing].place === index).sort((a, b) => errand.now[a].n - errand.now[b].n || a - b);
    here.slice(place.holds ?? 1).forEach((thing) => {
      events.push({ type: 'down', who: errand.now[thing].by, thing });
      change(errand, thing, { is: 'down', x: place.stand.x, z: place.stand.z });
    });
  });
  return events;
}

const EVENT = { home: 'home', down: 'down', held: 'taken', put: 'right' };
function accept(errand, thing, theirs, me) {
  const ours = errand.now[thing];
  if (!theirs || !newer(theirs, ours)) return [];
  errand.now[thing] = theirs;
  const events = [{ type: EVENT[theirs.is], who: theirs.by ?? ours.by, thing, ...(theirs.is === 'put' ? { place: theirs.place, count: countDone(errand) } : {}) }];
  // Somebody was quicker, and what I thought I had is gone from my hands.
  if (me && ours.is === 'held' && ours.by === me && theirs.by !== me) events.unshift({ type: 'lost', who: me, thing });
  return events;
}

/** One piece of news from `from`. Nobody can say that somebody else has taken or brought something. */
export function hearNews(errand, raw, from, me = null) {
  const thing = raw?.thing;
  if (!Number.isInteger(thing) || !errand.things[thing]) return [];
  const theirs = readThing(errand, thing, raw);
  if (!theirs || (theirs.by !== null && theirs.by !== from) || theirs.n > errand.now[thing].n + JUMP) return [];
  const before = isDone(errand);
  errand.mistakes = Math.max(errand.mistakes, readMistakes(raw.mistakes));
  const events = accept(errand, thing, theirs, me);
  return withDone(errand, before, [...events, ...tidy(errand)]);
}

/** Everything somebody else knows: for late joiners, and whenever two have to agree again. */
export function mergeErrand(errand, raw, me = null) {
  const theirs = readErrand(errand, raw);
  if (!theirs) return [];
  const before = isDone(errand);
  errand.mistakes = Math.max(errand.mistakes, theirs.mistakes);
  const events = theirs.now.flatMap((it, thing) => accept(errand, thing, it, me));
  return withDone(errand, before, [...events, ...tidy(errand)]);
}

/** A saved errand goes on. Whoever carried something then and is not here now has put it back. Returns whether the save was any good. */
export function restoreErrand(errand, raw, present = []) {
  const saved = readErrand(errand, raw);
  if (!saved) return false;
  saved.now.forEach((it, thing) => { if (it) errand.now[thing] = it; });
  errand.mistakes = saved.mistakes;
  tidy(errand);
  dropAbsent(errand, present);
  return true;
}
