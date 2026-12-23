// How two newer things look: the Paid receipt in your hand, and the puddles the Drizzle leaves.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import test from 'node:test';
import { ITEM_NAMES } from '../src/data/itemNames.js';
import { puddleWater } from '../src/entities/drizzleDrawing.js';

const read = (file) => fs.readFileSync(new URL(`../src/${file}`, import.meta.url), 'utf8').replace(/\r\n/g, '\n');

test('whatever can be in your bag can be seen in your hand, the Paid receipt too', () => {
  const held = read('props/heldItems.js');
  const places = held.match(/const PLACES = \{([\s\S]*?)\n\};/)[1];
  for (const id of Object.keys(ITEM_NAMES)) assert.match(places, new RegExp(`\\n  ${id}: \\{`), `${id} has no place in the hand`);
  // It borrows the room key's hand: the parts it takes away from it are there to be taken.
  const data = fs.readFileSync(new URL('../src/assets/rooms/items.glb', import.meta.url));
  const gltf = JSON.parse(data.subarray(20, 20 + data.readUInt32LE(12)).toString());
  const borrowed = held.match(/receipt: \{ hand: '(\w+)', without: \[([^\]]*)\]/);
  const node = gltf.nodes.find(({ name }) => name === borrowed[1]);
  const materials = [node, ...node.children.map((i) => gltf.nodes[i])].filter(({ mesh }) => mesh !== undefined).flatMap(({ mesh }) => gltf.meshes[mesh].primitives.map(({ material }) => gltf.materials[material].name));
  for (const name of borrowed[2].match(/\w+/g)) assert.ok(materials.includes(name), name);
  assert.ok(materials.includes('bone'), 'the hand itself stays');
});

test('the puddles under the umbrellas are clear water over the carpet, not black patches', () => {
  const water = puddleWater();
  assert.ok(water.transparent && water.opacity < 0.6 && !water.depthWrite && water.roughness < 0.2);
  assert.ok(water.userData.shared, 'one for every hall, never disposed with a room');
  assert.match(read('entities/drizzle.js'), /material: puddleWater\(\)/);
});

/** The heights of the corners of one piece of a building kit, measured from its own floor. */
function heightsOf(kit, piece) {
  const data = fs.readFileSync(new URL(`../src/assets/rooms/${kit}.glb`, import.meta.url));
  const jsonLength = data.readUInt32LE(12);
  const gltf = JSON.parse(data.subarray(20, 20 + jsonLength).toString());
  const bin = data.subarray(20 + jsonLength + 8);
  const node = gltf.nodes.find(({ name }) => name === piece);
  const meshes = [node, ...(node.children ?? []).map((i) => gltf.nodes[i])].filter(({ mesh }) => mesh !== undefined);
  return meshes.flatMap(({ mesh }) => gltf.meshes[mesh].primitives.flatMap(({ attributes }) => {
    const accessor = gltf.accessors[attributes.POSITION];
    const view = gltf.bufferViews[accessor.bufferView];
    const from = (view.byteOffset ?? 0) + (accessor.byteOffset ?? 0);
    const stride = view.byteStride ?? 12;
    return Array.from({ length: accessor.count }, (_, i) => bin.readFloatLE(from + i * stride + 4));
  }));
}

test('the puddles lie on top of whatever covers the floor: the rugs of the halls and the boards of the track below', () => {
  const lift = Number(read('entities/drizzle.js').match(/const PUDDLE_Y = ([\d.]+)/)?.[1]);
  const lowest = lift + Math.min(...heightsOf('service', 'puddle')) * 0.75; // as it is scaled where it is laid
  const rugs = ['runner_a', 'runner_b', 'rug_round'].flatMap((piece) => heightsOf('parts', piece));
  const wing = Number(read('legacyGame.js').match(/rug\.position\.set\(0, ([\d.]+), -length \/ 2\)/)[1]); // the runner in the colours of the wing
  const boards = heightsOf('luggage', 'track').filter((y) => y < 0.021); // the rails stand higher and stick out of the water
  for (const covering of [Math.max(...rugs), wing, Math.max(...boards)]) assert.ok(lowest > covering, `the water at ${lowest.toFixed(4)} is under a covering at ${covering}`);
  assert.ok(lift < 0.03, 'and it does not float over the rails');
});
