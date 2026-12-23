// The newer furniture (blender/furniture_more.py: a roll-top desk, a hat stand, a gramophone, a cabinet of small things,
// a card table, a chair turned to the wall, a folding mirror and a tea trolley) and where it stands. In the halls against a
// bare stretch of wall or under a picture, in the big rooms at places chosen by hand. It is kept apart from the floor plans,
// so that the buildings are the ones saved runs know: nothing else moves. Pure, so that the tests can walk round it.
import { createSeededRng } from './legacyRoomGeneration.js';

/** The foot of each piece as it is modelled, [minX, maxX, minZ, maxZ] in metres with its front toward +z, and how high it is. */
export const FURNITURE = {
  rolldesk: { foot: [-0.64, 0.64, -0.37, 0.36], high: 1.23 },
  hatstand: { foot: [-0.26, 0.35, -0.26, 0.37], high: 1.95 },
  gramophone: { foot: [-0.38, 0.34, -0.22, 0.39], high: 1.65 },
  curiocase: { foot: [-0.5, 0.5, -0.2, 0.23], high: 1.8 },
  cardtable: { foot: [-0.42, 0.45, -0.97, 0.98], high: 1.0, long: true }, // with its two chairs: longest from front to back
  turnedchair: { foot: [-0.34, 0.45, -0.44, 0.49], high: 1.45 },
  foldingmirror: { foot: [-0.75, 0.75, -0.08, 0.24], high: 1.93 },
  teatrolley: { foot: [-0.48, 0.41, -0.24, 0.24], high: 0.9 },
};

const round = (value) => Math.round(value * 1000) / 1000;
/** A box turned by rotY and set down at x, z, as the game's colliders are. */
function turnedBox(minX, maxX, minZ, maxZ, x, z, rotY) {
  const cos = Math.cos(rotY);
  const sin = Math.sin(rotY);
  const corners = [[minX, minZ], [maxX, minZ], [minX, maxZ], [maxX, maxZ]];
  const xs = corners.map(([a, b]) => x + a * cos + b * sin);
  const zs = corners.map(([a, b]) => z - a * sin + b * cos);
  return { minX: round(Math.min(...xs)), maxX: round(Math.max(...xs)), minZ: round(Math.min(...zs)), maxZ: round(Math.max(...zs)) };
}
/** What a piece at { piece, x, z, rotY } blocks. */
export const footOf = ({ piece, x, z, rotY = 0 }) => turnedBox(...FURNITURE[piece].foot, x, z, rotY);

// ---------------------------------------------------------------- the halls
/** What may hang over a piece, and how high its lowest edge is. A bay with anything else in it is left alone. */
const HANGS = { picture_a: 1.9, picture_b: 1.8, picture_c: 2, picture_d: 1.88, mirror: 1.4, wall_clock: 1.87 };
const USUAL = { hatstand: 4, teatrolley: 3, rolldesk: 2, turnedchair: 1, curiocase: 1, foldingmirror: 1, gramophone: 1 };
/** Per shape of hall (world/hallShapes.js): how often something stands there, how many pieces, and which of them, by weight. */
const HALLS = {
  corridor: { chance: 0.6, many: [1, 1], of: USUAL },
  narrow: { chance: 0.5, many: [1, 1], of: USUAL },
  arches: { chance: 0.6, many: [1, 1], of: USUAL },
  screens: { chance: 0.6, many: [1, 1], of: USUAL },
  columns: { chance: 0.7, many: [1, 1], of: USUAL },
  salon: { chance: 1, many: [2, 3], of: { cardtable: 3, gramophone: 3, curiocase: 2, foldingmirror: 2, teatrolley: 2, turnedchair: 1, rolldesk: 1 } },
  gallery: { chance: 1, many: [1, 2], of: { curiocase: 5, turnedchair: 2, gramophone: 1, foldingmirror: 1, rolldesk: 1 } },
  alcove: { chance: 1, many: [1, 2], of: { turnedchair: 3, gramophone: 2, teatrolley: 2, rolldesk: 2 } },
  service: { chance: 0.5, many: [1, 1], of: { teatrolley: 1 } },
};
const IN_THE_DARK = { turnedchair: 2, foldingmirror: 2, hatstand: 2 };
const GAP = 0.1; // from the wall to the back of a piece: the wainscot stands that far out

const overlap = (a, b, air = 0.05) => a.maxX + air > b.minX && a.minX - air < b.maxX && a.maxZ + air > b.minZ && a.minZ - air < b.maxZ;

/**
 * What stands in one hall: [{ piece, x, z, rotY }] in room coordinates, the same for everybody in a run. `stands` are the
 * bays of the side walls and what hallway.js has put into them; `spots` the lever, the niche and the clock.
 */
export function hallFurniture({ seed, roomNum, roomType, variation, width, length, entranceX, exitDoors, stands, colliders, wardrobes, dressers, spots }) {
  const rule = HALLS[variation];
  if (!rule) return [];
  const rng = createSeededRng((((seed ^ 0x5b1e7a93) >>> 0) + roomNum * 40503) >>> 0);
  if (rng() >= rule.chance) return [];
  const [least, most] = rule.many;
  const wanted = least + Math.floor(rng() * (most - least + 1));
  const weights = roomType === 'dark' ? IN_THE_DARK : rule.of;
  const half = width / 2;
  // Never before a wardrobe or a dresser, a door, the lever or the niche, nor where the Sitter's picture hangs.
  const taken = [
    ...colliders,
    ...wardrobes.map((at) => turnedBox(-1.02, 1.02, -0.72, 1.95, at.x, at.z, at.rotY)),
    ...dressers.map((at) => turnedBox(-1.2, 1.2, -0.6, 1.55, at.x, at.z, at.rotY)),
    ...spots.filter(Boolean).map((at) => turnedBox(-0.8, 0.8, -0.3, 1.5, at.x, at.z, at.rotY)),
    { minX: entranceX - 2, maxX: entranceX + 2, minZ: -3.2, maxZ: 0 },
    ...exitDoors.map((x) => ({ minX: x - 2, maxX: x + 2, minZ: -length, maxZ: -length + 3.2 })),
    { minX: (exitDoors.length > 1 ? 0 : 3.4) - 1.3, maxX: (exitDoors.length > 1 ? 0 : 3.4) + 1.3, minZ: -length, maxZ: -length + 2.6 },
  ];
  /** Clear of the straight way from door to door, on both sides of it. */
  const offTheWay = (box) => exitDoors.every((exitX) => [box.minZ, box.maxZ].every((z) => {
    const lane = entranceX + (exitX - entranceX) * Math.min(1, Math.max(0, -z / length));
    return box.minX - lane > 1.4 || lane - box.maxX > 1.4;
  }));
  const fits = (box) => box.minX >= -half + 0.02 && box.maxX <= half - 0.02 && box.minZ >= -length && box.maxZ <= 0 && offTheWay(box) && !taken.some((other) => overlap(box, other));

  const chosen = [];
  const names = Object.keys(weights);
  /** Tries the pieces in the order of a weighted draw until one fits there. */
  const stand = (place, high = Infinity) => {
    const left = names.filter((piece) => FURNITURE[piece].high < high && !chosen.some((one) => one.piece === piece));
    while (left.length) {
      let roll = rng() * left.reduce((sum, piece) => sum + weights[piece], 0);
      const at = Math.max(0, left.findIndex((piece) => (roll -= weights[piece]) <= 0));
      const [piece] = left.splice(at, 1);
      const spot = place(piece);
      const box = footOf(spot);
      if (!fits(box)) continue;
      chosen.push(spot);
      taken.push(box);
      return true;
    }
    return false;
  };

  const last = Math.max(0, ...stands.map(({ bay }) => bay));
  const free = stands.filter(({ bay, names: there }) => bay > 0 && bay < last && there.every((name) => Object.hasOwn(HANGS, name)));
  for (let i = free.length - 1; i > 0; i--) { const j = Math.floor(rng() * (i + 1)); [free[i], free[j]] = [free[j], free[i]]; }
  for (const { side, z, names: there } of free) {
    if (chosen.length >= wanted) break;
    stand((piece) => {
      const rotY = FURNITURE[piece].long ? (rng() < 0.5 ? 0 : Math.PI) : (-side * Math.PI) / 2;
      const box = footOf({ piece, x: 0, z: 0, rotY });
      return { piece, x: round(side > 0 ? half - GAP - box.maxX : -half + GAP - box.minX), z: round(z), rotY };
    }, Math.min(Infinity, ...there.map((name) => HANGS[name])));
  }
  // A sitting room is wide enough for something in the corners of its end walls as well.
  if (variation === 'salon') {
    for (const [far, side] of [[true, -1], [true, 1], [false, -1], [false, 1]]) {
      if (chosen.length >= wanted) break;
      stand((piece) => {
        const rotY = FURNITURE[piece].long ? Math.PI / 2 : far ? 0 : Math.PI;
        const box = footOf({ piece, x: 0, z: 0, rotY });
        return { piece, x: round(side > 0 ? half - 0.3 - box.maxX : -half + 0.3 - box.minX), z: round(far ? -length + GAP - box.minZ : -GAP - box.maxZ), rotY };
      });
    }
  }
  return chosen;
}

// ---------------------------------------------------------------- the big rooms
const [RIGHT, LEFT, BACK] = [-Math.PI / 2, Math.PI / 2, Math.PI]; // turned away from the right wall, the left one and the wall behind you
/** At these places of the floor plans, clear of everything that is walked past there. Room coordinates. */
export const ROOM_FURNITURE = {
  lobby: [
    { piece: 'hatstand', x: -4.1, z: -0.62, rotY: BACK },
    { piece: 'curiocase', x: -6.6, z: -0.56, rotY: BACK },
    { piece: 'teatrolley', x: 5.2, z: -0.6, rotY: BACK },
    { piece: 'gramophone', x: 11.42, z: -3.6, rotY: RIGHT },
    { piece: 'rolldesk', x: -11.29, z: -4.2, rotY: LEFT },
  ],
  lostproperty: [
    { piece: 'gramophone', x: -4.7, z: -11.9, rotY: 0.77 }, // turned to the armchairs by the stove
    { piece: 'curiocase', x: 6.1, z: -17.45, rotY: 0 },
    { piece: 'turnedchair', x: -7.2, z: -4, rotY: LEFT },
  ],
  library: [
    { piece: 'gramophone', x: -15.6, z: -0.9, rotY: BACK },
    { piece: 'curiocase', x: 15.6, z: -0.56, rotY: BACK },
    { piece: 'turnedchair', x: -15.6, z: -45, rotY: 0 },
    { piece: 'rolldesk', x: 15.2, z: -45.1, rotY: 0 },
  ],
  ballroom: [
    { piece: 'foldingmirror', x: 12.3, z: -3.6, rotY: RIGHT },
    { piece: 'gramophone', x: -12.2, z: -12.3, rotY: LEFT },
    { piece: 'cardtable', x: 11.95, z: -19.5, rotY: 0 },
    { piece: 'teatrolley', x: -12.2, z: -23, rotY: LEFT },
    { piece: 'turnedchair', x: -12, z: -31.6, rotY: LEFT },
  ],
  theatre: [
    { piece: 'foldingmirror', x: -6, z: -0.44, rotY: BACK }, // a dressing mirror behind the stage
    { piece: 'gramophone', x: 10.6, z: -2.6, rotY: RIGHT },
    { piece: 'turnedchair', x: -11.2, z: -24.6, rotY: LEFT },
  ],
  dining: [
    { piece: 'teatrolley', x: -11.38, z: -4, rotY: LEFT },
    { piece: 'hatstand', x: 4, z: -0.66, rotY: BACK },
  ],
  bedrooms: [
    { piece: 'foldingmirror', x: 4.5, z: -0.48, rotY: BACK },
    { piece: 'turnedchair', x: -7.2, z: -13.2, rotY: LEFT },
  ],
  bath: [
    { piece: 'foldingmirror', x: 3.9, z: -0.46, rotY: BACK },
    { piece: 'teatrolley', x: -4.6, z: -31.25, rotY: 0 },
  ],
  kitchen: [{ piece: 'teatrolley', x: 3.2, z: -27.4, rotY: 0 }],
  // On the ledge along the doors of the Long Corridor, where nobody walks, each under a picture (y: the ledge).
  longhall: [
    { piece: 'teatrolley', x: 3.42, y: 0.17, z: -15.87, rotY: RIGHT },
    { piece: 'turnedchair', x: -3.15, y: 0.16, z: -34.27, rotY: LEFT },
    { piece: 'rolldesk', x: -3.22, y: 0.16, z: -51.91, rotY: LEFT },
  ],
  timeoffice: [
    { piece: 'rolldesk', x: 4.5, z: -1.6, rotY: RIGHT },
    { piece: 'hatstand', x: -4.45, z: -9.4, rotY: 0.7 },
  ],
  backhall: [{ piece: 'hatstand', x: -4.4, z: -0.45, rotY: BACK }],
};

/** A floor plan of world/setRooms.js with its furniture: solid like the rest of the room. */
export const furnished = (plan, room) => {
  const furniture = ROOM_FURNITURE[room] ?? [];
  return furniture.length ? { ...plan, furniture, colliders: [...plan.colliders, ...furniture.map(footOf)] } : plan;
};
