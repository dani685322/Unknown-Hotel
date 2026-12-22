// The shapes an ordinary hallway can have, and which one lies behind which door. Pure, from the seed alone, so all players of a run walk through the same hotel.
// How each is furnished stands in hallway.js; the big scenes from Blender are in specialRooms.js.
import { createSeededRng } from './legacyRoomGeneration.js';
import { floorOfRun } from './floors.js';

export const BAY = 3.25; // metres from one pilaster to the next

/**
 * weight: how often it comes. width in metres, bays: how long it can be. kinds: which rooms can look like this (all, if left out).
 * wood: how often it has a wooden floor instead of the wing's carpet. on: the only floor that has it, if not both. below: its name in the Cellars.
 */
export const HALL_SHAPES = {
  corridor: { weight: 20, width: 10.5, bays: [6, 7, 8], subtitle: 'Hotel Corridor', below: 'Cellar Passage', wood: 0.4 },
  narrow: { weight: 12, width: 8.6, bays: [5, 6, 7], subtitle: 'Narrow Corridor', below: 'Low Passage', wood: 0.4 },
  arches: { weight: 15, width: 11.5, bays: [8, 9], subtitle: 'The Arches', below: 'Three Chambers', wood: 0.35 },
  screens: { weight: 13, width: 12, bays: [7, 8, 9], subtitle: 'Hall of Screens', below: 'The Bends', wood: 0.3 },
  columns: { weight: 10, width: 14, bays: [8, 9], subtitle: 'The Colonnade', below: 'The Pillars', wood: 1 },
  salon: { weight: 11, width: 15, bays: [5, 6], subtitle: 'Sitting Room', below: 'A Chamber', kinds: ['standard', 'locked', 'dark'], wood: 1 },
  service: { weight: 14, width: 6.6, bays: [5, 6, 7], subtitle: 'Service Corridor', kinds: ['standard', 'locked', 'dark'], wood: 0, on: 1 },
  drift: { weight: 13, width: 6.6, bays: [6, 7, 8], subtitle: 'A Drift', below: 'A Drift', kinds: ['standard', 'locked', 'dark'], wood: 0, on: 2 },
  alcove: { weight: 8, width: 12.5, bays: [8], subtitle: 'Hotel Hall (Check the Alcoves)', kinds: ['standard'], wood: 0.2, on: 1 },
  gallery: { weight: 9, width: 11.5, bays: [7, 8], subtitle: 'Gallery Hall (Listen for Footsteps)', kinds: ['standard'], wood: 1, on: 1 },
};
const ORDINARY = new Set(['standard', 'locked', 'dark', 'dupe']);
/** Rooms with a shape of their own: the first ones are plain, and the eyes of Seek look out of the walls before his hall. */
const FIXED = { 1: ['corridor', 6], 2: ['narrow', 6], 34: ['corridor', 7] };
const remembered = new Map();

/** Who cannot live where: Linen crawls along the ceiling, which the arches divide, and no portrait hangs behind the scenes. */
export const suitsShape = (kind, variation, floor = 1) => !(floor === 2 && (kind === 'linen' || kind === 'sitter')) && !((kind === 'linen' && ['arches', 'service'].includes(variation)) || (kind === 'sitter' && variation === 'service'));

/**
 * The shape of every ordinary room of a run: Map(room number → { shape, width, length, subtitle, floor }).
 * `kindOf(room)` tells what lies behind a door. No shape comes again within three hallways.
 */
export function hallShapesOf(seed, kindOf) {
  if (remembered.has(seed)) return remembered.get(seed);
  const rng = createSeededRng((seed ^ 0x6d1f03b5) >>> 0);
  const shapes = new Map();
  const level = floorOfRun(seed);
  let recent = [];
  for (let room = 1; room < 100; room++) {
    const kind = kindOf(room);
    const [roll, long, floor] = [rng(), rng(), rng()]; // always three, so that one room does not change all that follow
    if (!ORDINARY.has(kind)) continue;
    let [shape, bays] = FIXED[room] ?? [];
    if (!shape) {
      const fits = Object.entries(HALL_SHAPES).filter(([name, { kinds, on, width }]) => (!kinds || kinds.includes(kind)) && (on ?? level) === level && !recent.includes(name)
        && !(width < 7 && kindOf(room - 1) === 'dupe')); // its door would stand in the wall
      let left = roll * fits.reduce((sum, [, { weight }]) => sum + weight, 0);
      shape = fits.at(-1)[0];
      for (const [name, { weight }] of fits) { left -= weight; if (left <= 0) { shape = name; break; } }
      const choices = HALL_SHAPES[shape].bays;
      bays = choices[Math.floor(long * choices.length)];
    }
    const { width, subtitle, below, wood } = HALL_SHAPES[shape];
    shapes.set(room, { shape, width, length: bays * BAY, subtitle: level === 2 ? below : subtitle, floor: shape === 'service' ? 'stone' : kind !== 'dark' && floor < wood ? 'wood' : 'carpet' });
    recent = [shape, ...recent].slice(0, 2);
  }
  remembered.set(seed, shapes);
  if (remembered.size > 8) remembered.delete(remembered.keys().next().value);
  return shapes;
}
