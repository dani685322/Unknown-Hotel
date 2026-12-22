import assert from 'node:assert/strict';
import fs from 'node:fs';
import test from 'node:test';
import { FUSE_BOX, FUSE_SPOTS, PAPER_SPOTS, POWER_PATROL, chooseFuseSpots, choosePaperSpot } from '../src/core/puzzles.js';
import { createSeededRng } from '../src/world/legacyRoomGeneration.js';
import { createWalkGrid, findPath, lineClear } from '../src/entities/pathing.js';

const layoutOf = (file) => JSON.parse(fs.readFileSync(new URL(`../src/assets/rooms/${file}-layout.json`, import.meta.url), 'utf8'));
const box = ({ x, z, rotY }, along, deep) => { const [a, b] = Math.abs(Math.sin(rotY)) > 0.5 ? [deep, along] : [along, deep]; return { minX: x - a, maxX: x + a, minZ: z - b, maxZ: z + b }; };
const furnished = (layout, extra = []) => [...layout.colliders, ...layout.wardrobes.map((w) => box(w, 1.02, 0.72)), ...layout.dressers.map((d) => box(d, 1.16, 0.6)), ...extra];
const walker = (layout, colliders) => {
  const grid = createWalkGrid({ origin: { x: 0, z: 0 }, ...layout.size, colliders }, 0.4);
  return (to, slack, what) => { const end = findPath(grid, { x: 0, z: -2 }, to).at(-1); assert.ok(Math.hypot(end.x - to.x, end.z - to.z) <= slack, `${what} at ${to.x}, ${to.z}`); };
};

test('the boiler house: every logbook and paper can be reached, and the Stoker can walk his round', () => {
  const layout = layoutOf('boilerhouse');
  const { bookSpots, patrol, paperSpots = PAPER_SPOTS } = layout;
  const colliders = furnished(layout);
  const reaches = walker(layout, colliders);
  assert.ok(bookSpots.length >= 9 && paperSpots.length >= 3 && layout.wardrobes.length >= 4);
  bookSpots.forEach(({ faceX, faceZ, x, z }) => { reaches({ x: faceX, z: faceZ }, 0.8, 'a book'); assert.ok(Math.hypot(faceX - x, faceZ - z) < 2.6, 'near enough to take it'); });
  paperSpots.forEach((spot) => {
    assert.ok(spot.y > 0.5 && spot.y < 1.3 && !bookSpots.some(({ x, z }) => Math.hypot(x - spot.x, z - spot.z) < 0.5), `the paper at ${spot.x}, ${spot.z}`);
    const grid = createWalkGrid({ origin: { x: 0, z: 0 }, ...layout.size, colliders }, 0.4);
    const end = findPath(grid, { x: 0, z: -2 }, spot).at(-1);
    assert.ok(Math.hypot(end.x - spot.x, end.z - spot.z) < 1.9, `nobody gets near the paper at ${spot.x}, ${spot.z}`);
  });
  assert.ok(paperSpots.includes(choosePaperSpot(createSeededRng(3), paperSpots)));
  patrol.forEach((point, i) => assert.ok(lineClear(layout.colliders, point, patrol[(i + 1) % patrol.length], 0.5), `his round is blocked after point ${i}`));
});

test('the winding house: every fuse can be fetched, the cage stands where the hotel has its lift, and the round is free', () => {
  const layout = layoutOf('winder');
  const hotel = layoutOf('exit');
  const { fuseBox: at = FUSE_BOX, fuseSpots = FUSE_SPOTS, patrol = POWER_PATROL } = layout;
  assert.deepEqual(layout.lift, hotel.lift, 'the ride is made for this place');
  const colliders = furnished(layout, [{ minX: at.x - 0.68, maxX: at.x + 0.68, minZ: at.z - 0.1, maxZ: at.z + 0.36 }]);
  const reaches = walker(layout, colliders);
  fuseSpots.forEach((spot) => { assert.ok(!colliders.some((c) => spot.x > c.minX && spot.x < c.maxX && spot.z > c.minZ && spot.z < c.maxZ), `a fuse inside a machine at ${spot.x}, ${spot.z}`); reaches(spot, 0.9, 'a fuse'); });
  for (let seed = 1; seed <= 60; seed++) assert.equal(new Set(chooseFuseSpots(createSeededRng(seed), fuseSpots)).size, 5);
  reaches({ x: at.x, z: at.z + 1.2 }, 0.6, 'the fuse box');
  patrol.forEach((point, i) => assert.ok(lineClear(colliders, point, patrol[(i + 1) % patrol.length], 0.5), `the round is blocked after point ${i}`));
});

/** Every triangle of a piece as three points, straight from the file. */
function trianglesOf(file) {
  const bytes = fs.readFileSync(new URL(`../src/assets/rooms/${file}.glb`, import.meta.url));
  const size = bytes.readUInt32LE(12);
  const doc = JSON.parse(bytes.subarray(20, 20 + size).toString());
  const data = bytes.subarray(28 + size);
  const kinds = { 5126: ['readFloatLE', 4, 1], 5125: ['readUInt32LE', 4, 1], 5123: ['readUInt16LE', 2, 65535], 5122: ['readInt16LE', 2, 32767], 5121: ['readUInt8', 1, 255], 5120: ['readInt8', 1, 127] };
  const read = (index) => {
    const { bufferView, byteOffset = 0, componentType, count, type, normalized } = doc.accessors[index];
    const view = doc.bufferViews[bufferView];
    const [how, bytesEach, most] = kinds[componentType];
    const each = type === 'VEC3' ? 3 : 1;
    const step = view.byteStride || each * bytesEach;
    const out = new Float64Array(count * each);
    for (let i = 0; i < count; i++) for (let k = 0; k < each; k++) { const value = data[how]((view.byteOffset || 0) + byteOffset + i * step + k * bytesEach); out[i * each + k] = normalized ? value / most : value; }
    return out;
  };
  const pieces = new Map();
  const walk = (index, name, move, scale) => {
    const node = doc.nodes[index];
    const [t, s] = [node.translation ?? [0, 0, 0], node.scale ?? [1, 1, 1]];
    const to = t.map((v, k) => move[k] + v * scale[k]);
    const by = s.map((v, k) => v * scale[k]);
    if (node.mesh !== undefined) for (const { attributes, indices } of doc.meshes[node.mesh].primitives) {
      const [points, order] = [read(attributes.POSITION), read(indices)];
      for (let i = 0; i < order.length; i += 3) pieces.get(name).push([0, 1, 2].map((k) => [0, 1, 2].map((axis) => points[order[i + k] * 3 + axis] * by[axis] + to[axis])));
    }
    node.children?.forEach((child) => walk(child, name, to, by));
  };
  doc.scenes[0].nodes.forEach((index) => { const { name } = doc.nodes[index]; pieces.set(name, []); walk(index, name, [0, 0, 0], [1, 1, 1]); });
  return pieces;
}

test('wherever somebody can walk there is ground under their feet', () => {
  const STEP = 0.25;
  for (const file of ['cistern', 'lake', 'cavern', 'winehall', 'icehouse', 'workshop', 'winder', 'boilerhouse', 'railway']) {
    const layout = layoutOf(file);
    if (!layout.water && file !== 'cavern') continue; // elsewhere the plain floor lies under everything
    const { width, length } = layout.size;
    const [wide, long] = [Math.ceil(width / STEP), Math.ceil(length / STEP)];
    const ground = new Uint8Array(wide * long);
    const pieces = trianglesOf(file);
    for (const { piece, x, y = 0, z, rotY = 0, sx = 1, sz = 1 } of layout.placements) {
      const [cos, sin] = [Math.cos(rotY), Math.sin(rotY)];
      for (const triangle of pieces.get(piece) ?? []) {
        const [a, b, c] = triangle.map(([px, py, pz]) => ({ x: x + px * sx * cos + pz * sz * sin, y: y + py, z: z - px * sx * sin + pz * sz * cos }));
        if (Math.min(a.y, b.y, c.y) < -0.09 || Math.max(a.y, b.y, c.y) > 0.16) continue; // about where feet are
        const area = (b.x - a.x) * (c.z - a.z) - (c.x - a.x) * (b.z - a.z);
        if (Math.abs(area) < 1e-6) continue;
        const cells = (low, high, offset) => [Math.floor((low + offset) / STEP) - 1, Math.ceil((high + offset) / STEP) + 1];
        const [i0, i1] = cells(Math.min(a.x, b.x, c.x), Math.max(a.x, b.x, c.x), width / 2);
        const [j0, j1] = cells(-Math.max(a.z, b.z, c.z), -Math.min(a.z, b.z, c.z), 0);
        for (let i = Math.max(0, i0); i < Math.min(wide, i1); i++) for (let j = Math.max(0, j0); j < Math.min(long, j1); j++) {
          const [px, pz] = [(i + 0.5) * STEP - width / 2, -(j + 0.5) * STEP];
          const u = ((px - a.x) * (c.z - a.z) - (c.x - a.x) * (pz - a.z)) / area;
          const v = ((b.x - a.x) * (pz - a.z) - (px - a.x) * (b.z - a.z)) / area;
          if (u > -0.12 && v > -0.12 && u + v < 1.12) ground[i * long + j] = 1;
        }
      }
    }
    // Flood fill of all places a player can get to, without wardrobes and dressers, which stand somewhere else in every run.
    const free = (x, z) => Math.abs(x) < width / 2 - 0.9 && z < -0.5 && z > -length + 0.9 && !layout.colliders.some((c) => x > c.minX - 0.38 && x < c.maxX + 0.38 && z > c.minZ - 0.38 && z < c.maxZ + 0.38);
    const seen = new Uint8Array(wide * long);
    const queue = [[Math.floor(width / 2 / STEP), Math.floor(2 / STEP)]];
    let walked = 0; const holes = [];
    while (queue.length) {
      const [i, j] = queue.pop();
      if (i < 0 || j < 0 || i >= wide || j >= long || seen[i * long + j]) continue;
      seen[i * long + j] = 1;
      const [x, z] = [(i + 0.5) * STEP - width / 2, -(j + 0.5) * STEP];
      if (!free(x, z)) continue;
      walked++;
      const near = [[0, 0], [1, 0], [-1, 0], [0, 1], [0, -1]].some(([a, b]) => ground[(i + a) * long + j + b]);
      if (!near) holes.push(`${x.toFixed(1)}, ${z.toFixed(1)}`);
      queue.push([i + 1, j], [i - 1, j], [i, j + 1], [i, j - 1]);
    }
    assert.ok(walked > 800, `${file}: only ${walked} places to walk`);
    assert.ok(holes.length <= walked * 0.004, `${file}: no ground at ${holes.length} of ${walked} places, for example ${holes.slice(0, 6).join(' | ')}`);
  }
});
