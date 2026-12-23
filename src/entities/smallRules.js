// The small residents of Unknown Halls. Pure rules, one step at a time, no page and no picture.
//   the Latchling  hangs on your keys and pinches while you walk: stand still, and it slides off with a coin
//   Thimble        hops out of a drawer with some of your gold and ticks in the far corner: catch him, and he pays you back double
//   the Lodger     lives in the wardrobes and wants rent: pay, or he holds the door open for you
//   the Miscount   makes a second door beside the right one, but the wrong way round: walk through, and you are back at the entrance
// Each of them has to do with one player alone, so nothing here is sent to a party.
import { measureRoute, placeAlong } from './chase.js';

const purse = (gold) => Math.max(0, Math.floor(Number(gold) || 0));

// ---------------------------------------------------------------- the Latchling
export const LATCHLING = {
  still: 1.2, // seconds of standing still until it lets go
  slow: 0.4, // metres per second: slower than this counts as standing still
  every: 2, damage: 8, pinches: 4, // seconds of walking from pinch to pinch, what one costs, and after how many it has had enough
  keeps: 3, // gold
};

export const createLatchling = () => ({ mode: 'hangs', still: 0, walked: 0, pinched: 0 });

/**
 * One step. `speed` is how fast the player really moves. `danger` is true while something big is about: then it holds its breath too,
 * because nobody can stand still and get out of the way at once.
 * Returns 'pinches', 'leaves' (it takes latchlingFee) or 'drops' (it has pinched enough and takes nothing), or null.
 */
export function stepLatchling(state, dt, { speed, danger = false }) {
  if (state.mode === 'gone') return null;
  if (speed <= LATCHLING.slow) {
    state.still += dt;
    if (state.still < LATCHLING.still) return null;
    state.mode = 'gone';
    return 'leaves';
  }
  state.still = 0;
  if (danger) return null;
  state.walked += dt; // only steps count: whoever has just stopped is not pinched any more
  if (state.pinched >= LATCHLING.pinches) { state.mode = 'gone'; return 'drops'; }
  if (state.walked < LATCHLING.every) return null;
  state.walked -= LATCHLING.every;
  state.pinched += 1;
  return 'pinches';
}

/** The coins it keeps: never more than there are. */
export const latchlingFee = (gold) => Math.min(LATCHLING.keeps, purse(gold));

// ---------------------------------------------------------------- Thimble
export const THIMBLE = {
  borrows: 5, thanks: 5, // gold he takes, and what he adds when he has to give it back
  hops: 0.45, slips: 0.6, // seconds of his hop, and how long after it nobody can get hold of him
  speed: 7.2, // metres per second: quicker than a walk, slower than a sprint
  ticks: 12, reach: 1.7, // seconds in his corner, and how near you have to be
};

/**
 * His way: from the drawer to the wall and along it to the far end of the hall. He stops in the first place there with free floor
 * round it, from the corner toward the door, so that you can always get at him. He is so small that he runs under the furniture.
 */
export function thimbleWay(from, { originZ, endZ, width }, colliders = []) {
  const side = from.x < 0 ? -1 : 1;
  const back = originZ - from.z > from.z - endZ; // whichever end is farther from the drawer
  const z = back ? originZ - 1.2 : endZ + 1.2;
  const free = (x) => !colliders.some((box) => x + 0.5 > box.minX && x - 0.5 < box.maxX && z + 0.5 > box.minZ && z - 0.5 < box.maxZ);
  const corner = width / 2 - 1.2;
  let x = side * corner;
  for (let step = 0; step <= corner * 2; step += 0.3) if (free(side * (corner - step))) { x = side * (corner - step); break; }
  const edge = side * (width / 2 - 0.35);
  return measureRoute([{ x: from.x, z: from.z }, { x: edge, z: from.z }, { x: edge, z }, { x, z }]);
}

/** He takes what there is, up to five. */
export const createThimble = (way, gold) => ({ mode: 'hops', time: 0, along: 0, way, took: Math.min(THIMBLE.borrows, purse(gold)), at: placeAlong(way, 0) });

/** One step. Returns 'runs', 'ticks' or 'gone' (with the gold) when it happens, or null. */
export function stepThimble(state, dt) {
  if (state.mode === 'gone' || state.mode === 'caught') return null;
  state.time += dt;
  if (state.mode === 'hops') {
    if (state.time < THIMBLE.hops) return null;
    Object.assign(state, { mode: 'runs', time: 0 });
    return 'runs';
  }
  if (state.mode === 'runs') {
    state.along = Math.min(state.way.total, state.along + THIMBLE.speed * dt);
    state.at = placeAlong(state.way, state.along);
    if (state.along < state.way.total) return null;
    Object.assign(state, { mode: 'ticks', time: 0 });
    return 'ticks';
  }
  if (state.time < THIMBLE.ticks) return null;
  state.mode = 'gone';
  return 'gone';
}

/** Whether E would catch him from here. */
export const canCatch = ({ mode, time, at }, { x, z }) => (mode === 'ticks' || (mode === 'runs' && time >= THIMBLE.slips)) && Math.hypot(x - at.x, z - at.z) <= THIMBLE.reach;

/** Catches him. Returns the gold he gives you, or 0 if he is out of reach. */
export function catchThimble(state, player) {
  if (!canCatch(state, player)) return 0;
  state.mode = 'caught';
  return state.took + THIMBLE.thanks;
}

// ---------------------------------------------------------------- the Lodger
export const LODGER = {
  knocks: 6, opens: 10, // seconds of quiet until he knocks, and when he opens the door if nobody has paid
  rent: [2, 4, 8], // gold, each time for another six seconds of quiet. After that the wardrobe is not for hire any more
  calm: 1.5, // seconds of quiet he leaves you at least after a danger has passed
};

/** One for the whole run: he remembers what was paid in which wardrobe. */
export const createLodger = () => ({ wardrobe: null, time: 0, asks: false, paid: {} });

/** `name` is any name that belongs to this one wardrobe, such as '12:1'. */
export const enterWardrobe = (state, name) => { Object.assign(state, { wardrobe: String(name), time: 0, asks: false }); };
export const leaveWardrobe = (state) => { Object.assign(state, { wardrobe: null, time: 0, asks: false }); };

/** What the next six seconds cost, or null if he does not let this wardrobe any more. */
export const rentOf = ({ wardrobe, paid }) => LODGER.rent[paid[wardrobe] ?? 0] ?? null;

/**
 * One step while you are in a wardrobe. `danger` is true from the first warning of the Rosace, Clatter, the Girandole or Gloam until they are gone:
 * then he keeps as still as you do, so hiding from them is safe to the end.
 * Returns 'knocks', 'waits' (he takes his glove back because of a danger) or 'opens' when it happens, or null.
 */
export function stepLodger(state, dt, { danger = false } = {}) {
  if (state.wardrobe === null) return null;
  if (danger) {
    const asked = state.asks;
    state.asks = false;
    state.time = Math.min(state.time + dt, LODGER.knocks - LODGER.calm);
    return asked ? 'waits' : null;
  }
  state.time += dt;
  if (!state.asks && state.time >= LODGER.knocks) {
    state.asks = true;
    state.time = LODGER.knocks; // a long step must not eat the time you have for paying
    return 'knocks';
  }
  if (!state.asks || state.time < LODGER.opens) return null;
  leaveWardrobe(state);
  return 'opens';
}

/** Q in a wardrobe. Returns { paid, why }: the gold it cost, or 0 and 'early', 'full' or 'poor'. */
export function payRent(state, gold) {
  if (state.wardrobe === null || !state.asks) return { paid: 0, why: 'early' };
  const price = rentOf(state);
  if (price === null) return { paid: 0, why: 'full' };
  if (purse(gold) < price) return { paid: 0, why: 'poor' };
  state.paid[state.wardrobe] = (state.paid[state.wardrobe] ?? 0) + 1;
  Object.assign(state, { time: 0, asks: false });
  return { paid: price, why: null };
}

// ---------------------------------------------------------------- the Miscount
/** What it takes for writing you down once more, and the seconds of its scene: the door swings open, you walk in, it is dark, and you come in by the entrance. */
export const MISCOUNT = { costs: 10, opens: 0.45, walks: 0.3, dark: 0.75, there: 1.2, light: 1.4, ends: 1.95 };
/** The gold it takes: never more than there is. */
export const miscountFee = (gold) => Math.min(MISCOUNT.costs, purse(gold));

const unit = (value) => Math.max(0, Math.min(1, value));
/**
 * How things stand after `time` seconds: how far the door is open, how far you have walked through it, how dark it is, and how far you
 * have come in by the entrance, each from 0 to 1. You change places while it is quite dark. It is written into `now`, so that no frame has to make a new one.
 */
export function miscountAt(time, now = {}) {
  const { opens, walks, dark, there, light, ends } = MISCOUNT;
  now.before = time < there;
  now.door = now.before ? unit(time / opens) : 0;
  now.through = unit((time - walks) / (there - walks));
  now.dark = time < light ? unit((time - dark) / (there - dark - 0.05)) : 1 - unit((time - light) / (ends - light));
  now.inside = unit((time - there) / (ends - there));
  now.over = time >= ends;
  return now;
}

/** What players read. */
export const SMALL_WORDS = {
  latchling: {
    warning: 'Something hangs on your keys. Stand still!',
    leaves: (coins) => (coins > 1 ? `The Latchling lets go. It has kept ${coins} coins.` : coins === 1 ? 'The Latchling lets go. It has kept a coin.' : 'The Latchling lets go. It has looked for a coin and found none.'),
    drops: 'The Latchling has had enough and drops off.',
    tip: 'When your keys jingle by themselves, stand still for a moment.',
  },
  thimble: {
    warning: (took) => (took > 0 ? `Thimble! He has borrowed ${took} gold for a button.` : 'Thimble! He wanted to borrow gold for a button, but you have none.'),
    caught: (gold) => `Caught. He gives you ${gold} gold and an apologetic look.`,
    gone: 'The ticking has stopped. Thimble is gone, and so is the gold.',
    prompt: 'Catch Thimble',
  },
  lodger: {
    knocks: (price) => (price === null ? 'Three knocks behind the coats. The Lodger needs his wardrobe back now.' : `Three knocks behind the coats. The Lodger would like his rent [Q]: ${price} gold.`),
    paid: 'The glove closes round the coins. It is quiet again.',
    poor: 'You do not have enough gold for the rent.',
    opens: '“No rent, no room.” The Lodger holds the door open for you.',
    full: '“My room again, please.” The Lodger holds the door open for you.',
  },
  miscount: {
    again: (gold) => `“Counted twice.” The Miscount has written you down again.${gold > 0 ? ` That costs ${gold} gold.` : ''}`,
    tip: 'The Miscount never knows which side the handle belongs on.',
  },
};
