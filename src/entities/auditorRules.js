// The Night Auditor: an adding machine the size of a trunk that goes over the guests' accounts while the house sleeps. Pure numbers, no page and no picture.
//   It comes for whoever in the hall carries the most gold, and every step it takes on its eight type bars prints another line of their bill.
//   Settle up [Q], show it a receipt [Q], pull its crank [E], or step out of its lane while it counts: whoever does one of these in time is never touched.
//   Whoever still stands in front of its drawer when it has counted to the end pays the bill and a bruise. Until the account is closed, the way on stays shut.
// It is not Thimble, who borrows five gold and pays it back double, nor the Lodger, who lets his wardrobe: it bills one guest a share of their purse, once.
// All places are { x, z } in the world. Rooms lie end to end along -z, as hotelLayout.js gives them. A heading is like rotation.y: 0 looks along +z.
// Behind which doors it keeps office, and how often it comes, stands in the table of the newcomers (world/newcomers.js).
// Like the others in coverRules.js, its steps return plain words; what goes with them stands on the state (lane, caught, settled, refund, why).
import { isName } from '../core/errands.js';
import { keepsOffice, newcomerFits } from '../world/newcomers.js';
import { createWalkGrid, findPath, lineClear, walkPath } from './pathing.js';

export const AUDITOR = {
  // the bill
  bill: { share: 0.1, least: 3, most: 25 }, // a tenth of the purse, at least 3 and at most 25, and never more than there is
  interest: { every: 2, most: 15 }, // one gold more for every two lines it prints, and never more than fifteen
  // how it moves
  step: 1.2, // metres of one cycle of its walk clip, and a line on the strip with each
  walks: 1.8, fastest: 2.6, // metres per second on Normal; its feet keep pace with the floor up to 2.6
  turns: 2.5, // radians per second
  looks: 1.6, // seconds it looks up the account when its lamp comes on: the count clip, the same on every difficulty
  counts: 1.6, leastPart: 0.7, // seconds of the count before a charge on Normal, and the smallest part of them any difficulty leaves
  clanks: [0.51 / 1.6, 1.31 / 1.6], // where the two clanks of the count clip fall, as parts of it; each prints a line
  range: 2.6, front: 0.9, // it counts its guest from this near, and no more than this angle off its nose
  charge: 0.8, out: 0.3, lunge: 1.6, drawer: 0.77, // the charge clip, when its drawer is out, how far it skids before that, how far the drawer reaches past its middle
  half: 0.3, guest: 0.4, // half its width, and the room a guest takes on every side
  recovers: 0.8, // seconds it stands after a charge that missed
  near: 1.1, // it walks no nearer than this to anybody
  waits: 2.4, // metres it keeps from a wardrobe while its guest sits inside
  fromDoor: 1.8, // its lamp comes on this far into the hall from a door
  collects: 0.85, fetchesFor: 8, // metres from the coins at which it stops to count them, and the most seconds it looks for a way to them
  crank: { x: 0.292, z: -0.14, reach: 1.2, side: 0.2 }, // the handle on its +x side (on your right as it faces you), how near a hand must be, and how far to that side
  bows: 1.0, leaves: 1.0,
  damage: 25,
  body: 0.45, // the room it needs when it walks round furniture
  slice: 0.1, // a longer step is taken in pieces, so that no clank and no drawer is missed
};

const between = (value, low, high) => Math.max(low, Math.min(high, value));
const apart = (a, b) => Math.hypot(a.x - b.x, a.z - b.z);
/** How much of a warning is left: `factor` is the warning of the difficulty, `least` the smallest part that any of them leaves. No number counts as 1. */
const partLeft = (factor, least) => Math.max(least, Number(factor) || 1);
const purse = (gold) => Math.max(0, Math.floor(Number(gold) || 0));
const wrap = (angle) => Math.atan2(Math.sin(angle), Math.cos(angle));
const headingTo = (from, to) => Math.atan2(to.x - from.x, to.z - from.z);
const round = (value) => Math.round(value * 1000) / 1000;

/** Whether it keeps office behind this door: in the hotel from midnight until the clock strikes five, in the Cellars from Door C30 on. Never on the Back Stairs, never in a room of the table. */
export { keepsOffice };

/** It audits in the ordinary halls only: the big rooms have their own work, and the Back Stairs no time for accounts. */
export const auditorFits = ({ roomType } = {}, floor = 1) => newcomerFits('auditor', { roomType }, floor);

/** What it asks when its lamp comes on. */
export function billFor(gold) {
  const there = purse(gold);
  const { share, least, most } = AUDITOR.bill;
  return Math.min(there, Math.max(least, Math.min(most, Math.ceil(there * share))));
}

/** What its strip says now: the bill, and the interest of the lines it has printed since. */
export const owed = ({ base, lines }) => (base > 0 ? base + Math.min(AUDITOR.interest.most, Math.floor(lines / AUDITOR.interest.every)) : 0);

/** Whose account it goes over: the guest in the hall with the most gold, and of two with as much the first name in the alphabet. Nobody who lies on the floor. */
export function accountOf(guests = []) {
  let best = null;
  for (const guest of guests) {
    if (!isName(guest?.id) || guest.down || guest.inside === false) continue;
    const gold = purse(guest.gold);
    if (!best || gold > best.gold || (gold === best.gold && guest.id < best.id)) best = { id: guest.id, gold };
  }
  return best;
}

/** Where it may stand in a hall. */
export const auditGrid = ({ originZ, width, length }, colliders = []) => createWalkGrid({ origin: { x: 0, z: originZ }, width, length, colliders }, AUDITOR.body);

function nearestOpen(grid, point) {
  let best = null;
  let far = Infinity;
  for (let cell = 0; cell < grid.open.length; cell++) {
    if (!grid.open[cell]) continue;
    const spot = { x: grid.minX + (cell % grid.cols) * 0.4, z: grid.minZ + Math.floor(cell / grid.cols) * 0.4 };
    const away = apart(spot, point);
    if (away < far) { far = away; best = spot; }
  }
  return best;
}

/** Where its lamp comes on: by the door at the far end of the hall from its guest, on free floor. Before two doors it stands between them, so as not to tell which one is right. */
export function auditStart(hall, colliders = [], guest = null, grid = auditGrid(hall, colliders)) {
  const { originZ, endZ, entranceX = 0, exitX = 0, roomType } = hall;
  const far = !Number.isFinite(guest?.z) || guest.z >= (originZ + endZ) / 2;
  const door = far ? { x: roomType === 'dupe' ? 0 : exitX, z: endZ + AUDITOR.fromDoor } : { x: entranceX, z: originZ - AUDITOR.fromDoor };
  const at = nearestOpen(grid, door) ?? door;
  const look = Number.isFinite(guest?.x) && Number.isFinite(guest?.z) ? guest : { x: at.x, z: far ? originZ : endZ };
  return { x: round(at.x), z: round(at.z), heading: round(headingTo(at, look)) };
}

/**
 * Its lamp comes on. `guests` are those it may audit, as { id, x, z, gold, hiding, down, inside }: it takes the richest and bills a tenth of their purse.
 * Light it once somebody stands in the hall: at the moment its door opens everybody is still outside, and an empty hall owes nothing.
 * Whoever follows a leader gives `account`, `base` and `at` from the leader's word instead, and so gets the same visit.
 */
export function createAudit({ hall, colliders = [], guests = [], factor = 1, account, base, at } = {}) {
  const grid = auditGrid(hall, colliders);
  const holder = account !== undefined ? (isName(account) ? { id: account, gold: base } : null) : accountOf(guests);
  const guest = holder && guests.find(({ id }) => id === holder.id);
  const start = at ?? auditStart(hall, colliders, guest, grid);
  const part = partLeft(factor, AUDITOR.leastPart);
  return {
    mode: 'looks', time: 0, account: holder?.id ?? null, base: holder ? (account !== undefined ? between(purse(base), 0, AUDITOR.bill.most) : billFor(holder.gold)) : 0,
    lines: 0, walked: 0, x: start.x, z: start.z, heading: start.heading ?? 0, lane: null, charges: 0, struck: 0, settled: null, caught: null, why: null, refund: null, glow: 9,
    walks: Math.min(AUDITOR.fastest, AUDITOR.walks / part), counts: AUDITOR.counts * part, untold: [],
    hall: { originZ: hall.originZ, endZ: hall.endZ, entranceX: hall.entranceX ?? 0, width: hall.width }, colliders, grid, path: null, goal: null, plan: 0,
  };
}

// ---------------------------------------------------------------- what it does
const MODES = ['looks', 'walks', 'waits', 'counts', 'charges', 'recovers', 'fetches', 'tallies', 'takes', 'reads', 'rings', 'bows', 'leaves', 'gone'];
/** While it is in one of these the account is open and can be settled. */
const OPEN = new Set(['looks', 'walks', 'waits', 'counts', 'recovers']);
/** And in these its crank stands still and can be pulled: while it counts, the crank turns by itself. */
const CRANKABLE = new Set(['walks', 'waits', 'recovers']);
/** What it does once the account is settled: fetch the coins, read the receipt, or ring up NO SALE. */
const SCENE = { coins: 'fetches', receipt: 'reads', crank: 'rings' };
const WHYS = ['nil', 'closed', 'sign'];
/** A word from the network is nonsense past an hour in one mode: it may wait outside a wardrobe for a long time, but not for so long. */
const LONGEST = 3600;

function go(state, mode, events) {
  Object.assign(state, { mode, time: 0, path: null, goal: null });
  events.push(mode);
}
/** Every line swells its lamp a little: one swell at a time, so that it never pulses more than about three times a second. */
const SWELL = 0.35;
function print(state, events) {
  state.lines += 1;
  if (state.glow >= SWELL) state.glow = 0;
  events.push('prints');
}
/** The two clanks of a count, each once, however long the steps are. */
function clanks(state, before, length, events, prints) {
  for (const share of AUDITOR.clanks) {
    if (before >= share * length || state.time < share * length) continue;
    events.push('clank');
    if (prints) print(state, events);
  }
}
function turn(state, toward, dt) {
  const most = AUDITOR.turns * dt;
  state.heading = wrap(state.heading + between(wrap(toward - state.heading), -most, most));
}
/** Walks toward a place round the furniture, like the other walkers of the game, and no nearer than `stop`. Every step prints a line. */
function walkTo(state, goal, stop, dt, events) {
  const away = apart(state, goal);
  if (away <= stop) { turn(state, headingTo(state, goal), dt); return true; }
  const from = { x: state.x, z: state.z };
  state.plan = Math.max(0, state.plan - dt);
  if (lineClear(state.colliders, state, goal, AUDITOR.half)) { state.path = [{ x: goal.x, z: goal.z }]; state.goal = null; }
  else if (!state.goal || state.plan <= 0 || apart(goal, state.goal) > 0.4) { state.path = findPath(state.grid, state, goal); state.goal = { x: goal.x, z: goal.z }; state.plan = 0.3; }
  walkPath(state, state.path, Math.min(state.walks * dt, away - stop));
  const gone = apart(from, state);
  if (gone > 1e-6) turn(state, headingTo(from, state), dt);
  state.walked += gone;
  while (state.walked >= AUDITOR.step) { state.walked -= AUDITOR.step; if (auditKeepsDoor(state)) print(state, events); } // a settled account gets no more lines
  return apart(state, goal) <= stop + 0.05;
}

/** How far it can skid along a lane before it would run into something or out of the hall. */
function skidRoom(state, heading) {
  const { originZ, endZ, width } = state.hall;
  const [sx, sz] = [Math.sin(heading), Math.cos(heading)];
  let room = 0;
  for (let k = 1; k * 0.1 <= AUDITOR.lunge + 1e-9; k++) {
    const to = { x: state.x + sx * k * 0.1, z: state.z + sz * k * 0.1 };
    if (Math.abs(to.x) > width / 2 - AUDITOR.half - 0.05 || to.z > originZ - AUDITOR.half || to.z < endZ + AUDITOR.half || !lineClear(state.colliders, state, to, AUDITOR.half)) break;
    room = k * 0.1;
  }
  return round(room);
}

/** Whether somebody stands in its lane when the drawer is out: in front of its middle, no farther than the skid and the drawer reach, and not beside it. */
export function laneHits(lane, { x, z }, margin = 0) {
  if (!lane) return false;
  const [dx, dz] = [x - lane.x, z - lane.z];
  const along = dx * Math.sin(lane.heading) + dz * Math.cos(lane.heading);
  const across = Math.abs(dx * Math.cos(lane.heading) - dz * Math.sin(lane.heading));
  return along >= -margin && along <= lane.skid + AUDITOR.drawer + AUDITOR.guest + margin && across <= AUDITOR.half + AUDITOR.guest + margin;
}

/** It counts its guest when they stand near, before its nose, in plain sight, and not in a wardrobe. */
function seesToCount(state, holder) {
  if (!holder || holder.hiding || holder.down || holder.inside === false || !Number.isFinite(holder.x) || !Number.isFinite(holder.z)) return false;
  if (apart(state, holder) > AUDITOR.range || Math.abs(wrap(headingTo(state, holder) - state.heading)) > AUDITOR.front) return false;
  return lineClear(state.colliders, state, holder, 0.2);
}

/** Where it waits for a guest it cannot audit just now: before the wardrobe they sit in, or by the door they have gone out by. */
function waitingPlace(state, holder) {
  if (holder.inside === false) return { x: state.hall.entranceX, z: state.hall.originZ - AUDITOR.fromDoor };
  const away = apart(state, holder) || 1;
  const keep = Math.min(away, AUDITOR.waits);
  return { x: holder.x + ((state.x - holder.x) / away) * keep, z: holder.z + ((state.z - holder.z) / away) * keep };
}

/** The account is closed for another reason: its guest lies on the floor or has left the party, or holds up the sign. It goes without a bow. */
function close(state, why, events) {
  state.why = why;
  go(state, 'leaves', events);
}

/** One piece of a step, never longer than AUDITOR.slice. */
function stepSlice(state, dt, guests, me, leads, danger, events) {
  const before = state.time;
  state.time += dt;
  state.glow += dt;
  const holder = guests.find(({ id }) => id === state.account) ?? null;
  switch (state.mode) {
    case 'looks':
      clanks(state, before, AUDITOR.looks, events, false);
      if (state.time < AUDITOR.looks) break;
      if (state.base > 0) go(state, 'walks', events);
      else { state.why = 'nil'; go(state, 'bows', events); } // an empty purse owes nothing
      break;
    case 'walks':
    case 'waits': {
      if (!holder || holder.down) { if (leads) close(state, 'closed', events); break; }
      if (holder.hiding || holder.inside === false || !Number.isFinite(holder.x)) {
        const place = Number.isFinite(holder.x) || holder.inside === false ? waitingPlace(state, holder) : state;
        if (apart(state, place) > 0.15) { walkTo(state, place, 0.1, dt, events); break; }
        if (Number.isFinite(holder.x) && holder.inside !== false) turn(state, headingTo(state, holder), dt); // it keeps its lamp on the wardrobe
        if (state.mode === 'walks') go(state, 'waits', events);
        break;
      }
      if (state.mode === 'waits') go(state, 'walks', events);
      if (leads && !danger && seesToCount(state, holder)) { // while something else is about it does not begin to count: nobody can do both
        const heading = headingTo(state, holder);
        state.heading = heading; // it plants its bars and squares up: the game turns the model there in a quarter of a second
        state.lane = { x: round(state.x), z: round(state.z), heading: round(heading), skid: skidRoom(state, heading) };
        state.charges += 1;
        go(state, 'counts', events);
        break;
      }
      walkTo(state, holder, AUDITOR.near, dt, events);
      break;
    }
    case 'counts':
      if (leads && danger) { go(state, 'recovers', events); break; } // something else has come: it loses count, and has to begin again
      clanks(state, before, state.counts, events, true);
      if (state.time >= state.counts) go(state, 'charges', events);
      break;
    case 'charges': {
      const { lane } = state;
      if (lane) {
        const skid = lane.skid * (1 - (1 - between(state.time / AUDITOR.out, 0, 1)) ** 2);
        state.x = lane.x + Math.sin(lane.heading) * skid;
        state.z = lane.z + Math.cos(lane.heading) * skid;
      }
      if (before < AUDITOR.out && state.time >= AUDITOR.out && state.struck !== state.charges) {
        state.struck = state.charges; // once for each charge, also when the leader's word puts its clock back a little
        const mine = me !== null && me === state.account && holder && !holder.hiding && !holder.down && !state.settled && !state.caught;
        if (mine && laneHits(lane, holder)) {
          state.caught = { who: state.account, gold: Math.min(owed(state), purse(holder.gold)) };
          events.push('hits');
        } else events.push('strikes');
      }
      if (state.time >= AUDITOR.charge) go(state, state.why ? 'leaves' : state.caught ? 'bows' : state.settled ? SCENE[state.settled.how] : 'recovers', events);
      break;
    }
    case 'recovers':
      if (state.time >= AUDITOR.recovers) go(state, 'walks', events);
      break;
    case 'fetches': {
      const coins = state.settled ?? state;
      if (walkTo(state, coins, AUDITOR.collects, dt, events) || state.time >= AUDITOR.fetchesFor) go(state, 'tallies', events);
      break;
    }
    case 'tallies':
    case 'reads':
    case 'rings':
      clanks(state, before, AUDITOR.looks, events, false);
      if (state.time >= AUDITOR.looks) go(state, state.mode === 'tallies' ? 'takes' : 'bows', events);
      break;
    case 'takes':
      if (before < AUDITOR.out && state.time >= AUDITOR.out) events.push('pockets');
      if (state.time >= AUDITOR.charge) go(state, 'bows', events);
      break;
    case 'bows':
      if (state.time >= AUDITOR.bows) go(state, 'leaves', events);
      break;
    case 'leaves':
      if (state.time >= AUDITOR.leaves) go(state, 'gone', events);
      break;
    default:
      break;
  }
}

/**
 * One step. `guests` as for createAudit, with everybody it may audit; `me` is the name of the player whose game this is.
 * Only `leads` (the leader, or a game of one) decides when it begins to count and when an account is closed; the others are told, and walk along meanwhile.
 * While `danger` is true, because something else is about, it begins no count, and a count it had begun is lost.
 * Whether its drawer catches somebody is decided by that guest's own game alone. Returns, as they happen:
 *   walks, waits, counts (state.lane), charges, recovers, fetches, tallies, takes, reads, rings, bows, leaves, gone: it begins to do this (state.why, auditEnd)
 *   prints (a line: owed(state) is the bill now), clank (for the sound), strikes (its drawer is out and has caught nobody here),
 *   hits (it has caught me: state.caught.gold, AUDITOR.damage), pockets (the coins vanish into its drawer),
 *   and from a teammate's word: settled (state.settled), caught (state.caught), refund (state.refund: give it back).
 */
export function stepAudit(state, dt, { guests = [], me = null, leads = true, danger = false } = {}) {
  const events = state.untold.splice(0); // what a word from the party, a settlement or the sign has changed, and nobody has been told yet
  if (state.mode === 'gone' || !(dt > 0)) return events;
  for (let left = dt; left > 1e-9 && state.mode !== 'gone'; left -= AUDITOR.slice) stepSlice(state, Math.min(AUDITOR.slice, left), guests, me, leads, danger, events);
  return events;
}

/** Whether the way on stays shut: as long as the account is open. In a hall with two doors, both of them. */
export const auditKeepsDoor = (state) => Boolean(state) && state.base > 0 && !state.settled && !state.caught && !state.why && state.mode !== 'gone';
/** Whether it asks something of its guest now: while it counts or its drawer comes out. Then the small ones keep still. */
export const auditDanger = (state) => Boolean(state) && (state.mode === 'counts' || state.mode === 'charges');
/** How the visit ended, once it has gone: 'nil', 'closed', 'sign', 'coins', 'receipt', 'crank' or 'caught'. */
export const auditEnd = (state) => state.why ?? state.settled?.how ?? (state.caught ? 'caught' : null);

// ---------------------------------------------------------------- how to get past it
function record(state, settled) {
  state.settled = settled;
  if (state.mode !== 'charges') go(state, SCENE[settled.how], state.untold); // a drawer that is out comes back first
}

/**
 * Q in the hall. `payer` is { id, x, z, gold, receipts }. A receipt is shown first if there is one; otherwise the coins are put down where the payer stands.
 * The guest it audits may always settle, with everything they carry if that is less than the bill; anybody else puts down the whole bill.
 * Returns { paid, how } or { paid: 0, why }: 'closed' (there is nothing to settle), 'late' (its drawer is out already) or 'poor'.
 */
export function settleAudit(state, payer = {}) {
  if (!isName(payer.id) || !Number.isFinite(payer.x) || !Number.isFinite(payer.z)) return { paid: 0, why: 'closed' };
  if (state.mode === 'charges' && !state.settled && !state.caught) return { paid: 0, why: 'late' };
  if (!OPEN.has(state.mode) || !auditKeepsDoor(state)) return { paid: 0, why: 'closed' };
  if (purse(payer.receipts) > 0) {
    record(state, { by: payer.id, how: 'receipt', paid: 0, x: round(payer.x), z: round(payer.z) });
    return { paid: 0, how: 'receipt' };
  }
  const bill = owed(state);
  const there = purse(payer.gold);
  const paid = payer.id === state.account ? Math.min(bill, there) : there >= bill ? bill : 0;
  if (paid <= 0) return { paid: 0, why: 'poor' };
  record(state, { by: payer.id, how: 'coins', paid, x: round(payer.x), z: round(payer.z) });
  return { paid, how: 'coins' };
}

/** A place of its own, turned with it, in the world. */
const toWorld = (state, { x, z }) => ({ x: state.x + x * Math.cos(state.heading) + z * Math.sin(state.heading), z: state.z - x * Math.sin(state.heading) + z * Math.cos(state.heading) });
/** A place in the world as it sees it: x toward the side of its crank, z toward its drawer. */
export function ownPlace(state, { x, z }) {
  const [dx, dz] = [x - state.x, z - state.z];
  return { x: dx * Math.cos(state.heading) - dz * Math.sin(state.heading), z: dx * Math.sin(state.heading) + dz * Math.cos(state.heading) };
}
/** Where the handle of its crank is, for the prompt. */
export const crankAt = (state) => toWorld(state, AUDITOR.crank);

/** Whether E would reach its crank from here: beside it on the crank side, never in front of its drawer, and only while the crank stands still. */
export function canCrank(state, player) {
  if (!CRANKABLE.has(state.mode) || !auditKeepsDoor(state) || !Number.isFinite(player?.x) || !Number.isFinite(player?.z)) return false;
  const own = ownPlace(state, player);
  return own.x >= AUDITOR.crank.side && Math.hypot(own.x - AUDITOR.crank.x, own.z - AUDITOR.crank.z) <= AUDITOR.crank.reach;
}

/** E at its crank: it rings up NO SALE, prints a nought, bows and goes. Anybody may pull it. Returns whether it worked. */
export function pullCrank(state, who, player) {
  if (!isName(who) || !canCrank(state, player)) return false;
  record(state, { by: who, how: 'crank', paid: 0, x: round(player.x), z: round(player.z) });
  return true;
}

/** The Do Not Disturb sign, held up as its drawer reaches you: it has to respect that, gives the coins back, and goes. Returns whether it went. */
export function dismissAudit(state) {
  if (state.mode === 'gone' || state.why) return false;
  state.caught = null;
  close(state, 'sign', state.untold);
  return true;
}

/** How bright its lamp burns, from 0 to about 1.35. It comes on in 0.4 s, swells a little with every line it prints, burns brighter while it counts, and goes out as it leaves. Nothing jumps. */
export function lampLevel(state) {
  if (state.mode === 'gone') return 0;
  const on = state.mode === 'looks' ? between(state.time / 0.4, 0, 1) : 1;
  const out = state.mode === 'leaves' ? 1 - between(state.time / 0.6, 0, 1) : 1;
  const swell = 0.2 * Math.sin(Math.PI * between(state.glow / SWELL, 0, 1));
  const counting = state.mode === 'counts' ? 0.15 * between(state.time / 0.3, 0, 1) : state.mode === 'charges' ? 0.15 * (1 - between(state.time / 0.3, 0, 1)) : 0;
  return round(on * out * (1 + swell + counting));
}

// ---------------------------------------------------------------- the party
/** What the others have to know. */
export const auditState = (state) => ({
  mode: state.mode, time: round(state.time), account: state.account, base: state.base, lines: state.lines, x: round(state.x), z: round(state.z), heading: round(state.heading),
  lane: state.lane && { ...state.lane }, charges: state.charges, settled: state.settled && { ...state.settled }, caught: state.caught && { ...state.caught }, why: state.why,
});

/** Whatever comes over the network, or null if it makes no sense. */
export function readAudit(raw) {
  if (!raw || typeof raw !== 'object' || !MODES.includes(raw.mode)) return null;
  const inside = (value, low, high) => Number.isFinite(value) && value >= low && value <= high;
  const whole = (value, high) => Number.isInteger(value) && value >= 0 && value <= high;
  const place = (one) => inside(one?.x, -40, 40) && inside(one?.z, -7000, 10);
  const most = AUDITOR.bill.most + AUDITOR.interest.most;
  if (!inside(raw.time, 0, LONGEST) || !whole(raw.base, AUDITOR.bill.most) || !whole(raw.lines, 9999) || !whole(raw.charges, 9999) || !place(raw) || !inside(raw.heading, -7, 7)) return null;
  if (raw.account !== null && !isName(raw.account)) return null;
  const { lane, settled, caught } = raw;
  if (lane !== null && !(typeof lane === 'object' && place(lane) && inside(lane.heading, -7, 7) && inside(lane.skid, 0, AUDITOR.lunge))) return null;
  if (settled !== null && !(typeof settled === 'object' && isName(settled.by) && Object.hasOwn(SCENE, settled.how) && whole(settled.paid, most) && place(settled))) return null;
  if (caught !== null && !(typeof caught === 'object' && isName(caught.who) && whole(caught.gold, most))) return null;
  if (raw.why !== null && !WHYS.includes(raw.why)) return null;
  return {
    mode: raw.mode, time: raw.time, account: raw.account, base: raw.base, lines: raw.lines, x: raw.x, z: raw.z, heading: wrap(raw.heading), charges: raw.charges, why: raw.why,
    lane: lane && { x: lane.x, z: lane.z, heading: wrap(lane.heading), skid: lane.skid },
    settled: settled && { by: settled.by, how: settled.how, paid: settled.paid, x: settled.x, z: settled.z },
    caught: caught && { who: caught.who, gold: caught.gold },
  };
}

/** How an account was closed, if it was: by a settlement, a catch or something else. */
const closureOf = ({ settled, caught, why }) => (caught ? { kind: 'caught', by: caught.who } : settled ? { kind: settled.how, by: settled.by } : why && why !== 'nil' ? { kind: why, by: null } : null);
const sameClosure = (a, b) => Boolean(a && b) && a.kind === b.kind && a.by === b.by;

/**
 * Joins what somebody else's game knows to our own, as the others do in coverRules.js. Returns false for nonsense, which changes nothing, and true otherwise.
 * The leader's word sets everything. Anybody else can only close an open account: by settling it, by pulling the crank, or, the guest it audits, by being caught
 * or holding up the sign. Of two that close it at once the leader's word decides; whoever paid in vain gets it back (event 'refund', state.refund { how, paid }).
 * `from` is the name of whoever sent it, `me` the name of the player whose game this is. What it has changed is told by the next stepAudit.
 */
export function mergeAudit(state, raw, fromLeader = false, { from = null, me = null } = {}) {
  const theirs = readAudit(raw);
  if (!theirs) return false;
  if (state.mode === 'gone') return true; // it does not come back
  const ours = closureOf(state);
  const told = closureOf(theirs);
  if (!fromLeader) {
    if (ours || !told || theirs.account !== state.account) return true;
    if ((told.kind === 'caught' || told.kind === 'sign') && from !== state.account) return true; // only the guest it audits can say that it has caught them
    if (told.kind === 'closed') return true; // that is for the leader to say
    adopt(state, theirs, { closureOnly: true });
    return true;
  }
  if (ours && !told) return true; // the leader has not heard of it yet
  if (ours && !sameClosure(ours, told)) {
    const back = state.settled?.by === me && state.settled.how !== 'crank' ? { how: state.settled.how, paid: state.settled.paid } : state.caught?.who === me && state.caught.gold > 0 ? { how: 'caught', paid: state.caught.gold } : null;
    if (back) { state.refund = back; state.untold.push('refund'); }
  }
  adopt(state, theirs, { closureOnly: false });
  return true;
}

/** Takes over another game's closure, or with the leader's word everything it says. Tells what has changed, so that clips and words follow. */
function adopt(state, theirs, { closureOnly }) {
  const events = state.untold;
  const known = closureOf(state);
  const told = closureOf(theirs);
  if (told && !sameClosure(known, told)) {
    if (theirs.settled) events.push('settled');
    if (theirs.caught) events.push('caught');
  }
  if (closureOnly) {
    Object.assign(state, { settled: theirs.settled, caught: theirs.caught, why: theirs.why ?? state.why });
    const next = theirs.caught ? 'bows' : theirs.why === 'sign' ? 'leaves' : SCENE[theirs.settled?.how];
    if (next && state.mode !== 'charges') go(state, next, events);
    return;
  }
  const before = state.mode;
  Object.assign(state, {
    mode: theirs.mode, time: theirs.time, account: theirs.account, base: theirs.base, lines: theirs.lines, x: theirs.x, z: theirs.z, heading: theirs.heading,
    lane: theirs.lane, charges: theirs.charges, settled: theirs.settled, caught: theirs.caught, why: theirs.why, path: null, goal: null,
  });
  if (theirs.mode !== before) events.push(theirs.mode);
}

// ---------------------------------------------------------------- what players read
/** Its page in the guest register, for RESIDENTS in data/register.js. Met in the hotel and in the Cellars, so it counts for Sociable like the Porter. */
export const AUDITOR_RESIDENT = {
  id: 'auditor', name: 'The Night Auditor', from: 51, room: 'the hallways after midnight',
  about: 'An adding machine that goes over the books while the house sleeps. It walks on its type bars, and every step adds a line to somebody\'s bill.',
  survive: 'It comes for whoever carries the most gold. Settle up [Q] or show it a receipt. Or step out of its way while it counts, and pull the crank on its side [E] before it counts again.',
};

export const AUDIT_WORDS = {
  name: 'the Night Auditor',
  lights: (bill) => `The Night Auditor is going over your account: ${bill} gold. Settle up [Q], or keep out of its way.`,
  lightsFor: (who, bill) => `The Night Auditor is going over ${who}'s account: ${bill} gold. You can settle it for them at its drawer [E], or pull the crank on its side [E].`,
  billFor: (who, bill) => `${who}'s bill: ${bill} gold`,
  bill: (bill) => `Bill: ${bill} gold [Q]`,
  drawer: 'Settle the account',
  nil: 'The Night Auditor finds an empty purse. It prints a nought, bows, and goes.',
  counts: 'It has stopped to count. Step out of its way, or settle up [Q]!',
  turning: 'The crank is turning. Wait until it stands still.',
  door: 'The door is on account. Settle up first.',
  paid: (gold) => `You leave ${gold} gold on the floor. The Night Auditor will collect it. The door is open.`,
  paidFor: (who, gold) => `${who} has settled the account: ${gold} gold. The door is open.`,
  receiptFor: (who) => `${who} has shown it a receipt. The door is open.`,
  receipt: 'It reads the receipt, punches it, and bows. Paid in full. The door is open.',
  crank: 'You pull its crank. NO SALE. The Night Auditor bows, and the door is open.',
  crankBy: (who) => `${who} has pulled its crank. NO SALE. The door is open.`,
  caught: (gold) => (gold > 0 ? `Its drawer takes ${gold} gold. The account is closed.` : 'Its drawer finds nothing to take, but it has made its point. The account is closed.'),
  caughtOther: (who) => `The Night Auditor has caught ${who}. The account is closed.`,
  poor: 'You do not have enough gold to settle this account.',
  late: 'Too late: its drawer is out!',
  refund: 'Somebody was quicker. Your coins jump back into your purse.',
  closed: 'The Night Auditor closes the account and goes.',
  found: 'A receipt, stamped PAID. Show it [Q] to whoever asks you to settle up.',
  prompt: 'Pull the crank',
  promptDesc: 'Ring up NO SALE',
  tip: 'The Night Auditor comes for the most gold. Settle up [Q] or show it a receipt; step out of its way while it counts, and pull the crank on its side [E] while it stands still.',
};
