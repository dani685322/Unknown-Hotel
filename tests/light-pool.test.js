import assert from 'node:assert/strict';
import test from 'node:test';
import * as THREE from 'three';
import { LightPool, RoomLight } from '../src/graphics/LightPool.js';
import { softSetLamp } from '../src/graphics/lampFeel.js';

/** A row of halls with two chandeliers each, the first of which casts shadows, as the game builds them. */
function hotel(halls = 4) {
  const scene = new THREE.Scene();
  const lamps = [];
  for (let hall = 0; hall < halls; hall++) for (const [i, share] of [1 / 3, 2 / 3].entries()) {
    const lamp = new RoomLight(0xffffff, 1.05, 18, 1.7);
    lamp.wantsShadow = i === 0;
    lamp.position.set(0, 3.8, -(hall + share) * 22);
    scene.add(lamp);
    lamps.push(lamp);
  }
  scene.updateMatrixWorld(true);
  return { scene, lamps };
}

for (const budget of [7, 5, 4]) {
  test(`walking through the halls with ${budget} lights never makes a lamp drop out`, () => {
    const { scene, lamps } = hotel();
    const pool = new LightPool(scene, 7);
    pool.setBudget(budget);
    scene.updateMatrixWorld(true);
    const viewer = new THREE.Vector3(0, 1.7, -2);
    pool.update(viewer, 1 / 60);
    let drops = 0;
    let idle = 0;
    let frames = 0;
    for (const way of [-1, 1]) for (let i = 0; i < 60 * 14; i++) {
      viewer.z += (way * 6) / 60;
      lamps.forEach((lamp, k) => { lamp.intensity = 1.05 * (0.92 + Math.sin(frames * 0.6 + k) * 0.05 + (frames % 67 === k ? -0.35 : 0)); }); // they flicker like in the game
      const before = pool.slots.map(({ source, light }) => [source, light.intensity]);
      pool.update(viewer, 1 / 60);
      before.forEach(([source, intensity]) => { // a lamp that was fully lit must not go black from one frame to the next
        if (!source || intensity < 0.5) return;
        const now = pool.slots.find((slot) => slot.source === source)?.light.intensity ?? 0;
        if (now < 0.2) drops++;
      });
      if (!pool.slots[0].source) idle++;
      frames++;
    }
    assert.equal(drops, 0);
    assert.ok(idle < frames * 0.02, `the shadow lamp was idle in ${idle} of ${frames} frames`);
    assert.equal(pool.slots.filter(({ light }) => light.visible).length, budget, 'the number of real lights stays the same');
  });
}

test('the lamps of the big rooms burn soft and warm, except on the lowest preset', () => {
  const scene = new THREE.Scene();
  const warm = softSetLamp(new RoomLight(0xffd8a0, 2, 20, 1.7));
  const cold = softSetLamp(new RoomLight(0x9fe0cc, 2, 20, 1.7));
  const fire = softSetLamp(new RoomLight(0xff6f24, 2, 20, 1.7));
  cold.position.x = 3;
  fire.position.x = -3;
  scene.add(warm, cold, fire);
  scene.updateMatrixWorld(true);
  const pool = new LightPool(scene, 4);
  pool.snap();
  pool.update(new THREE.Vector3(0, 1.7, 1), 1 / 60);
  const lit = (source) => pool.lightFor(source);
  assert.ok(lit(warm).decay < 1.7 && lit(warm).intensity < 2, 'a longer falloff, and a little less strength');
  assert.ok(lit(warm).color.b < warm.color.b, 'warmer than its own colour');
  assert.equal(lit(cold).color.getHex(), cold.color.getHex(), 'gas light keeps its colour');
  assert.equal(lit(fire).color.getHex(), fire.color.getHex(), 'so does a fire');

  pool.softLamps = false; // 'lowest'
  pool.update(new THREE.Vector3(0, 1.7, 1), 1 / 60);
  assert.deepEqual([lit(warm).decay, lit(warm).intensity, lit(warm).color.getHex()], [1.7, 2, 0xffd8a0]);
});

test('two lamps of about the same strength do not take the last light from each other all the time', () => {
  const HZ = 60;
  for (const budget of [7, 5, 4]) for (let ratio = 0.8; ratio <= 1.6; ratio += 0.02) {
    const scene = new THREE.Scene();
    const lamps = Array.from({ length: 9 }, (_, i) => {
      const lamp = new RoomLight(0xffffff, 1, 12);
      lamp.base = i < budget - 1 ? 1.5 : i === budget - 1 ? 1 : i === budget ? ratio : 0.3; // the last two that count are rivals
      lamp.wantsShadow = i === 0;
      lamp.position.set(Math.cos(i), 3, Math.sin(i));
      scene.add(lamp);
      return lamp;
    });
    scene.updateMatrixWorld(true);
    const pool = new LightPool(scene, 7);
    pool.setBudget(budget);
    const viewer = new THREE.Vector3(0, 1.7, 0);
    let changes = 0;
    let falling = null;
    for (let frame = 0; frame < HZ * 6; frame++) {
      lamps.forEach((lamp, i) => { lamp.intensity = lamp.base * (0.92 + Math.sin((frame / HZ) * 37 + i) * 0.05); });
      pool.update(viewer, 1 / HZ);
      if (frame < HZ) continue; // they may sort themselves out first
      const now = pool.slots.slice(0, budget).map(({ level }) => level < 0.95);
      now.forEach((low, i) => { if (low && falling && !falling[i]) changes += 1; });
      falling = now;
    }
    assert.ok(changes <= 1, `${changes} dips in five seconds with ${budget} lights and a rival of ${ratio.toFixed(2)}`);
  }
});
