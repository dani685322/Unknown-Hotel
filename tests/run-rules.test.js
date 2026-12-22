import assert from 'node:assert/strict';
import test from 'node:test';
import { doorOfKey, isSpentKey, keyFits, ownsAutosave, readIndexes, restartChoice, roomKey, screechSpot } from '../src/core/runRules.js';
import { avatarLoop, isGreeting, startAction, stepAction } from '../src/entities/avatarMoves.js';
import { DIFFICULTY_TIERS, difficultyTier } from '../src/data/balance.js';
import { chooseEntityEncounter } from '../src/world/legacyRoomGeneration.js';

test('a key opens its own door only, and is spent once that door is behind you', () => {
  const key = roomKey(13);
  assert.equal(key.name, 'Key 013');
  assert.equal(keyFits(key, 13), true);
  assert.equal(keyFits(key, 14), false);
  assert.equal(isSpentKey(key, 12), false);
  assert.equal(isSpentKey(key, 13), true);
  assert.equal(doorOfKey({ id: 'key', name: 'Key 040' }), 40, 'saves from before keys had a number');
  assert.equal(isSpentKey({ id: 'key', name: 'Room Key' }, 3), true, 'a key to nowhere is no use');
  assert.equal(isSpentKey({ id: 'lockpick' }, 99), false);
});

test('book lists from a save or a teammate are cleaned', () => {
  assert.deepEqual(readIndexes([0, 4, 4, 5, -1, 1.5, '2', null], 5), [0, 4]);
  assert.deepEqual(readIndexes('01234', 5), []);
  assert.deepEqual(readIndexes(undefined, 5), []);
});

test('a shared run never touches an older solo save', () => {
  assert.equal(ownsAutosave({ mode: 'client', sharedRun: true, seed: 1, savedSeed: null }), false);
  assert.equal(ownsAutosave({ mode: 'solo', sharedRun: true, seed: 1, savedSeed: 2 }), false, 'after leaving the party');
  assert.equal(ownsAutosave({ mode: 'solo', sharedRun: true, seed: 1, savedSeed: null }), true, 'nothing to lose');
  assert.equal(ownsAutosave({ mode: 'solo', sharedRun: true, seed: 1, savedSeed: 1 }), true, 'its own save');
  assert.equal(ownsAutosave({ mode: 'solo', sharedRun: false, seed: 1, savedSeed: 2 }), true);
});

test('the end screen always has a way on', () => {
  const choose = (state) => restartChoice({ inParty: false, leads: false, company: false, escaped: false, soloSave: false, ...state });
  assert.equal(choose({ inParty: true, escaped: true, company: true }), 'wait');
  assert.equal(choose({ inParty: true, escaped: true, company: true, leads: true }), 'again');
  assert.equal(choose({ inParty: true, escaped: true, leads: true }), 'new', 'alone in the party');
  assert.equal(choose({ inParty: true }), 'rejoin');
  assert.equal(choose({ soloSave: true }), 'resume');
  assert.equal(choose({ escaped: true }), 'new');
});

test('Screech always hangs inside the room and off the camera', () => {
  const room = { origin: { x: 0, z: 0 }, width: 10.5, length: 22 };
  for (const player of [{ x: 0, z: -0.55 }, { x: 4.35, z: -10 }, { x: -4.35, z: -21.1 }]) {
    for (let angle = 0; angle < 6.3; angle += 0.3) {
      const { x, z } = screechSpot(player, { x: Math.sin(angle) * 2.7, z: Math.cos(angle) * 2.7 }, room);
      assert.ok(Math.abs(x) < 5.25 && z < 0 && z > -22);
      assert.ok(Math.hypot(x - player.x, z - player.z) >= 1.2 - 1e-9);
    }
  }
});

test('difficulty: Normal is unchanged, and each step up is harder', () => {
  const { Normal } = DIFFICULTY_TIERS;
  assert.deepEqual([Normal.chance, Normal.damage, Normal.warning], [1, 1, 1]);
  assert.equal(difficultyTier(undefined), Normal);
  assert.equal(difficultyTier('constructor'), Normal);
  const monsters = Object.values(DIFFICULTY_TIERS).map(({ chance }) => {
    let count = 0;
    for (let seed = 1; seed <= 400; seed++) if (chooseEntityEncounter({ roomType: 'standard', roomNum: 40, sessionSeed: seed * 97, lastEntityRoom: 36, chance })) count++;
    return count;
  });
  for (let i = 1; i < monsters.length; i++) assert.ok(monsters[i] > monsters[i - 1], monsters.join(' '));
  const tiers = Object.values(DIFFICULTY_TIERS);
  for (let i = 1; i < tiers.length; i++) assert.ok(tiers[i].damage > tiers[i - 1].damage && tiers[i].warning < tiers[i - 1].warning);
});

test('avatars wave at greetings, and walking off cancels it', () => {
  for (const text of ['hi', 'Hey all', 'hello!', 'yo', '/wave', 'wave 👋', 'hiii']) assert.equal(isGreeting(text), true, text);
  for (const text of ['history', 'you go', 'yes', 'oh hi', '']) assert.equal(isGreeting(text), false, text);
  let action = startAction('wave');
  action = stepAction(action, 3, 0.1);
  assert.equal(action.started, false, 'still slowing down');
  action = stepAction(action, 0, 0.1);
  assert.equal(action.started, true);
  assert.equal(stepAction(action, 3, 0.1), null, 'walked off');
  let seconds = 0;
  for (let next = startAction('use'); next; next = stepAction(next, 0, 0.05)) seconds += 0.05;
  assert.ok(Math.abs(seconds - 0.6) < 0.11);
  assert.equal(avatarLoop({ speed: 0, crouching: true, scared: true }), 'crouch');
  assert.equal(avatarLoop({ speed: 0, scared: true }), 'scared');
  assert.equal(avatarLoop({ speed: 3, crouching: true }), 'sneak');
  assert.equal(avatarLoop({ speed: 6 }), 'run');
});
