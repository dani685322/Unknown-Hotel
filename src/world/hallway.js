// How an ordinary hallway is furnished: panels, pilasters, ceiling, and one thing after another along the walls.
// Pure planning in room coordinates, from the seed alone, so all players of a run walk through the same hotel.
import { createSeededRng } from './legacyRoomGeneration.js';
import { BAY, HALL_SHAPES } from './hallShapes.js';
import { floorRecord } from './floors.js';
import { hallFurniture } from './furnishings.js';
import { barricades } from '../entities/keyRun.js';

const PITCH = 3.25; // about the width of one bay, from pilaster to pilaster
const PANEL = 3.0; // the modelled width of a wainscot, which is stretched a little to fit
const CORNICE = 3.25;
const BEAM = 10.5;
const COFFER = 3.2;
const DOOR_HALF = 1.52; // half of a door casing
const NICHE_FRAME = 1.5; // the picture in front of a niche
/** Half the width and the height of the hole behind such a picture. */
export const NICHE = { half: 0.6, top: 1.9 };

/**
 * What can stand in a bay. `piece` comes from the hallway kit, `prop` is one of the hotel's own furniture.
 * `half` is half its width along the wall and `deep` how far it stands out; things without `deep` do not block the way.
 * `above` lists what may hang over it.
 */
const PICTURES = ['picture_a', 'picture_b', 'picture_c', 'picture_d'];
const LOW = [...PICTURES, 'mirror', 'wall_clock', null];
const THINGS = {
  guestdoor_a: { piece: true, out: 0.07, number: true },
  guestdoor_b: { piece: true, out: 0.07, number: true },
  guestdoor_open: { piece: true, out: 0.07, number: true },
  window: { piece: true, out: 0.05, above: ['radiator'] },
  radiator: { piece: true, half: 0.8, deep: 0.42, above: ['window', ...PICTURES] },
  bench: { piece: true, half: 0.82, deep: 0.68, above: LOW },
  bust: { piece: true, half: 0.34, deep: 0.6 },
  trolley: { piece: true, half: 0.66, deep: 0.65 },
  luggage: { piece: true, half: 0.6, deep: 0.7, above: PICTURES },
  laundry_cart: { piece: true, half: 0.66, deep: 0.92 },
  umbrella_stand: { piece: true, half: 0.32, deep: 0.42, above: ['mirror'] },
  telephone: { piece: true },
  fire_bucket: { piece: true },
  picture_a: { piece: true }, picture_b: { piece: true }, picture_c: { piece: true }, picture_d: { piece: true },
  mirror: { piece: true }, wall_clock: { piece: true },
  plant: { prop: true, half: 0.4, deep: 0.8, above: PICTURES },
  seating: { prop: true, half: 1.0, deep: 1.05, above: LOW, shift: 0.49 },
  floorlamp: { prop: true, half: 0.32, deep: 0.65, above: PICTURES },
  clock: { prop: true, half: 0.42, deep: 0.6 },
  console: { prop: true, half: 0.82, deep: 0.55 },
  // from the second set of parts
  bookcase: { piece: true, file: 'parts', half: 1.3, deep: 0.42 },
  globe: { piece: true, file: 'parts', half: 0.4, deep: 0.8, out: 0.5, above: PICTURES },
  palm: { piece: true, file: 'parts', half: 0.42, deep: 1.2, out: 0.86 },
  stuffed_bear: { piece: true, file: 'parts', half: 0.5, deep: 1.0, out: 0.55 },
  // behind the scenes
  staffdoor_a: { piece: true, file: 'service', out: 0.07 }, staffdoor_b: { piece: true, file: 'service', out: 0.07 },
  shelf_supplies: { piece: true, file: 'service', half: 1.2, deep: 0.6 },
  crates: { piece: true, file: 'service', half: 0.8, deep: 0.8, above: ['bells', null] },
  mop: { piece: true, file: 'service', half: 0.5, deep: 0.7, above: ['timeclock', 'bells', null] },
  trunk_stack: { piece: true, file: 'service', half: 0.75, deep: 0.7 },
  boiler_small: { piece: true, file: 'service', half: 0.6, deep: 0.9 },
  dumbwaiter: { piece: true, file: 'service' }, chute: { piece: true, file: 'service' }, bells: { piece: true, file: 'service' }, timeclock: { piece: true, file: 'service' },
  // on the Back Stairs
  flight: { piece: true, file: 'backstairs', half: 1.5, deep: 1.3 }, boot_rack: { piece: true, file: 'backstairs', half: 1.0, deep: 0.5, above: ['bells', null] },
  livery_rack: { piece: true, file: 'backstairs', half: 1.2, deep: 0.45 }, ironing: { piece: true, file: 'backstairs', half: 0.9, deep: 0.7, above: ['bells', null] },
};
/** The same places in a wall, filled from another kit. */
const KITS = {
  usual: {},
  columns: { pilaster: ['half_column', 'parts'] },
  service: { wainscot: ['tiles', 'service'], wainscot_worn: ['tiles_broken', 'service'], cornice: ['pipes', 'service'], pilaster: ['downpipe', 'service'], beam: ['duct', 'service'], coffer: ['slab', 'service'] },
};
/** In the Cellars every part comes from the kit of its depth, under other names. */
const BELOW = {
  wainscot: 'panel', wainscot_worn: 'panel_worn', pilaster: 'post', coffer: 'ceiling', fireplace: 'hearth', billiard: 'centre', runner: 'track',
};
/** What stands and hangs along the walls down there: half its width, how deep it stands out, and how often it comes. */
const BELOW_THINGS = {
  vault: {
    door_a: { often: 2.6 }, door_b: { often: 1.8 }, door_open: { often: 0.9 }, opening: { often: 2.4 },
    barrel_stack: { often: 2.6, half: 1.25, deep: 0.9 }, wine_rack: { often: 2.8, half: 1.2, deep: 0.5 }, coal_heap: { often: 1.4, half: 1.22, deep: 0.85 }, crate_stack: { often: 1.8, half: 0.95, deep: 0.86 },
    shelf_jars: { often: 1.6, half: 1.1, deep: 0.5 }, bottle_bin: { often: 1.6, half: 1.21, deep: 0.62 }, ladder_low: { often: 1.0, half: 0.76, deep: 0.8 }, hanging_hams: { often: 1.2 },
  },
  works: {
    door_a: { often: 2.4 }, door_b: { often: 1.8 }, door_open: { often: 0.8 }, opening: { often: 2.4 },
    tank: { often: 2.2, half: 0.5, deep: 0.9 }, valve_stand: { often: 2.4, half: 1.25, deep: 0.6 }, pump_small: { often: 1.8, half: 0.5, deep: 0.75 }, tool_bench: { often: 1.5, half: 1.2, deep: 0.7 },
    barrel_drum: { often: 1.6, half: 1.2, deep: 0.88 }, gauge_board: { often: 1.6 }, hose_reel: { often: 1.4 }, ladder_iron: { often: 1.4 },
  },
  mine: {
    door_a: { often: 1.8 }, door_b: { often: 1.6 }, door_open: { often: 1.2 }, opening: { often: 2.6 },
    ore_cart: { often: 2, half: 1.0, deep: 0.9 }, prop_stack: { often: 1.8, half: 1.23, deep: 0.9 }, tool_rack: { often: 1.8, half: 1.08, deep: 0.45 }, powder_box: { often: 1.2, half: 0.95, deep: 0.88 },
    rock_heap: { often: 1.8, half: 1.24, deep: 0.9 }, mushrooms: { often: 2.4, half: 1.0, deep: 0.6 }, bucket_winch: { often: 1.2, half: 0.9, deep: 0.85 }, root_curtain: { often: 1.8 },
  },
  // The pieces keep the names of the kit above: a trolley, a rack of trunks, belts, the scales, a heap of cases, the porters' lamps, a hoist, garment bags.
  luggage: {
    door_a: { often: 2.4 }, door_b: { often: 1.8 }, door_open: { often: 1.0 }, opening: { often: 2.2 },
    ore_cart: { often: 2.4, half: 1.23, deep: 0.9 }, prop_stack: { often: 2.6, half: 1.22, deep: 0.82 }, tool_rack: { often: 1.4 }, powder_box: { often: 1.4, half: 1.21, deep: 0.94 },
    rock_heap: { often: 2.2, half: 1.25, deep: 0.98 }, mushrooms: { often: 1.4, half: 1.05, deep: 0.62 }, bucket_winch: { often: 1.2, half: 1.2, deep: 0.84 }, root_curtain: { often: 1.6 },
  },
};
export const belowThings = (kit) => BELOW_THINGS[kit];

/** How wide the parts of the second set are on the floor (metres from the middle, or half their size). */
const PART = { opening: 2.3, sideOpening: 1.7, dividerDeep: 0.37, dividerWide: 10.5, screenLong: 3.3, screenDeep: 0.26, columnAt: 3.5, column: 0.49, curtain: 1.55 };
export const thingInfo = (name) => THINGS[name];

const WEIGHTS = {
  usual: { guestdoor_a: 6, guestdoor_b: 3, guestdoor_open: 0.6, window: 2.4, radiator: 1.6, bench: 1.6, bust: 0.8, trolley: 1, luggage: 1, laundry_cart: 0.7, umbrella_stand: 0.7, telephone: 0.6, fire_bucket: 0.6, picture: 1.6, plant: 1.1, palm: 0.9, bookcase: 1.2, globe: 0.5, seating: 1.6, floorlamp: 1.1, clock: 0.9, console: 1.3 },
  dark: { guestdoor_a: 3, guestdoor_b: 1.5, guestdoor_open: 4, window: 2.6, radiator: 1, bust: 1.6, trolley: 0.8, luggage: 1.4, laundry_cart: 1.6, picture: 2, clock: 0.6 },
  gallery: { picture: 7, bust: 3.4, bench: 2.4, window: 1.4, guestdoor_a: 1, clock: 0.6, plant: 1 },
  salon: { picture: 3, bookcase: 4, window: 3, bust: 1.4, clock: 1.4, console: 1.6, floorlamp: 2, palm: 1.6, globe: 1.6, mirror: 1.4 },
  columns: { guestdoor_a: 3, picture: 3, bench: 2.4, bust: 2.6, palm: 2.6, window: 2.6, mirror: 1.6, clock: 1, seating: 1.4 },
  service: { staffdoor_a: 4, staffdoor_b: 2.4, shelf_supplies: 3, crates: 2.4, mop: 1.8, trunk_stack: 1.6, boiler_small: 1.4, dumbwaiter: 1.6, chute: 1.6, bells: 1.4, timeclock: 1.2 },
  scullery: { staffdoor_a: 3, staffdoor_b: 1.6, shelf_supplies: 4, crates: 3.4, boiler_small: 3, mop: 1.8, dumbwaiter: 2, bells: 1, boot_rack: 0.8 },
  linenway: { staffdoor_a: 3, staffdoor_b: 2, livery_rack: 2.6, ironing: 2.4, chute: 3, trunk_stack: 1.4, shelf_supplies: 1.4, bells: 1 },
  landing: { staffdoor_a: 3.4, staffdoor_b: 2, boot_rack: 2.4, livery_rack: 1.4, trunk_stack: 1.8, bells: 1.6, mop: 1.2 },
};

const pick = (rng, weights) => {
  const entries = Object.entries(weights);
  let roll = rng() * entries.reduce((sum, [, weight]) => sum + weight, 0);
  for (const [name, weight] of entries) { roll -= weight; if (roll <= 0) return name; }
  return entries[0][0];
};

/** The bays of a side wall: pilasters at the borders, things in the middles. */
export function baysOf(length) {
  const count = Math.round(length / PITCH);
  const pitch = length / count;
  return {
    pitch,
    pilasters: Array.from({ length: count - 1 }, (_, i) => -pitch * (i + 1)),
    middles: Array.from({ length: count }, (_, i) => -pitch * (i + 0.5)),
  };
}

/** The stretches of an end wall beside its doors. */
export function besideDoors(width, doors) {
  const gaps = [...doors].sort((a, b) => a - b);
  const parts = [];
  let from = -width / 2;
  for (const door of gaps) { parts.push([from, door - DOOR_HALF]); from = door + DOOR_HALF; }
  parts.push([from, width / 2]);
  return parts.filter(([a, b]) => b - a > 0.7);
}

/**
 * Plans one hallway. Returns kit pieces and hotel furniture with their places, where the wardrobes, dressers and wall lamps go,
 * what players bump into, the small numbers for the guest doors, the lever of a gate and the niche behind a picture.
 */
export function planHallway({ roomNum, roomType, variation = 'straight', width, length, height, seed, entranceX = 0, exitDoors = [0], gate = false, secret = null, floor = 'carpet', kit: depthKit = null, clock: clockWanted = false }) {
  const rng = createSeededRng(((seed ^ 0x2f6b41d3) + roomNum * 15485863) >>> 0);
  const { pitch, pilasters, middles } = baysOf(length);
  const placements = [];
  const props = [];
  const colliders = [];
  const numbers = [];
  const lamps = [];
  const nooks = [];
  const wall = (side) => (side * width) / 2;
  const facing = (side) => (side < 0 ? Math.PI / 2 : -Math.PI / 2);
  const staff = Boolean(HALL_SHAPES[variation]?.staff); // behind the scenes
  const race = Boolean(floorRecord(seed).race); // there a clock on the wall means time, so no other thing may look like one
  const kit = staff ? KITS.service : KITS[variation] ?? KITS.usual;
  const things = depthKit ? BELOW_THINGS[depthKit] : THINGS;
  const put = (name, x, z, rotY, more = {}) => { const [piece, file] = depthKit ? [BELOW[name] ?? name, depthKit] : kit[name] ?? [name, THINGS[name]?.file]; placements.push({ piece, ...(file ? { file } : {}), x, y: 0, z, rotY, ...more }); };
  const part = (piece, x, z, rotY = 0, more = {}) => placements.push({ piece: depthKit ? BELOW[piece] ?? piece : piece, file: depthKit ?? 'parts', x, y: 0, z, rotY, ...more });
  /** The game's own lamps are replaced by those of the place. */
  const wallLamp = depthKit ? `${depthKit}:lamp_wall` : staff ? 'service:bulb_cage' : null;
  const block = (cx, cz, hx, hz) => colliders.push({ minX: cx - hx, maxX: cx + hx, minZ: cz - hz, maxZ: cz + hz });
  const aged = depthKit === 'mine' ? 0.5 : roomType === 'dark' ? 0.55 : 0.16; // two plain panels of rock side by side look alike
  const panel = () => (rng() < aged ? 'wainscot_worn' : 'wainscot');
  const stretch = (size, model) => ({ sx: size / model });

  // ---- walls and ceiling
  for (const side of [-1, 1]) {
    middles.forEach((z) => {
      put(panel(), wall(side), z, facing(side), stretch(pitch - 0.24, PANEL));
      put('cornice', wall(side), z, facing(side), stretch(pitch + 0.02, CORNICE));
    });
    pilasters.forEach((z, i) => {
      put('pilaster', wall(side), z, facing(side));
      if (roomType !== 'dark' && i % 3 === (side < 0 ? 1 : 2) % 3) lamps.push({ x: wall(side) - side * ({ works: 0.262, mine: 0.285 }[depthKit] ?? 0.21), y: 2.75, z, rotY: facing(side), ...(wallLamp ? { model: wallLamp } : {}) });
    });
  }
  const ends = [{ z: 0, rotY: Math.PI, doors: [entranceX] }, { z: -length, rotY: 0, doors: exitDoors }];
  for (const { z, rotY, doors } of ends) {
    besideDoors(width, doors).forEach(([a, b]) => {
      const count = Math.max(1, Math.ceil((b - a) / (PANEL * 1.42)));
      const each = (b - a) / count;
      for (let i = 0; i < count; i++) put(panel(), a + each * (i + 0.5), z, rotY, stretch(each, PANEL));
    });
    const parts = Math.round(width / CORNICE);
    for (let i = 0; i < parts; i++) put('cornice', -width / 2 + (width / parts) * (i + 0.5), z, rotY, stretch(width / parts + 0.02, CORNICE));
  }
  pilasters.forEach((z) => put('beam', 0, z, 0, stretch(width, BEAM)));
  middles.forEach((z) => put('coffer', 0, z, 0, { ...stretch(width, BEAM), sz: (pitch - 0.36) / COFFER }));

  // ---- the Key Corridor of Doors 045 to 048 (entities/keyRun.js): nothing to stop at, windows and pictures, and two piles of luggage to get round
  if (roomType === 'keyrun') {
    middles.forEach((z, i) => {
      for (const side of [-1, 1]) if (i % 2 === (side < 0 ? 0 : 1)) put(side < 0 ? 'window' : PICTURES[i % PICTURES.length], wall(side) - side * (side < 0 ? 0.05 : 0.1), z, facing(side));
    });
    const PILE = ['luggage', 'trunk_stack', 'trolley', 'luggage', 'laundry_cart'];
    for (const { z, minX, maxX } of barricades(length, width)) {
      const each = (maxX - minX) / PILE.length;
      PILE.forEach((name, i) => put(name, minX + each * (i + 0.5), z, i % 2 ? Math.PI : 0));
      block((minX + maxX) / 2, z, (maxX - minX) / 2, 0.45);
    }
    const chandeliers = [1 / 3, 2 / 3].map((share) => ({ kind: 'chandelier', x: 0, z: -length * share }));
    return { placements, props, colliders, wardrobes: [], dressers: [], lamps, nooks, numbers, lever: null, niche: null, clock: null, hanging: chandeliers, runner: false, height, furniture: [] };
  }

  // ---- places the game itself needs, each in the middle of a bay
  const nearest =(z) => middles.reduce((best, middle, i) => (Math.abs(middle - z) < Math.abs(middles[best] - z) ? i : best), 0);
  const free = { '-1': new Set(middles.keys()), 1: new Set(middles.keys()) };
  const claim = (side, bay) => { free[side].delete(bay); return middles[bay]; };
  const first = rng() < 0.5 ? -1 : 1;
  const [early, late, drawersEarly, drawersLate] = [0.24 + rng() * 0.18, 0.58 + rng() * 0.2, 0.2 + rng() * 0.25, 0.6 + rng() * 0.28];
  const wardrobes = [
    { side: first, bay: nearest(-length * early) },
    { side: -first, bay: nearest(-length * late) },
  ].map(({ side, bay }) => ({ x: wall(side) - side * 0.78, z: claim(side, bay), rotY: facing(side) }));
  const wanted = (side, share) => { const options = [...free[side]]; return options.reduce((best, bay) => (Math.abs(middles[bay] + length * share) < Math.abs(middles[best] + length * share) ? bay : best), options[0]); };
  const dressers = [
    { side: -first, bay: wanted(-first, drawersEarly) },
    { side: first, bay: wanted(first, drawersLate) },
  ].map(({ side, bay }) => ({ x: wall(side) - side * 0.66, z: claim(side, bay), rotY: facing(side) }));

  if (variation === 'alcove') {
    for (const side of [-1, 1]) {
      const options = [...free[side]].filter((bay) => bay > 0 && bay < middles.length - 1);
      const bay = options.reduce((best, one) => (Math.abs(middles[one] + length * 0.54) < Math.abs(middles[best] + length * 0.54) ? one : best), options[0]);
      if (bay === undefined) continue;
      const z = claim(side, bay);
      put('alcove', wall(side), z, facing(side));
      block(wall(side) - side * 0.3, z, 0.3, 1.32);
      nooks.push({ x: wall(side) - side * 0.75, y: 1.9, z });
    }
  }

  // ---- what gives the hall its shape
  const hanging = [1 / 3, 2 / 3].map((share) => ({ kind: depthKit ? 'lamp' : staff ? 'bulb' : 'chandelier', x: 0, z: -length * share }));
  const border = (share) => pilasters.reduce((best, z) => (Math.abs(z + length * share) < Math.abs(best + length * share) ? z : best), pilasters[0]);
  /** Where the straight line from door to door is at z: what rushes through the halls comes along it. */
  const lane = (z) => entranceX + ((exitDoors.length === 1 ? exitDoors[0] : 0) - entranceX) * (-z / length);
  if (variation === 'arches') {
    const sx = width / PART.dividerWide;
    const crossings = [border(0.34), border(0.67)];
    crossings.forEach((z, i) => {
      const open = (i + roomNum) % 2 === 0 || Math.abs(lane(z)) > 1; // the wide one where the way does not lead through the middle
      part(open ? 'divider' : 'divider_b', 0, z, 0, { sx });
      const from = (open ? PART.opening : PART.sideOpening) * sx;
      for (const side of [-1, 1]) block(side * (width / 2 + from) / 2, z, (width / 2 - from) / 2, PART.dividerDeep);
    });
    hanging.splice(0, 2, ...[crossings[0] / 2, (crossings[0] + crossings[1]) / 2, (crossings[1] - length) / 2].map((z) => ({ kind: depthKit ? 'lamp' : 'chandelier', x: 0, z })));
  }
  if (variation === 'screens') {
    const start = rng() < 0.5 ? 1 : -1;
    for (let i = 1, n = 0; i < pilasters.length; i += 2, n++) {
      const side = n % 2 ? -start : start;
      part('screen', wall(side), pilasters[i], side < 0 ? 0 : Math.PI);
      block(wall(side) - side * PART.screenLong / 2, pilasters[i], PART.screenLong / 2, PART.screenDeep);
    }
  }
  if (variation === 'columns') {
    pilasters.forEach((z, i) => {
      if (i % 2) return;
      for (const side of [-1, 1]) { part('column', side * PART.columnAt, z); block(side * PART.columnAt, z, PART.column, PART.column); }
    });
    hanging.splice(0, 2, ...[0.2, 0.5, 0.8].map((share) => ({ kind: depthKit ? 'lamp' : 'chandelier', x: 0, z: -length * share })));
  }
  if (variation === 'salon') {
    const middle = -length * 0.52;
    const hearth = rng() < 0.5 ? -1 : 1;
    const hearthBay = [...free[hearth]].reduce((best, bay) => (Math.abs(middles[bay] - middle) < Math.abs(middles[best] - middle) ? bay : best), [...free[hearth]][0]);
    const z = claim(hearth, hearthBay);
    part('fireplace', wall(hearth), z, facing(hearth));
    block(wall(hearth) - hearth * 0.4, z, 0.4, 1.52);
    nooks.push({ x: wall(hearth) - hearth * 1.3, y: 1.0, z, fire: true });
    if (depthKit) {
      part('billiard', 0, middle);
      block(0, middle, 0.97, 1.62);
      hanging.splice(0, 2, { kind: 'lamp', x: 0, z: middle }, { kind: 'lamp', x: 0, z: -2.4 }, { kind: 'lamp', x: 0, z: -length + 2.4 });
    } else if (rng() < 0.55) {
      part('billiard', 0, middle);
      block(0, middle, 0.92, 1.62);
      hanging.splice(0, 2, { kind: 'billiard', x: 0, z: middle }, { kind: 'chandelier', x: 0, z: -2.4 }, { kind: 'chandelier', x: 0, z: -length + 2.4 });
    } else {
      part('rug_round', 0, middle);
      for (const side of [-1, 1]) { // two pairs of armchairs, looking at each other across the rug
        part('sofa_group', side * 3.9, middle, -side * (Math.PI / 2));
        block(side * 3.15, middle, 0.77, 1.62);
      }
    }
    // Something for the far corner, on the side away from the fire, where nothing else has to be reached.
    const corner = -hearth;
    const bay = [...free[corner]].filter((one) => middles[one] < -length * 0.5).at(-1) ?? [...free[corner]].at(-1);
    if (bay !== undefined && !depthKit) {
      const at = claim(corner, bay);
      if (rng() < 0.5) { part('piano', wall(corner) - corner * 1.35, at, corner * 0.5); block(wall(corner) - corner * 1.35, at, 1.15, 1.2); }
      else { part('stuffed_bear', wall(corner) - corner * 0.6, at, facing(corner)); block(wall(corner) - corner * 0.6, at, 0.52, 0.52); }
    }
  }
  const woven = ['columns', 'gallery'].includes(variation); // the Persian rugs; elsewhere it wears the colours of the wing
  const runner = floor === 'wood' && variation !== 'salon' && !woven;
  if (floor === 'wood' && woven) middles.forEach((z) => part((seed + roomNum) % 2 ? 'runner_a' : 'runner_b', 0, z, 0, { sz: pitch / BAY }));
  if (staff) {
    placements.push({ piece: 'grate', file: 'service', x: 0, y: 0, z: -length * (0.3 + rng() * 0.4), rotY: 0 });
    if (rng() < 0.7) placements.push({ piece: 'puddle', file: 'service', x: (rng() - 0.5) * 2.4, y: 0, z: -length * (0.2 + rng() * 0.6), rotY: rng() * 6 });
    const curtains = variation === 'linenway' ? [border(0.32), border(0.68)] : rng() < 0.6 ? [border(rng() < 0.5 ? 0.35 : 0.65)] : [];
    for (const z of curtains) {
      placements.push({ piece: 'curtain_strips', file: 'service', x: 0, y: 0, z, rotY: 0, sx: width / 6.5 });
      for (const side of [-1, 1]) block(side * (width / 2 + PART.curtain) / 2, z, (width / 2 - PART.curtain) / 2, 0.16);
    }
  }
  if (variation === 'landing') { // the stair that leads nowhere any more
    const side = [...free[1]].length >= [...free[-1]].length ? 1 : -1;
    const options = [...free[side]].filter((bay) => bay > 0 && bay < middles.length - 1);
    const bays = options.length ? options : [...free[side]];
    const z = claim(side, bays[Math.floor(rng() * bays.length)]);
    put('flight', wall(side) - side * 0.1, z, facing(side));
    block(wall(side) - side * 0.69, z, 0.65, 1.5);
  }

  let lever = null;
  if (gate) { // in the first two thirds of the room, never beside the gate itself
    const fits = (side) => [...free[side]].filter((bay) => bay > 0 && middles[bay] > -length * 0.66);
    let side = rng() < 0.5 ? -1 : 1;
    if (!fits(side).length) side = -side; // that wall is full
    const options = fits(side).length ? fits(side) : [...free[side]];
    if (options.length) lever = { x: wall(side) - side * 0.1, z: claim(side, options[Math.floor(rng() * options.length)]), rotY: facing(side) };
  }
  let niche = null;
  if (secret) {
    const side = rng() < 0.5 ? -1 : 1;
    const options = [...free[side]].filter((bay) => bay > 0 && bay < middles.length - 1);
    if (options.length) {
      const z = claim(side, options[Math.floor(rng() * options.length)]);
      niche = { side, x: wall(side) - side * 0.02, z, rotY: facing(side), find: secret };
      // The panel behind the picture makes way for the hole: a narrow one stays on either side.
      placements.splice(placements.findIndex((at) => at.piece.startsWith('wainscot') && at.x === wall(side) && at.z === z), 1);
      const rest = (pitch - 0.24 - NICHE_FRAME) / 2;
      for (const end of [-1, 1]) put(panel(), wall(side), z + (end * (NICHE_FRAME + rest)) / 2, facing(side), stretch(rest, PANEL));
    }
  }

  let clock = null;
  if (clockWanted) { // where you see it coming: not right beside a door
    const inner = (side) => [...free[side]].filter((bay) => bay > 0 && bay < middles.length - 1);
    let side = rng() < 0.5 ? -1 : 1;
    if (!inner(side).length) side = -side;
    const options = inner(side).length ? inner(side) : [...free[side]];
    if (options.length) clock = { x: wall(side) - side * 0.1, z: claim(side, options[Math.floor(rng() * options.length)]), rotY: facing(side) };
  }

  // ---- everything else
  const weights = depthKit ? Object.fromEntries(Object.entries(things).map(([name, { often }]) => [name, often])) : { ...(staff ? WEIGHTS[variation] : WEIGHTS[roomType] ?? WEIGHTS[variation] ?? WEIGHTS.usual) };
  if (race) delete weights.timeclock;
  if (variation === 'arches') delete weights.bookcase; // too wide between two walls
  let doorsSoFar = 0;
  const stands = []; // what each bay has been given, for the newer furniture (furnishings.js)
  for (const side of [-1, 1]) {
    for (const bay of [...free[side]].sort((a, b) => a - b)) {
      const stand = { side, bay, z: middles[bay], names: [] };
      stands.push(stand);
      if (rng() < 0.08) continue; // a bare wall now and then
      let name = pick(rng, weights);
      if (name === 'picture') name = PICTURES[Math.floor(rng() * PICTURES.length)];
      const info = things[name];
      const z = middles[bay];
      const add = (thing) => {
        const { piece = Boolean(depthKit), out = 0.1, half, deep, number, shift = 0 } = things[thing];
        stand.names.push(thing);
        const hangs = !deep;
        if (piece) put(thing, wall(side) - side * (hangs ? things[thing].out ?? (depthKit ? 0.1 : 0.02) : out), z, facing(side));
        else props.push({ kind: thing, x: wall(side) - side * (deep / 2 + 0.06), z: z - side * shift, rotY: facing(side) });
        if (deep) block(wall(side) - side * (deep / 2 + 0.04), z, deep / 2, half);
        if (number) numbers.push({ text: String(roomNum * 10 + (doorsSoFar += 1)), x: wall(side) - side * 0.29, y: 1.75, z, rotY: facing(side) });
      };
      add(name);
      if (info.above && rng() < 0.75) { const over = info.above[Math.floor(rng() * info.above.length)]; if (over && !(race && over === 'timeclock')) add(over); }
      // The same thing is less likely to come again in this room.
      const key = PICTURES.includes(name) ? 'picture' : name;
      if (weights[key]) weights[key] *= name.startsWith('guestdoor') || variation === 'gallery' ? 0.8 : 0.35;
    }
  }

  // ---- what lies about
  const rubble = roomType === 'dark' ? 3 : rng() < 0.3 ? 1 : 0;
  for (let i = 0; i < rubble; i++) put('debris', (rng() - 0.5) * (width - 4), -4 - rng() * (length - 8), rng() * Math.PI * 2);
  if (roomType === 'dark' && variation === 'corridor' && !depthKit && rng() < 0.6) {
    const side = rng() < 0.5 ? -1 : 1;
    const z = -length * (0.4 + rng() * 0.2);
    put('chandelier_fallen', side * 1.9, z + 0.68, 0);
    block(side * 1.9, z, 0.74, 0.68);
  }
  // The newer furniture, on the guest floor only: nothing new in the Cellars, nor on the Back Stairs, where one is chased.
  const furniture = depthKit || race ? [] : hallFurniture({ seed, roomNum, roomType, variation, width, length, entranceX, exitDoors, stands, colliders, wardrobes, dressers, spots: [lever, niche, clock] });
  return { placements, props, colliders, wardrobes, dressers, lamps, nooks, numbers, lever, niche, clock, hanging, runner, height, furniture };
}
