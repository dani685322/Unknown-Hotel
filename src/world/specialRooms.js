// The big rooms that a run meets on the way: dining hall, kitchen, winter garden, swimming bath, theatre and so on.
// Each is one scene from Blender (see setRooms.js). Which door they lie behind is worked out from the seed, so everyone in a run meets the same.
import { createSeededRng } from './legacyRoomGeneration.js';
import { floorOfRun, floorRecord } from './floors.js';

/**
 * Size in metres (the same as in the room's layout file), the name on the screen, the mist and its thickness, the light from nowhere
 * (from above, from below), the dust, what the floor sounds like, and the hum and hiss behind everything.
 */
export const SPECIAL_ROOMS = {
  dining: {
    subtitle: 'Dinner Is Served', width: 24, length: 32, height: 7.5, placed: true,
    fog: [0x0b0706, 0.028], sky: [0x5a3a2a, 0x160c0a], dust: [0xffd89e, 0.055], floor: 'wood', hum: [42, 0.03], air: [600, 0],
  },
  kitchen: {
    subtitle: 'The Kitchen', width: 20, length: 28, height: 5.6, from: 5, on: [1, 3],
    fog: [0x090807, 0.032], sky: [0x54483a, 0x14100c], dust: [0xffe2b8, 0.045], floor: 'stone', hum: [56, 0.03], air: [320, 0.03],
  },
  glasshouse: {
    subtitle: 'The Winter Garden', width: 22, length: 34, height: 8.4, from: 9,
    fog: [0x050a0b, 0.026], sky: [0x3b5560, 0x0c1410], dust: [0xb9dcd2, 0.05], floor: 'stone', hum: [52, 0.02], air: [1900, 0.035],
  },
  laundry: {
    subtitle: 'The Laundry', width: 18, length: 30, height: 5.2, from: 9, on: [1, 3],
    fog: [0x0a0c0d, 0.034], sky: [0x4a5357, 0x101312], dust: [0xe6eef2, 0.06], floor: 'stone', hum: [62, 0.034], air: [260, 0.05],
  },
  bedrooms: {
    subtitle: 'The Connecting Rooms', width: 16, length: 30, height: 4.8, from: 3,
    fog: [0x0a0607, 0.036], sky: [0x57403a, 0x150c0b], dust: [0xffd8ae, 0.05], floor: 'carpet', hum: [44, 0.034], air: [600, 0],
  },
  bath: {
    subtitle: 'The Swimming Bath', width: 22, length: 32, height: 8, from: 9,
    fog: [0x04090b, 0.024], sky: [0x3a5860, 0x0a1414], dust: [0xbfe6e0, 0.05], floor: 'stone', hum: [48, 0.026], air: [1100, 0.03],
  },
  ballroom: {
    subtitle: 'The Ballroom', width: 26, length: 34, height: 8.5, from: 12, half: 1,
    fog: [0x0b0708, 0.022], sky: [0x614538, 0x1a0f0c], dust: [0xffdca6, 0.055], floor: 'wood', hum: [40, 0.026], air: [600, 0.008],
  },
  theatre: {
    subtitle: 'The Little Theatre', width: 24, length: 36, height: 9.5, from: 43, half: 2,
    fog: [0x0c0506, 0.022], sky: [0x5c3830, 0x180b0a], dust: [0xffd0a0, 0.05], floor: 'wood', hum: [38, 0.03], air: [500, 0.008],
  },
  // The Concierge lives here, and nobody else comes in.
  longhall: {
    subtitle: 'The Long Corridor', width: 8, length: 66, height: 4.4, placed: true, quiet: true,
    fog: [0x0e100c, 0.05], sky: [0x4a4a34, 0x12120c], dust: [0xd8d6b0, 0.05], floor: 'carpet', hum: [38, 0.034], air: [420, 0.02],
  },
  // ---- the Cellars
  winehall: {
    subtitle: 'The Great Cellar', width: 24, length: 32, height: 7, from: 5, on: [2],
    fog: [0x0a0604, 0.028], sky: [0x5a3c26, 0x150c08], dust: [0xffd8a0, 0.055], floor: 'stone', hum: [40, 0.03], air: [420, 0.012],
  },
  cistern: {
    subtitle: 'The Cistern', width: 22, length: 34, height: 7.5, from: 9, on: [2],
    fog: [0x03090a, 0.03], sky: [0x34504c, 0x08100f], dust: [0xb8e6dc, 0.045], floor: 'stone', hum: [46, 0.03], air: [900, 0.03],
  },
  icehouse: {
    subtitle: 'The Ice House', width: 18, length: 28, height: 5.6, from: 9, on: [2],
    fog: [0x0a1218, 0.034], sky: [0x4c6478, 0x0c1218], dust: [0xe6f4ff, 0.06], floor: 'stone', hum: [58, 0.03], air: [1600, 0.03],
  },
  cavern: {
    subtitle: 'The Cavern', width: 26, length: 38, height: 10, from: 20, on: [2], deep: 11, // a chasm: the plain floor lies far below
    fog: [0x03060c, 0.024], sky: [0x2c4460, 0x080c14], dust: [0x9fd4ff, 0.06], floor: 'stone', hum: [34, 0.036], air: [260, 0.04],
  },
  workshop: {
    subtitle: 'The Workshop', width: 20, length: 28, height: 5.6, from: 3, on: [2],
    fog: [0x0a0705, 0.03], sky: [0x5a422c, 0x140d08], dust: [0xffe0b0, 0.055], floor: 'wood', hum: [50, 0.028], air: [600, 0.01],
  },
  lake: {
    subtitle: 'The Underground Lake', width: 30, length: 38, height: 13, placed: true, on: [2],
    fog: [0x02060c, 0.02], sky: [0x2a4a66, 0x060a12], dust: [0x9fd4ff, 0.06], floor: 'stone', hum: [32, 0.036], air: [700, 0.04],
  },
  // Nobody hunts you there.
  lostproperty: {
    subtitle: 'Lost Property', width: 16, length: 18, height: 5.2, placed: true, quiet: true, on: [1, 2],
    fog: [0x0d0805, 0.026], sky: [0x6a4a2c, 0x1c120a], dust: [0xffdf9e, 0.05], floor: 'wood', hum: [44, 0.012], air: [900, 0.012],
  },
};

/** The same air for sculpted rooms that every run has at a fixed place. deep: something can be seen below the floor there, so the plain one lies that much lower. */
export const SCENE_AIR = {
  lobby: { fog: [0x0c0705, 0.02], sky: [0x6e4c36, 0x20120b], dust: [0xffd89e, 0.055], floor: 'stone' },
  backhall: { fog: [0x080a08, 0.03], sky: [0x4c5648, 0x10140f], dust: [0xf2e6c0, 0.045], floor: 'stone', hum: [58, 0.03], air: [420, 0.02] },
  timeoffice: { fog: [0x0b0a08, 0.022], sky: [0x6a6456, 0x1a1814], dust: [0xffe9c0, 0.05], floor: 'stone', hum: [44, 0.012], air: [1200, 0.014] },
  checkout: { fog: [0x0c0a08, 0.018], sky: [0x7a6a58, 0x241a14], dust: [0xffe6bc, 0.055], floor: 'stone' },
  railway: { fog: [0x080605, 0.026], sky: [0x54402c, 0x120c08], dust: [0xffcf96, 0.05], floor: 'stone' },
  lowerlobby: { deep: 1.7, fog: [0x080605, 0.03], sky: [0x5a3c28, 0x140c08], dust: [0xffcf96, 0.055], floor: 'stone' },
  keyoffice: { fog: [0x0d0805, 0.019], sky: [0x9a7250, 0x3a2416], dust: [0xffdc9a, 0.055], floor: 'wood' }, // a high sky: dark wood and green silk swallow the light, above all on 'lowest'
};

/** Whether a big room belongs to a floor: `on` lists its floors, and without it the room is in the hotel. */
export const isOnFloor = (kind, floor) => (SPECIAL_ROOMS[kind].on ?? [1]).includes(floor);
/** The rooms that are handed out by the seed. */
export const roamingRooms = (floor = 1) => Object.keys(SPECIAL_ROOMS).filter((kind) => !SPECIAL_ROOMS[kind].placed && isOnFloor(kind, floor)); // the others stand in the table of floors
export const ROAMING_ROOMS = roamingRooms(1);

/**
 * How often each of them comes in one run (one with a `half` only once, in that half of it): once per round. APART: how many doors lie between two of them at least.
 */
const APART = 4;

const remembered = new Map();

/**
 * Which rooms are special: Map(room number → kind). `isPlain(room)` says whether an ordinary hallway stands there now and
 * `leavesInTheMiddle(room)` whether the way out of it is in the middle of the wall, because these rooms are entered there.
 */
export function chooseSpecialRooms(seed, { isPlain, leavesInTheMiddle }, kinds = roamingRooms(floorOfRun(seed))) {
  const key = `${seed}:${kinds}`;
  if (remembered.has(key)) return remembered.get(key);
  const rng = createSeededRng((seed ^ 0x3c91b7d) >>> 0);
  const chosen = new Map();
  const free = [];
  const { first, last, rounds, clear } = floorRecord(seed).deal;
  for (let room = first; room <= last; room++) if (!clear.includes(room) && isPlain(room) && leavesInTheMiddle(room - 1)) free.push(room);
  // Round by round through the hotel, so that both halves of a run get some of each.
  for (let round = 0; round < rounds; round++) {
    const order = kinds.filter((kind) => (SPECIAL_ROOMS[kind].half ?? round + 1) === round + 1);
    for (let i = order.length - 1; i > 0; i--) { const j = Math.floor(rng() * (i + 1)); [order[i], order[j]] = [order[j], order[i]]; }
    // Whoever comes only once, and whoever found no place in the round before, chooses first, while there is still room.
    const met = new Set(chosen.values());
    const urgent = (kind) => (SPECIAL_ROOMS[kind].half ? 2 : round > 0 && !met.has(kind) ? 1 : 0);
    order.sort((a, b) => urgent(b) - urgent(a));
    const low = (last / rounds) * round;
    const high = (last / rounds) * (round + 1);
    for (const kind of order) {
      const fits = free.filter((room) => room >= SPECIAL_ROOMS[kind].from && room > low && room <= high && [...chosen.keys()].every((other) => Math.abs(other - room) >= APART));
      if (fits.length) chosen.set(fits[Math.floor(rng() * fits.length)], kind);
    }
  }
  remembered.set(key, chosen);
  if (remembered.size > 8) remembered.delete(remembered.keys().next().value);
  return chosen;
}
