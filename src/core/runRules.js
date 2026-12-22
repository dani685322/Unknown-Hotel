// Small rules of a run that must be the same everywhere they are used. Pure, so they can be tested.
import { doorName } from '../world/floors.js';

/** How many of the same thing fit into one slot of the bag. Lamps and keys are carried one by one. */
export const MOST_OF_A_KIND = 50;
const STACKS = new Set(['lockpick', 'vitamins', 'crucifix']);
export const isStacked = (id) => STACKS.has(id);

/** The key to one door. It fits no other. `door` counts from 1 on both floors; its name has the number on the door. */
export const roomKey = (door, seed = 0) => ({ id: 'key', name: `Key ${doorName(door, seed)}`, icon: '🔑', charges: 1, maxCharges: 1, door });

/** Which door a key is for. Saves from before keys had a number carry it in the name. */
export const doorOfKey = (item) => Number(item?.door ?? /\d+/.exec(item?.name ?? '')?.[0] ?? NaN);

export const keyFits = (item, door) => item?.id === 'key' && item.charges > 0 && doorOfKey(item) === door;

/** Whether an item is a key to a door that the player in `room` has already gone through. */
export const isSpentKey = (item, room) => item?.id === 'key' && !(doorOfKey(item) > room);

/** Turns whatever a save or another player sent into a clean list of small numbers. */
export const readIndexes = (list, count) => [...new Set(Array.isArray(list) ? list : [])]
  .filter((index) => Number.isInteger(index) && index >= 0 && index < count);

/**
 * Whether the run being played may write to, or clear, the one solo autosave on this device.
 * A run shared with a party never replaces an older solo run, not even after the party has ended.
 */
export function ownsAutosave({ mode, sharedRun, seed, savedSeed }) {
  if (mode !== 'solo') return false;
  return !sharedRun || savedSeed === undefined || savedSeed === null || savedSeed === seed;
}

/** What the button on the end screen does: wait, again, rejoin, resume (an older solo run) or new. */
export function restartChoice({ inParty, leads, company, escaped, soloSave }) {
  if (inParty && !escaped) return 'rejoin';
  if (inParty && !leads) return 'wait';
  if (inParty && company) return 'again';
  return soloSave ? 'resume' : 'new';
}

/**
 * Where Screech hangs: `offset` from the player, but always inside the room, and never right on top of the camera.
 */
export function screechSpot(player, offset, { origin, width = 10, length }) {
  const side = width / 2 - 0.6;
  const x = Math.max(-side, Math.min(side, player.x + offset.x));
  const z = Math.max(origin.z - length + 0.6, Math.min(origin.z - 0.6, player.z + offset.z));
  if (Math.hypot(x - player.x, z - player.z) >= 1.2) return { x, z };
  return { x: player.x + (player.x > 0 ? -1.5 : 1.5), z };
}
