// The build's half of the model packing; the page's half is unpack-model.js, which the builds write into their pages.
// A packed model is its GLB with
//   positions in steps of a quarter millimetre (finer for small shapes that are shown blown up; corners whose rounding
//   would make flat details flicker are kept exactly),
//   normals as two numbers each, and colours as 10 bits spread so that the dark ones keep fine steps,
//   all of it as differences from the number before, byte by byte,
// ready to be gzipped. Every packed model is unpacked again and compared here, so a build cannot ship a broken one.
import { packPlan, unpackModel } from './unpack-model.js';
import { closePairs, facesOf, gapOf, isLost, readGlb, valuesOf } from './glb-faces.mjs';

/** Places per metre: no corner moves by more than an eighth of a millimetre on any axis. */
export const PER_METRE = 4000;
const STEPS = 1023; // the colour steps of unpack-model.js
const FOLD = 511; // and its normal steps

/** The source of the two functions of unpack-model.js, for a script in a built page. */
export const unpackerSource = () => `${packPlan}\n${unpackModel}`;

/** How large each node is ever shown: its own scale or the largest one an animation gives it, times that of what carries it. */
export function largestScales(glb) {
  const { json } = glb;
  const own = json.nodes.map(({ scale }) => (scale ? Math.max(...scale.map(Math.abs)) : 1));
  for (const { channels, samplers } of json.animations ?? []) for (const { sampler, target } of channels) {
    if (target.path === 'scale') for (const value of valuesOf(glb, samplers[sampler].output) ?? []) own[target.node] = Math.max(own[target.node], Math.abs(value));
  }
  const above = new Map();
  json.nodes.forEach(({ children = [] }, node) => children.forEach((child) => above.set(child, node)));
  const whole = (node) => (node === undefined ? 1 : own[node] * whole(above.get(node)));
  return json.nodes.map((_, node) => whole(node));
}

/**
 * Places per unit for every position accessor: a quarter millimetre where the shape is shown largest, and at least a
 * thousand places across the shape (some are made tiny and blown up by an animation or by the game).
 */
function fineness(glb) {
  const scales = largestScales(glb);
  const shown = new Map();
  glb.json.nodes.forEach(({ mesh }, node) => {
    for (const { attributes } of glb.json.meshes[mesh]?.primitives ?? []) shown.set(attributes.POSITION, Math.max(shown.get(attributes.POSITION) ?? 0, scales[node]));
  });
  return (accessor, values) => {
    let across = 0;
    for (let axis = 0; axis < 3; axis++) {
      let low = Infinity, high = -Infinity;
      for (let i = axis; i < values.length; i += 3) { low = Math.min(low, values[i]); high = Math.max(high, values[i]); }
      across = Math.max(across, high - low);
    }
    return Math.max(PER_METRE * (shown.get(accessor) ?? 1), across > 0 ? 1024 / across : 0) || PER_METRE;
  };
}

/** Which vertices must keep their exact positions, so that faces lying closely on each other keep their order. */
function keptExactly(glb, rounded) {
  const read = new Map();
  const before = (accessor) => read.get(accessor) ?? read.set(accessor, valuesOf(glb, accessor)).get(accessor);
  const now = (accessor) => rounded.get(accessor) ?? before(accessor);
  const pairs = closePairs(facesOf(glb), before);
  const exact = new Map(); // position accessor → vertices
  for (let more = true; more;) {
    more = false;
    for (const pair of pairs) {
      if (!isLost(pair.gap, gapOf(pair, now))) continue;
      for (const { position, a, b, c } of [pair.first, pair.second]) {
        const set = exact.get(position) ?? exact.set(position, new Set()).get(position);
        for (const vertex of [a, b, c]) {
          if (set.has(vertex) || !rounded.has(position)) continue;
          set.add(vertex);
          rounded.get(position).set(before(position).subarray(3 * vertex, 3 * vertex + 3), 3 * vertex);
          more = true;
        }
      }
    }
  }
  return exact;
}

/** The numbers of a part as they stand in the file, unsigned, of its own width. */
function words(bin, { count, items, width, at, stride }) {
  const view = new DataView(bin.buffer, bin.byteOffset, bin.byteLength);
  const get = width === 1 ? 'getUint8' : width === 2 ? 'getUint16' : 'getUint32';
  const out = new Array(count * items);
  for (let k = 0; k < count; k++) for (let c = 0; c < items; c++) out[k * items + c] = view[get](at + k * stride + c * width, true);
  return out;
}

/** Each number as the difference from the one before it in the same component, turned into a small positive number. */
function differences(values, items, bits) {
  const count = values.length / items;
  const out = new Uint32Array(values.length);
  for (let c = 0; c < items; c++) {
    let before = 0;
    for (let k = 0; k < count; k++) {
      const value = values[k * items + c];
      const step = ((value - before) << (32 - bits)) >> (32 - bits);
      out[c * count + k] = ((step << 1) ^ (step >> 31)) >>> 0;
      before = value;
    }
  }
  return out;
}

/** A unit normal as a point of an octahedron laid flat. */
function fold([x, y, z]) {
  const sum = Math.abs(x) + Math.abs(y) + Math.abs(z) || 1;
  let u = x / sum, v = y / sum;
  if (z < 0) { const was = u; u = (1 - Math.abs(v)) * (u >= 0 ? 1 : -1); v = (1 - Math.abs(was)) * (v >= 0 ? 1 : -1); }
  return [Math.round(u * FOLD), Math.round(v * FOLD)];
}

const bytesOfPart = ({ count, items, width, at, stride }, mark) => {
  for (let k = 0; k < count; k++) mark(at + k * stride, items * width);
};

/**
 * Packs one GLB. Returns { data (to be gzipped), length (of the GLB that comes back out), exact (vertices kept exactly) }
 * and throws when the unpacked model does not have the same shapes as the one that went in.
 */
export function packModel(bytes, name = 'model') {
  const glb = readGlb(bytes);
  const json = structuredClone(glb.json);
  const { bin } = glb;

  // What cannot be taken apart (odd places, or bytes that two of them share) stays as it is.
  const covered = new Uint8Array(bin.length);
  const skip = [];
  for (const part of packPlan(json)) {
    let free = part.count > 0 && part.at % part.width === 0 && part.stride % part.width === 0;
    if (free) bytesOfPart(part, (from, length) => { for (let i = from; i < from + length; i++) if (covered[i]) free = false; });
    if (free) bytesOfPart(part, (from, length) => covered.fill(1, from, from + length));
    else skip.push(part.index);
  }
  const parts = packPlan(json, skip);

  // Positions on their grid.
  const unitsFor = fineness(glb);
  const units = [];
  const steps = new Map(); // position accessor → whole steps
  const rounded = new Map(); // position accessor → what comes back
  for (const part of parts.filter(({ how }) => how === 'p')) {
    const values = valuesOf(glb, part.index);
    const unit = unitsFor(part.index, values);
    units.push(unit);
    steps.set(part.index, Array.from(values, (value) => Math.round(value * unit)));
    rounded.set(part.index, Float32Array.from(steps.get(part.index), (step) => step / unit));
  }
  const exact = keptExactly(glb, rounded);
  for (const [accessor, values] of rounded) { // the box round each shape, as it now is
    for (const [key, pick] of [['min', Math.min], ['max', Math.max]]) {
      if (json.accessors[accessor][key]) json.accessors[accessor][key] = [0, 1, 2].map((axis) => values.reduce((most, value, i) => (i % 3 === axis ? pick(most, value) : most), values[axis]));
    }
  }

  // The bytes that are kept exactly: those corners, normals that are nowhere near one long (only their direction is
  // drawn, so a normal that is a little long or short comes back one long), and anything no part covers.
  const keep = new Uint8Array(bin.length);
  for (const part of parts) {
    for (const vertex of exact.get(part.index) ?? []) keep.fill(1, part.at + vertex * part.stride, part.at + vertex * part.stride + 12);
  }
  const numbers = parts.map((part) => {
    if (part.how === 'p') return differences(steps.get(part.index), 3, 32);
    if (part.how === 'n') {
      const values = valuesOf(glb, part.index);
      const flat = [];
      for (let k = 0; k < part.count; k++) {
        const normal = values.subarray(3 * k, 3 * k + 3);
        if (!(Math.abs(Math.hypot(...normal) - 1) < 0.1)) keep.fill(1, part.at + k * part.stride, part.at + k * part.stride + 12);
        flat.push(...fold(normal));
      }
      return differences(flat, 2, 16);
    }
    if (part.how === 'c') return differences(words(bin, part).map((value) => Math.round(Math.sqrt(value / 65535) * STEPS)), part.items, 16);
    return differences(words(bin, part), part.items, 8 * part.width);
  });
  for (let i = 0; i < bin.length; i++) if (bin[i] && !covered[i]) keep[i] = 1;
  const patch = [];
  for (let from = keep.indexOf(1); from >= 0;) {
    let to = from;
    while (keep[to]) to++;
    patch.push(from, to - from);
    from = keep.indexOf(1, to);
  }

  // Put together: the header, the first bytes of the GLB as they are, the numbers of each kind, the exact bytes.
  const text = new TextEncoder().encode(JSON.stringify(json));
  const jsonLength = Math.ceil(text.length / 4) * 4;
  const head = Buffer.alloc(28 + jsonLength, ' ');
  [0x46546c67, 2, 28 + jsonLength + bin.length, jsonLength, 0x4e4f534a].forEach((value, i) => head.writeUInt32LE(value, 4 * i));
  head.set(text, 20);
  head.writeUInt32LE(bin.length, 20 + jsonLength);
  head.writeUInt32LE(0x004e4942, 24 + jsonLength);
  const header = Buffer.from(JSON.stringify({ head: head.length, size: head.length + bin.length, units, skip: skip.length ? skip : undefined, patch: patch.length ? patch : undefined }));
  const streams = [];
  for (const how of ['p', 'n', 'c', 'd1', 'd2', 'd4']) {
    const mine = parts.map((part, i) => [part, numbers[i]]).filter(([part]) => part.how === how);
    const width = how === 'p' || how === 'd4' ? 4 : how === 'd1' ? 1 : 2;
    const stream = Buffer.alloc(width * mine.reduce((sum, [part]) => sum + part.values, 0));
    let next = 0;
    for (let byte = 0; byte < width; byte++) for (const [, values] of mine) for (const value of values) stream[next++] = (value >>> (8 * byte)) & 255;
    streams.push(stream);
  }
  const length = Buffer.alloc(4);
  length.writeUInt32LE(header.length);
  const exactBytes = [];
  for (let i = 0; i < patch.length; i += 2) exactBytes.push(bin.subarray(patch[i], patch[i] + patch[i + 1]));
  const packed = Buffer.concat([length, header, head, ...streams, ...exactBytes]);

  const back = new Uint8Array(unpackModel(packed));
  compare(glb, back, parts, units, name);
  return { data: packed, length: back.length, exact: [...exact.values()].reduce((sum, set) => sum + set.size, 0) };
}

/** Throws unless `back` is the model that went in, within the rounding. */
function compare(glb, back, parts, units, name) {
  const fail = (what) => { throw new Error(`${name} does not unpack to the same model: ${what}`); };
  const out = readGlb(back);
  const places = new Set(parts.filter(({ how }) => how === 'p').map(({ index }) => index)); // only their boxes may differ
  const plain = ({ json }) => JSON.stringify({ ...json, accessors: json.accessors.map((accessor, i) => (places.has(i) ? { ...accessor, min: null, max: null } : accessor)) });
  if (plain(out) !== plain(glb) || out.bin.length !== glb.bin.length) fail('its description');
  const rounded = new Uint8Array(glb.bin.length);
  let grid = 0;
  for (const part of parts) {
    if (part.how[0] === 'd') continue;
    bytesOfPart(part, (from, length) => rounded.fill(1, from, from + length));
    const was = valuesOf(glb, part.index);
    const is = valuesOf(out, part.index);
    const unit = part.how === 'p' ? units[grid++] : 0;
    for (let i = 0; i < was.length; i++) {
      let wanted = was[i], allowed;
      if (part.how === 'p') allowed = 0.5 / unit + Math.abs(wanted) * 2 ** -23;
      else if (part.how === 'c') allowed = 65535 * (Math.sqrt(wanted / 65535) / STEPS + 0.25 / STEPS ** 2) + 1;
      else { // the same direction
        const long = Math.hypot(...was.subarray(i - (i % 3), i - (i % 3) + 3));
        wanted /= long || 1;
        allowed = 0.006;
      }
      if (!(Math.abs(is[i] - wanted) <= allowed || is[i] === was[i])) fail(`number ${i} of accessor ${part.index} is ${is[i]}, not ${wanted}`);
    }
  }
  for (let i = 0; i < glb.bin.length; i++) if (!rounded[i] && glb.bin[i] !== out.bin[i]) fail(`byte ${i}`);
}
