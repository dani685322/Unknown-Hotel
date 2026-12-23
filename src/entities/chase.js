// Measuring the way through a winding hall. Pure geometry, so that whatever rolls or runs along it can be checked without playing it.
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

/** Fear lends you wings: sprinting costs less than half as much stamina while the Latchkey is awake. */
export const CHASE_STAMINA = 0.42;
