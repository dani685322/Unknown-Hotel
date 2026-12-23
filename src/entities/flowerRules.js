// The pale flowers of the Winter Garden. They stand on edge across the narrow ways, like gates: they close in the light of a lamp
// that somebody carries, and open again in the dark. They hurt nobody. Pure rules; everybody works them out alone from where the guests
// stand and whose light burns, so there is nothing to send.
import { createWalkGrid, findPath } from './pathing.js';

export const FLOWER = {
  count: 3, // the garden has three rows of beds with two ways through each of them, and one way in every row stays free
  sees: 7, // metres from which it feels a light
  closes: 0.5, waits: 0.7, opens: 0.5, // seconds; so it is open 1.2 seconds after the light has gone out
  narrow: [1.5, 3.3], // metres between two beds that a flower can fill
  thick: 0.2, // half of its depth
  model: 0.465, // half the width of the model as it was made: draw it `half / model` times as large
  apart: 4.5, clear: 2.2, // metres between two flowers, and between a flower and the front of a wardrobe or dresser
  ends: 5, // and none so near to the two doors of the room
};

export const FLOWER_WORDS = {
  first: 'The pale flowers close in the light. Put yours out [F], and they open.',
  shut: 'It is shut tight. It does not like your light.',
  tip: 'The pale flowers of the Winter Garden open in the dark. With a light in your hand there is always a longer way round.',
};

const frontOf = ({ x, z, rotY }) => ({ x: x + Math.sin(rotY) * 1.4, z: z + Math.cos(rotY) * 1.4 });
/** What a closed flower bars, from bed to bed. */
export const flowerBox = ({ x, z, half, rotY }) => {
  const [wide, deep] = rotY === 0 ? [half, FLOWER.thick] : [FLOWER.thick, half];
  return { minX: x - wide, maxX: x + wide, minZ: z - deep, maxZ: z + deep };
};

const gridOf = ({ size, colliders }, more = []) => createWalkGrid({ origin: { x: 0, z: 0 }, width: size.width, length: size.length, colliders: [...colliders, ...more] }, 0.4);
/** Every place somebody can walk to from the entrance. */
function reached({ cols, rows, open, minX, minZ }) {
  const found = new Uint8Array(open.length);
  const start = Math.round((-2 - minZ) / 0.4) * cols + Math.round(-minX / 0.4);
  const next = open[start] ? [start] : [];
  if (next.length) found[start] = 1;
  while (next.length) {
    const cell = next.pop();
    const col = cell % cols;
    for (const [to, inside] of [[cell - 1, col > 0], [cell + 1, col < cols - 1], [cell - cols, cell >= cols], [cell + cols, cell < cols * (rows - 1)]]) {
      if (inside && open[to] && !found[to]) { found[to] = 1; next.push(to); }
    }
  }
  return found;
}

/** The gap between the beds at a place, from side to side (rotY 0) or from front to back, or null if a flower does not fit in. */
function gapAt({ size, colliders }, x, z) {
  let [left, right, back, front] = [-size.width / 2, size.width / 2, -size.length, 0];
  for (const box of colliders) {
    if (z > box.minZ && z < box.maxZ) { if (box.maxX <= x) left = Math.max(left, box.maxX); else right = Math.min(right, Math.max(x, box.minX)); }
    if (x > box.minX && x < box.maxX) { if (box.maxZ <= z) back = Math.max(back, box.maxZ); else front = Math.min(front, Math.max(z, box.minZ)); }
  }
  const fits = (width) => width >= FLOWER.narrow[0] && width <= FLOWER.narrow[1];
  if (fits(right - left)) return { x: (left + right) / 2, z, half: (right - left) / 2, rotY: 0 };
  return fits(front - back) ? { x, z: (back + front) / 2, half: (front - back) / 2, rotY: Math.PI / 2 } : null;
}

const surveys = new WeakMap(); // floor plan → what survey() found in it

/** What has no luck in it: where one can walk, the places a flower fits and the way from door to door. Once per floor plan. */
function survey(plan) {
  const known = surveys.get(plan);
  if (known) return known;
  const { width, length } = plan.size;
  const keepClear = [...plan.wardrobes, ...plan.dressers].map(frontOf);
  const whole = gridOf(plan);
  const before = reached(whole);
  const isFree = (x, z) => before[Math.round((z - whole.minZ) / 0.4) * whole.cols + Math.round((x - whole.minX) / 0.4)] === 1;
  const gaps = [];
  for (let z = -FLOWER.ends; z >= FLOWER.ends - length; z -= 0.5) for (let x = 1 - width / 2; x < width / 2; x += 0.5) {
    const gap = isFree(x, z) ? gapAt(plan, x, z) : null;
    if (!gap || gaps.some((one) => Math.hypot(one.x - gap.x, one.z - gap.z) < 0.3)) continue;
    // There must be somewhere to go on both sides of it, or it would only shut off a corner.
    const [dx, dz] = gap.rotY === 0 ? [0, 1.2] : [1.2, 0];
    if (!isFree(gap.x + dx, gap.z + dz) || !isFree(gap.x - dx, gap.z - dz)) continue;
    if (!keepClear.some((spot) => Math.hypot(spot.x - gap.x, spot.z - gap.z) < FLOWER.clear)) gaps.push(gap);
  }
  const way = [{ x: 0, z: -2 }, ...findPath(whole, { x: 0, z: -2 }, { x: 0, z: -length + 1.6 })];
  const found = { before, gaps, way };
  surveys.set(plan, found);
  return found;
}

/** Does the slow part of flowerPlaces() ahead of time, in a quiet moment on the title screen. */
export const prepareFlowers = (plan) => { survey(plan); };

/**
 * Where the flowers stand: [{ x, z, half, rotY }] in room coordinates, the same for everybody with the same `rng`.
 * The first one always stands on the shortest way, so that putting the light out is worth it. With all of them shut every corner
 * of the garden can still be reached, so nobody is ever locked in, or out.
 */
export function flowerPlaces(plan, rng, count = FLOWER.count) {
  const { before, gaps, way } = survey(plan);
  const wayRound = (all) => {
    const grid = gridOf(plan, all.map(flowerBox));
    const after = reached(grid);
    return before.every((was, cell) => !was || !grid.open[cell] || after[cell]);
  };
  const onTheWay = ({ x, z, half, rotY }) => rotY === 0 && way.slice(1).some((to, i) => {
    const from = way[i];
    if ((from.z - z) * (to.z - z) > 0 || from.z === to.z) return false;
    return Math.abs(from.x + (to.x - from.x) * (z - from.z) / (to.z - from.z) - x) < half;
  });
  const mixed = gaps.map((gap) => [rng(), gap]).sort((a, b) => a[0] - b[0]).map(([, gap]) => gap);
  const first = mixed.find((gap) => onTheWay(gap) && wayRound([gap]));
  const places = first ? [first] : [];
  for (const gap of mixed) {
    if (places.length >= count) break;
    if (places.every((one) => Math.hypot(one.x - gap.x, one.z - gap.z) >= FLOWER.apart) && wayRound([...places, gap])) places.push(gap);
  }
  return places.map((place) => ({ ...place })); // the survey keeps its own
}

/** `shut` is 0 (open) to 1 (closed), `dark` the seconds since it last felt a light. */
export const createFlowers = (places) => places.map((place) => ({ ...place, shut: 0, dark: FLOWER.waits }));
/** Whether it bars the way. Then its box belongs to the colliders. */
export const isBarred = ({ shut }) => shut > 0.5;

const standsIn = ({ x, z, half, rotY }, one) => {
  const [across, through] = rotY === 0 ? [one.x - x, one.z - z] : [one.z - z, one.x - x];
  return Math.abs(across) < half + 0.4 && Math.abs(through) < FLOWER.thick + 0.4;
};

/**
 * One step. `guests` are { x, z, lit } in room coordinates: everybody in the garden, and whether a light burns in their hand.
 * Returns what has happened: [{ type: 'closes' | 'shut' | 'opens' | 'open', flower }].
 */
export function flowerStep(flowers, dt, guests = []) {
  const events = [];
  flowers.forEach((flower, i) => {
    const before = flower.shut;
    if (guests.some((one) => one.lit && Math.hypot(one.x - flower.x, one.z - flower.z) <= FLOWER.sees)) {
      flower.dark = 0;
      // It never closes on anybody: it waits until they have stepped out. Once it bars the way nobody can be inside, only lean against it.
      if (isBarred(flower) || !guests.some((one) => standsIn(flower, one))) flower.shut = Math.min(1, flower.shut + dt / FLOWER.closes);
    } else {
      const waited = Math.max(0, FLOWER.waits - flower.dark);
      flower.dark += dt;
      flower.shut = Math.max(0, flower.shut - Math.max(0, dt - waited) / FLOWER.opens);
    }
    if (flower.shut < 1e-9) flower.shut = 0;
    if (flower.shut > before) events.push(...(before === 0 ? [{ type: 'closes', flower: i }] : []), ...(flower.shut === 1 ? [{ type: 'shut', flower: i }] : []));
    if (flower.shut < before) events.push(...(before === 1 ? [{ type: 'opens', flower: i }] : []), ...(flower.shut === 0 ? [{ type: 'open', flower: i }] : []));
  });
  return events;
}

/** A teammate as the network tells it, in world coordinates, or null if it makes no sense. `origin` is the room's own zero. */
export function readGuest(state, origin = { x: 0, z: 0 }) {
  if (!state || typeof state !== 'object' || ![state.x, state.z].every((value) => Number.isFinite(value) && Math.abs(value) < 1e5)) return null;
  return { x: state.x - origin.x, z: state.z - origin.z, lit: state.lit === true };
}
