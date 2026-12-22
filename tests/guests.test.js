import assert from 'node:assert/strict';
import test from 'node:test';
import { LINEN, PORTER, SITTER, inSight, linenStep, porterStep, sitterPose, sitterStep } from '../src/entities/guestRules.js';

const DT = 1 / 60;
/** Lets a monster live for some seconds; `player(time)` says what the player does. Returns every mode it was in. */
function live(step, seconds, player, state = {}) {
  const modes = [];
  let travelled = 0;
  for (let time = 0; time < seconds; time += DT) {
    travelled += step(state, DT, player(time, state)) * DT;
    if (state.mode && modes.at(-1) !== state.mode) modes.push(state.mode);
  }
  return { modes, travelled, state };
}

test('the Porter leaves everyone alone who keeps walking', () => {
  const { modes, travelled } = live(porterStep, 10, () => ({ playerSpeed: 6, hiding: false, distance: 5, here: true }));
  assert.deepEqual(modes, ['walk']);
  assert.ok(Math.abs(travelled - 23) < 0.2, `he covers ${travelled.toFixed(1)} m`);
});

test('the Porter comes for whoever stands still or hides, but forgives a quick start', () => {
  assert.deepEqual(live(porterStep, 3, () => ({ playerSpeed: 0, hiding: false, distance: 6, here: true })).modes, ['walk', 'notice', 'rush']);
  assert.deepEqual(live(porterStep, 3, () => ({ playerSpeed: 0, hiding: true, distance: 6, here: true })).modes, ['walk', 'notice', 'rush']);
  assert.deepEqual(live(porterStep, 3, () => ({ playerSpeed: 0, hiding: false, distance: 20, here: true })).modes, ['walk'], 'too far away to notice');
  const quick = live(porterStep, 4, (time, state) => ({ playerSpeed: state.mode === 'notice' && state.time > 0.3 ? 5 : state.mode === 'walk' && time > 1.5 ? 5 : 0, hiding: false, distance: 6, here: true }));
  assert.deepEqual(quick.modes, ['walk', 'notice', 'walk']);
});

test('running shakes the Porter off, and a sprint is faster than he is', () => {
  const { modes } = live(porterStep, 6, (time, state) => ({ playerSpeed: state.mode === 'rush' || time > 3 ? 8.8 : 0, hiding: false, distance: 6, here: true }));
  assert.deepEqual(modes, ['walk', 'notice', 'rush', 'walk']);
  assert.ok(PORTER.rush < 8.8 && PORTER.rush > 6.25, 'walking away is not enough, sprinting is');
});

test('Linen passes over whoever stands in the dark, and drops on a light', () => {
  const dark = live(linenStep, 8, () => ({ lit: false, hiding: false, distance: 2 }));
  assert.deepEqual(dark.modes, ['crawl']);
  assert.ok(dark.travelled > 16);
  assert.deepEqual(live(linenStep, 4, () => ({ lit: true, hiding: false, distance: 4 })).modes, ['crawl', 'listen', 'drop', 'crawl']);
  assert.deepEqual(live(linenStep, 4, () => ({ lit: true, hiding: true, distance: 4 })).modes, ['crawl'], 'a wardrobe hides the light');
  const late = live(linenStep, 4, (time, state) => ({ lit: state.mode !== 'listen' && time < 1.8, hiding: false, distance: 4 }));
  assert.deepEqual(late.modes, ['crawl', 'listen', 'crawl'], 'putting it out in time is enough');
  assert.ok(LINEN.patience + LINEN.listenSeconds > 1.5, 'there is time to find the F key');
});

test('Linen strikes only once', () => {
  const { modes } = live(linenStep, 12, () => ({ lit: true, hiding: false, distance: 4 }));
  assert.equal(modes.filter((mode) => mode === 'drop').length, 1);
});

test('the Sitter stands still while she is looked at and never teleports', () => {
  assert.equal(live(sitterStep, 10, () => ({ seen: true })).travelled, 0);
  const blind = live(sitterStep, 4, () => ({ seen: false }));
  assert.ok(blind.travelled > 8 && blind.travelled < SITTER.speed * 4);
  const glances = live(sitterStep, 10, (time) => ({ seen: time % 1 > 0.1 }));
  assert.equal(glances.travelled, 0, 'a quick look round is safe');
  assert.equal(live(sitterStep, 1.5, () => ({ seen: false })).travelled, 0, 'she waits a moment before the first step');
});

test('what counts as looking at her', () => {
  const eyes = { x: 0, z: 0 };
  assert.ok(inSight(eyes, { x: 0, z: -1 }, { x: 0, z: -9 }));
  assert.ok(inSight(eyes, { x: 0, z: -1 }, { x: 4, z: -6 }), 'at the side of the screen');
  assert.ok(!inSight(eyes, { x: 0, z: -1 }, { x: 9, z: -3 }));
  assert.ok(!inSight(eyes, { x: 0, z: -1 }, { x: 0, z: 5 }));
  assert.deepEqual([14, 8, 4, 1].map(sitterPose), ['pose_1', 'pose_2', 'pose_3', 'pose_4']);
});
