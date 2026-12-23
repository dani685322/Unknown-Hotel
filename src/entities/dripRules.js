// The Drip: hangs under the ceilings of the Cellars and falls on whoever walks beneath. Pure rules.
import { createWalkGrid, findPath } from './pathing.js';

/**
 * from: the first room it hangs in. radius: how near you come before it notices. catches: how near to the spot below it you must be when it lands.
 * It notices so early that whoever simply walks on arrives together with it; who stops, crouches, steps aside or runs is missed.
 * Times in seconds, `tear` is what one press of E takes off.
 */
export const DRIP = { from: 4, often: 0.36, radius: 3.6, catches: 0.95, twitch: 0.34, fall: 0.3, holds: 3.4, tear: 0.45, leaves: 0.9, bite: 8, perSecond: 5, every: 1.5 };
/** Where the ceiling is, by the building parts of a depth. */
export const CEILING = { vault: 4.25, works: 4.4, mine: 4.0, luggage: 4.25 };

/**
 * Places in a hall, in room coordinates: over the ways, never at a door, a lamp or a wardrobe, and always with a way round them.
 * The same `rng` gives everybody the same places.
 */
export function dripSpots({ width, length, colliders, wardrobes, dressers, hanging = [], entranceX = 0, exitX = 0 }, rng) {
  if (rng() > DRIP.often) return [];
  const count = 1 + Math.floor(rng() * 2.6);
  const spots = [];
  const furniture = [...colliders, ...wardrobes.map(({ x, z }) => ({ minX: x - 0.72, maxX: x + 0.72, minZ: z - 1.02, maxZ: z + 1.02 })), ...dressers.map(({ x, z }) => ({ minX: x - 0.6, maxX: x + 0.6, minZ: z - 1.16, maxZ: z + 1.16 }))];
  const fronts = [...wardrobes, ...dressers].map(({ x, z }) => ({ x: x - Math.sign(x) * 1.4, z }));
  const clear = (x, z, gap) => !furniture.some((c) => x > c.minX - gap && x < c.maxX + gap && z > c.minZ - gap && z < c.maxZ + gap);
  const wayRound = (all) => {
    const grid = createWalkGrid({ origin: { x: 0, z: 0 }, width, length, colliders: [...furniture, ...all.map(({ x, z }) => ({ minX: x - 0.75, maxX: x + 0.75, minZ: z - 0.75, maxZ: z + 0.75 }))] }, 0.4);
    const end = findPath(grid, { x: entranceX, z: -1.2 }, { x: exitX, z: -length + 1.1 }).at(-1);
    return Math.hypot(end.x - exitX, end.z + length - 1.1) < 0.7;
  };
  for (let i = 0; i < 40 && spots.length < count; i++) {
    const x = (rng() - 0.5) * Math.min(4.4, width - 4.4);
    const z = -4.5 - rng() * (length - 9);
    if (!clear(x, z, 0.5)) continue;
    if (hanging.some((lamp) => Math.hypot(lamp.x - x, lamp.z - z) < 1.1) || fronts.some((spot) => Math.hypot(spot.x - x, spot.z - z) < 1.6)) continue;
    if (spots.some((spot) => Math.hypot(spot.x - x, spot.z - z) < 4)) continue;
    if (wayRound([...spots, { x, z }])) spots.push({ x, z, rotY: rng() * Math.PI * 2 });
  }
  return spots;
}

/**
 * One moment of its life. `state` is { mode, time }, `away` how far you stand from the spot beneath it, `safe` whether it leaves you alone.
 * Returns what happened: 'noticed', 'falls', 'caught', 'missed', 'gone' or null.
 */
export function dripStep(state, dt, { away, safe = false }) {
  state.mode ??= 'hang';
  state.time = (state.time ?? 0) + dt;
  const go = (mode, news) => { state.mode = mode; state.time = 0; return news; };
  switch (state.mode) {
    case 'hang': return !safe && away < DRIP.radius ? go('twitch', 'noticed') : null;
    case 'twitch': return state.time >= DRIP.twitch ? go('drop', 'falls') : null;
    case 'drop': return state.time >= DRIP.fall ? (!safe && away < DRIP.catches ? go('cling', 'caught') : go('leave', 'missed')) : null;
    case 'cling': return state.time >= DRIP.holds ? go('leave', 'released') : null;
    case 'leave': return state.time >= DRIP.leaves ? go('gone', 'gone') : null;
    default: return null;
  }
}
