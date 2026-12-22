// Small frights: where the vines of the winter garden lie, which wardrobes are taken, and when somebody stands at the window. Pure rules.
import { createWalkGrid, findPath } from './pathing.js';

export const CREEPER = { count: 4, radius: 0.46, damage: 8, holds: 2.2, tear: 0.42, opensAgain: 14 };

/** The front of a wardrobe or dresser, where people run to. */
const frontOf = ({ x, z, rotY }) => ({ x: x + Math.sin(rotY) * 1.4, z: z + Math.cos(rotY) * 1.4 });

/**
 * Places for the vines in a room, in room coordinates: on the ways, but never in front of a door, a wardrobe or a dresser,
 * and always with a way round them. The same `rng` gives the same places to everybody.
 */
export function creeperSpots(plan, rng, count = CREEPER.count) {
  const { width, length } = plan.size;
  const keepClear = [...plan.wardrobes, ...plan.dressers].map(frontOf);
  const spots = [];
  const free = (x, z) => !plan.colliders.some((c) => x > c.minX - 0.8 && x < c.maxX + 0.8 && z > c.minZ - 0.8 && z < c.maxZ + 0.8);
  const wayRound = (all) => {
    const colliders = [...plan.colliders, ...all.map(({ x, z }) => ({ minX: x - 0.55, maxX: x + 0.55, minZ: z - 0.55, maxZ: z + 0.55 }))];
    const grid = createWalkGrid({ origin: { x: 0, z: 0 }, width, length, colliders }, 0.4);
    const end = findPath(grid, { x: 0, z: -2 }, { x: 0, z: -length + 1.6 }).at(-1);
    return Math.hypot(end.x, end.z + length - 1.6) < 0.8;
  };
  for (let i = 0; i < 160 && spots.length < count; i++) {
    const x = (rng() - 0.5) * (width - 4);
    const z = -5 - rng() * (length - 10);
    if (!free(x, z)) continue;
    if (keepClear.some((spot) => Math.hypot(spot.x - x, spot.z - z) < 2.2) || spots.some((spot) => Math.hypot(spot.x - x, spot.z - z) < 4.5)) continue;
    if (wayRound([...spots, { x, z }])) spots.push({ x, z, rotY: rng() * Math.PI * 2 });
  }
  return spots;
}

/** Whether this wardrobe is taken when it is opened for the first time: about one in fifteen, from Door 12 on. */
export const isTaken = (roomNum, index, seed) => roomNum >= 12 && ((seed % 9973) * 31 + roomNum * 17 + index * 7) % 15 === 0;

/** Whether somebody stands at the window in this flash of lightning. `n` counts the flashes near a window. */
export const someoneAtWindow = (n) => n % 4 === 2;

/** The best window for it: in front of you, neither at your nose nor lost in the dark. `windows` and `me` are { x, z }, `look` is a direction. */
export function windowInSight(windows, me, look) {
  let best = null;
  for (const one of windows) {
    const dx = one.x - me.x; const dz = one.z - me.z;
    const away = Math.hypot(dx, dz);
    if (away < 2.5 || away > 15) continue;
    const dot = (dx * look.x + dz * look.z) / (away * (Math.hypot(look.x, look.z) || 1));
    if (dot > 0.8 && (!best || away < best.away)) best = { window: one, away };
  }
  return best?.window ?? null;
}
