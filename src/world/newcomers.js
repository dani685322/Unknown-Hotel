// The four who came last to Unknown Halls, and where and how often each of them comes. One table for all four, so that they never crowd the halls.
// Each has a part of the night of its own, and none comes before Door 010, into a big room or a landmark, or below the hotel where it does not belong:
//   the Drizzle        in the evening (Doors 010 to 049), when the guests used to come in out of the rain
//   the Runner         at any hour from Door 010, laid by the seed in a few halls of the hotel: a trap that lies there, not a visitor
//   the Night Auditor  the night audit, from midnight until the clock strikes five (Doors 051 to 091); below, where no clock tells the hour, from C30
//   the Wake-Up Call   from one in the morning (Door 059), more often with every hour nearer to seven
// Upstairs they take their place from the Rosace, who comes most often of all, so that everybody else is met as often as before; below, Clatter keeps his.
// Pure. It imports only modules that import nothing, because legacyRoomGeneration.js reads it, and so do the rules of each of the four.
import { HOTEL_NIGHT, hoursGone } from '../core/nightHours.js';
import { FLOORS } from './floors.js';

/** The ordinary hallways: the only rooms any of the four comes into. */
const HALLWAYS = new Set(['standard', 'dark', 'locked', 'dupe']);
/** Where Clatter's rails run: hasRails in coverRules.js, written out here, so that this table needs nothing that needs the room plans. */
const railsRun = ({ roomType, variation }) => HALLWAYS.has(roomType) && variation !== 'salon';

/** weight: next to the other visitors of legacyRoomGeneration.js, by floor. The Wake-Up Call's is [at one in the morning, more for every hour after]. */
export const NEWCOMERS = {
  drizzle: { floors: [1, 2], doors: [10, 49], weight: { 1: 17, 2: 13 } },
  runner: { floors: [1], doors: [10, 99], often: 0.035, apart: 5 }, // in this share of the halls that suit it, and so many doors between two
  auditor: { floors: [1, 2], hours: [6, 10], below: 30, weight: { 1: 19, 2: 8 } }, // hours gone since six in the evening; below: the first door in the Cellars
  wakeup: { floors: [1, 2], doors: [59, 99], weight: { 1: [12, 3], 2: [10, 3] } },
};
/**
 * Upstairs the Rosace gives up as much of its 42 in a hallway as the newcomers who may come there weigh, and keeps at least `least`.
 * Below, Clatter keeps all of his: there are only five who come through those halls, and he must stay the one who comes most often.
 */
export const MAKING_ROOM = { kind: 'rush', least: { 1: 12 } };

/** The first door behind which a newcomer may be met, on any floor. */
export const firstDoorOf = (kind) => (kind === 'auditor' ? NEWCOMERS.auditor.below : NEWCOMERS[kind]?.doors[0] ?? Infinity);

/** Whether the Night Auditor keeps office behind this door: in the hotel from midnight until the clock strikes five, in the Cellars from Door C30 on. Never in a room of the table, never on the Back Stairs. */
export function keepsOffice(roomNum, floor = 1) {
  const record = FLOORS[floor];
  const room = Number(roomNum);
  if (!record || !NEWCOMERS.auditor.floors.includes(Number(floor)) || !Number.isInteger(room) || room <= 0 || room >= record.rooms || Object.hasOwn(record.fixed, room)) return false;
  if (!record.clockHours) return room >= NEWCOMERS.auditor.below;
  const gone = hoursGone(room, record);
  return gone >= NEWCOMERS.auditor.hours[0] && gone <= NEWCOMERS.auditor.hours[1];
}

/** How much the Wake-Up Call weighs behind a door: nothing before one in the morning, more with every hour nearer to seven. The Cellars keep the hotel's hours, counted from their doors. */
export function wakeupWeight(roomNum, floor = 1) {
  const { doors: [from, to], floors, weight } = NEWCOMERS.wakeup;
  if (!floors.includes(Number(floor)) || !(roomNum >= from && roomNum <= to)) return 0;
  const [first, more] = weight[floor];
  return first + more * (hoursGone(roomNum, HOTEL_NIGHT) - hoursGone(from, HOTEL_NIGHT));
}

/** Whether a newcomer may come into a room at all, whoever calls: `room` is { roomType, variation }. */
export function newcomerFits(kind, { roomType, variation } = {}, floor = 1) {
  const row = NEWCOMERS[kind];
  if (!row?.floors.includes(Number(floor)) || !HALLWAYS.has(roomType)) return false;
  if (kind === 'runner') return variation !== 'salon'; // a billiard table or a rug stands in the middle of a sitting room
  if (kind === 'wakeup' && Number(floor) === 2) return railsRun({ roomType, variation }); // its ring calls Clatter down there, and Clatter keeps to his rails
  return true;
}

/** How much a newcomer weighs behind a door, next to the others: 0 where it never comes. The Runner is not chosen this way. */
export function newcomerWeight(kind, roomNum, floor = 1) {
  if (kind === 'drizzle') {
    const { doors: [from, to], floors, weight } = NEWCOMERS.drizzle;
    return floors.includes(Number(floor)) && roomNum >= from && roomNum <= to ? weight[floor] : 0;
  }
  if (kind === 'auditor') return keepsOffice(roomNum, floor) ? NEWCOMERS.auditor.weight[floor] : 0;
  if (kind === 'wakeup') return wakeupWeight(roomNum, floor);
  return 0;
}

/**
 * The rows for ENCOUNTERS in legacyRoomGeneration.js, in its own shape. Its chooser has to hand the floor to `weight` and leave out a weight of 0.
 * The Runner is not among them: the seed lays it when a hall is built (runnerRooms in entities/runnerRules.js).
 */
export const NEWCOMER_VISITORS = ['drizzle', 'auditor', 'wakeup'].map((kind) => ({
  kind,
  from: firstDoorOf(kind),
  weight: (roomNum, floor = 1) => newcomerWeight(kind, roomNum, floor),
  fits: ({ roomType, variation, floor = 1 }) => newcomerFits(kind, { roomType, variation }, floor),
}));

/** What a visitor of the old table weighs in a room once the newcomers have taken their place there. `room` is { roomType, variation }. */
export function makingRoom(kind, weight, roomNum, floor = 1, room = {}) {
  const least = MAKING_ROOM.least[floor];
  if (kind !== MAKING_ROOM.kind || least === undefined) return weight;
  const theirs = NEWCOMER_VISITORS.reduce((sum, one) => sum + (roomNum >= one.from && one.fits({ ...room, floor }) ? one.weight(roomNum, floor) : 0), 0);
  return theirs > 0 ? Math.max(least, weight - theirs) : weight;
}
