// In the Hotel the creatures do not come with the doors. Each has a clock of its own: about every five minutes it tosses a coin,
// and on heads it comes as soon as the room suits it. Several may be about at once, but only one that rushes.
// The Cellars and the Back Stairs keep their visitors behind their doors (world/legacyRoomGeneration.js). Pure.

/** Who comes by the clock in the Hotel, and from which door on. The Drizzle, the Night Auditor and the Wake-Up Call also keep their hours (world/newcomers.js). */
export const REGULARS = {
  rush: { from: 4 }, ambush: { from: 12 }, eyes: { from: 5 }, screech: { from: 1 },
  gloam: { from: 8 }, porter: { from: 14 }, linen: { from: 22 }, sitter: { from: 30 },
  drizzle: { from: 10 }, auditor: { from: 51 }, wakeup: { from: 59 },
};

/** Never both at once: Gloam is only walked through with a light, and Linen drops on whoever holds one. */
export const NEVER_TOGETHER = [['gloam', 'linen']];

/** Rooms with enough going on of their own: no visitor comes into them. */
export const UNVISITED = ['seek', 'library', 'dining', 'finale', 'lostproperty', 'longhall', 'backhall', 'timeoffice', 'keyrun', 'keyoffice'];

/**
 * Seconds, and the coin. `rest`: the pause after such a room, and between two that rush. `apart`: between any two arrivals, so that
 * each warning is heard. `idle`: a lone player who has not stirred for so long is left alone. `bells`: what the servants' bells take off.
 */
export const VISITS = { every: 300, spread: 60, chance: 0.5, most: 0.9, rest: 20, apart: 8, idle: 30, bells: 120, soonest: 15 };

const wait = (random) => VISITS.every + (random() * 2 - 1) * VISITS.spread;

/** A clock for every regular. `saved` is what a saved run remembers; anything odd in it starts that clock again. */
export function createClocks(saved = null, random = Math.random) {
  return Object.fromEntries(Object.keys(REGULARS).map((kind) => {
    const { left, due } = saved?.[kind] ?? {};
    const kept = Number.isFinite(left) && left >= 0 && left <= VISITS.every + VISITS.spread;
    return [kind, kept ? { left, due: due === true } : { left: wait(random), due: false }];
  }));
}

/** The coin as the difficulty, the house rules and every Night Lamp bend it: half and half on Normal. */
export const visitChance = (factor = 1, lamps = 0) => Math.min(VISITS.most, VISITS.chance * factor + lamps);

export function tickClocks(clocks, seconds, chance = VISITS.chance, random = Math.random) {
  for (const clock of Object.values(clocks)) {
    clock.left -= seconds;
    if (clock.left > 0) continue;
    clock.left = wait(random);
    if (random() < chance) clock.due = true;
  }
}

/** The servants' bells: everybody tosses sooner. */
export function hurryClocks(clocks) {
  for (const clock of Object.values(clocks ?? {})) clock.left = Math.min(clock.left, Math.max(VISITS.soonest, clock.left - VISITS.bells));
}
