// Seeded room planning for the legacy first-person hotel in index.html.
// Geometry remains owned by DoorsHotelGame; this module owns which room to build.
import { SPECIAL_ROOMS, chooseSpecialRooms } from './specialRooms.js';
import { HALL_SHAPES, hallShapesOf, suitsShape } from './hallShapes.js';
import { floorOfRun, floorRecord } from './floors.js';
import { DEPTHS, wingOf } from './wings.js';
import { hasRails } from '../entities/coverRules.js';
import { NEWCOMER_VISITORS, makingRoom } from './newcomers.js';
import { runnerFits, runnerRooms } from '../entities/runnerRules.js';
import { keyRunRoom } from '../entities/keyRun.js';

export function createSeededRng(seed) {
  let a = seed >>> 0;
  return function () {
    a |= 0;
    a = (a + 0x6D2B79F5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

/** What lies in the niche behind a picture. */
function rollSecret(rng) {
  const roll = rng();
  if (roll < 0.14) return { kind: 'crucifix' };
  if (roll < 0.32) return { kind: 'vitamins' };
  if (roll < 0.5) return { kind: 'lockpicks' };
  return { kind: 'coins_large', gold: 35 + Math.floor(rng() * 46) };
}

/** Rooms that stand at a fixed place in every run. */
const isLandmark = (roomNum, { fixed, rooms }) => roomNum < 0 || roomNum >= rooms || Object.hasOwn(fixed, roomNum);

/** What an ordinary door leads to before the big rooms are handed out: 'dark', 'locked', 'dupe', 'standard', or null for the landmarks. */
function ordinaryKind(roomNum, sessionSeed) {
  const record = floorRecord(sessionSeed);
  if (isLandmark(roomNum, record)) return null;
  const [dark, locked, dupe] = record.odds ?? [0.18, 0.34, 0.43];
  const roll = createSeededRng(sessionSeed + roomNum * 7919)();
  if (roomNum <= (record.calm ?? 0)) return 'standard';
  if (roll < dark) return 'dark';
  if (roll < locked) return 'locked';
  return roll < dupe && roomNum > 3 && !Object.hasOwn(record.fixed, roomNum + 1) ? 'dupe' : 'standard'; // those are entered through the middle of the wall
}

/** Every big room of a run: Map(room number → kind). */
export const specialRoomsOf = (sessionSeed) => chooseSpecialRooms(sessionSeed, {
  isPlain: (room) => ordinaryKind(room, sessionSeed) === 'standard',
  leavesInTheMiddle: (room) => ordinaryKind(room, sessionSeed) !== 'dupe',
});

/** What lies behind a door: one of the four ordinary kinds, a big room, or null for the landmarks. */
const kindOf = (roomNum, sessionSeed, special) => floorRecord(sessionSeed).fixed[roomNum]?.roomType ?? special.get(roomNum) ?? ordinaryKind(roomNum, sessionSeed);

const HALLWAY = new Set(['standard', 'locked', 'dupe', 'dark']);

const CLOCK_EVERY = 4;
/** The halls where a clock hangs that can be wound: one in every block of four doors, from Door 3 on. Only in a race. */
const clocksOf = new Map();
export function clockRooms(sessionSeed) {
  const { race, rooms } = floorRecord(sessionSeed);
  if (!race) return new Set();
  if (clocksOf.has(sessionSeed)) return clocksOf.get(sessionSeed);
  const rng = createSeededRng((sessionSeed ^ 0x41c6ce57) >>> 0);
  const special = specialRoomsOf(sessionSeed);
  const chosen = new Set();
  for (let first = 3; first + CLOCK_EVERY - 1 < rooms - 1; first += CLOCK_EVERY) {
    const roll = rng();
    const halls = Array.from({ length: CLOCK_EVERY }, (_, i) => first + i).filter((room) => HALLWAY.has(kindOf(room, sessionSeed, special)));
    if (halls.length) chosen.add(halls[Math.floor(roll * halls.length)]);
  }
  clocksOf.set(sessionSeed, chosen);
  if (clocksOf.size > 8) clocksOf.delete(clocksOf.keys().next().value);
  return chosen;
}

export function createRoomPlan(roomNum, sessionSeed) {
  const record = floorRecord(sessionSeed);
  const own = record.fixed[Math.min(roomNum, record.rooms)];
  const cellars = floorOfRun(sessionSeed) === 2;
  const rng = createSeededRng(sessionSeed + roomNum * 7919);
  let roomType = 'standard';
  let subtitle = 'Hotel Corridor';
  let width = 10.5;
  let length = 22;
  let height = 4.8;
  let variation = 'straight';
  let floor = 'carpet';

  if (own) {
    ({ roomType, subtitle, width, length, height } = own);
  } else {
    rng(); // the number that ordinaryKind looks at
    const special = specialRoomsOf(sessionSeed);
    roomType = kindOf(roomNum, sessionSeed, special);
    if (roomType === 'dark') subtitle = 'Dark Room';
    else if (roomType === 'locked') subtitle = 'Locked Room';
    else if (roomType === 'dupe') subtitle = 'Two Doors';
    else if (Object.hasOwn(SPECIAL_ROOMS, roomType)) ({ subtitle, width, length, height } = SPECIAL_ROOMS[roomType]);
    if (cellars && roomType === 'dark') subtitle = 'No Light Down Here';
    const hall = hallShapesOf(sessionSeed, (room) => kindOf(room, sessionSeed, special)).get(roomNum);
    if (hall) {
      ({ shape: variation, width, length, floor } = hall);
      if (roomType === 'standard') subtitle = hall.subtitle;
    }
  }

  // Doors 040 to 049 of the Hotel are always the same: the Key Run and its Key Office (entities/keyRun.js).
  const set = floorOfRun(sessionSeed) === 1 ? keyRunRoom(roomNum) : null;
  if (set) ({ roomType, subtitle, width, length, height, variation, floor } = set);

  // Rolled apart from the rest, so that the rooms themselves stay as they are.
  const extra = createSeededRng(sessionSeed + roomNum * 7919 + 0x2b5c9);
  const gate = !set && roomType === 'standard' && ['corridor', 'narrow', 'screens', 'columns'].includes(variation) && roomNum >= 7 && extra() < 0.24;
  if (gate) subtitle = 'Barred Corridor';
  const secret = !set && !cellars && ['standard', 'locked', 'dark'].includes(roomType) && variation !== 'salon' && !HALL_SHAPES[variation]?.staff && roomNum >= 2 && extra() < 0.15 ? rollSecret(extra) : null;

  const kit = cellars ? DEPTHS[wingOf(roomNum, sessionSeed)].kit : null; // the building parts of its halls
  if (kit) floor = 'ground';
  return { roomNum, roomType, subtitle, width, length, height, variation, floor, kit, gate, secret, clock: clockRooms(sessionSeed).has(roomNum), rng };
}

/** The Rosace needs plaster overhead: there is none over the courtyard and the winter garden, and none left over the lake. */
const NO_PLASTER = new Set(['lake', 'courtyard', 'glasshouse']);
/** The Girandole flies from one end of a room to the other: no walls and no winding way in between. */
const NO_FLIGHT = new Set(['lake', 'bedrooms', 'railway', 'seek']);
/** Who may come: from which door on, how often compared to the others, and in which rooms. In the Cellars Clatter has the place of the Rosace, and keeps to its rails. */
const ENCOUNTERS = [
  { kind: 'rush', from: 4, weight: (room, floor, plan) => makingRoom('rush', 42, room, floor, plan), fits: ({ roomType, variation, floor }) => (floor === 2 ? hasRails({ roomType, variation }) : !NO_PLASTER.has(roomType)) },
  { kind: 'ambush', from: 12, weight: (room) => 4 + room * 0.07, fits: ({ roomType }) => !NO_FLIGHT.has(roomType) },
  { kind: 'eyes', from: 5, weight: () => 20 },
  { kind: 'gloam', from: 8, weight: () => 10, fits: ({ roomType }) => roomType !== 'dark' }, // it needs lamps to put out
  { kind: 'porter', from: 14, weight: () => 12, fits: ({ roomType }) => HALLWAY.has(roomType) },
  { kind: 'linen', from: 22, weight: () => 18, fits: ({ roomType }) => HALLWAY.has(roomType) && roomType !== 'dark' },
  { kind: 'sitter', from: 30, weight: () => 14.5, fits: ({ roomType }) => HALLWAY.has(roomType) },
  ...NEWCOMER_VISITORS, // the Drizzle, the Night Auditor and the Wake-Up Call: where and how often stands in world/newcomers.js
];
/** Whether one of them can come into a room at all, whoever calls. */
export const visitorFits = (kind, { roomType, variation }, floor = 1) => ENCOUNTERS.find((one) => one.kind === kind)?.fits?.({ roomType, variation, floor }) ?? true;
/** After a monster at least this many doors are quiet, and after LONG_QUIET doors one becomes more likely with every door. */
const QUIET = 3;
const LONG_QUIET = 6;

/** Which monster comes in a room, or null. The same for everyone who shares the seed. */
export function chooseEntityEncounter({ roomType, variation, roomNum, sessionSeed, lastEntityRoom, chance = 1, pause = QUIET }) {
  const roll = createSeededRng(sessionSeed + roomNum * 7919 + 0x5f3759df);
  const [whether, which, screech] = [roll(), roll(), roll()];
  const mode = floorRecord(sessionSeed).monsters; // a floor may keep some of them out, and leave more doors between two
  if (SPECIAL_ROOMS[roomType]?.quiet || roomType === 'railway') return null; // the shop is a safe place, the Concierge shares his corridor with nobody, and on the railway the train is enough
  if (runnerFits({ roomType, variation }) && runnerRooms(sessionSeed).has(roomNum)) return null; // the seed has laid the Runner in this hall: no visitor comes into it, not even the Latchling
  // Screech belongs to the dark rooms and does not count as one of the big ones.
  if (roomType === 'dark' && screech < Math.min(pause < QUIET ? 0.93 : 0.85, (mode?.screech ?? 0.45) * chance)) return 'screech';
  const quiet = roomNum - Math.max(0, lastEntityRoom);
  if (roomNum < 4 || quiet < (mode ? mode.quiet - QUIET + pause : pause)) return null;
  const likely = (0.36 + Math.min(0.16, roomNum * 0.002)) * chance * (mode?.chance ?? 1) + Math.max(0, quiet - LONG_QUIET) * (mode?.longQuiet ?? 0.09);
  if (whether >= Math.min(pause < QUIET ? 0.93 : 0.9, likely)) return null;
  const floor = floorOfRun(sessionSeed);
  const able = ENCOUNTERS.filter(({ kind, from }) => roomNum >= from && (mode?.only.includes(kind) ?? true) && suitsShape(kind, variation, floor) && visitorFits(kind, { roomType, variation }, floor)).map(({ kind, weight }) => ({ kind, weight: weight(roomNum, floor, { roomType, variation }) })).filter(({ weight }) => weight > 0);
  let left = which * able.reduce((sum, { weight }) => sum + weight, 0);
  for (const { kind, weight } of able) { left -= weight; if (left <= 0) return kind; }
  return able.at(-1)?.kind ?? null;
}
