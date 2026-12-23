// What the review's tests share: the real halls of the hotel and the Cellars, built as the game builds them, and walking distances over them.
import { createWalkGrid } from '../../src/entities/pathing.js';
import { belowThings, planHallway } from '../../src/world/hallway.js';
import { layOutHotel } from '../../src/world/hotelLayout.js';
import { createRoomPlan } from '../../src/world/legacyRoomGeneration.js';
import { seedForFloor } from '../../src/world/floors.js';
import { footOf } from '../../src/world/furnishings.js';

export const [WALK, REACTION] = [6.25, 0.6];
/** The warning of Hell with the Short Notice house rule (0.7 x 0.67): every one of the four keeps 0.7 of its warning at the least. */
export const WORST = 0.7 * 0.67;
export const ORDINARY = ['standard', 'dark', 'locked', 'dupe'];
export const CELL = 0.4;
/** How close to the end walls the game lets a player stand (hotelLayout.js): behind them the door they came in by, before them a shut door. */
export const [BEHIND, AHEAD] = [0.55, 0.9];

/** The ordinary halls of some runs, each at the origin, with all their furniture as one list of boxes, and the grid a player walks on. */
export function hallsOf(floor, seeds = 3, keep = () => true) {
  const halls = [];
  for (let n = 1; n <= seeds; n++) {
    const seed = seedForFloor(n * 97, floor);
    for (const { roomNum, roomType, entranceX, exitX } of layOutHotel(seed)) {
      if (!ORDINARY.includes(roomType)) continue;
      const plan = createRoomPlan(roomNum, seed);
      if (!keep(plan, floor)) continue;
      if (plan.kit && !belowThings(plan.kit)) plan.kit = 'vault'; // a depth may be planned before its furniture is; here only the shape of the hall counts
      const built = planHallway({ ...plan, seed, entranceX, exitDoors: roomType === 'dupe' ? [-2.4, 2.4] : [exitX] });
      const { width, length, variation } = plan;
      const colliders = [...built.colliders, ...built.wardrobes.map(({ x, z }) => ({ minX: x - 0.72, maxX: x + 0.72, minZ: z - 1.02, maxZ: z + 1.02 })), ...built.dressers.map(({ x, z }) => ({ minX: x - 0.6, maxX: x + 0.6, minZ: z - 1.16, maxZ: z + 1.16 })), ...built.furniture.map(footOf)];
      const grid = createWalkGrid({ origin: { x: 0, z: 0 }, width, length, colliders }, CELL);
      const hall = { name: `${variation} ${roomType} ${roomNum} on floor ${floor}, seed ${seed}`, floor, seed, roomNum, roomType, variation, width, length, originZ: 0, endZ: -length, entranceX, exitX, built, colliders, grid };
      hall.cells = reached(grid, { x: entranceX, z: -1.2 }).filter((cell) => { const { z } = placeOf(grid, cell); return z <= -BEHIND && z >= -length + AHEAD; });
      halls.push(hall);
    }
  }
  return halls;
}

export const placeOf = ({ cols, minX, minZ }, cell) => ({ x: minX + (cell % cols) * CELL, z: minZ + Math.floor(cell / cols) * CELL });
/** The open cell nearest a place. */
export function cellOf(grid, { x, z }) {
  const { cols, rows, open, minX, minZ } = grid;
  const [col, row] = [Math.round((x - minX) / CELL), Math.round((z - minZ) / CELL)];
  let best = [-1, Infinity];
  for (let r = Math.max(0, row - 4); r <= Math.min(rows - 1, row + 4); r++) for (let c = Math.max(0, col - 4); c <= Math.min(cols - 1, col + 4); c++) {
    if (!open[r * cols + c]) continue;
    const away = Math.hypot(minX + c * CELL - x, minZ + r * CELL - z);
    if (away < best[1]) best = [r * cols + c, away];
  }
  return best[0];
}
/** Every cell that can be walked to from a place. */
function reached(grid, from) {
  const { cols, rows, open } = grid;
  const start = cellOf(grid, from);
  if (start < 0) return [];
  const queue = [start];
  const seen = new Set(queue);
  for (const cell of queue) {
    const col = cell % cols;
    for (const next of [cell - cols, cell + cols, col > 0 ? cell - 1 : -1, col < cols - 1 ? cell + 1 : -1]) if (next >= 0 && next < cols * rows && open[next] && !seen.has(next)) { seen.add(next); queue.push(next); }
  }
  return queue;
}

/** Metres from some places to every cell, the way a player walks: straight or across, never round a corner of the furniture. */
export function walkingField(grid, sources) {
  const { cols, rows, open } = grid;
  const cost = new Float64Array(open.length).fill(Infinity);
  const heap = [];
  const push = (score, cell) => { let i = heap.push([score, cell]) - 1; while (i > 0) { const up = (i - 1) >> 1; if (heap[up][0] <= heap[i][0]) break; [heap[up], heap[i]] = [heap[i], heap[up]]; i = up; } };
  const pop = () => { const top = heap[0]; const last = heap.pop(); if (heap.length) { heap[0] = last; for (let i = 0; ;) { let least = i; for (const child of [2 * i + 1, 2 * i + 2]) if (child < heap.length && heap[child][0] < heap[least][0]) least = child; if (least === i) break; [heap[least], heap[i]] = [heap[i], heap[least]]; i = least; } } return top; };
  for (const cell of sources) if (cell >= 0) { cost[cell] = 0; push(0, cell); }
  while (heap.length) {
    const [score, cell] = pop();
    if (score > cost[cell]) continue;
    const [col, row] = [cell % cols, Math.floor(cell / cols)];
    for (let dr = -1; dr <= 1; dr++) for (let dc = -1; dc <= 1; dc++) {
      const [c, r] = [col + dc, row + dr];
      if ((!dr && !dc) || c < 0 || r < 0 || c >= cols || r >= rows) continue;
      const next = r * cols + c;
      if (!open[next] || (dr && dc && (!open[row * cols + c] || !open[r * cols + col]))) continue;
      const total = score + (dr && dc ? CELL * Math.SQRT2 : CELL);
      if (total < cost[next]) { cost[next] = total; push(total, next); }
    }
  }
  return cost;
}
/** The cells farthest from some places by walking, `count` of them. */
export const farthest = (hall, field, count) => hall.cells.filter((cell) => Number.isFinite(field[cell])).sort((a, b) => field[b] - field[a]).slice(0, count);
