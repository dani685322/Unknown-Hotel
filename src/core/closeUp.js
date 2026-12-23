// The rules behind climbing into a wardrobe and searching a drawer. Pure numbers, so they can be tested.
import { doorName } from '../world/floors.js';

const clamp = (value) => Math.max(0, Math.min(1, value));
const ease = (value) => { const t = clamp(value); return t * t * (3 - 2 * t); };

export const CLOSET_IN_SECONDS = 0.95;
export const CLOSET_OUT_SECONDS = 0.6;
/** Doors open up to 105 degrees. Hidden, they stay open by a hand's width to peek through. */
export const DOOR_ANGLE = (105 * Math.PI) / 180;
export const PEEK = 0.19;

/** Climbing in: how far the doors are open, how far inside you are and how far you have turned round, each from 0 to 1. */
export const climbIn = (time) => {
  const p = clamp(time / CLOSET_IN_SECONDS);
  const doors = p < 0.7 ? ease(p / 0.3) : 1 - ease((p - 0.7) / 0.3) * (1 - PEEK);
  return { doors, inside: ease((p - 0.18) / 0.47), turned: ease((p - 0.3) / 0.45), done: p >= 1 };
};

/** Climbing out again: you already face the room. */
export const climbOut = (time) => {
  const p = clamp(time / CLOSET_OUT_SECONDS);
  const doors = p < 0.7 ? PEEK + ease(p / 0.35) * (1 - PEEK) : 1 - ease((p - 0.7) / 0.3);
  return { doors, inside: 1 - ease((p - 0.22) / 0.5), turned: 1, done: p >= 1 };
};

/** Where you stand in front of a wardrobe and where your eyes are inside it. `rotY` is the way its front faces. */
export function closetSpots({ x, z, rotY }) {
  const dx = Math.sin(rotY);
  const dz = Math.cos(rotY);
  return {
    front: { x: x + dx * 1.3, z: z + dz * 1.3 },
    eyes: { x: x - dx * 0.12, y: 1.58, z: z - dz * 0.12 },
    yaw: Math.atan2(-dx, -dz), // looking out
  };
}

/** The shortest way from one direction to another. */
export const turnBetween = (from, to, share) => from + Math.atan2(Math.sin(to - from), Math.cos(to - from)) * share;

// ---------------------------------------------------------------- drawers
/** The four drawers of a dresser: the part that slides, and where its front is (x right, y up, seen from the front). */
export const DRAWERS = [
  { part: 'drawerTop', x: 0, y: 1.0, wide: true },
  { part: 'drawerLeft', x: -0.5, y: 0.71, wide: false },
  { part: 'drawerRight', x: 0.5, y: 0.71, wide: false },
  { part: 'drawerBottom', x: 0, y: 0.42, wide: true },
];
export const DRAWER_SLIDE = 0.42;

// The chance of each find in one drawer. Two dressers have eight drawers, so a room gives about two or three finds.
// The receipt stands last, so that only drawers that were empty can hold one: every older find stays exactly where it was.
const FINDS = [['spider', 0.03], ['crucifix', 0.009], ['lockpicks', 0.03], ['vitamins', 0.038], ['bandage', 0.05], ['battery', 0.06], ['coins_large', 0.05], ['coins_small', 0.18], ['receipt', 0.01]];
const JUNK = ['letter', 'letters', 'pencil', 'watch', 'comb', 'thread', 'photo', 'glove', 'matches'];

function rollFind(rng) {
  let roll = rng();
  for (const [kind, chance] of FINDS) {
    if (roll < chance) {
      if (kind === 'coins_small') return { kind, gold: 2 + Math.floor(rng() * 5) };
      if (kind === 'coins_large') return { kind, gold: 12 + Math.floor(rng() * 13) };
      return { kind };
    }
    roll -= chance;
  }
  return null;
}

/**
 * What lies in the four drawers of one dresser. The same `rng` gives the same drawers to every player of a run.
 * `keyDoor` puts the key to that door into one of them, or null for no key.
 */
export function fillDrawers(rng, keyDoor = null) {
  const keyDrawer = keyDoor === null ? -1 : Math.floor(rng() * DRAWERS.length);
  return DRAWERS.map(({ wide }, index) => {
    const find = index === keyDrawer ? { kind: 'roomkey', door: keyDoor } : rollFind(rng);
    const spots = wide ? [-0.62, -0.3, 0.3, 0.62] : [-0.24, 0.24];
    const junk = [];
    const left = [...JUNK];
    for (const x of spots) {
      if (rng() > 0.55) continue;
      junk.push({ kind: left.splice(Math.floor(rng() * left.length), 1)[0], x, z: (rng() - 0.5) * 0.24, turn: (rng() - 0.5) * 2.4 });
    }
    return { find, junk };
  });
}

/** How a find is named on the screen before you take it. */
export function findLabel(find, seed = 0) {
  switch (find?.kind) {
    case 'roomkey': return `Key to Door ${doorName(find.door, seed)}`;
    case 'coins_small': case 'coins_large': return `${find.gold} gold`;
    case 'lockpicks': return 'Pass key';
    case 'vitamins': return 'Night coffee';
    case 'bandage': return 'Bandage';
    case 'battery': return 'Lamp battery';
    case 'crucifix': return 'Do Not Disturb sign';
    case 'receipt': return 'Paid receipt';
    default: return find?.name ?? ''; // a lost thing brings its own
  }
}

/**
 * What E would use: the thing you look at, among those within reach. Things close together, such as drawers,
 * are told apart by the direction of your eyes; a door or wardrobe right beside you still counts without looking straight at it.
 * `front` ({ x, z }) says to which side a thing on a shelf faces: nobody reaches it through the bookcase from behind.
 */
export function chooseTarget(eyes, look, items, reach = 3.25) {
  let best = null;
  let lowest = Infinity;
  for (const item of items) {
    if (item.done) continue;
    const dx = item.worldPos.x - eyes.x;
    const dy = item.worldPos.y - eyes.y;
    const dz = item.worldPos.z - eyes.z;
    const away = Math.hypot(dx, dy, dz);
    if (away > (item.reach ?? reach)) continue;
    const angle = Math.acos(Math.max(-1, Math.min(1, (dx * look.x + dy * look.y + dz * look.z) / (away || 1))));
    if (item.near && angle > 0.9) continue; // small things must be looked at
    if (item.front && dx * item.front.x + dz * item.front.z > -0.15) continue;
    const score = away * 0.5 + angle * 2.4;
    if (score < lowest) { lowest = score; best = item; }
  }
  return best;
}
