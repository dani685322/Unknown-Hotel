import assert from 'node:assert/strict';
import test from 'node:test';
import * as THREE from 'three';
import { lampMethods, lampsPassed } from '../src/entities/lamps.js';

test('only the lamps on the way break, each of them once', () => {
  const lamps = [{ z: -4 }, { z: -9 }, { z: -16 }];
  assert.deepEqual(lampsPassed(lamps, -3, -10).map(({ z }) => z), [-4, -9]);
  assert.deepEqual(lampsPassed(lamps, -10, -20).map(({ z }) => z), [-16]);
  assert.deepEqual(lampsPassed(lamps, -20, -10).map(({ z }) => z), [-16], 'also on the way back');
  assert.deepEqual(lampsPassed(lamps, -5, -5), []);
});

test('a broken lamp goes dark, loses its flames, and its splinters are cleaned up', () => {
  const flame = new THREE.Mesh(new THREE.BoxGeometry(), new THREE.MeshBasicMaterial({ name: 'glow-flame' }));
  const chandelier = new THREE.Group();
  chandelier.add(flame);
  chandelier.position.set(0, 4.7, -8);
  const entry = { group: chandelier, breaks: true, dim: 1 };
  const safe = { group: new THREE.Group(), dim: 1 };
  const room = { origin: { z: -100 }, group: new THREE.Group(), roomLights: [entry, safe] };
  const game = Object.assign(Object.create(lampMethods), { activeRooms: [room], sound: {} });
  game.breakLamps(-100, -120);
  game.breakLamps(-100, -120);
  assert.equal(entry.dead, true);
  assert.equal(flame.visible, false);
  assert.equal(safe.dead, undefined, 'the lamps of the big rooms only dim');
  assert.equal(game.flyingGlass.length, 1);
  for (let i = 0; i < 80; i++) game.updateGlass(1 / 60);
  assert.equal(game.flyingGlass.length, 0);
  assert.equal(room.group.children.length, 0);
});
