// In the Hotel the creatures do not come with the doors. Each of the regulars has a clock of its own: about every five minutes it
// tosses a coin, and on heads it comes as soon as the room suits it. Several may be about at once, but only one that rushes.
// The Cellars and the Back Stairs keep their visitors behind their doors (world/legacyRoomGeneration.js). Pure.

/** Who comes by the clock in the Hotel, and from which door on. */
export const REGULARS = { rush: { from: 4 }, ambush: { from: 12 }, eyes: { from: 5 }, screech: { from: 1 } };

/** These do not come into the Hotel on their own. An administrator can still call them, and most of them live below. */
export const NOT_IN_THE_HOTEL = new Set(['gloam', 'porter', 'linen', 'sitter', 'concierge', 'drizzle', 'runner', 'auditor', 'wakeup']);
export const staysAway = (kind, floor) => floor === 1 && NOT_IN_THE_HOTEL.has(kind);

/** Rooms with enough going on of their own: no visitor comes into them. */
export const UNVISITED = ['seek', 'library', 'dining', 'finale', 'lostproperty', 'longhall', 'backhall', 'timeoffice'];

/** Seconds, and the coin. `rest`: the pause after such a room, and between two that rush. `bells`: what the servants' bells take off. */
export const VISITS = { every: 300, spread: 60, chance: 0.5, most: 0.9, rest: 20, bells: 120, soonest: 15 };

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
