// Reading a GLB at build time, and finding the faces that lie on top of one another so closely that moving their corners
// by a fraction of a millimetre could make them flicker: flat wall details, panels, boards, the frames of doors.

const TYPES = { 5120: Int8Array, 5121: Uint8Array, 5122: Int16Array, 5123: Uint16Array, 5125: Uint32Array, 5126: Float32Array };
const GETTERS = { 5120: 'getInt8', 5121: 'getUint8', 5122: 'getInt16', 5123: 'getUint16', 5125: 'getUint32', 5126: 'getFloat32' };
export const ITEMS = { SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4, MAT4: 16 };

/** { json, bin } of a GLB as Blender writes it: the JSON part and one binary part. */
export function readGlb(bytes) {
  const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
  const jsonLength = view.getUint32(12, true);
  const binLength = bytes.byteLength >= 28 + jsonLength ? view.getUint32(20 + jsonLength, true) : -1;
  if (view.getUint32(0, true) !== 0x46546c67 || bytes.byteLength !== 28 + jsonLength + binLength) throw new Error('not a GLB with one JSON part and one binary part');
  const json = JSON.parse(new TextDecoder().decode(bytes.subarray(20, 20 + jsonLength)));
  return { json, bin: bytes.subarray(28 + jsonLength) };
}

/** The numbers of one accessor, one after another (null for one without its own bytes, as morph shapes can be). */
export function valuesOf({ json, bin }, index) {
  const accessor = json.accessors[index];
  const view = json.bufferViews[accessor.bufferView];
  if (!view) return null;
  const Type = TYPES[accessor.componentType];
  const items = ITEMS[accessor.type];
  const stride = view.byteStride ?? items * Type.BYTES_PER_ELEMENT;
  const start = (view.byteOffset ?? 0) + (accessor.byteOffset ?? 0);
  const data = new DataView(bin.buffer, bin.byteOffset, bin.byteLength);
  const get = GETTERS[accessor.componentType];
  const values = new Type(accessor.count * items);
  for (let k = 0; k < accessor.count; k++) for (let c = 0; c < items; c++) values[k * items + c] = data[get](start + k * stride + c * Type.BYTES_PER_ELEMENT, true);
  return values;
}

/** a × b for 4 × 4 matrices laid out column by column. */
export function times(a, b) {
  const out = new Array(16);
  for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++) out[c * 4 + r] = a[r] * b[c * 4] + a[4 + r] * b[c * 4 + 1] + a[8 + r] * b[c * 4 + 2] + a[12 + r] * b[c * 4 + 3];
  return out;
}

/** Where a node stands in its parent. */
function local({ matrix, translation: [tx, ty, tz] = [0, 0, 0], rotation: [x, y, z, w] = [0, 0, 0, 1], scale: [sx, sy, sz] = [1, 1, 1] }) {
  if (matrix) return matrix;
  return [
    (1 - 2 * (y * y + z * z)) * sx, 2 * (x * y + w * z) * sx, 2 * (x * z - w * y) * sx, 0,
    2 * (x * y - w * z) * sy, (1 - 2 * (x * x + z * z)) * sy, 2 * (y * z + w * x) * sy, 0,
    2 * (x * z + w * y) * sz, 2 * (y * z - w * x) * sz, (1 - 2 * (x * x + y * y)) * sz, 0,
    tx, ty, tz, 1,
  ];
}
const HOME = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1];

/** Every node with a mesh: { node, mesh, root (its piece), matrix (in the model's space, at rest) }. */
export function meshNodes(json) {
  const found = [];
  const walk = (node, above, root) => {
    const here = times(above, local(json.nodes[node]));
    const { mesh, children = [] } = json.nodes[node];
    if (mesh !== undefined) found.push({ node, mesh, root, matrix: here });
    children.forEach((child) => walk(child, here, root));
  };
  for (const node of json.scenes[json.scene ?? 0].nodes) walk(node, HOME, node);
  return found;
}

/** The triangles of some mesh nodes. A corner is [position accessor, vertex]; `matrix` puts it in place. */
export function facesOf(glb, nodes = meshNodes(glb.json)) {
  const faces = [];
  const indices = new Map();
  for (const { mesh, matrix, root } of nodes) {
    for (const primitive of glb.json.meshes[mesh].primitives) {
      if ((primitive.mode ?? 4) !== 4) continue;
      const position = primitive.attributes.POSITION;
      if (!indices.has(primitive)) indices.set(primitive, primitive.indices === undefined ? Array.from({ length: glb.json.accessors[position].count }, (_, i) => i) : valuesOf(glb, primitive.indices));
      const order = indices.get(primitive);
      const two = Boolean(glb.json.materials?.[primitive.material]?.doubleSided);
      for (let i = 0; i + 2 < order.length; i += 3) faces.push({ position, a: order[i], b: order[i + 1], c: order[i + 2], matrix, two, root });
    }
  }
  return faces;
}

const corner = (face, positions, vertex) => {
  const p = positions(face.position), m = face.matrix, at = vertex * 3;
  const x = p[at], y = p[at + 1], z = p[at + 2];
  return [m[0] * x + m[4] * y + m[8] * z + m[12], m[1] * x + m[5] * y + m[9] * z + m[13], m[2] * x + m[6] * y + m[10] * z + m[14]];
};
/** The three corners of a face in place. `positions(accessor)` gives the numbers to use. */
export const corners = (face, positions) => [corner(face, positions, face.a), corner(face, positions, face.b), corner(face, positions, face.c)];

const minus = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const area = (flat) => Math.abs(flat.reduce((sum, [x, y], i) => sum + x * flat[(i + 1) % flat.length][1] - y * flat[(i + 1) % flat.length][0], 0)) / 2;

/** The part of the flat shape `shape` that lies inside the triangle a b c (all turned the same way round). */
function cut(shape, a, b, c) {
  let left = shape;
  for (const [p, q] of [[a, b], [b, c], [c, a]]) {
    const side = (s) => (q[0] - p[0]) * (s[1] - p[1]) - (q[1] - p[1]) * (s[0] - p[0]);
    const out = [];
    for (let i = 0; i < left.length; i++) {
      const from = left[i], to = left[(i + 1) % left.length];
      const before = side(from), after = side(to);
      if (before >= 0) out.push(from);
      if ((before >= 0) !== (after >= 0)) { const t = before / (before - after); out.push([from[0] + t * (to[0] - from[0]), from[1] + t * (to[1] - from[1])]); }
    }
    left = out;
    if (left.length < 3) return [];
  }
  return left;
}

/** How high the face through `points` lies above the spot (x, y) of the plane spanned by u and v, measured along n. */
function height(points, { n, u, v, x, y }) {
  const facing = cross(minus(points[1], points[0]), minus(points[2], points[0]));
  const spot = [u[0] * x + v[0] * y, u[1] * x + v[1] * y, u[2] * x + v[2] * y];
  return dot(facing, minus(points[0], spot)) / dot(facing, n);
}

/** How far the second face of a pair lies before the first one (negative: behind it), with these positions. */
export const gapOf = (pair, positions) => height(corners(pair.second, positions), pair) - height(corners(pair.first, positions), pair);

/** A gap is lost when the two swap places, or come much closer than they were. */
export const isLost = (before, after) => Math.sign(after) !== Math.sign(before) || Math.abs(after) < Math.min(Math.abs(before) / 2, 0.00005);

/**
 * Pairs of faces that look the same way (either way, where one is drawn from both sides), cover one another, and lie
 * between `apart` and `near` metres from each other: they are drawn cleanly now and must stay so.
 */
export function closePairs(faces, positions, { apart = 0.00002, near = 0.002, smallest = 4e-6 } = {}) {
  const flat = [];
  const buckets = new Map(); // direction and height above zero → faces
  for (const face of faces) {
    const points = corners(face, positions);
    const normal = cross(minus(points[1], points[0]), minus(points[2], points[0]));
    const long = Math.hypot(...normal);
    if (long < 2 * smallest) continue; // too small to be seen
    const n = [normal[0] / long, normal[1] / long, normal[2] / long];
    const key = `${Math.round(n[0] * 20)},${Math.round(n[1] * 20)},${Math.round(n[2] * 20)}`;
    const level = Math.floor(dot(n, points[0]) / near);
    const bucket = buckets.get(key) ?? buckets.set(key, new Map()).get(key);
    (bucket.get(level) ?? bucket.set(level, []).get(level)).push(flat.push({ face, points, n }) - 1);
  }
  const pairs = [];
  for (const bucket of buckets.values()) {
    for (const [level, here] of bucket) {
      const all = here.concat(bucket.get(level + 1) ?? []);
      if (all.length < 2) continue;
      const { n } = flat[here[0]];
      const side = cross(Math.abs(n[0]) < 0.9 ? [1, 0, 0] : [0, 1, 0], n);
      const u = side.map((value) => value / Math.hypot(...side));
      const v = cross(n, u);
      const shapes = all.map((index, i) => {
        const shape = flat[index].points.map((point) => [dot(point, u), dot(point, v)]);
        const [p, q, r] = shape;
        if ((q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0]) < 0) shape.reverse();
        const xs = shape.map(([x]) => x), ys = shape.map(([, y]) => y);
        return { index, shape, own: i < here.length, minX: Math.min(...xs), maxX: Math.max(...xs), minY: Math.min(...ys), maxY: Math.max(...ys) };
      }).sort((a, b) => a.minX - b.minX);
      for (let i = 0; i < shapes.length; i++) {
        const a = shapes[i];
        for (let j = i + 1; j < shapes.length && shapes[j].minX < a.maxX; j++) {
          const b = shapes[j];
          // two that both lie one level up are looked at with their own level
          if ((!a.own && !b.own) || b.minY >= a.maxY || b.maxY <= a.minY) continue;
          const first = flat[a.index], second = flat[b.index];
          const facing = dot(first.n, second.n);
          if (!(facing > 0.9995 || (facing < -0.9995 && (first.face.two || second.face.two)))) continue;
          const over = cut(a.shape, ...b.shape);
          if (over.length < 3 || area(over) < smallest) continue;
          const pair = { first: first.face, second: second.face, n, u, v, x: over.reduce((sum, [x]) => sum + x, 0) / over.length, y: over.reduce((sum, [, y]) => sum + y, 0) / over.length, area: area(over) };
          pair.gap = height(second.points, pair) - height(first.points, pair);
          if (Math.abs(pair.gap) >= apart && Math.abs(pair.gap) <= near) pairs.push(pair);
        }
      }
    }
  }
  return pairs;
}
