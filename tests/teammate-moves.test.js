// What a teammate's figure does: climbing into a wardrobe and out of it, shivering inside, searching drawers and picking
// things up; and Mister Lost's and the Concierge's second ways of waiting.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import test from 'node:test';
import * as THREE from 'three';
import { AVATAR_ACTIONS, WARDROBE, startAction, wardrobeStep } from '../src/entities/avatarMoves.js';

const element = () => ({ textContent: '', style: { setProperty() {} }, classList: { add() {}, remove() {}, toggle() {}, contains: () => false }, append() {} });
globalThis.document = { getElementById: () => element(), createElement: () => element() };
const { closeUpMethods } = await import('../src/closeUpMethods.js');

const creature = (name) => {
  const bytes = fs.readFileSync(new URL(`../src/assets/creatures/${name}.glb`, import.meta.url));
  const gltf = JSON.parse(bytes.subarray(20, 20 + bytes.readUInt32LE(12)).toString());
  return Object.fromEntries(gltf.animations.map((clip) => [clip.name, Math.max(...clip.samplers.map((s) => gltf.accessors[s.input].max[0]))]));
};

test('the figures have the clips that are played, and they last as long as the game thinks', () => {
  const explorer = creature('explorer');
  for (const [clip, seconds] of [['search', AVATAR_ACTIONS.search], ['pickup', AVATAR_ACTIONS.pickup], ['closet_in', WARDROBE.in], ['closet_out', WARDROBE.out]]) assert.ok(Math.abs(explorer[clip] - seconds) < 0.05, `${clip} takes ${explorer[clip]} s`);
  assert.ok(explorer.hide_shiver > 1);
  assert.ok(creature('keeper').idle_2 && creature('concierge').wait_2);
  assert.ok(startAction('search') && startAction('pickup') && !startAction('closet_in'), 'the wardrobe is not a gesture: the figure is carried');
});

test('climbing in carries the figure through open doors and leaves them ajar; climbing out brings it back and shuts them', () => {
  const walk = (phase, seconds) => Array.from({ length: Math.round(seconds * 100) + 1 }, (_, i) => wardrobeStep(phase, i / 100));
  const into = walk('in', WARDROBE.in);
  const out = walk('out', WARDROBE.out);
  const inside = wardrobeStep('inside', 7);
  assert.deepEqual([into[0].ahead, into[0].up, into[0].doors], [WARDROBE.from, 0, 0]);
  assert.ok(Math.abs(into.at(-1).ahead - inside.ahead) < 1e-9 && Math.abs(into.at(-1).up - inside.up) < 1e-9 && Math.abs(into.at(-1).doors - WARDROBE.ajar) < 1e-9);
  assert.ok(into.at(-1).done && !inside.done && inside.doors === WARDROBE.ajar, 'who hides keeps the doors ajar, so their shiver can be seen');
  assert.ok(Math.abs(out[0].ahead - inside.ahead) < 1e-9 && Math.abs(out[0].doors - WARDROBE.ajar) < 1e-9);
  assert.ok(out.at(-1).done && out.at(-1).doors === 0 && out.at(-1).up === 0 && Math.abs(out.at(-1).ahead - WARDROBE.from) < 1e-9);
  for (const steps of [into, out]) steps.forEach((step, i) => {
    if (i) assert.ok(Math.abs(step.ahead - steps[i - 1].ahead) < 0.06 && Math.abs(step.doors - steps[i - 1].doors) < 0.12, 'no jumps');
    if (Math.abs(step.ahead - 0.55) < 0.1) assert.ok(step.doors > 0.8, `nobody walks through a shut door (${step.doors.toFixed(2)} at ${step.ahead.toFixed(2)})`);
  });
});

/** A game with one room and two wardrobes against the left wall, and a teammate's figure. */
function game() {
  const wardrobe = (z) => ({ closet: { x: -4.4, z, rotY: Math.PI / 2, left: new THREE.Object3D(), right: new THREE.Object3D() } });
  const sent = [];
  const it = Object.assign(Object.create(closeUpMethods), {
    activeRooms: [{ interactables: [wardrobe(-6), { type: 'door' }, wardrobe(-12)] }], hideView: null, sent,
    multiplayer: { broadcast: (message) => sent.push(message) },
  });
  const avatar = { hiding: false, hp: 100, targetPos: new THREE.Vector3(-2.9, 1.7, -11.4), group: new THREE.Group(), action: null, closetAt: null };
  avatar.group.position.set(-2.9, 0, -11.4);
  return { it, avatar, closets: it.activeRooms[0].interactables.filter((item) => item.closet).map((item) => item.closet) };
}
const run = (it, avatar, seconds, trail) => {
  let last = null;
  for (let t = 0; t < seconds; t += 1 / 60) { last = it.updateTeammateCloset(avatar, 1 / 60, trail); if (last) avatar.group.position.set(last.x, last.y, last.z); }
  return last;
};

test('a teammate climbs into the wardrobe they chose, shivers there behind doors ajar, and climbs out to where they are', () => {
  const { it, avatar, closets: [near, far] } = game();
  Object.assign(avatar, { hiding: true, closetAt: { x: -4.4, z: -6 } }); // the one they named, not the nearest
  it.teammateCloset(avatar, true);
  assert.equal(avatar.wardrobe.closet, near);
  assert.equal(it.updateTeammateCloset(avatar, 0.01, {}).clip, 'closet_in');
  const hidden = run(it, avatar, 1.2, {});
  assert.deepEqual([hidden.clip, hidden.y.toFixed(2)], ['hide_shiver', String(WARDROBE.floor)]);
  assert.ok(Math.abs(hidden.x - (-4.4 + WARDROBE.from - WARDROBE.far)) < 0.01 && Math.abs(hidden.z + 6) < 0.01, 'inside, looking out');
  assert.ok(Math.abs(near.right.rotation.y - WARDROBE.ajar * (105 * Math.PI) / 180) < 0.01 && far.right.rotation.y === 0);
  avatar.hiding = false;
  const trail = { x: -3.1, z: -6, yaw: Math.PI / 2 };
  avatar.targetPos.set(trail.x, 1.7, trail.z);
  it.teammateCloset(avatar, true);
  assert.equal(it.updateTeammateCloset(avatar, 0.01, trail).clip, 'closet_out');
  const out = run(it, avatar, 1.3, trail);
  assert.equal(out, null);
  assert.ok(!avatar.wardrobe && near.right.rotation.y === 0 && near.left.rotation.y === -0, 'the doors are shut again');
  assert.ok(Math.abs(avatar.group.position.x - trail.x) < 0.1, 'and the figure is where its words put it');
});

test('an older page names no wardrobe: the nearest one is taken; a figure first seen inside does not climb in', () => {
  const { it, avatar, closets: [, far] } = game();
  avatar.hiding = true;
  it.teammateCloset(avatar, false);
  assert.equal(avatar.wardrobe.closet, far);
  assert.equal(it.updateTeammateCloset(avatar, 0.01, {}).clip, 'hide_shiver');
  avatar.hiding = false;
  avatar.targetPos.set(0, 1.7, -40); // carried off: a door that slammed
  it.teammateCloset(avatar, true);
  assert.ok(!avatar.wardrobe && far.right.rotation.y === 0);
});

test('a wardrobe out of sight is found later, and you never see the figure round your own eyes', () => {
  const { it, avatar, closets: [near] } = game();
  const rooms = it.activeRooms;
  it.activeRooms = [];
  Object.assign(avatar, { hiding: true, closetAt: { x: -4.4, z: -6 } });
  it.teammateCloset(avatar, true);
  assert.equal(it.updateTeammateCloset(avatar, 0.1, {}), null);
  it.activeRooms = rooms;
  assert.equal(it.updateTeammateCloset(avatar, 0.1, {}).clip, 'hide_shiver');
  it.hideView = { closet: near };
  near.right.rotation.y = 1; // your own view holds the doors
  const step = it.updateTeammateCloset(avatar, 0.1, {});
  assert.ok(step.mine && near.right.rotation.y === 1);
  avatar.hp = 0;
  assert.equal(it.updateTeammateCloset(avatar, 0.1, {}), null);
  assert.ok(!avatar.wardrobe);
});

test('whoever the Runner has rolled up is in no wardrobe, and whoever was in one has left it', () => {
  const { it, avatar, closets: [, far] } = game();
  Object.assign(avatar, { hiding: true, rolledAt: 1000 }); // hidden inside the carpet, two steps from a wardrobe
  assert.equal(it.updateTeammateCloset(avatar, 0.1, {}), null);
  assert.ok(!avatar.wardrobe && far.right.rotation.y === 0);
  avatar.rolledAt = 0;
  assert.equal(it.updateTeammateCloset(avatar, 0.1, {}).clip, 'hide_shiver');
  avatar.rolledAt = 2000;
  assert.equal(it.updateTeammateCloset(avatar, 0.1, {}), null);
  assert.ok(!avatar.wardrobe && far.right.rotation.y === 0);
});

test('searching a drawer and picking a thing up are told to the others, after the message of the deed itself', async () => {
  const { it } = game();
  const low = new THREE.Vector3(1, 0.7, -3);
  const high = new THREE.Vector3(1, 1.6, -3);
  it.reach = null;
  it.reachFor(low, 'take');
  it.sent.push({ type: 'puzzle', what: 'fuse' }); // as takeFuse does, right after its hand moves
  await null;
  assert.deepEqual(it.sent.map(({ type, clip }) => clip ?? type), ['puzzle', 'pickup']);
  it.sent.length = 0;
  it.showMates('search');
  it.reachFor(low, 'take'); // out of the drawer just searched: part of the same movement
  it.reachFor(high, 'take');
  it.reachFor(low, 'pull');
  await null;
  assert.deepEqual(it.sent.map(({ clip }) => clip), ['search', 'use']);
});
