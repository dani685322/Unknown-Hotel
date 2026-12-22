// Steam that blows across the passages of the Waterworks and the Engine Floor. Wait until it stops, or crouch under it. Pure rules.

/** often: in how many halls. Times in seconds: it hisses for `warns`, blows for `blows` and rests for `rests`. deep: how thick the jet is along the hall. */
export const STEAM = { often: 0.42, warns: 0.55, blows: 1.9, rests: 1.9, deep: 0.55, damage: 9, again: 1.3, height: 1.35 };
const ROUND = STEAM.warns + STEAM.blows + STEAM.rests;

/** What a jet does at `time`: 'rests', 'warns' or 'blows', and how strong it is (0 to 1). `phase` moves its round against the others. */
export function steamAt(time, phase = 0) {
  const at = (((time + phase) % ROUND) + ROUND) % ROUND;
  if (at < STEAM.warns) return { mode: 'warns', strength: 0.18 * (at / STEAM.warns) };
  const blowing = at - STEAM.warns;
  if (blowing < STEAM.blows) return { mode: 'blows', strength: Math.min(1, blowing / 0.16, (STEAM.blows - blowing) / 0.3) };
  return { mode: 'rests', strength: 0 };
}

/**
 * Where the pipes are leaking in a hall, in room coordinates: at borders between two bays, never near a door or beside a wall that crosses the hall.
 * `side` is the wall the steam comes from. The same `rng` gives everybody the same places.
 */
export function steamSpots({ length, bay = 3.25, colliders = [] }, rng) {
  if (rng() > STEAM.often) return [];
  const borders = [];
  for (let z = -bay * 2; z > -length + bay * 1.5; z -= bay) if (!colliders.some((c) => z > c.minZ - 0.9 && z < c.maxZ + 0.9 && (c.maxX - c.minX > 1.4))) borders.push(z);
  const count = Math.min(borders.length, rng() < 0.4 ? 2 : 1);
  const spots = [];
  for (let i = 0; i < count; i++) {
    const [z] = borders.splice(Math.floor(rng() * borders.length), 1);
    if (spots.every((other) => Math.abs(other.z - z) > bay * 1.4)) spots.push({ z, side: rng() < 0.5 ? -1 : 1, phase: rng() * ROUND });
  }
  return spots;
}

/** Whether somebody at `z` is burnt by a jet: not when it rests, not when they crouch under it. */
export const steamBurns = (jet, { z, crouching }, { mode, strength }) => mode === 'blows' && strength > 0.5 && !crouching && Math.abs(z - jet.z) < STEAM.deep;
