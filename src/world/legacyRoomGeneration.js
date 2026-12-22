// Seeded room planning for the legacy first-person hotel in index.html.
// Geometry remains owned by DoorsHotelGame; this module owns which room to build.
import { SPECIAL_ROOMS, chooseSpecialRooms, fixedRoom } from './specialRooms.js';
import { hallShapesOf, suitsShape } from './hallShapes.js';
import { floorOfRun } from './floors.js';
import { DEPTHS, wingOf } from './wings.js';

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

/** The rooms in front of Seek, the library, the courtyard and the exit, which are entered through the middle of the wall. */
const CENTRE_DOOR_ROOMS = new Set([34, 49, 51, 89, 99]);

/** What lies in the niche behind a picture. */
function rollSecret(rng) {
  const roll = rng();
  if (roll < 0.14) return { kind: 'crucifix' };
  if (roll < 0.32) return { kind: 'vitamins' };
  if (roll < 0.5) return { kind: 'lockpicks' };
  return { kind: 'coins_large', gold: 35 + Math.floor(rng() * 46) };
}

const isLandmark = (roomNum) => roomNum <= 0 || [35, 50, 90].includes(roomNum) || roomNum >= 100 || Boolean(fixedRoom(roomNum)); // the same doors on both floors

/** What an ordinary door leads to before the big rooms are handed out: 'dark', 'locked', 'dupe', 'standard', or null for the landmarks. */
function ordinaryKind(roomNum, sessionSeed) {
  if (isLandmark(roomNum)) return null;
  const roll = createSeededRng(sessionSeed + roomNum * 7919)();
  if (roll < 0.18) return 'dark';
  if (roll < 0.34) return 'locked';
  return roll < 0.43 && roomNum > 3 && !CENTRE_DOOR_ROOMS.has(roomNum) ? 'dupe' : 'standard';
}

/** Every big room of a run: Map(room number → kind). */
export const specialRoomsOf = (sessionSeed) => chooseSpecialRooms(sessionSeed, {
  isPlain: (room) => ordinaryKind(room, sessionSeed) === 'standard',
  leavesInTheMiddle: (room) => ordinaryKind(room, sessionSeed) !== 'dupe',
});

/** What lies behind a door: one of the four ordinary kinds, a big room, or null for the landmarks. */
const kindOf = (roomNum, sessionSeed, special) => fixedRoom(roomNum, floorOfRun(sessionSeed)) ?? special.get(roomNum) ?? ordinaryKind(roomNum, sessionSeed);

export function createRoomPlan(roomNum, sessionSeed) {
  const cellars = floorOfRun(sessionSeed) === 2;
  const rng = createSeededRng(sessionSeed + roomNum * 7919);
  let roomType = 'standard';
  let subtitle = 'Hotel Corridor';
  let width = 10.5;
  let length = 22;
  let height = 4.8;
  let variation = 'straight';
  let floor = 'carpet';

  if (roomNum === 0) {
    roomType = 'reception';
    subtitle = cellars ? 'The Lower Reception' : 'The Reception Lobby';
    [width, length, height] = cellars ? [24, 26, 6.6] : [24, 26, 8];
  } else if (roomNum === 35) {
    roomType = 'seek';
    subtitle = cellars ? 'The Old Railway' : 'Seek Grand Corridor';
    width = 26;
    length = 64;
    height = 5.6;
  } else if (roomNum === 50) {
    roomType = 'library';
    subtitle = cellars ? 'The Boiler House (Stay Silent!)' : 'The Library (Stay Silent!)';
    width = 34;
    length = 46;
    height = 11;
  } else if (roomNum === 90 && !cellars) {
    roomType = 'courtyard';
    subtitle = 'The Rainy Courtyard';
    width = 30;
    length = 38;
    height = 14;
  } else if (roomNum >= 100) {
    roomType = 'finale';
    subtitle = cellars ? 'The Winding House (Exit)' : 'Electrical Room (Exit)';
    width = 22;
    length = 28;
    height = 8;
  } else {
    rng(); // the number that ordinaryKind looks at
    const special = specialRoomsOf(sessionSeed);
    roomType = kindOf(roomNum, sessionSeed, special);
    if (roomType === 'dark') subtitle = 'Dark Room (Watch for Screech)';
    else if (roomType === 'locked') subtitle = 'Locked Room (Find Key or Lockpick)';
    else if (roomType === 'dupe') subtitle = 'Corridor (Watch for Dupe Doors)';
    else if (Object.hasOwn(SPECIAL_ROOMS, roomType)) ({ subtitle, width, length, height } = SPECIAL_ROOMS[roomType]);
    if (cellars && roomType === 'dark') subtitle = 'No Light Down Here (Watch for Screech)';
    const hall = hallShapesOf(sessionSeed, (room) => kindOf(room, sessionSeed, special)).get(roomNum);
    if (hall) {
      ({ shape: variation, width, length, floor } = hall);
      if (roomType === 'standard') subtitle = hall.subtitle;
    }
  }

  // Rolled apart from the rest, so that the rooms themselves stay as they are.
  const extra = createSeededRng(sessionSeed + roomNum * 7919 + 0x2b5c9);
  const gate = roomType === 'standard' && ['corridor', 'narrow', 'screens', 'columns'].includes(variation) && roomNum >= 7 && extra() < 0.24;
  if (gate) subtitle = 'Barred Corridor (Find the Lever)';
  const secret = !cellars && ['standard', 'locked', 'dark'].includes(roomType) && !['service', 'salon'].includes(variation) && roomNum >= 2 && extra() < 0.15 ? rollSecret(extra) : null;

  const kit = cellars ? DEPTHS[wingOf(roomNum, sessionSeed)].kit : null; // the building parts of its halls
  if (kit) floor = 'ground';
  return { roomNum, roomType, subtitle, width, length, height, variation, floor, kit, gate, secret, rng };
}

const HALLWAY = new Set(['standard', 'locked', 'dupe', 'dark']);
/** Who may come: from which door on, how often compared to the others, and in which rooms. */
const ENCOUNTERS = [
  { kind: 'rush', from: 4, weight: () => 42, fits: ({ roomType }) => roomType !== 'lake' }, // a sunken hotel lies in his way there
  { kind: 'ambush', from: 12, weight: (room) => 4 + room * 0.07, fits: ({ roomType }) => roomType !== 'lake' },
  { kind: 'eyes', from: 5, weight: () => 20 },
  { kind: 'gloam', from: 8, weight: () => 10, fits: ({ roomType }) => roomType !== 'dark' }, // it needs lamps to put out
  { kind: 'porter', from: 14, weight: () => 12, fits: ({ roomType }) => HALLWAY.has(roomType) },
  { kind: 'linen', from: 22, weight: () => 18, fits: ({ roomType }) => HALLWAY.has(roomType) && roomType !== 'dark' },
  { kind: 'sitter', from: 30, weight: () => 14.5, fits: ({ roomType }) => HALLWAY.has(roomType) },
];
/** After a monster at least this many doors are quiet, and after LONG_QUIET doors one becomes more likely with every door. */
const QUIET = 3;
const LONG_QUIET = 6;

/** Which monster comes in a room, or null. The same for everyone who shares the seed. */
export function chooseEntityEncounter({ roomType, variation, roomNum, sessionSeed, lastEntityRoom, chance = 1, pause = QUIET }) {
  const roll = createSeededRng(sessionSeed + roomNum * 7919 + 0x5f3759df);
  const [whether, which, screech] = [roll(), roll(), roll()];
  if (SPECIAL_ROOMS[roomType]?.quiet) return null; // the shop is a safe place, and the Concierge shares his corridor with nobody
  // Screech belongs to the dark rooms and does not count as one of the big ones.
  if (roomType === 'dark' && screech < Math.min(pause < QUIET ? 0.93 : 0.85, 0.45 * chance)) return 'screech';
  const quiet = roomNum - Math.max(0, lastEntityRoom);
  if (roomNum < 4 || quiet < pause) return null;
  const likely = (0.36 + Math.min(0.16, roomNum * 0.002)) * chance + Math.max(0, quiet - LONG_QUIET) * 0.09;
  if (whether >= Math.min(pause < QUIET ? 0.93 : 0.9, likely)) return null;
  const able = ENCOUNTERS.filter(({ kind, from, fits }) => roomNum >= from && suitsShape(kind, variation, floorOfRun(sessionSeed)) && (fits?.({ roomType }) ?? true)).map(({ kind, weight }) => ({ kind, weight: weight(roomNum) }));
  let left = which * able.reduce((sum, { weight }) => sum + weight, 0);
  for (const { kind, weight } of able) { left -= weight; if (left <= 0) return kind; }
  return able.at(-1)?.kind ?? null;
}
