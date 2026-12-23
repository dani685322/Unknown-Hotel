import assert from 'node:assert/strict';
import test from 'node:test';
import * as THREE from 'three';
import { LEVERS, PACE, aimedAt, fitDistance, flickLever, fuseTimes, holdLook, knifeAngle, leverOfKey, leverX, mainFree, makeLevers, readLevers, swingDoor } from '../src/core/leverBoard.js';
import { HUNTER_SPEED, LISTEN_SECONDS, STEP_SHAKE, feetHeard, hearAt, listenOn, loudest, mateSteps, stepJolt, stepOn, strideAt } from '../src/core/hearing.js';
import { FUSES } from '../src/core/puzzles.js';
import { legacyEntityMethods } from '../src/entities/LegacyEntitySystem.js';
import { puzzleMethods } from '../src/puzzleMethods.js';
import { leverMethods } from '../src/leverMethods.js';

// Just enough of a page for the box to be built and the panel in the corner to be written.
const pen = new Proxy({}, { get: () => () => ({ addColorStop() {} }), set: () => true });
const element = () => ({ classList: { add() {}, remove() {}, toggle() {} }, style: { setProperty() {} }, querySelector: () => ({}), addEventListener() {}, textContent: '', innerHTML: '' });
globalThis.document = { getElementById: element, createElement: () => ({ width: 0, height: 0, getContext: () => pen }) };

/** A player in the power house, with the real methods of the box, the board and the hunter. */
function game() {
  const sent = [];
  const sounds = [];
  const g = Object.assign(Object.create({ ...legacyEntityMethods, ...puzzleMethods, ...leverMethods }), {
    sent, sounds, sound: new Proxy({}, { get: (_, name) => () => sounds.push(name) }),
    multiplayer: { botId: 'bot', remotePlayers: new Map(), broadcast: (message) => sent.push(message) },
    currentRoomNum: 100, isAlive: true, isHiding: false, isCrouching: false, lockView: null, movingGates: [], inventory: [], selectedSlot: 0, screenShake: 0, godmode: true,
    playerPos: new THREE.Vector3(3.9, 1.7, -25.6), camHeight: 1.72, yaw: 0, pitch: 0, camera: new THREE.PerspectiveCamera(75, 16 / 9, 0.05, 100),
    moveState: { forward: false, backward: false, left: false, right: false },
    currentRoomData: { roomType: 'finale', roomLights: [], colliders: [], origin: new THREE.Vector3(), width: 22, length: 28 },
    showBanner() {}, updateHUD() {}, triggerJumpscareVisual() {}, damagePlayer() {}, reachFor() {}, hunterName: () => 'the Figure',
  });
  g.room = new THREE.Group();
  g.interactables = [];
  g.hotelRooms = new Map([[100, g.currentRoomData]]);
  g.restoreBooks = () => {};
  g.setupPowerHouse(g.room, new THREE.Vector3(), g.interactables, () => {}, () => 0.4);
  return g;
}
const wait = (g, seconds) => { for (let t = 0; t < seconds; t += 0.05) g.updatePuzzles(0.05); };
const told = (g, what) => g.sent.filter((message) => message.what === what).length;
const bringFuses = (g, count = FUSES) => { for (let i = 0; i < count; i++) g.takeFuse(i); };

test('a lever goes up once, and the main lever is free only when all four are', () => {
  const up = makeLevers();
  assert.equal(up.length, 4);
  assert.equal(flickLever(up, 2), true);
  assert.equal(flickLever(up, 2), false, 'it stays up');
  for (const bad of [-1, 4, 1.5, '1', undefined, NaN]) assert.equal(flickLever(up, bad), false, `${bad}`);
  assert.equal(mainFree(up), false);
  [0, 1, 3].forEach((i) => flickLever(up, i));
  assert.equal(mainFree(up), true);
  assert.deepEqual(readLevers([true, 'yes', 1, true, true]), [true, false, false, true]);
  assert.deepEqual(readLevers('nonsense'), [false, false, false, false]);
});

test('number keys and the places on the box', () => {
  assert.deepEqual(['Digit1', 'Numpad4', 'Digit5', 'KeyE'].map(leverOfKey), [0, 3, null, null]);
  for (let i = 0; i < LEVERS; i++) assert.equal(aimedAt(leverX(i), 0.78), i);
  assert.equal(aimedAt(0, 0.78), null, 'between the second and the third there is nothing');
  assert.equal(aimedAt(0, 0.5), 'main');
  assert.equal(aimedAt(0.6, 0.78), null);
  assert.equal(aimedAt(0, 1.2), null);
});

test('the heavy door starts slowly, swings a little past and comes to rest, however slow the pictures are', () => {
  for (const step of [1 / 60, 0.1, 0.25]) {
    const hinge = { at: 0, speed: 0 };
    let most = 0;
    for (let t = 0; t < 3; t += step) most = Math.max(most, swingDoor(hinge, true, step));
    assert.ok(most > 1.01 && most < 1.12, `runs to ${most}`);
    assert.ok(Math.abs(hinge.at - 1) < 0.02);
    for (let t = 0; t < 3; t += step) assert.ok(swingDoor(hinge, false, step) >= 0);
    assert.ok(hinge.at < 0.02);
  }
  const hinge = { at: 0, speed: 0 };
  assert.ok(swingDoor(hinge, true, 0.2) < 0.35, 'it takes a moment to get going');
});

test('the fuses click home one after another, never more than three lamps a second', () => {
  const times = fuseTimes(5);
  times.slice(1).forEach((time, i) => assert.ok(time - times[i] > 1 / 3));
  assert.ok(times[0] >= 1, 'the door is given time to open');
  assert.ok(fuseTimes(1, true)[0] < 0.5);
  assert.ok(knifeAngle(0) > 2 && knifeAngle(1) === 0);
  assert.ok(fitDistance(0.5, 0.45, 75, 0.5) > fitDistance(0.5, 0.45, 75, 1.8), 'further back on a narrow screen');
  const held = holdLook(Math.PI * 2 + 2, -1.2, 0);
  assert.ok(Math.abs(held.yaw - 0.6) < 1e-9 && held.pitch === -0.5);
});

test('everything the hunter does is at three quarters of the old pace', () => {
  assert.ok(Math.abs(HUNTER_SPEED.round - 2.55) < 1e-9 && Math.abs(HUNTER_SPEED.steps - 4.8) < 1e-9 && Math.abs(HUNTER_SPEED.noise - 4.2) < 1e-9);
});

test('who can be heard: walkers in this room, not the crouching, the hidden, the fallen or the AI helper', () => {
  assert.equal(feetHeard({ moving: true }), true);
  assert.equal(feetHeard({ moving: true, crouching: true }), false);
  assert.equal(feetHeard({ moving: true, hiding: true }), false);
  assert.equal(feetHeard({ moving: false }), false);
  const mate = (id, more) => ({ id, roomNum: 100, speed: 5, hp: 100, crouching: false, hiding: false, group: { position: new THREE.Vector3(id.length, 0, -3) }, ...more });
  const heard = mateSteps([mate('Ann'), mate('bot'), mate('Crouch', { crouching: true }), mate('Hidden', { hiding: true }), mate('Down', { hp: 0 }), mate('Still', { speed: 0.3 }), mate('Elsewhere', { roomNum: 99 })], 100, 'bot');
  assert.deepEqual(heard, [{ x: 3, z: -3 }]);
  assert.deepEqual(loudest({ x: 0, z: 0 }, [{ x: 9, z: 0 }, { x: 0, z: 2 }]), { x: 0, z: 2 });
  let memory = hearAt({ x: 1, z: 2 });
  for (let t = 0; t < LISTEN_SECONDS - 0.11; t += 0.1) memory = listenOn(memory, 0.1);
  assert.ok(memory);
  assert.equal(listenOn(memory, 0.2), null);
});

const puppet = () => ({ clip: null, play(clip) { this.clip = clip; }, update() {} });
function hunted() {
  const g = game();
  g.figureEntity = { mesh: new THREE.Group(), creature: puppet(), listenIn: 1, pause: 0, stagger: 0, next: 0, patrol: [{ x: -8, z: -4 }, { x: 8, z: -4 }] };
  g.figureEntity.mesh.position.set(0, 0, -3);
  g.playerPos.set(0, 1.7, -20);
  return g;
}
const hunt = (g, seconds) => { for (let t = 0; t < seconds; t += 0.05) g.updateEntities(0.05, t, new THREE.Vector3(0, 0, -1)); };
const awayFrom = (g, x, z) => Math.hypot(g.figureEntity.mesh.position.x - x, g.figureEntity.mesh.position.z - z);

test('the Figure goes to where it last heard you, listens there three seconds, and goes back to its round', () => {
  const g = hunted();
  g.moveState.forward = true;
  hunt(g, 0.5);
  g.moveState.forward = false;
  g.playerPos.set(9, 1.7, -26); // gone without a sound
  let last = g.figureEntity.mesh.position.clone();
  let arrived = null;
  let left = null;
  for (let t = 0; t < 12; t += 0.05) {
    g.updateEntities(0.05, t, new THREE.Vector3(0, 0, -1));
    assert.ok(last.distanceTo(g.figureEntity.mesh.position) <= 0.05 * 4.8 + 1e-6, 'never faster than three quarters of before');
    last = g.figureEntity.mesh.position.clone();
    if (arrived === null && awayFrom(g, 0, -20) < 0.01) arrived = t;
    else if (arrived !== null && left === null && awayFrom(g, 0, -20) > 0.01) left = t;
    else if (arrived !== null && left === null && g.figureEntity.heard && t > arrived + 0.1) assert.equal(g.figureEntity.creature.clip, 'listen');
  }
  assert.ok(arrived !== null && arrived < 4, 'it came to the very place');
  assert.ok(left - arrived >= 3 && left - arrived < 3.2, `it stayed ${left - arrived} s`);
  assert.equal(g.figureEntity.heard, null);
  assert.equal(g.figureEntity.creature.clip === 'charge', false);
});

test('its footfalls: a longer stride the faster it goes, one to three a second, felt only near it', () => {
  assert.ok(strideAt(HUNTER_SPEED.round) < strideAt(HUNTER_SPEED.steps), 'longer strides when it hurries');
  for (const speed of Object.values(HUNTER_SPEED)) {
    const perSecond = speed / strideAt(speed);
    assert.ok(perSecond > 1 && perSecond < 3, `${perSecond.toFixed(2)} footfalls a second at ${speed} m/s`);
  }
  assert.equal(stepJolt(0), STEP_SHAKE.strongest);
  assert.ok(stepJolt(3) > stepJolt(8) && stepJolt(8) > 0, 'the closer, the harder');
  assert.equal(stepJolt(STEP_SHAKE.reach), 0);
  assert.equal(stepJolt(30), 0);
  for (const fps of [20, 60, 144]) { // the same number of footfalls however fast the pictures come
    let clock = 0;
    let landed = 0;
    for (let frame = 0; frame < fps * 10; frame++) {
      const next = stepOn(clock, HUNTER_SPEED.steps / fps, HUNTER_SPEED.steps);
      clock = next.clock;
      landed += next.landed;
    }
    assert.equal(landed, Math.floor((HUNTER_SPEED.steps * 10) / strideAt(HUNTER_SPEED.steps) + 1e-9), `${fps} pictures a second`);
  }
});

test('close by, every footfall of the hunter shakes your view and thuds; far off it does not', () => {
  const g = hunted();
  g.figureEntity.listenIn = 99; // no standing still to listen during this test
  const thuds = () => g.sounds.filter((name) => name === 'playHunterStep').length;
  hunt(g, 4); // on its round, more than 12 m from you
  assert.equal(thuds(), 0);
  assert.equal(g.screenShake, 0);
  g.playerPos.set(0, 1.7, -7); // now a few metres from its round, standing still
  hunt(g, 4);
  assert.ok(thuds() >= 5, `${thuds()} footfalls felt in 4 s`);
  assert.ok(g.screenShake > 0 && g.screenShake <= STEP_SHAKE.strongest);
});

test('a new sound takes the place of the old one, also a teammate walking', () => {
  const g = hunted();
  g.moveState.forward = true;
  hunt(g, 0.2);
  g.moveState.forward = false;
  assert.deepEqual([g.figureEntity.heard.x, g.figureEntity.heard.z], [0, -20]);
  hunt(g, 6); // it has arrived and is listening
  const mate = { id: 'Ann', roomNum: 100, speed: 5, hp: 100, group: { position: new THREE.Vector3(-6, 0, -12) } };
  g.multiplayer.remotePlayers.set('Ann', mate);
  hunt(g, 0.1);
  assert.deepEqual([g.figureEntity.heard.x, g.figureEntity.heard.z, g.figureEntity.heard.there], [-6, -12, false]);
  mate.crouching = true;
  mate.group.position.set(8, 0, -26);
  hunt(g, 2.5);
  assert.ok(awayFrom(g, -6, -12) < 0.01, 'a crouching teammate is not followed');
});

test('a full box opens into the lever board; the main lever waits for all four', () => {
  const g = game();
  bringFuses(g);
  g.useFuseBox();
  assert.equal(told(g, 'fuses'), 1);
  assert.equal(g.lockView?.kind, 'levers');
  g.useLever(0);
  assert.equal(told(g, 'breaker'), 0, 'not before the shutter is up');
  wait(g, 1);
  assert.ok(g.fuses.hinge.at > 0.5 && g.fuses.reveal === 0, 'the door is swinging');
  wait(g, 4);
  assert.equal(g.fuses.reveal, 1);
  assert.ok(g.fuses.board.slats.every((slat) => !slat.visible));
  assert.ok(g.sounds.includes('playBoxDoor') && g.sounds.includes('playShutter'));

  for (const code of ['Digit1', 'Digit1', 'Digit2', 'Numpad3']) assert.equal(g.lockKey(code), true);
  assert.equal(told(g, 'breaker'), 3, 'each lever is told once');
  g.useLever('main');
  g.throwSwitch();
  assert.equal(g.fuses.on, false);
  assert.equal(g.fuses.free, 0);
  g.lockKey('Digit4');
  wait(g, 1);
  assert.equal(g.fuses.free, 1, 'the catch is off');
  assert.ok(g.fuses.pose.every((pose) => pose === 1));
  assert.ok(g.fuses.board.lamps.every((lamp) => lamp.material.emissiveIntensity > 2));
  assert.equal(g.fuses.on, false, 'the four small ones give no power');

  g.figureEntity = { mesh: new THREE.Group() };
  g.useLever('main');
  g.useLever('main');
  g.throwSwitch();
  assert.equal(g.fuses.on, true);
  assert.equal(told(g, 'switch'), 1);
  assert.equal(g.sounds.filter((name) => name === 'playPowerUp').length, 1);
  assert.equal(g.figureEntity.heard.kind, 'noise');
  assert.ok(Math.abs(g.figureEntity.heard.x - 3.5) < 1e-9, 'it is called to the box');
});

test('the look finds the lever, E flicks it, E on nothing and Escape step back', () => {
  const g = game();
  bringFuses(g);
  g.useFuseBox();
  wait(g, 5);
  const frame = () => {
    g.updateLockView(0.05);
    g.camera.lookAt(g.camera.position.clone().add(new THREE.Vector3(-Math.sin(g.yaw) * Math.cos(g.pitch), Math.sin(g.pitch), -Math.cos(g.yaw) * Math.cos(g.pitch))));
  };
  for (let i = 0; i < 20; i++) frame();
  const eye = g.camera.position.clone();
  assert.ok(Math.abs(eye.x - 3.9) < 1e-6 && eye.z < -26, `close to the box: ${eye.z}`);
  const board = new THREE.Vector3(3.9 + leverX(1), 0.85 + 0.78, -27.42 + 0.17 + 0.215);
  g.yaw = Math.atan2(eye.x - board.x, eye.z - board.z);
  g.pitch = Math.atan2(board.y - eye.y, Math.hypot(board.x - eye.x, board.z - eye.z));
  frame();
  assert.equal(g.leverUnder(), 1);
  g.lockKey('KeyE');
  assert.deepEqual(g.fuses.up, [false, true, false, false]);
  assert.equal(g.lockView.leaving, false);
  g.yaw = 0;
  g.pitch = 0;
  frame();
  g.lockKey('KeyE');
  assert.equal(g.lockView.leaving, true);
  for (let i = 0; i < 20; i++) frame();
  assert.equal(g.lockView, null);
  g.useFuseBox();
  assert.equal(g.lockKey('KeyW'), true, 'the feet stay put');
  g.lockKey('Escape');
  assert.equal(g.lockView.leaving, true);
});

test('a box short of fuses falls shut again, and opens fully when the last ones come', () => {
  const g = game();
  bringFuses(g, 3);
  g.useFuseBox();
  assert.equal(g.lockView, null);
  wait(g, 2);
  assert.equal(g.fuses.doorOpen, true);
  wait(g, 5);
  assert.equal(g.fuses.doorOpen, false);
  assert.equal(g.fuses.reveal, 0);
  bringFuses(g);
  g.useFuseBox();
  wait(g, 5);
  assert.equal(g.fuses.reveal, 1);
});

test('teammates share the levers, and the main lever counts once', () => {
  const g = game();
  g.receivePuzzle({ what: 'fuses', room: 100 }, 'Eve'); // nothing found yet here: nothing to put in
  bringFuses(g);
  g.receivePuzzle({ what: 'fuses', room: 100 }, 'Eve');
  wait(g, 5);
  for (const index of ['1', 9, -1, null]) g.receivePuzzle({ what: 'breaker', room: 100, index }, 'Eve');
  g.receivePuzzle({ what: 'breaker', room: 99, index: 0 }, 'Eve');
  assert.deepEqual(g.fuses.up, [false, false, false, false]);
  g.receivePuzzle({ what: 'breaker', room: 100, index: 2 }, 'Eve');
  assert.deepEqual(g.fuses.up, [false, false, true, false]);
  assert.equal(g.sent.filter((message) => message.what === 'breaker').length, 0, 'what is heard is not told again');
  g.receivePuzzle({ what: 'switch', room: 100 }, 'Eve');
  g.receivePuzzle({ what: 'switch', room: 100 }, 'Max');
  assert.equal(g.fuses.on, true);
  assert.equal(g.sounds.filter((name) => name === 'playPowerUp').length, 1);
  assert.equal(told(g, 'switch'), 0);
});

test('somebody who joins late finds the levers as the others left them', () => {
  const first = game();
  bringFuses(first);
  first.useFuseBox();
  wait(first, 5);
  first.useLever(0);
  first.useLever(3);
  const late = game();
  late.restorePuzzles(JSON.parse(JSON.stringify(first.puzzleState())));
  assert.deepEqual(late.fuses.up, [true, false, false, true]);
  assert.equal(late.fuses.reveal, 1);
  assert.equal(late.fuses.hinge.at, 1);
  assert.equal(late.fuses.on, false);
  assert.equal(late.sent.length, 0);
  first.useLever(1);
  first.useLever(2);
  first.useLever('main');
  const later = game();
  later.restorePuzzles(first.puzzleState());
  assert.equal(later.fuses.on, true);
  assert.ok(mainFree(later.fuses.up));
  assert.equal(later.sent.length, 0);
  assert.ok(PACE.shut > 0);
});
