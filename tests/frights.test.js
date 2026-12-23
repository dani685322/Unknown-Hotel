// The pale flowers of the winter garden in the game, wardrobes that are taken, and somebody at the window. The rules of the flowers are in flower-rules.test.js.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import test from 'node:test';
import * as THREE from 'three';
import { frightMethods } from '../src/entities/frights.js';
import { dripMethods } from '../src/entities/drips.js';
import { FLOWER, FLOWER_WORDS, isBarred } from '../src/entities/flowerRules.js';
import { isTaken, someoneAtWindow, windowInSight } from '../src/entities/frightRules.js';
import { createWalkGrid, findPath } from '../src/entities/pathing.js';

const garden = JSON.parse(fs.readFileSync(new URL('../src/assets/rooms/glasshouse-layout.json', import.meta.url), 'utf8'));
const START = -400;
const FRAME = 1 / 60;

/** Just enough of the game to stand in one winter garden. */
function visit({ seed = 5, light = true, others = [] } = {}) {
  const log = { banners: [], sounds: [], hits: [] };
  const colliders = garden.colliders.map((box) => ({ ...box, minZ: box.minZ + START, maxZ: box.maxZ + START }));
  const room = { roomNum: 20, roomType: 'glasshouse', group: new THREE.Group(), origin: new THREE.Vector3(0, 0, START), width: garden.size.width, length: garden.size.length, colliders, interactables: [] };
  const game = Object.assign(Object.create({ ...dripMethods, ...frightMethods }), {
    log, room, runId: 'one', sessionSeed: seed, isAlive: true, isHiding: false, itemLightOn: light, selectedSlot: 0, inventory: [{ id: 'lighter', charges: 50 }], activeRooms: [room], currentRoomData: room, screenShake: 0,
    playerPos: new THREE.Vector3(0, 1.7, START - 1), multiplayer: { botId: 'bot', remotePlayers: new Map(others.map((one) => [one.id, one])) },
    sound: new Proxy({}, { get: (_, name) => () => { log.sounds.push(name); } }), showBanner: (text) => log.banners.push(text), hasAnnouncedMonster: () => false, damagePlayer: (...hit) => log.hits.push(hit),
  });
  game.plantFlowers(room, garden);
  return game;
}
/** So many metres before a flower, on the side of the entrance. */
const before = (game, i, metres) => { const { x, z, rotY } = game.room.flowers.list[i]; game.playerPos.set(x + (rotY ? metres : 0), 1.7, START + z + (rotY ? 0 : metres)); };
const step = (game, seconds) => { for (let time = 0; time < seconds - 1e-9; time += FRAME) game.updateFlowers(FRAME); };
const wayOut = (game) => {
  const boxes = game.room.colliders.map((box) => ({ ...box, minZ: box.minZ - START, maxZ: box.maxZ - START }));
  const { width, length } = garden.size;
  const end = findPath(createWalkGrid({ origin: { x: 0, z: 0 }, width, length, colliders: boxes }, 0.4), { x: 0, z: -2 }, { x: 0, z: -length + 1.6 }).at(-1);
  return Math.hypot(end.x, end.z + length - 1.6) < 0.8;
};

test('a light within seven metres shuts a flower, and then it bars the way; it hurts nobody', () => {
  for (let seed = 1; seed <= 30; seed++) {
    const game = visit({ seed });
    const free = game.room.colliders.length;
    assert.equal(game.room.flowers.list.length, FLOWER.count);
    before(game, 0, 3);
    step(game, 0.6);
    assert.ok(game.room.flowers.shapes[0].barred && game.room.colliders.length > free);
    assert.equal(game.room.interactables[0].done, false, 'E says why it is shut');
    const barred = game.room.flowers.shapes.filter((shape) => shape.barred).length;
    step(game, 20);
    assert.equal(game.room.colliders.length, free + barred, 'its box is added once, however long it stays shut');
    assert.ok(wayOut(game), `seed ${seed}: there is a way round`);
    assert.deepEqual(game.log.hits, []);
  }
});

test('with all of them shut there is still a way round', () => {
  for (let seed = 1; seed <= 60; seed++) {
    const game = visit({ seed });
    for (const { box } of game.room.flowers.shapes) game.room.colliders.push(box);
    assert.ok(wayOut(game), `seed ${seed}`);
  }
});

test('1.2 seconds after your light has gone out every flower stands open, whatever put it out', () => {
  const out = [(game) => { game.itemLightOn = false; }, (game) => { game.inventory[0].charges = 0; }, (game) => { game.selectedSlot = 1; }, (game) => { game.isHiding = true; }, (game) => { game.inventory = []; }];
  for (const putOut of out) for (let i = 0; i < FLOWER.count; i++) {
    const game = visit();
    const free = game.room.colliders.length;
    before(game, i, 2.5);
    step(game, 1);
    assert.ok(isBarred(game.room.flowers.list[i]));
    putOut(game);
    step(game, 1.22);
    assert.ok(game.room.flowers.list.every(({ shut }) => shut === 0));
    assert.equal(game.room.colliders.length, free);
    assert.ok(game.room.interactables.every(({ done }) => done), 'an open flower asks for nothing');
  }
});

test('the light of a teammate counts as well, but not the one of the machine, of a hidden or of a fallen guest', () => {
  const mate = (over = {}) => { const { x, z } = visit().room.flowers.list[0]; return { id: 'bob', targetPos: new THREE.Vector3(x, 0, START + z + 3), lightOn: true, hiding: false, hp: 100, ...over }; };
  const shutBy = (one) => { const game = visit({ light: false, others: [one] }); step(game, 1); return isBarred(game.room.flowers.list[0]); };
  assert.equal(shutBy(mate()), true);
  for (const over of [{ lightOn: false }, { hiding: true }, { hp: 0 }, { id: 'bot' }, { lightOn: 'yes' }]) assert.equal(shutBy(mate(over)), false, JSON.stringify(over));
  const game = visit({ light: false, others: [mate()] });
  step(game, 1);
  game.multiplayer.remotePlayers.clear(); // they have left the party
  step(game, 1.3);
  assert.ok(!isBarred(game.room.flowers.list[0]));
  assert.equal(game.room.flowers.guests.length, 1);
});

test('the note about them is shown once in a run, and only for your own light', () => {
  const game = visit();
  before(game, 0, 3);
  step(game, 1);
  game.itemLightOn = false; step(game, 2);
  game.itemLightOn = true; step(game, 1);
  assert.deepEqual(game.log.banners, [FLOWER_WORDS.first]);
  game.room.interactables[0].onInteract();
  assert.equal(game.log.banners.length, 2, 'E at a shut flower says it again');
  game.runId = 'two';
  game.itemLightOn = false; step(game, 2);
  game.itemLightOn = true; step(game, 1);
  assert.equal(game.log.banners.length, 3);
});

test('nothing holds your feet any more, and E is free for other things; the Drip keeps its own', () => {
  const read = (file) => fs.readFileSync(new URL(`../src/${file}`, import.meta.url), 'utf8');
  const source = ['legacyGame.js', 'entities/frights.js', 'entities/frightRules.js'].map(read).join('\n');
  for (const old of ['rooted', 'tearLoose', 'creeperSpots', 'CREEPER', 'Thorns', 'ankles']) assert.ok(!source.includes(old), `${old} is still there`);
  assert.match(read('legacyGame.js'), /if \(this\.tearDrip\(\)\) return;/);
  assert.equal(visit().tearDrip(), false, 'with nothing on your face the key goes on to the door');
});

test('about one wardrobe in fifteen is taken, and none in the first rooms', () => {
  let taken = 0; let all = 0; let without = 0;
  for (let seed = 1; seed <= 300; seed++) {
    let here = 0;
    for (let room = 1; room < 100; room++) for (let i = 0; i < 2; i++) {
      const yes = isTaken(room, i, seed);
      if (room < 12) assert.equal(yes, false);
      else { all += 1; if (yes) here += 1; }
    }
    taken += here;
    if (!here) without += 1;
  }
  assert.ok(taken / all > 0.05 && taken / all < 0.09, `${taken / all}`);
  assert.equal(without, 0);
});

test('somebody stands at every fourth window that lights up, and only at one you are looking at', () => {
  assert.deepEqual([1, 2, 3, 4, 5, 6].map(someoneAtWindow), [false, true, false, false, false, true]);
  const windows = [{ x: 4, z: -6, id: 'right' }, { x: -4, z: -6, id: 'left' }, { x: 4, z: -40, id: 'far' }, { x: 0.5, z: -1, id: 'close' }];
  assert.equal(windowInSight(windows, { x: 0, z: 0 }, { x: 0.55, z: -0.83 }).id, 'right');
  assert.equal(windowInSight(windows, { x: 0, z: 0 }, { x: 0, z: 1 }), null);
  assert.equal(windowInSight([], { x: 0, z: 0 }, { x: 0, z: 1 }), null);
});
