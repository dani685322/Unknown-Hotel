// The floor of a big room from Blender seen from above, on a fine grid: where there is floor at all (not water or a drop),
// and how far every spot is from whatever stands on it. contactShade.js draws shadows with it. Pure: it only reads meshes.

/** Metres a cell of the grid is wide. */
export const CELL = 0.1;
const MARGIN = 0.5; // walls may stand a little outside the room's size
/** Floor lies this near to y = 0. What rises higher than that, up to TALL, stands on it. */
const LEVEL = 0.06;
const TALL = 1.1;

const identity = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1];

/** a * b, both column by column as three.js keeps them. */
function multiply(a, b, out) {
  for (let col = 0; col < 16; col += 4) {
    const x = b[col], y = b[col + 1], z = b[col + 2], w = b[col + 3];
    for (let row = 0; row < 4; row++) out[col + row] = a[row] * x + a[row + 4] * y + a[row + 8] * z + a[row + 12] * w;
  }
  return out;
}

/** Marks the cells whose middle lies in the triangle (corners in cells). */
function fill(grid, cols, rows, ax, az, bx, bz, cx, cz) {
  const area = (bx - ax) * (cz - az) - (bz - az) * (cx - ax);
  if (Math.abs(area) < 1e-6) return;
  const from = Math.max(0, Math.floor(Math.min(az, bz, cz)));
  const to = Math.min(rows - 1, Math.floor(Math.max(az, bz, cz)));
  const left = Math.max(0, Math.floor(Math.min(ax, bx, cx)));
  const right = Math.min(cols - 1, Math.floor(Math.max(ax, bx, cx)));
  const sign = Math.sign(area);
  for (let row = from; row <= to; row++) {
    const z = row + 0.5;
    for (let col = left; col <= right; col++) {
      const x = col + 0.5;
      if (((bx - ax) * (z - az) - (bz - az) * (x - ax)) * sign >= -1e-9 && ((cx - bx) * (z - bz) - (cz - bz) * (x - bx)) * sign >= -1e-9
        && ((ax - cx) * (z - cz) - (az - cz) * (x - cx)) * sign >= -1e-9) grid[row * cols + col] = 1;
    }
  }
}

/** Marks the cells a line passes through: a wall seen from above is nothing but lines. */
function trace(grid, cols, rows, ax, az, bx, bz) {
  const steps = Math.max(1, Math.ceil(Math.hypot(bx - ax, bz - az) * 2));
  for (let i = 0; i <= steps; i++) {
    const col = Math.floor(ax + (bx - ax) * (i / steps));
    const row = Math.floor(az + (bz - az) * (i / steps));
    if (col >= 0 && row >= 0 && col < cols && row < rows) grid[row * cols + col] = 1;
  }
}

/** A 0/1 grid with the cells next to a marked one marked too (grow), or only those left whose neighbours all are (shrink). */
function spread(grid, cols, rows, shrink) {
  const out = new Uint8Array(grid);
  const from = shrink ? 1 : 0;
  const to = 1 - from;
  for (let row = 0; row < rows; row++) {
    for (let col = 0, at = row * cols; col < cols; col++, at++) {
      if (grid[at] !== from) continue;
      if ((col > 0 && grid[at - 1] === to) || (col < cols - 1 && grid[at + 1] === to)
        || (row > 0 && grid[at - cols] === to) || (row < rows - 1 && grid[at + cols] === to)) out[at] = to;
    }
  }
  return out;
}

/** How far each cell is from the nearest marked one, in metres (two sweeps, a few per cent too long at most). */
export function distances(grid, cols, rows) {
  const far = new Float32Array(cols * rows);
  for (let i = 0; i < far.length; i++) far[i] = grid[i] ? 0 : 1e6;
  const slant = Math.SQRT2;
  // Each sweep takes the neighbours it has already passed: the row before (three cells) and the one beside it.
  for (let pass = 0; pass < 2; pass++) {
    const step = pass ? -1 : 1;
    const [firstRow, firstCol] = pass ? [rows - 1, cols - 1] : [0, 0];
    for (let row = firstRow; row >= 0 && row < rows; row += step) {
      const back = row - step >= 0 && row - step < rows ? (row - step) * cols : -1;
      for (let col = firstCol; col >= 0 && col < cols; col += step) {
        const at = row * cols + col;
        let best = far[at];
        if (best === 0) continue;
        if (col - step >= 0 && col - step < cols && far[at - step] + 1 < best) best = far[at - step] + 1;
        if (back >= 0) {
          if (far[back + col] + 1 < best) best = far[back + col] + 1;
          if (col > 0 && far[back + col - 1] + slant < best) best = far[back + col - 1] + slant;
          if (col < cols - 1 && far[back + col + 1] + slant < best) best = far[back + col + 1] + slant;
        }
        far[at] = best;
      }
    }
  }
  for (let i = 0; i < far.length; i++) far[i] *= CELL;
  return far;
}

/**
 * The map of a room of `width` by `length` (its own zero at the middle of the entrance wall, the room towards -z) from the meshes
 * under `root`, which stands at that zero. `floor[cell]`: there is floor. `stands[cell]`: something stands on it.
 */
export function createFloorMap(root, { width, length }) {
  const minX = -width / 2 - MARGIN;
  const minZ = -length - MARGIN;
  const cols = Math.ceil((width + 2 * MARGIN) / CELL);
  const rows = Math.ceil((length + 2 * MARGIN) / CELL);
  const floor = new Uint8Array(cols * rows);
  const stands = new Uint8Array(cols * rows);
  const own = new Float32Array(16);
  let points = new Float32Array(3000);

  const lay = (geometry, m) => {
    const box = geometry.boundingBox ?? (geometry.computeBoundingBox(), geometry.boundingBox);
    // From above, how low and how high the whole copy reaches: most chandeliers and ceilings need no further look.
    const { min, max } = box;
    const mid = m[1] * (min.x + max.x) / 2 + m[5] * (min.y + max.y) / 2 + m[9] * (min.z + max.z) / 2 + m[13];
    const half = Math.abs(m[1]) * (max.x - min.x) / 2 + Math.abs(m[5]) * (max.y - min.y) / 2 + Math.abs(m[9]) * (max.z - min.z) / 2;
    if (mid - half > TALL || mid + half < -LEVEL) return;
    const { position } = geometry.attributes;
    if (points.length < position.count * 3) points = new Float32Array(position.count * 3);
    for (let i = 0; i < position.count; i++) {
      const x = position.getX(i), y = position.getY(i), z = position.getZ(i);
      points[i * 3] = (m[0] * x + m[4] * y + m[8] * z + m[12] - minX) / CELL;
      points[i * 3 + 1] = m[1] * x + m[5] * y + m[9] * z + m[13];
      points[i * 3 + 2] = (m[2] * x + m[6] * y + m[10] * z + m[14] - minZ) / CELL;
    }
    const index = geometry.index?.array;
    const corners = index?.length ?? position.count;
    for (let i = 0; i < corners; i += 3) {
      const a = (index ? index[i] : i) * 3, b = (index ? index[i + 1] : i + 1) * 3, c = (index ? index[i + 2] : i + 2) * 3;
      const ay = points[a + 1], by = points[b + 1], cy = points[c + 1];
      const low = Math.min(ay, by, cy), high = Math.max(ay, by, cy);
      if (low > TALL || high < -LEVEL) continue;
      const ax = points[a], az = points[a + 2], bx = points[b], bz = points[b + 2], cx = points[c], cz = points[c + 2];
      if (low >= -LEVEL && high <= LEVEL) {
        // Only what faces up is floor: the upright rim of a tile or a basin is not.
        if ((bz - az) * (cx - ax) - (bx - ax) * (cz - az) > 0) fill(floor, cols, rows, ax, az, bx, bz, cx, cz);
      } else if (high > LEVEL) {
        mark(ax, az, bx, bz, cx, cz);
      }
    }
  };
  /** Something that stands: a small triangle marks its corners, a flat one its inside too, an upright one its longest side. */
  const mark = (ax, az, bx, bz, cx, cz) => {
    const wide = Math.max(ax, bx, cx) - Math.min(ax, bx, cx);
    const deep = Math.max(az, bz, cz) - Math.min(az, bz, cz);
    if (wide < 1 && deep < 1) {
      dot(ax, az); dot(bx, bz); dot(cx, cz);
      return;
    }
    const area = Math.abs((bx - ax) * (cz - az) - (bz - az) * (cx - ax));
    if (area > 1) fill(stands, cols, rows, ax, az, bx, bz, cx, cz);
    if (area > wide + deep) return; // broad enough that its sides add nothing
    const ab = (bx - ax) ** 2 + (bz - az) ** 2, bc = (cx - bx) ** 2 + (cz - bz) ** 2, ca = (ax - cx) ** 2 + (az - cz) ** 2;
    if (ab >= bc && ab >= ca) trace(stands, cols, rows, ax, az, bx, bz);
    else if (bc >= ca) trace(stands, cols, rows, bx, bz, cx, cz);
    else trace(stands, cols, rows, cx, cz, ax, az);
  };
  const dot = (x, z) => {
    if (x >= 0 && z >= 0 && x < cols && z < rows) stands[(z | 0) * cols + (x | 0)] = 1;
  };

  const walk = (object, above) => {
    if (object.matrixAutoUpdate) object.updateMatrix();
    const here = multiply(above, object.matrix.elements, new Float32Array(16));
    if (object.isMesh && !object.userData.isGlow && !object.material.transparent && object.geometry.type !== 'PlaneGeometry') {
      if (object.isInstancedMesh) for (let i = 0; i < object.count; i++) lay(object.geometry, multiply(here, object.instanceMatrix.array.subarray(i * 16, i * 16 + 16), own));
      else lay(object.geometry, here);
    }
    for (const child of object.children) walk(child, here);
  };
  walk(root, identity);

  return { cols, rows, minX, minZ, floor: spread(spread(floor, cols, rows, false), cols, rows, true), stands };
}

/** Whether there is floor at a place of the room. */
export function isFloor({ cols, rows, minX, minZ, floor }, x, z) {
  const col = Math.floor((x - minX) / CELL);
  const row = Math.floor((z - minZ) / CELL);
  return col >= 0 && row >= 0 && col < cols && row < rows && floor[row * cols + col] === 1;
}

/**
 * The floor near to what stands on it, as squares of `step` cells: { position, near, index }, with for every corner its distance
 * to the nearest thing. Squares over water or a drop are left out, and so is floor farther than `reach` from everything.
 */
export function cornerShade(map, reach, lift, step = 2) {
  const { cols, rows, minX, minZ, floor, stands } = map;
  const far = distances(stands, cols, rows);
  // Under a wall or a table the floor may stop short: next to floor, the ground there still counts.
  const next = spread(spread(floor, cols, rows, false), cols, rows, false);
  const solid = (col, row) => col >= 0 && row >= 0 && col < cols && row < rows && (floor[row * cols + col] === 1 || (stands[row * cols + col] === 1 && next[row * cols + col] === 1));
  const position = [], near = [], index = [];
  const made = new Int32Array((cols + 1) * (rows + 1)); // corner → its number + 1
  const corner = (col, row) => {
    const key = row * (cols + 1) + col;
    if (!made[key]) {
      position.push(minX + col * CELL, lift, minZ + row * CELL);
      made[key] = near.push(Math.min(reach, far[Math.min(rows - 1, row) * cols + Math.min(cols - 1, col)]));
    }
    return made[key] - 1;
  };
  for (let row = 0; row + step <= rows; row += step) for (let col = 0; col + step <= cols; col += step) {
    let near0 = reach;
    let whole = true;
    for (let r = row; r < row + step && whole; r++) for (let c = col; c < col + step; c++) {
      if (!solid(c, r)) { whole = false; break; }
      near0 = Math.min(near0, far[r * cols + c]);
    }
    if (!whole || near0 >= reach) continue;
    const a = corner(col, row), b = corner(col + step, row), c = corner(col + step, row + step), d = corner(col, row + step);
    index.push(a, c, b, a, d, c); // the face looks up
  }
  return { position, near, index };
}
