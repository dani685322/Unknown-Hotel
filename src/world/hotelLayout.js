// The floor plan of the whole hotel: where each of its rooms stands, end to end along -z, and where its doors are.
// Worked out once from the seed, so every player in a run shares the same building.
import { createRoomPlan } from './legacyRoomGeneration.js';
import { lastRoomOf } from './floors.js';

export const DUPE_DOOR_X = 2.4;
/** How close to the wall ahead and behind a player may stand, and half the width they can walk through in a doorway. */
const AHEAD = 0.9;
const BEHIND = 0.55;
const DOORWAY = 0.72;
/** The door shuts behind you here: what begins in these rooms ends in them. */
const SEALED = new Set(['seek', 'dining', 'finale', 'timeoffice']);

export function layOutHotel(seed) {
  let originZ = 0;
  let entranceX = 0;
  return Array.from({ length: lastRoomOf(seed) + 1 }, (_, roomNum) => {
    const { roomType, width, length, rng } = createRoomPlan(roomNum, seed);
    // The first number a dupe room draws decides which of its two doors is real (see createRoom).
    const exitX = roomType === 'dupe' ? (rng() < 0.5 ? -DUPE_DOOR_X : DUPE_DOOR_X) : 0;
    const room = { roomNum, roomType, width, length, originZ, endZ: originZ - length, entranceX, exitX, sealed: SEALED.has(roomType) };
    originZ = room.endZ;
    entranceX = exitX;
    return room;
  });
}

/** Where somebody stands who is carried through a door that slams shut: in the doorway, not behind the wall beside it. */
export function throughDoor({ x, z }, { entranceX, originZ }) {
  if (z <= originZ - BEHIND) return { x, z };
  return { x: Math.max(entranceX - 0.6, Math.min(entranceX + 0.6, x)), z: originZ - 1.2 };
}

/** Where a teammate stands. They tell their distance from the start of the room they have reached, which need not be the one we have reached. */
export function whereTheyStand(rooms, roomNum, distance, ownStart) {
  return (rooms?.[roomNum]?.originZ ?? ownStart) + distance;
}

/** Whether z lies in the rooms standing open to us, from `first` to `last`. */
export function withinReach(rooms, first, last, z) {
  const [from, to] = [rooms?.[first], rooms?.[Math.min(last, (rooms?.length ?? 1) - 1)]];
  return Boolean(from && to) && z <= from.originZ + 1 && z >= to.endZ - 1;
}

/** The room a point is in. `rooms` follow each other without gaps; outside them the nearest end counts. */
export function roomAt(rooms, z) {
  return rooms.find((room) => z > room.endZ) ?? rooms[rooms.length - 1];
}

/**
 * Keeps a player inside a row of rooms joined by open doors. Changes `p` ({ x, z }) in place.
 * `previousZ` and `previousX` are where they stood a moment ago, so that even a long step cannot pass through a wall,
 * and only somebody who was in the doorway is held by its frame.
 */
export function keepInside(p, previousZ, rooms, previousX = null) {
  const clamp = (value, low, high) => Math.max(low, Math.min(high, value));
  p.z = clamp(p.z, rooms[rooms.length - 1].endZ + AHEAD, rooms[0].originZ - BEHIND);
  for (const { originZ: wall, entranceX } of rooms.slice(1)) {
    const near = wall + AHEAD;
    const far = wall - BEHIND;
    const inWall = p.z < near && p.z > far;
    const jumped = (previousZ >= near && p.z <= far) || (previousZ <= far && p.z >= near);
    if (!inWall && !jumped) continue;
    if (Math.abs(p.x - entranceX) <= DOORWAY) return p;
    const inFrame = previousX === null || Math.abs(previousX - entranceX) <= DOORWAY + 0.1;
    if (previousZ < near && previousZ > far && inFrame) p.x = clamp(p.x, entranceX - DOORWAY, entranceX + DOORWAY); // the door frame
    else p.z = previousZ >= wall ? near : far;
    break;
  }
  const half = roomAt(rooms, p.z).width / 2 - 0.9;
  p.x = clamp(p.x, -half, half);
  return p;
}
