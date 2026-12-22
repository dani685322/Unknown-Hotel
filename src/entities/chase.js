// How Seek hunts along a winding hall. Pure geometry and numbers, so that the chase can be checked without playing it.
// A route is a list of { x, z } points from the entrance to the exit; `along` is a distance in metres on it.

/** Adds up the distances, once per chase. */
export function measureRoute(points) {
  let total = 0;
  const marks = points.map((point, i) => {
    if (i) total += Math.hypot(point.x - points[i - 1].x, point.z - points[i - 1].z);
    return { x: point.x, z: point.z, along: total };
  });
  return { marks, total };
}

/** The place at a distance along the route. */
export function placeAlong({ marks, total }, along) {
  const at = Math.max(0, Math.min(total, along));
  const next = Math.max(1, marks.findIndex((mark) => mark.along >= at));
  const [a, b] = [marks[next - 1], marks[next]];
  const share = b.along > a.along ? (at - a.along) / (b.along - a.along) : 0;
  return { x: a.x + (b.x - a.x) * share, z: a.z + (b.z - a.z) * share };
}

/**
 * How far along the route a player is. Only looks near where they were a moment ago (`last`),
 * because the hall doubles back and another stretch of it may be just behind the wall.
 */
export function distanceAlong({ marks }, point, last = null, reach = 12) {
  let best = last ?? 0;
  let nearest = Infinity;
  for (let i = 1; i < marks.length; i++) {
    const [a, b] = [marks[i - 1], marks[i]];
    if (last !== null && (b.along < last - reach || a.along > last + reach)) continue;
    const dx = b.x - a.x;
    const dz = b.z - a.z;
    const share = Math.max(0, Math.min(1, ((point.x - a.x) * dx + (point.z - a.z) * dz) / (dx * dx + dz * dz || 1)));
    const away = Math.hypot(point.x - a.x - dx * share, point.z - a.z - dz * share);
    if (away < nearest) { nearest = away; best = a.along + (b.along - a.along) * share; }
  }
  return best;
}

/**
 * Metres per second for a gap in metres. Far behind it is faster than any sprint, so you never lose it;
 * right behind you it is a little slower than a sprint, so whoever keeps running and dodging gets away.
 * Walking (6.25) or stopping is never fast enough.
 */
export const chaseSpeed = (gap) => Math.max(7.2, Math.min(10.5, 7.2 + (gap - 5) * 0.3));

/** Fear lends you wings: sprinting costs less than half as much stamina while Seek is after you. */
export const CHASE_STAMINA = 0.42;

/** Whether a point is within `width` metres of an arm that reaches from the wall in a direction. */
export function touchesArm(point, { x, z, dx, dz }, reach, width) {
  const share = Math.max(0, Math.min(reach, (point.x - x) * dx + (point.z - z) * dz));
  return Math.hypot(point.x - x - dx * share, point.z - z - dz * share) < width;
}
