import assert from 'node:assert/strict';
import fs from 'node:fs';
import test from 'node:test';
import { FLOWER, FLOWER_WORDS, createFlowers, flowerBox, flowerPlaces, flowerStep, isBarred, readGuest } from '../src/entities/flowerRules.js';
import { createWalkGrid, findPath, walkPath } from '../src/entities/pathing.js';
import { createSeededRng } from '../src/world/legacyRoomGeneration.js';

const garden = JSON.parse(fs.readFileSync(new URL('../src/assets/rooms/glasshouse-layout.json', import.meta.url), 'utf8'));
const { width, length } = garden.size;
const IN = { x: 0, z: -2 };
const OUT = { x: 0, z: -length + 1.6 };
const placesOf = (seed) => flowerPlaces(garden, createSeededRng(seed));
const wayOut = (from, shut = []) => findPath(createWalkGrid({ origin: { x: 0, z: 0 }, width, length, colliders: [...garden.colliders, ...shut.map(flowerBox)] }, 0.4), from, OUT);
const frontOf = ({ x, z, rotY }) => ({ x: x + Math.sin(rotY) * 1.4, z: z + Math.cos(rotY) * 1.4 });
const touches = (flower, { x, z }) => { const box = flowerBox(flower); return x > box.minX - 0.38 && x < box.maxX + 0.38 && z > box.minZ - 0.38 && z < box.maxZ + 0.38; };

/**
 * Somebody walks through the garden. `how`: 'lit' keeps the light on and goes round the flowers; 'dark' has put it out at the entrance;
 * 'learns' comes with a light on the straight way, stops in front of a shut flower, puts the light out and waits until it opens.
 */
function stroll({ seed, how, speed = 6.25, fps = 60 }) {
  const flowers = createFlowers(placesOf(seed));
  const me = { ...IN, lit: how !== 'dark' };
  const path = wayOut(IN, how === 'lit' ? flowers : []);
  const dt = 1 / fps;
  let think = 0; let stops = 0;
  for (let time = 0; time < 90; time += dt) {
    flowerStep(flowers, dt, [me]);
    const ahead = { x: me.x, z: me.z };
    const rest = path.map((point) => ({ ...point }));
    walkPath(ahead, rest, 1);
    const bars = flowers.find((flower) => isBarred(flower) && (touches(flower, ahead) || touches(flower, me)));
    if (bars) {
      if (how !== 'learns') return { arrived: false, time, stops };
      if (me.lit) { think += dt; if (think >= 0.6) { me.lit = false; think = 0; stops += 1; } }
      continue; // waits
    }
    if (walkPath(me, path, speed * dt)) return { arrived: true, time, stops };
    if (!me.lit && how === 'learns' && !flowers.some((flower) => Math.hypot(flower.x - me.x, flower.z - me.z) < 2)) me.lit = true; // past it: light again
    assert.ok(!flowers.some((flower) => isBarred(flower) && touches(flower, me)), 'nobody walks through a shut flower');
  }
  return { arrived: false, time: 90, stops };
}

test('three flowers in every garden, from bed to bed across a way, the same for every player', () => {
  const different = new Set();
  for (let seed = 1; seed <= 120; seed++) {
    const places = placesOf(seed);
    assert.deepEqual(places, placesOf(seed));
    assert.equal(places.length, FLOWER.count);
    different.add(JSON.stringify(places));
    for (const [i, { x, z, half, rotY }] of places.entries()) {
      assert.ok(z <= -FLOWER.ends && z >= FLOWER.ends - length, 'not at the doors');
      assert.ok(half * 2 >= FLOWER.narrow[0] && half * 2 <= FLOWER.narrow[1]);
      for (const spot of [...garden.wardrobes, ...garden.dressers].map(frontOf)) assert.ok(Math.hypot(spot.x - x, spot.z - z) >= FLOWER.clear, 'not where people run to');
      for (const other of places.slice(i + 1)) assert.ok(Math.hypot(other.x - x, other.z - z) >= FLOWER.apart);
      for (const to of [half + 0.1, -half - 0.1]) { // there is a bed at both ends, so there is no slipping past
        const [ex, ez] = rotY === 0 ? [x + to, z] : [x, z + to];
        assert.ok(garden.colliders.some((box) => ex > box.minX && ex < box.maxX && ez > box.minZ && ez < box.maxZ), `seed ${seed}: a gap beside the flower at ${x}, ${z}`);
      }
    }
  }
  assert.ok(different.size > 60, `${different.size} different gardens`);
});

test('with all of them shut there is still a way to the exit, to every wardrobe and to every dresser', () => {
  for (let seed = 1; seed <= 120; seed++) {
    const colliders = [...garden.colliders, ...placesOf(seed).map(flowerBox)];
    const grid = createWalkGrid({ origin: { x: 0, z: 0 }, width, length, colliders }, 0.4);
    for (const to of [OUT, ...[...garden.wardrobes, ...garden.dressers].map(frontOf)]) {
      const end = findPath(grid, IN, to).at(-1);
      assert.ok(Math.hypot(end.x - to.x, end.z - to.z) < 0.8, `seed ${seed}: no way to ${to.x.toFixed(1)}, ${to.z.toFixed(1)}`);
    }
  }
});

test('with a light you get through the long way, in the dark straight on, and that is quicker', () => {
  let saved = 0; let worth = 0;
  for (let seed = 1; seed <= 60; seed++) {
    const [lit, dark, learns] = ['lit', 'dark', 'learns'].map((how) => stroll({ seed, how }));
    assert.ok(lit.arrived && dark.arrived && learns.arrived, `seed ${seed}: ${lit.arrived}, ${dark.arrived}, ${learns.arrived}`);
    assert.ok(lit.time < 16, `the way round takes ${lit.time.toFixed(1)} s`);
    assert.ok(dark.time <= lit.time + 0.05);
    assert.ok(learns.stops >= 1, 'one of them always stands on the shortest way');
    assert.ok(learns.time < dark.time + learns.stops * 2.2, 'putting the light out costs a moment, no more');
    saved += lit.time - dark.time;
    if (lit.time - dark.time > 0.4) worth += 1;
  }
  assert.ok(worth >= 30, `the dark way is worth it in ${worth} of 60 gardens`);
  assert.ok(saved / 60 > 0.4, `${(saved / 60).toFixed(2)} s on average`);
});

test('nobody slips through with the light on, not even at a sprint, on slow and fast computers', () => {
  for (const fps of [10, 30, 144]) for (let seed = 1; seed <= 25; seed++) {
    const flowers = createFlowers(placesOf(seed));
    const [flower] = flowers;
    const me = { x: flower.x, z: flower.z + 9, lit: true };
    for (; me.z > flower.z + FLOWER.thick + 0.4; me.z -= 8.8 / fps) flowerStep(flowers, 1 / fps, [me]);
    assert.ok(isBarred(flower) && flower.shut === 1, `${fps} pictures a second, seed ${seed}`);
  }
});

test('it closes within half a second, stays shut in the light, and is open 1.2 seconds after it has gone out', () => {
  const flowers = createFlowers(placesOf(5));
  const [flower] = flowers;
  const me = { x: flower.x, z: flower.z + 3, lit: true };
  const events = [];
  const run = (seconds) => { for (let i = 0; i < Math.round(seconds * 60); i++) events.push(...flowerStep(flowers, 1 / 60, [me]).filter((event) => event.flower === 0).map(({ type }) => type)); };
  run(0.5);
  assert.ok(flower.shut > 0.999);
  run(30);
  assert.equal(flower.shut, 1, 'waiting in the light does not help');
  me.lit = false;
  run(0.6);
  assert.equal(flower.shut, 1, 'a quick flicker of the light does not open it');
  run(0.65);
  assert.equal(flower.shut, 0);
  assert.deepEqual(events, ['closes', 'shut', 'opens', 'open']);
  for (const fps of [5, 144]) {
    const again = createFlowers(placesOf(5));
    flowerStep(again, 1, [{ ...me, lit: true }]);
    assert.equal(again[0].shut, 1);
    for (let i = 0; i < Math.ceil(1.2 * fps); i++) flowerStep(again, 1 / fps, [me]);
    assert.ok(again[0].shut < 0.02, `${fps} pictures a second`);
  }
});

test('it feels a light from seven metres, whoever carries it, and it never closes on anybody', () => {
  const flowers = createFlowers(placesOf(8));
  const [flower] = flowers;
  const at = (away, lit) => ({ x: flower.x, z: flower.z + away, lit });
  flowerStep(flowers, 1, [at(7.2, true)]);
  assert.equal(flower.shut, 0);
  flowerStep(flowers, 1, [at(3, false), at(-6.8, true)]);
  assert.equal(flower.shut, 1, 'the light of a teammate counts as well');
  const other = createFlowers(placesOf(8));
  for (let i = 0; i < 300; i++) flowerStep(other, 1 / 60, [at(0.2, false), at(3, true)]);
  assert.ok(!isBarred(other[0]), 'a teammate who stands in it holds it open');
  for (let i = 0; i < 40; i++) flowerStep(other, 1 / 60, [at(1.2, false), at(3, true)]);
  assert.ok(isBarred(other[0]), 'until they have stepped out');
  const third = createFlowers(placesOf(8));
  for (let i = 0; i < 18; i++) flowerStep(third, 1 / 60, [at(1.3, true)]); // the light goes on right in front of it
  assert.ok(isBarred(third[0]) && third[0].shut < 1);
  for (let i = 0; i < 40; i++) flowerStep(third, 1 / 60, [at(0.58, true)]);
  assert.equal(third[0].shut, 1, 'leaning against it does not hold it half open');
});

test('nonsense from the network changes nothing', () => {
  for (const bad of [null, 3, {}, { x: 1 }, { x: 'a', z: 2 }, { x: NaN, z: 0 }, { x: Infinity, z: 0 }, { x: 1e9, z: 0 }]) assert.equal(readGuest(bad), null);
  assert.deepEqual(readGuest({ x: 4, z: -120, lit: true, name: 'x' }, { x: 1, z: -100 }), { x: 3, z: -20, lit: true });
  assert.equal(readGuest({ x: 4, z: 1, lit: 'yes' }).lit, false);
});

test('a small room without narrow ways simply has no flowers', () => {
  assert.deepEqual(flowerPlaces({ size: { width: 10, length: 20 }, colliders: [], wardrobes: [], dressers: [] }, createSeededRng(1)), []);
});

test('every line can be shown', () => {
  for (const [name, line] of Object.entries(FLOWER_WORDS)) assert.ok(line.length > 3 && line.length < 130, name);
});
