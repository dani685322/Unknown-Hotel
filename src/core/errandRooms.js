// The four rooms in which you carry things: the Library, Dinner Is Served, the Boiler House and the Winding House. Pure.
// Where everything stands is worked out from the floor plans in src/assets/rooms, which are handed in as `plan`, so nothing can stand in the air
// if a room is built anew. All places are in the room's own metres: the door you come in by is at 0, 0 and the room lies along -z.
import { createSeededRng } from '../world/legacyRoomGeneration.js';
import { createWalkGrid, findPath, lineClear, walkPath } from '../entities/pathing.js';
import { carriedBy, countDone, createErrand, dropAbsent, errandState, fits, hearNews, isName, mergeErrand, newsOf, put, putDown, readErrand, restoreErrand, sendHome, take } from './errands.js';
import { PACE } from './hearing.js';

export const BODY = 0.4; // a player is 0.38 m wide to each side
export const EYES = { standing: 1.7, seated: 1.15 };
export const REACH = 2.6; // from the eyes to a thing, a place or a chair
const ENTRANCE = { x: 0, z: -1.5 };

const shuffled = (list, rng) => {
  const all = [...list];
  for (let i = all.length - 1; i > 0; i--) { const j = Math.floor(rng() * (i + 1)); [all[i], all[j]] = [all[j], all[i]]; }
  return all;
};
const apart = (a, b) => Math.hypot(a.x - b.x, a.z - b.z);
const round = (value) => Math.round(value * 1000) / 1000;
/** Which quarter of a room a place lies in, from 0 to 3. */
const quarterOf = (plan, { x, z }) => (x < 0 ? 0 : 1) + (z < -plan.size.length / 2 ? 2 : 0);
/** A point of a turned piece: `side` to its right as it looks at you, `front` metres before it. */
const beside = ({ x, z, rotY = 0 }, side, front) => ({ x: round(x + side * Math.cos(rotY) + front * Math.sin(rotY)), z: round(z - side * Math.sin(rotY) + front * Math.cos(rotY)) });

/**
 * Where people can stand in a room and get to from the door. `near(at)` is the nearest such place: a thing put down there can always be fetched.
 * `wardrobes: false` for a room in which none are set up. `solid`: what the game puts in besides the floor plan.
 */
export function groundOf(plan, { wardrobes = true, solid = [] } = {}) {
  const box = ({ x, z, rotY }, along, deep) => { const [a, b] = Math.abs(Math.sin(rotY)) > 0.5 ? [deep, along] : [along, deep]; return { minX: x - a, maxX: x + a, minZ: z - b, maxZ: z + b }; };
  const colliders = [...plan.colliders, ...(wardrobes ? plan.wardrobes : []).map((it) => box(it, 1.02, 0.72)), ...plan.dressers.map((it) => box(it, 1.16, 0.6)), ...solid];
  const grid = createWalkGrid({ origin: { x: 0, z: 0 }, ...plan.size, colliders }, BODY);
  const { minX, minZ, cols, open } = grid;
  const spot = (cell) => ({ x: minX + (cell % cols) * 0.4, z: minZ + Math.floor(cell / cols) * 0.4 });
  // Water poured in at the door: every place it gets to can be walked to.
  const start = [...open.keys()].filter((cell) => open[cell]).reduce((best, cell) => (apart(spot(cell), ENTRANCE) < apart(spot(best), ENTRANCE) ? cell : best));
  const reached = new Uint8Array(open.length);
  reached[start] = 1;
  const wet = [start];
  for (let i = 0; i < wet.length; i++) {
    const cell = wet[i];
    for (const next of [cell - cols, cell + cols, cell % cols ? cell - 1 : -1, (cell + 1) % cols ? cell + 1 : -1]) {
      if (next < 0 || next >= open.length || !open[next] || reached[next]) continue;
      reached[next] = 1;
      wet.push(next);
    }
  }
  const spots = wet.map(spot);
  const gap = (at) => Math.min(...colliders.map((c) => Math.hypot(at.x - Math.max(c.minX, Math.min(at.x, c.maxX)), at.z - Math.max(c.minZ, Math.min(at.z, c.maxZ)))));
  const near = (at) => {
    const best = spots.reduce((one, other) => (apart(other, at) < apart(one, at) ? other : one));
    return apart(best, at) < 0.4 && gap(at) >= BODY && lineClear(colliders, best, at, BODY) ? { x: at.x, z: at.z } : { x: round(best.x), z: round(best.z) };
  };
  const { width, length } = plan.size;
  return { colliders, spots, gap, near, bounds: { minX: -width / 2, maxX: width / 2, minZ: -length, maxZ: 0 } };
}

// ---------------------------------------------------------------- the Library
/** The signs on the spines and on the brass plates; their pictures are in SYMBOLS in core/puzzles.js. */
export const SIGNS = ['key', 'bell', 'moon', 'hourglass', 'candle', 'crown', 'spade'];
export const LIBRARY = {
  overdue: 4,
  texts: {
    enter: 'Four books are overdue. Put them back and the door opens. Crouch [C]: the Butler hears, but cannot see.',
    taken: (sign) => `An overdue book with ${sign === 'hourglass' ? 'an' : 'a'} ${sign} on its spine. Find the gap with the same sign.`,
    right: (left) => `It fits. A bolt slides back. ${left} more to go.`,
    firstWrong: 'That book does not belong here. It falls down, and something above you begins to hiss.',
    wrong: 'That book does not belong here. Look at the sign on the brass plate.',
    done: 'The last book is home. All four bolts are back, and the door is open.',
  },
};
export function layOutLibrary(seed, plan) {
  const rng = createSeededRng((seed ^ 0x2b7e1516) >>> 0);
  const ground = groundOf(plan);
  const signs = shuffled(SIGNS, rng);
  const gaps = shuffled(plan.gapSpots, rng).slice(0, SIGNS.length); // the empty places at the ends of the bookcases
  const spots = shuffled(plan.bookSpots, rng);
  const overdue = shuffled(signs, rng).slice(0, LIBRARY.overdue);
  return {
    kind: 'library', ground,
    places: gaps.map(({ x, y, z, rotY, faceX, faceZ }, i) => ({ sign: signs[i], holds: 1, wrong: 'falls', x, y, z, rotY, stand: { x: faceX, z: faceZ } })),
    // Somebody has pushed them in anywhere: they stick out between the others on the shelves, one in every quarter of the room.
    things: overdue.map((sign, i) => {
      const { x, y, z, rotY, faceX, faceZ } = spots.find((spot) => quarterOf(plan, spot) === i);
      return { kind: 'book', sign, x, y, z, rotY, stand: { x: faceX, z: faceZ } };
    }),
  };
}

// ---------------------------------------------------------------- Dinner Is Served
export const DISHES = ['fish', 'roast', 'pudding'];
export const DINNER = {
  chairs: 12, sideboard: 1.0, table: 0.79,
  tables: [0, 1, 4], // the round tables with an order card
  // The Butler's round, through every lane between the tables.
  round: [
    { x: -4, z: -3.4 }, { x: -4.2, z: -11.4 }, { x: -9.8, z: -11.6 }, { x: -9.8, z: -17.4 }, { x: -3.2, z: -17.4 }, { x: -3.2, z: -25 }, { x: -3.2, z: -28.8 }, { x: 8.6, z: -28.8 },
    { x: 8.8, z: -23.4 }, { x: 3.2, z: -23.2 }, { x: 3.2, z: -17.4 }, { x: 7, z: -17.4 }, { x: 7, z: -11.2 }, { x: 8.6, z: -8.2 }, { x: 10.4, z: -6 }, { x: 10.2, z: -2.2 }, { x: 4, z: -2.2 },
  ],
  texts: {
    enter: 'Dinner is served. Guests sit, staff carry. Do not let him find you standing about.',
    taken: (dish) => `The ${dish} is under this cover. Look for the card that says ${dish}.`,
    right: (left) => `Served! ${left} more to go. He comes to look at the table, so do not stay here.`,
    wrong: 'This table has ordered something else. He has heard it!',
    notices: 'A little bell rings. The Butler has seen you standing. Sit down or walk away!',
    seated: 'You sit. Whoever sits is a guest.',
    usedChair: 'Nobody sits on the same chair twice in this house.',
    escorts: '“This way, please.”',
    dishHome: 'Your dish is back on the sideboard.',
    done: 'Everybody has been served. The Butler bows, and the door is open.',
    tip: 'The Butler looks after guests. Whoever sits is a guest.',
  },
};
/** The napkins that stand where the dishes have to go. Leave them out when the room is furnished. */
export const inTheWay = ({ piece, x, y, z }) => piece === 'napkin' && x > 11 && y < 1.03 && z < -25 && z > -28;

export function layOutDinner(seed, plan) {
  const rng = createSeededRng((seed ^ 0x3c6ef372) >>> 0);
  const ground = groundOf(plan, { wardrobes: false }); // no wardrobes here: chairs are what keeps you safe
  const [service] = plan.placements.filter(({ piece }) => piece === 'service');
  const rounds = plan.placements.filter(({ piece }) => piece === 'round_table');
  const orders = shuffled(DISHES, rng);
  const things = shuffled(DISHES, rng).map((sign, i) => {
    const side = 1.2 - i * 0.65; // between the plates and the candles
    return { kind: 'dish', sign, ...beside(service, side, 0.7), y: DINNER.sideboard, rotY: service.rotY, stand: ground.near(beside(service, side, 1.5)) };
  });
  const places = DINNER.tables.map((index, i) => {
    const table = rounds[index]; // the card and the dish go between two of its six plates
    return { sign: orders[i], holds: 1, wrong: 'stays', ...beside(table, -0.013, -0.38), y: DINNER.table, rotY: table.rotY + Math.PI, card: { ...beside(table, -0.02, -0.66), y: DINNER.table }, stand: ground.near(beside(table, 0, -1.6)) };
  });
  return { kind: 'dinner', ground, things, places, chairs: chooseChairs(rng, plan, ground) };
}

/** Twelve chairs all over the room, as far from each other as they can be, so that one is always near. */
function chooseChairs(rng, plan, ground) {
  const free = plan.placements.filter(({ piece }) => piece === 'chair').map((chair) => ({ x: chair.x, z: chair.z, rotY: chair.rotY, stand: ground.near(beside(chair, 0, -0.75)) })).filter((chair) => apart(chair, chair.stand) < 1.15);
  const chosen = [free[Math.floor(rng() * free.length)]];
  while (chosen.length < DINNER.chairs) {
    const lonely = (chair) => Math.min(...chosen.map((other) => apart(chair, other)));
    chosen.push(free.reduce((best, chair) => (lonely(chair) > lonely(best) ? chair : best)));
  }
  return chosen;
}

// ---------------------------------------------------------------- the Boiler House
export const BOILER = {
  shovels: 4,
  boilers: [0, 1, 4, 5], // the four in the corners have a fire door that can be opened
  hooks: [[0, 0], [1, -1.016], [1, 1.014], [2, 0]], // which board, and how far from its middle: between two shovels that hang there already
  hookY: 2.05,
  shutIn: 12, // seconds an open door keeps him busy, the way there included
  hot: 45, // seconds until a door that he has shut can be opened again: with four doors nobody keeps him busy all the time
  texts: {
    enter: 'Four shovels are missing. Hang them back on their hooks and the door opens.',
    taken: 'A coal shovel. There are free hooks on the three boards along the walls.',
    right: (left) => `It hangs. ${left} more to go.`,
    opened: 'The fire door stands open. He will come and shut it, so be somewhere else!',
    hot: 'The latch is still too hot to touch.',
    notices: 'The Stoker turns round. Get out of his sight, or open a fire door!',
    takes: '“Coal does not walk about.”',
    done: 'All the shovels hang. The Stoker counts them and nods, and the door is open.',
    tip: 'He cannot bear an open furnace. Open one, and be somewhere else.',
  },
};
export function layOutBoilerHouse(seed, plan) {
  const rng = createSeededRng((seed ^ 0x510e527f) >>> 0);
  const ground = groundOf(plan);
  const of = (name) => plan.placements.filter(({ piece }) => piece === name);
  // One shovel in every quarter of the room, leaning against a rack: just outside of it, on the side from which it can be fetched.
  const spots = shuffled(plan.bookSpots, rng);
  const things = Array.from({ length: BOILER.shovels }, (_, i) => spots.find((spot) => quarterOf(plan, spot) === i)).map((spot) => {
    const to = { x: spot.faceX, z: spot.faceZ };
    let at = { x: spot.x, z: spot.z };
    for (let t = 0; t < 1 && ground.gap(at) < 0.12; t += 0.02) at = { x: round(spot.x + (to.x - spot.x) * t), z: round(spot.z + (to.z - spot.z) * t) };
    return { kind: 'shovel', ...at, y: 0, rotY: spot.rotY, stand: to };
  });
  const boards = of('shovels');
  const places = BOILER.hooks.map(([board, side]) => ({ holds: 1, ...beside(boards[board], side, 0.22), y: BOILER.hookY, rotY: boards[board].rotY, stand: ground.near(beside(boards[board], side, 1.1)) }));
  const doors = BOILER.boilers.map((index) => {
    const boiler = of('boiler')[index];
    const side = boiler.z > -15 ? -0.7 * Math.sign(boiler.x) : 0.7 * Math.sign(boiler.x);
    return { ...beside(boiler, side, 2.95), y: 1.62, rotY: boiler.rotY, stand: ground.near(beside(boiler, side, 3.75)) };
  });
  return { kind: 'boilerhouse', ground, things, places, doors };
}

// ---------------------------------------------------------------- the Winding House
export const WINDING = {
  sacks: 4,
  pan: { x: 3.9, y: 1.25, z: -26.95, half: 0.42, sinks: 0.09 }, // hangs beside the way into the cage and goes down a little with every sack
  cageIn: 5, // seconds from the last sack until the cage is there
  every: 14, hum: 2.5, runs: 1.6, line: 1.7, from: -0.3, to: -27, damage: 70, // Clatter on the rails along the middle
  texts: {
    enter: 'The cage waits far below. Four sacks of coal in the pan will pull it up.',
    taken: 'A sack of coal. Carry it to the pan beside the cage.',
    right: (left) => `The pan goes down a little. ${left} more to go.`,
    hums: 'The rails are humming. Get off the track!',
    done: 'The pan is full, and the rails are quiet. The cage is coming!',
    here: 'The cage is here. Step in!',
    tip: 'Clatter cannot leave the rails. When they hum, stand against the wall.',
  },
};
export function layOutWindingHouse(seed, plan) {
  const rng = createSeededRng((seed ^ 0x1f83d9ab) >>> 0);
  const { x, y, z, half } = WINDING.pan;
  const solid = [{ minX: x - half, maxX: x + half, minZ: z - half, maxZ: z + half }]; // the game has to add this one to the room's colliders
  const ground = groundOf(plan, { solid });
  // Two on each side of the rails, so nobody gets round crossing them.
  const side = (sign) => shuffled(plan.fuseSpots.filter((spot) => Math.sign(spot.x) === sign), rng).slice(0, WINDING.sacks / 2);
  return {
    kind: 'winding', ground, solid,
    things: [...side(-1), ...side(1)].map((spot, i) => ({ kind: 'sack', x: spot.x, y: 0, z: spot.z, rotY: round(i * 1.3), stand: { x: spot.x, z: spot.z } })),
    places: [{ holds: WINDING.sacks, x, y, z, rotY: 0, stand: ground.near({ x, z: z + half + 0.6 }) }],
  };
}
/** Clatter by the clock alone, so everybody in a party sees it in the same place: { mode: 'quiet', 'hums' or 'runs', z }. */
export function clatterAt(time) {
  const { every, hum, runs, from, to } = WINDING;
  const left = every - (time % every) - runs; // it runs at the end of every fourteen seconds, so it is quiet when you come in
  if (left > hum) return { mode: 'quiet', z: null };
  if (left > 0) return { mode: 'hums', z: null };
  return { mode: 'runs', z: from + (to - from) * Math.min(1, -left / runs) };
}

// ---------------------------------------------------------------- the Butler and the Stoker
/**
 * Both walk their round, notice somebody within `notices` metres (`loaded`: with something in their hands), stop for a moment, which is your
 * warning, and walk up to them. You get away by being `gives` metres further off, and then they have forgotten you for `forgets` seconds.
 * What you bring is heard: the Butler looks at every table that is served, the Stoker at every shovel that rings on its hook. During such a call
 * they notice only who is within `busy` metres. The Butler reaches over chairs, but the Stoker does not look or reach round a boiler (`sees`).
 * They walk, come and are called at three quarters of their old pace (PACE), as everywhere else; what they notice and when they let go is their own.
 */
export const BUTLER = { walks: 3.4 * PACE, comes: 4.6 * PACE, called: 4.6 * PACE, notices: 6, loaded: 9, busy: 3, stops: 0.8, gives: 3, reach: 1.3, damage: 35, mercy: 6, forgets: 2, rests: 2.4, stays: 3, sees: false };
export const STOKER = { walks: 3.4 * PACE, comes: 5.4 * PACE, called: 5.6 * PACE, notices: 7, loaded: 7, busy: 7, stops: 0.8, gives: 3, reach: 1.3, damage: 60, mercy: 6, forgets: 2, rests: 3, stays: 3, sees: true };

export const createStaff = (round, at = 0) => ({ mode: 'round', x: round[at].x, z: round[at].z, next: at, time: 0, after: null, calls: [], spared: {}, path: null, goal: null, plan: 0 });

/** Walks round the furniture like the game's other walkers: straight on if nothing is in the way, else by a path that is planned at most every 0.3 s. */
export function createWalker(plan, colliders, clearance = 0.6) {
  const grid = createWalkGrid({ origin: { x: 0, z: 0 }, ...plan.size, colliders }, clearance);
  return (who, target, speed, dt) => {
    who.plan = Math.max(0, who.plan - dt);
    const moved = !who.goal || apart(target, who.goal) > 0.1;
    if (lineClear(colliders, who, target, clearance)) { who.path = [{ x: target.x, z: target.z }]; who.goal = null; }
    else if (moved && who.plan <= 0) { who.path = findPath(grid, who, target); who.goal = { x: target.x, z: target.z }; who.plan = 0.3; }
    else if (moved) { walkPath(who, who.path ?? [], speed * dt); return false; }
    return walkPath(who, who.path, speed * dt);
  };
}

/** He comes once for a noise, however often it is made: whoever hammers E at the wrong table must not keep him there for minutes. */
export const callStaff = (staff, call) => { if (staff.mode !== 'done' && !staff.calls.some(({ what, place }) => what === call.what && place === call.place)) staff.calls.push(call); };

/** One step. guests: [{ id, x, z, seated, hidden, loaded }], only those inside the room. Returns 'notices', 'loses' and 'takes' with a name, 'arrives' and 'finishes' with the call. */
export function stepStaff(staff, dt, { rules, round, walk, guests, colliders }) {
  if (staff.mode === 'done') return [];
  staff.time += dt;
  for (const id of Object.keys(staff.spared)) if ((staff.spared[id] -= dt) <= 0) delete staff.spared[id];
  const go = (mode, after = null) => { staff.mode = mode; staff.time = 0; staff.after = after; };
  const [call] = staff.calls;
  const notable = (guest, reach) => !guest.seated && !guest.hidden && !Object.hasOwn(staff.spared, guest.id) && apart(staff, guest) <= reach && (!rules.sees || lineClear(colliders, staff, guest));
  const range = (guest) => (guest.loaded ? rules.loaded : rules.notices);
  const nearest = () => guests.filter((guest) => notable(guest, call ? call.busy : range(guest))).sort((a, b) => apart(staff, a) - apart(staff, b) || (a.id < b.id ? -1 : 1))[0];

  if (staff.mode === 'rests') { if (staff.time >= rules.rests) go('round'); return []; }
  if (staff.mode === 'stops' || staff.mode === 'comes') {
    const guest = guests.find(({ id }) => id === staff.after);
    // Whoever has sat down is a guest, and whoever is far enough away has got away.
    if (!guest || call?.busy === 0 || !notable(guest, range(guest) + rules.gives)) {
      const who = staff.after;
      staff.spared[who] = rules.forgets;
      go('round');
      return [{ type: 'loses', who, seated: guest?.seated === true }];
    }
    if (staff.mode === 'stops') { if (staff.time >= rules.stops) go('comes', guest.id); return []; }
    const other = nearest();
    if (other && other.id !== guest.id && apart(staff, other) < apart(staff, guest) - 2) { go('stops', other.id); return [{ type: 'notices', who: other.id }]; }
    walk(staff, guest, rules.comes, dt);
    if (apart(staff, guest) >= rules.reach || (rules.sees && !lineClear(colliders, staff, guest))) return [];
    staff.spared[guest.id] = rules.mercy;
    go('rests');
    return [{ type: 'takes', who: guest.id, damage: rules.damage }];
  }
  const seen = nearest();
  if (seen) { go('stops', seen.id); return [{ type: 'notices', who: seen.id }]; }
  if (call) {
    call.time = (call.time ?? 0) + dt;
    if (!call.there) {
      staff.mode = 'called';
      if (!walk(staff, call, rules.called, dt)) return [];
      call.there = 0.001;
      return [{ type: 'arrives', call }];
    }
    call.there += dt;
    if (call.there < rules.stays || call.time < (call.atLeast ?? 0)) return [];
    staff.calls.shift();
    go('round');
    return [{ type: 'finishes', call }];
  }
  staff.mode = 'round';
  if (walk(staff, round[staff.next], rules.walks, dt)) staff.next = (staff.next + 1) % round.length;
  return [];
}

// ---------------------------------------------------------------- a room being played
const LAYOUTS = { library: layOutLibrary, dinner: layOutDinner, boilerhouse: layOutBoilerHouse, winding: layOutWindingHouse };
const furthest = (round) => round.reduce((far, point, i) => (apart(point, ENTRANCE) > apart(round[far], ENTRANCE) ? i : far), 0);

export function createErrandRoom(kind, seed, plan) {
  const layout = LAYOUTS[kind](seed, plan);
  const room = { kind, layout, entrance: ENTRANCE, time: 0, over: false, errand: createErrand({ things: layout.things, places: layout.places, bounds: layout.ground.bounds }) };
  if (kind === 'dinner') Object.assign(room, { chairs: layout.chairs.map(() => ({ n: 0, by: null })), round: DINNER.round, rules: BUTLER });
  if (kind === 'boilerhouse') Object.assign(room, { fires: layout.doors.map(() => ({ n: 0, hot: 0 })), round: plan.patrol, rules: STOKER });
  if (kind === 'winding') Object.assign(room, { cage: null, cageTold: false });
  if (room.rules) { room.walk = createWalker(plan, layout.ground.colliders); room.staff = createStaff(room.round, furthest(room.round)); } // he starts as far from the door as he can
  return room;
}

export const seatOf = (room, who) => room.chairs?.findIndex(({ n, by }) => n === 1 && by === who) ?? -1;
export const isOpen = (room, fire) => room.fires[fire]?.n % 2 === 1; // every opening and every shutting counts one up
const served = (room, all) => {
  // A finished room stays finished: if two have hung up the same shovel in the same moment, one falls down again behind the open door.
  const events = all.filter(({ type }) => type !== 'done' || !room.over);
  for (const event of events) {
    // A served dish draws the Butler to that table, and a shovel that rings on its hook draws the Stoker to that board.
    if (room.staff && ['right', 'wrong'].includes(event.type)) callStaff(room.staff, { ...room.layout.places[event.place].stand, what: 'place', place: event.place, busy: room.rules.busy });
    if (event.type !== 'done') continue;
    room.over = true;
    if (room.staff) Object.assign(room.staff, { mode: 'done', calls: [], after: null, time: 0 });
    if (room.kind === 'winding') room.cage ??= WINDING.cageIn;
  }
  return events;
};

/** What a player does. Guests who sit let others carry. Each returns a list of events. */
export const takeThing = (room, who, thing) => (seatOf(room, who) >= 0 ? [] : take(room.errand, who, thing));
export const bringThing = (room, who, place) => (seatOf(room, who) >= 0 ? [] : served(room, put(room.errand, who, place)));
export const dropThing = (room, who, at) => putDown(room.errand, who, Number.isFinite(at?.x) && Number.isFinite(at?.z) ? room.layout.ground.near(at) : null);
export function sit(room, who, chair) {
  if (!isName(who) || !Number.isInteger(chair) || room.chairs?.[chair]?.n !== 0 || seatOf(room, who) >= 0) return [];
  room.chairs[chair] = { n: 1, by: who };
  return [{ type: 'sits', who, chair }];
}
export function rise(room, who) {
  const chair = seatOf(room, who);
  if (chair < 0) return [];
  room.chairs[chair] = { n: 2, by: who };
  return [{ type: 'rises', who, chair, ...room.layout.chairs[chair].stand }];
}
/** An open fire door comes before everything else, and he has no eyes for anybody until it is shut. */
function callFire(room, fire) {
  const { calls } = room.staff;
  calls.splice(calls.findIndex(({ what }) => what !== 'fire') < 0 ? calls.length : calls.findIndex(({ what }) => what !== 'fire'), 0, { ...room.layout.doors[fire].stand, what: 'fire', fire, busy: 0, atLeast: BOILER.shutIn });
}
export function openFire(room, fire) {
  const door = Number.isInteger(fire) ? room.fires?.[fire] : null;
  if (!door || isOpen(room, fire) || door.hot > 0 || room.staff.mode === 'done') return [];
  door.n += 1;
  callFire(room, fire);
  return [{ type: 'opened', fire }];
}

/** One step of the room. guests: [{ id, x, z, hidden }], room-local, only those inside. Returns events; 'hit' says who loses how much. */
export function stepErrandRoom(room, dt, guests) {
  const before = room.time;
  room.time += dt;
  if (room.kind === 'winding') return stepWinding(room, dt, before, guests);
  room.fires?.forEach((fire) => { fire.hot = Math.max(0, fire.hot - dt); });
  if (!room.staff) return [];
  const known = guests.map((guest) => ({ ...guest, seated: seatOf(room, guest.id) >= 0, loaded: room.errand.now.some(({ is, by }) => is === 'held' && by === guest.id) }));
  const events = stepStaff(room.staff, dt, { rules: room.rules, round: room.round, walk: room.walk, guests: known, colliders: room.layout.ground.colliders });
  return events.flatMap((event) => {
    if (event.type === 'finishes' && event.call.what === 'fire') { shut(room, event.call.fire); return [{ type: 'shuts', fire: event.call.fire }]; }
    if (event.type !== 'takes') return [event];
    const at = guests.find(({ id }) => id === event.who);
    // The Butler shows you to the door and takes the dish back. The Stoker leaves you where you are, but you drop what you had.
    return [hitOf(room, event.who), ...(room.kind === 'dinner' ? sendHome(room.errand, event.who) : dropThing(room, event.who, at))];
  });
}
function shut(room, fire) {
  if (!isOpen(room, fire)) return;
  room.fires[fire].n += 1;
  room.fires[fire].hot = BOILER.hot;
}

function stepWinding(room, dt, before, guests) {
  if (room.cage !== null) {
    room.cage = Math.max(0, room.cage - dt);
    if (room.cage > 0 || room.cageTold) return [];
    room.cageTold = true; // told once, also when the leader, a save or a friend said first that it is there: without it nobody gets out
    return [{ type: 'cage' }];
  }
  const [then, now] = [clatterAt(before), clatterAt(room.time)];
  const events = then.mode === now.mode ? [] : [{ type: now.mode }];
  if (now.mode !== 'runs' && then.mode !== 'runs') return events;
  const [back, front] = [then.z ?? WINDING.from, now.mode === 'runs' ? now.z : WINDING.to];
  for (const { id, x, z, hidden } of guests) if (!hidden && Math.abs(x) < WINDING.line && z <= back + 0.5 && z >= front - 0.5 && room.struck?.[id] !== Math.floor(before / WINDING.every)) {
    (room.struck ??= {})[id] = Math.floor(before / WINDING.every); // once for every run
    events.push({ type: 'hit', who: id, damage: WINDING.damage, by: 'clatter', to: null });
  }
  return events;
}

// ---------------------------------------------------------------- the others, late joiners and saves
const MODES = ['round', 'stops', 'comes', 'rests', 'called', 'done'];
const seconds = (value, most) => (Number.isFinite(value) ? Math.max(0, Math.min(most, value)) : 0);
/** What the others, a late joiner or a save has to know. */
export function roomState(room) {
  const { kind, time, chairs, fires, cage, staff } = room;
  return {
    kind, time: Math.round(time * 100) / 100, errand: errandState(room.errand), cage: cage ?? null,
    chairs: chairs?.map((chair) => ({ ...chair })) ?? null, fires: fires?.map((fire) => ({ ...fire })) ?? null,
    staff: staff ? { x: round(staff.x), z: round(staff.z), next: staff.next, mode: staff.mode, after: staff.after } : null,
  };
}
/** Whatever came over the network or out of a save, or null if it is not about this room. */
export function readRoom(room, raw) {
  if (!raw || typeof raw !== 'object' || raw.kind !== room.kind) return null;
  const errand = readErrand(room.errand, raw.errand);
  if (!errand) return null;
  const list = (ours, theirs, read) => (ours ? ours.map((_, i) => (Array.isArray(theirs) && theirs.length === ours.length && theirs[i] && typeof theirs[i] === 'object' ? read(theirs[i]) : null)) : null);
  const { minX, maxX, minZ, maxZ } = room.layout.ground.bounds;
  const { staff } = raw;
  return {
    errand, time: seconds(raw.time, 36000), cage: Number.isFinite(raw.cage) ? seconds(raw.cage, WINDING.cageIn) : null,
    chairs: list(room.chairs, raw.chairs, ({ n, by }) => (n === 0 ? { n, by: null } : [1, 2].includes(n) && isName(by) ? { n, by } : null)),
    fires: list(room.fires, raw.fires, ({ n, hot }) => (Number.isInteger(n) && n >= 0 && n < 100000 ? { n, hot: seconds(hot, BOILER.hot) } : null)),
    staff: room.staff && staff && Number.isInteger(staff.next) && staff.next >= 0 && staff.next < room.round.length && [staff.x, staff.z].every(Number.isFinite) && staff.x >= minX && staff.x <= maxX && staff.z >= minZ && staff.z <= maxZ && MODES.includes(staff.mode)
      ? { x: staff.x, z: staff.z, next: staff.next, mode: staff.mode, after: isName(staff.after) ? staff.after : null } : null,
  };
}

/** A chair as somebody else sees it: used counts more than taken, and of two who sit down in the same moment the first name in the alphabet stays. */
function joinChair(room, index, theirs, me) {
  const ours = room.chairs[index];
  if (theirs.n < ours.n || theirs.n === 0 || (theirs.n === ours.n && theirs.by >= ours.by)) return [];
  room.chairs[index] = theirs;
  const events = [{ type: theirs.n === 1 ? 'sits' : 'rises', who: theirs.by, chair: index }];
  if (me && ours.n === 1 && ours.by === me && theirs.by !== me) events.unshift({ type: 'stands', who: me, chair: index, ...room.layout.chairs[index].stand }); // two on one chair: I have to get up
  return events;
}
function joinFire(room, index, theirs, fromLeader = false) {
  if (fromLeader && theirs.n === room.fires[index].n) room.fires[index].hot = theirs.hot; // only the leader's clock lets a latch cool down
  if (theirs.n <= room.fires[index].n) return [];
  const wasOpen = isOpen(room, index);
  room.fires[index] = { ...theirs };
  room.staff.calls = room.staff.calls.filter(({ fire }) => fire !== index);
  if (isOpen(room, index)) callFire(room, index);
  return isOpen(room, index) === wasOpen ? [] : [{ type: wasOpen ? 'shuts' : 'opened', fire: index }];
}

/** What the leader tells about the Butler and the Stoker. How much a hit costs is never in the message: everybody knows that from the rules. */
const STAFF_NEWS = ['notices', 'loses', 'hit'];
/** The message for the others about something that has just happened, made from its event, or null if they need not be told. */
export function roomNews(room, event) {
  if (Number.isInteger(event.thing)) return { what: 'thing', ...newsOf(room.errand, event.thing), ...(event.type === 'wrong' ? { tried: event.place } : {}) };
  if (Number.isInteger(event.chair)) return { what: 'chair', chair: event.chair, n: room.chairs[event.chair].n };
  if (Number.isInteger(event.fire)) return { what: 'fire', fire: event.fire, n: room.fires[event.fire].n, hot: room.fires[event.fire].hot };
  return room.staff && STAFF_NEWS.includes(event.type) ? { what: 'staff', type: event.type, who: event.who } : null; // in the Winding House everybody has a clock of their own
}
/** What he does to somebody, as an event. */
const hitOf = (room, who) => (room.kind === 'dinner' ? { type: 'hit', who, damage: room.rules.damage, by: 'butler', to: { ...room.entrance } } : { type: 'hit', who, damage: room.rules.damage, by: 'stoker', to: null });
/** Such a message from `from`. Returns events, like everything else. Only the leader (`fromLeader`) can say what the Butler and the Stoker do. */
export function hearRoom(room, raw, from, me = null, { fromLeader = false } = {}) {
  if (!raw || typeof raw !== 'object' || !isName(from)) return [];
  const known = (list, index) => Number.isInteger(index) && Boolean(list?.[index]); // whole numbers only: a name such as '__proto__' is found in every list
  if (raw.what === 'chair') return known(room.chairs, raw.chair) && [1, 2].includes(raw.n) ? joinChair(room, raw.chair, { n: raw.n, by: from }, me) : [];
  if (raw.what === 'fire') return known(room.fires, raw.fire) && Number.isInteger(raw.n) && raw.n <= room.fires[raw.fire].n + 4 ? joinFire(room, raw.fire, { n: raw.n, hot: seconds(raw.hot, BOILER.hot) }) : [];
  if (raw.what === 'staff') {
    if (!fromLeader || !room.staff || !STAFF_NEWS.includes(raw.type) || !isName(raw.who)) return [];
    if (raw.type !== 'hit') return [{ type: raw.type, who: raw.who }];
    return raw.who === me && seatOf(room, me) >= 0 ? [] : [hitOf(room, raw.who)]; // I sat down before the word reached the leader, and he never touches a guest who sits
  }
  if (raw.what !== 'thing') return [];
  // A dish at the wrong table stays in the hands of whoever carries it, but the Butler has heard it all the same. And the first wrong book
  // brings somebody, whoever has brought it. Only what is really in somebody's hands can be brought to the wrong place.
  const held = known(room.errand.now, raw.thing) && carriedBy(room.errand, from) === raw.thing;
  const tried = held && known(room.errand.places, raw.tried) && !fits(room.errand, raw.thing, raw.tried) ? served(room, [{ type: 'wrong', who: from, thing: raw.thing, place: raw.tried, first: room.errand.mistakes === 0 }]) : [];
  return [...tried, ...served(room, hearNews(room.errand, raw, from, me))];
}

/** Joins what somebody else knows to our own. Things, chairs and fire doors agree by themselves; the clock and the Butler are the leader's. */
export function mergeRoom(room, raw, { me = null, fromLeader = false } = {}) {
  const theirs = readRoom(room, raw);
  if (!theirs) return [];
  const events = [];
  theirs.chairs?.forEach((chair, i) => { if (chair) events.push(...joinChair(room, i, chair, me)); });
  theirs.fires?.forEach((fire, i) => { if (fire) events.push(...joinFire(room, i, fire, fromLeader)); });
  events.push(...served(room, mergeErrand(room.errand, raw.errand, me)));
  if (fromLeader) {
    room.time = theirs.time;
    if (theirs.staff && room.staff.mode !== 'done') Object.assign(room.staff, theirs.staff, { path: null, goal: null });
  }
  if (theirs.cage !== null && room.cage !== null) room.cage = Math.min(room.cage, theirs.cage);
  return events;
}
/** The leader alone lets the Butler and the Stoker walk. Whoever becomes the leader goes on from where he stood last. */
export function takeOver(room) {
  if (!room.staff || room.staff.mode === 'done') return;
  Object.assign(room.staff, { mode: 'round', time: 0, after: null, path: null, goal: null, calls: [] });
  room.fires?.forEach((_, fire) => { if (isOpen(room, fire)) callFire(room, fire); });
}
/** Players who have left, fallen or gone through a door let go of everything. `lastSeen`: { name: { x, z } }. */
export function leaveRoom(room, present, lastSeen = {}) {
  room.chairs?.forEach((chair, i) => { if (chair.n === 1 && !present.includes(chair.by)) room.chairs[i] = { n: 2, by: chair.by }; });
  const near = Object.fromEntries(Object.entries(lastSeen).filter(([, at]) => Number.isFinite(at?.x) && Number.isFinite(at?.z)).map(([id, at]) => [id, room.layout.ground.near(at)]));
  return dropAbsent(room.errand, present, near);
}

/** A saved room goes on. What has been brought stays, a used chair stays used, and he starts his round far away from the door. */
export function restoreRoom(room, raw, present = []) {
  const saved = readRoom(room, raw);
  if (!saved) return false;
  restoreErrand(room.errand, raw.errand, present);
  saved.chairs?.forEach((chair, i) => { if (chair) room.chairs[i] = chair; });
  saved.fires?.forEach((fire, i) => { if (fire) room.fires[i] = { n: fire.n + (fire.n % 2), hot: fire.hot }; }); // an open door has been shut meanwhile
  leaveRoom(room, present);
  if (countDone(room.errand) === room.errand.things.length) served(room, [{ type: 'done' }]);
  if (room.kind === 'winding' && room.cage !== null && saved.cage !== null) room.cage = saved.cage;
  return true;
}
