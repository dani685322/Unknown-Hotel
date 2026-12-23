// How somebody comes at you when they have reached you: at once, in one leap. Without the game, so that tests can check it.
const LEAPS = 0.2; // seconds

/** So long you see it. The end page waits for it. */
export const SCARE_SECONDS = 0.85;
/** At `time` seconds: how many times further away than at the end it is. */
export const comesTo = (time) => 3.2 - 2.2 * (1 - (1 - Math.min(1, time / LEAPS)) ** 3);
/** How much it trembles, less and less. */
export const joltOf = (time) => 0.05 * Math.max(0, 1 - time / SCARE_SECONDS);
