// Lightning and failing lamps. Both stay under three flashes a second, which is safe for players with epilepsy.
/** How bright the sky is lit by lightning, from 0 to 1: one soft flash about every quarter of a minute, never a flicker. */
export function lightning(time) {
  const since = (time + 6) % 16;
  return since < 0.12 ? since / 0.12 : Math.max(0, 1 - (since - 0.12) / 0.9);
}

/** A failing lamp: long dark or bright spells and at most two or three changes a second, which is safe for everyone's eyes. */
export function sparking(time, seed = 0) {
  const step = Math.floor(time * 2.5 + seed);
  const chance = Math.abs(Math.sin(step * 12.9898 + seed * 78.233) * 43758.5453) % 1;
  return chance < 0.35 ? 0.15 : chance < 0.5 ? 1.5 : 1;
}
