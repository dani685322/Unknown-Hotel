// The one-file builds pack the models smaller (scripts/offline/pack-model.mjs). Every model must come back with the same
// shapes within the rounding, and flat details must stay in front of what they lie on.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import test from 'node:test';
import { fileURLToPath } from 'node:url';
import { closePairs, facesOf, gapOf, isLost, meshNodes, readGlb, times, valuesOf } from '../scripts/offline/glb-faces.mjs';
import { largestScales, packModel, unpackerSource } from '../scripts/offline/pack-model.mjs';

const root = fileURLToPath(new URL('..', import.meta.url));
const assets = path.join(root, 'src/assets');
const files = ['creatures', 'rooms'].flatMap((folder) => fs.readdirSync(path.join(assets, folder)).filter((name) => name.endsWith('.glb')).map((name) => `${folder}/${name}`));
/** The decoder exactly as the built pages get it, so it is known to stand on its own. */
const unpack = new Function(`${unpackerSource()}\nreturn unpackModel;`)();

const models = new Map(); // file → { was, is }
function unpacked(file) {
  if (!models.has(file)) {
    const bytes = fs.readFileSync(path.join(assets, file));
    const is = readGlb(new Uint8Array(unpack(new Uint8Array(packModel(bytes, file).data))));
    models.set(file, { was: readGlb(bytes), is });
  }
  return models.get(file);
}
const reader = (glb) => {
  const read = new Map();
  return (accessor) => read.get(accessor) ?? read.set(accessor, valuesOf(glb, accessor)).get(accessor);
};
/** How a colour of 0..1 shows on the screen, 0..255. */
const onScreen = (light) => 255 * (light <= 0.0031308 ? 12.92 * light : 1.055 * light ** (1 / 2.4) - 0.055);

test('every model unpacks to the same shapes: within an eighth of a millimetre, half a degree and half a shade', () => {
  assert.ok(files.length > 70);
  for (const file of files) {
    const { was, is } = unpacked(file);
    const primitives = was.json.meshes.flatMap((mesh) => mesh.primitives);
    const used = (name) => new Set(primitives.map(({ attributes }) => attributes[name]));
    const [places, normals, colours] = [used('POSITION'), used('NORMAL'), used('COLOR_0')];
    const plain = ({ json }) => JSON.stringify({ ...json, accessors: json.accessors.map((accessor, i) => (places.has(i) ? { ...accessor, min: null, max: null } : accessor)) });
    assert.equal(plain(is), plain(was), `${file}: its description changed`);
    const scales = largestScales(was); // some shapes are made tiny and blown up by an animation
    const shown = new Map();
    was.json.nodes.forEach(({ mesh }, node) => {
      for (const { attributes } of was.json.meshes[mesh]?.primitives ?? []) shown.set(attributes.POSITION, Math.max(shown.get(attributes.POSITION) ?? 0, scales[node]));
    });
    const rounded = new Uint8Array(was.bin.length); // the bytes that are allowed to differ
    was.json.accessors.forEach((accessor, i) => {
      const kind = places.has(i) && accessor.componentType === 5126 ? 'place' : normals.has(i) && accessor.componentType === 5126 ? 'normal' : colours.has(i) && accessor.componentType === 5123 ? 'colour' : null;
      if (!kind) return; // everything else must be the same byte for byte: see below
      const a = valuesOf(was, i), b = valuesOf(is, i);
      const view = was.json.bufferViews[accessor.bufferView];
      const items = a.length / accessor.count, size = items * a.BYTES_PER_ELEMENT;
      for (let k = 0; k < accessor.count; k++) {
        const from = (view.byteOffset ?? 0) + (accessor.byteOffset ?? 0) + k * (view.byteStride ?? size);
        rounded.fill(1, from, from + size);
      }
      let worst = 0;
      if (kind === 'place') for (let v = 0; v < a.length; v++) worst = Math.max(worst, Math.abs(b[v] - a[v]) * (shown.get(i) ?? 1));
      if (kind === 'colour') for (let v = 0; v < a.length; v++) worst = Math.max(worst, Math.abs(onScreen(b[v] / 65535) - onScreen(a[v] / 65535)));
      if (kind === 'normal') for (let v = 0; v < a.length; v += 3) {
        const long = Math.hypot(a[v], a[v + 1], a[v + 2]) * Math.hypot(b[v], b[v + 1], b[v + 2]);
        if (long > 0) worst = Math.max(worst, Math.acos(Math.min(1, (a[v] * b[v] + a[v + 1] * b[v + 1] + a[v + 2] * b[v + 2]) / long)) * 180 / Math.PI);
      }
      const allowed = { place: 0.00013, normal: 0.5, colour: 0.5 }[kind];
      assert.ok(worst <= allowed, `${file}: ${kind} accessor ${i} is off by ${worst}`);
    });
    const changed = was.bin.findIndex((byte, at) => !rounded[at] && byte !== is.bin[at]);
    assert.equal(changed, -1, `${file}: byte ${changed} of the binary part changed`);
  }
});

test('flat details stay in front of what they lie on', () => {
  for (const file of files) {
    const { was, is } = unpacked(file);
    const after = reader(is);
    const lost = closePairs(facesOf(was), reader(was)).filter((pair) => isLost(pair.gap, gapOf(pair, after)));
    assert.equal(lost.length, 0, `${file}: ${lost.length} pairs of faces came together or swapped places`);
  }
});

test('and so do those where one piece of a room lies on another', () => {
  const rooms = fs.readdirSync(path.join(assets, 'rooms')).filter((name) => name.endsWith('-layout.json'));
  assert.ok(rooms.length > 25);
  for (const name of rooms) {
    const file = `rooms/${name.replace('-layout.json', '.glb')}`;
    const { was, is } = unpacked(file);
    const nodes = meshNodes(was.json);
    const { placements = [] } = JSON.parse(fs.readFileSync(path.join(assets, 'rooms', name), 'utf8'));
    const placed = placements.flatMap(({ piece, x = 0, y = 0, z = 0, rotY = 0, sx = 1, sz = 1 }, place) => { // as placeSetPieces does
      const c = Math.cos(rotY), s = Math.sin(rotY);
      const to = [c * sx, 0, -s * sx, 0, 0, 1, 0, 0, s * sz, 0, c * sz, 0, x, y, z, 1];
      return nodes.filter((node) => was.json.nodes[node.root].name === piece).map((node) => ({ ...node, matrix: times(to, node.matrix), root: place }));
    });
    const after = reader(is);
    const lost = closePairs(facesOf(was, placed), reader(was), { apart: 0.00005, smallest: 1e-4 })
      .filter((pair) => pair.first.root !== pair.second.root && isLost(pair.gap, gapOf(pair, after)));
    assert.equal(lost.length, 0, `${name}: ${lost.length} pairs of faces came together or swapped places`);
  }
});

test('both one-file builds pack the models and write the decoder into their page', () => {
  for (const file of ['scripts/offline/build.mjs', 'scripts/build-rmodel.mjs']) {
    const build = fs.readFileSync(path.join(root, file), 'utf8');
    for (const part of ['packModel(bytes, name)', 'unpackerSource()', 'unpackModel(']) assert.ok(build.includes(part), `${file}: ${part}`);
  }
  assert.ok(!/<\/script|<!--/i.test(unpackerSource()));
});
