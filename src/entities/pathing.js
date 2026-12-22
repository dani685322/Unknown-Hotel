// Finds the way round furniture for monsters that walk. Pure geometry, seen from above in world metres:
// points are { x, z } and a room's colliders are { minX, maxX, minZ, maxZ } rectangles.
const CELL = 0.4;
const DIAGONAL = Math.SQRT2;

/** Whether the straight line from a to b misses every rectangle, each grown by `margin` on all sides. */
export function lineClear(colliders, a, b, margin = 0) {
  const dx = b.x - a.x;
  const dz = b.z - a.z;
  return !colliders?.some((box) => {
    let enter = 0;
    let leave = 1;
    const slab = (from, delta, min, max) => {
      if (Math.abs(delta) < 1e-9) return from > min && from < max;
      const first = (min - from) / delta;
      const second = (max - from) / delta;
      enter = Math.max(enter, Math.min(first, second));
      leave = Math.min(leave, Math.max(first, second));
      return enter < leave;
    };
    return slab(a.x, dx, box.minX - margin, box.maxX + margin) && slab(a.z, dz, box.minZ - margin, box.maxZ + margin);
  });
}

/** Marks where something `clearance` metres wide on each side can stand in a room. */
export function createWalkGrid({ origin, width = 10, length, colliders = [] }, clearance = 0.6) {
  const minX = (origin.x ?? 0) - width / 2 + clearance;
  const minZ = origin.z - length + clearance;
  const cols = Math.max(1, Math.floor((width - 2 * clearance) / CELL) + 1);
  const rows = Math.max(1, Math.floor((length - 2 * clearance) / CELL) + 1);
  const open = new Uint8Array(cols * rows).fill(1);
  // Only the cells round each piece are looked at: a big room has thousands of cells and a hundred pieces.
  const near = (value, low, count) => Math.max(0, Math.min(count - 1, Math.floor((value - low) / CELL)));
  for (const box of colliders) {
    const [left, right] = [near(box.minX - clearance, minX, cols), near(box.maxX + clearance, minX, cols) + 1];
    const [back, front] = [near(box.minZ - clearance, minZ, rows), near(box.maxZ + clearance, minZ, rows) + 1];
    for (let row = back; row <= Math.min(front, rows - 1); row++) {
      const z = minZ + row * CELL;
      const dz = z - Math.max(box.minZ, Math.min(z, box.maxZ));
      for (let col = left; col <= Math.min(right, cols - 1); col++) {
        const x = minX + col * CELL;
        if (Math.hypot(x - Math.max(box.minX, Math.min(x, box.maxX)), dz) < clearance) open[row * cols + col] = 0;
      }
    }
  }
  return { minX, minZ, cols, rows, open, colliders, clearance };
}

const spotOf = (grid, cell) => ({ x: grid.minX + (cell % grid.cols) * CELL, z: grid.minZ + Math.floor(cell / grid.cols) * CELL });

/** The open cell nearest a point. One with nothing in between wins, so a goal never lands on the far side of a shelf. */
function openCellNear(grid, point) {
  const { cols, rows, open } = grid;
  const col = Math.max(0, Math.min(cols - 1, Math.round((point.x - grid.minX) / CELL)));
  const row = Math.max(0, Math.min(rows - 1, Math.round((point.z - grid.minZ) / CELL)));
  let fallback = -1;
  let fallbackAway = Infinity;
  let limit = Math.max(cols, rows);
  for (let ring = 0; ring <= limit; ring++) {
    let best = -1;
    let bestAway = Infinity;
    for (let r = Math.max(0, row - ring); r <= Math.min(rows - 1, row + ring); r++) {
      const step = Math.abs(r - row) === ring ? 1 : 2 * ring;
      for (let c = col - ring; c <= col + ring; c += step) {
        if (c < 0 || c >= cols || !open[r * cols + c]) continue;
        const spot = spotOf(grid, r * cols + c);
        const away = Math.hypot(spot.x - point.x, spot.z - point.z);
        if (fallback < 0) limit = Math.min(limit, ring + 6);
        if (away < fallbackAway) { fallback = r * cols + c; fallbackAway = away; }
        if (away < bestAway && lineClear(grid.colliders, point, spot)) { best = r * cols + c; bestAway = away; }
      }
    }
    if (best >= 0) return best;
  }
  return fallback;
}

/** A small binary heap: the cell with the lowest score comes out first. */
class Queue {
  constructor() { this.items = []; }
  push(score, cell) {
    const { items } = this;
    let i = items.push([score, cell]) - 1;
    while (i > 0) {
      const parent = (i - 1) >> 1;
      if (items[parent][0] <= items[i][0]) break;
      [items[parent], items[i]] = [items[i], items[parent]];
      i = parent;
    }
  }
  pop() {
    const { items } = this;
    const [top] = items;
    const last = items.pop();
    if (!items.length) return top[1];
    items[0] = last;
    for (let i = 0; ;) {
      let least = i;
      for (const child of [2 * i + 1, 2 * i + 2]) if (child < items.length && items[child][0] < items[least][0]) least = child;
      if (least === i) return top[1];
      [items[least], items[i]] = [items[i], items[least]];
      i = least;
    }
  }
}

/**
 * The points to walk through to get from one place to another (A*), without the start.
 * When the goal cannot be reached the way leads as near to it as possible.
 */
export function findPath(grid, from, to) {
  const { cols, rows, open, colliders, clearance } = grid;
  const start = openCellNear(grid, from);
  const goal = openCellNear(grid, to);
  if (start < 0 || goal < 0) return [];
  const away = (cell) => {
    const x = Math.abs((cell % cols) - (goal % cols));
    const z = Math.abs(Math.floor(cell / cols) - Math.floor(goal / cols));
    return Math.max(x, z) + (DIAGONAL - 1) * Math.min(x, z);
  };
  const cost = new Float32Array(open.length).fill(Infinity);
  const cameFrom = new Int32Array(open.length).fill(-1);
  const done = new Uint8Array(open.length);
  const queue = new Queue();
  let nearest = start;
  cost[start] = 0;
  queue.push(away(start), start);
  while (queue.items.length) {
    const cell = queue.pop();
    if (done[cell]) continue;
    done[cell] = 1;
    if (away(cell) < away(nearest)) nearest = cell;
    if (cell === goal) break;
    const col = cell % cols;
    const row = Math.floor(cell / cols);
    for (let dr = -1; dr <= 1; dr++) {
      for (let dc = -1; dc <= 1; dc++) {
        const c = col + dc;
        const r = row + dr;
        const next = r * cols + c;
        if (c < 0 || r < 0 || c >= cols || r >= rows || !open[next] || done[next]) continue;
        if (dr && dc && (!open[row * cols + c] || !open[r * cols + col])) continue; // no cutting corners
        const total = cost[cell] + (dr && dc ? DIAGONAL : 1);
        if (total >= cost[next]) continue;
        cost[next] = total;
        cameFrom[next] = cell;
        queue.push(total + away(next), next);
      }
    }
  }
  const points = [];
  for (let cell = nearest; cell >= 0; cell = cameFrom[cell]) points.unshift(spotOf(grid, cell));
  if (nearest === goal && lineClear(colliders, points.at(-1), to, clearance)) points.push({ x: to.x, z: to.z });
  // Keep only the corners: skip every point that can be passed in a straight line.
  const corners = [];
  let anchor = from;
  for (let i = 1; i < points.length; i++) {
    if (lineClear(colliders, anchor, points[i], clearance)) continue;
    anchor = points[i - 1];
    corners.push(anchor);
  }
  corners.push(points.at(-1));
  return corners;
}

/** Moves `at` along a path, dropping the points it has passed. Returns whether it has arrived. */
export function walkPath(at, path, distance) {
  while (path.length) {
    const dx = path[0].x - at.x;
    const dz = path[0].z - at.z;
    const gap = Math.hypot(dx, dz);
    if (gap > distance) {
      at.x += (dx / gap) * distance;
      at.z += (dz / gap) * distance;
      return false;
    }
    at.x = path[0].x;
    at.z = path[0].z;
    distance -= gap;
    path.shift();
  }
  return true;
}

/** A round through any room, for one that does not bring its own. Room-local, like all furniture. */
export function defaultPatrol({ width = 10, length }) {
  const side = width * 0.28;
  return [{ x: -side, z: -length * 0.22 }, { x: side, z: -length * 0.22 }, { x: 0, z: -length * 0.5 }, { x: side, z: -length * 0.78 }, { x: -side, z: -length * 0.78 }, { x: 0, z: -length * 0.5 }];
}
