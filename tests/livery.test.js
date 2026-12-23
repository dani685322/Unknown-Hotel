import assert from 'node:assert/strict';
import test from 'node:test';
import { RACE, createRace } from '../src/core/raceClock.js';
import { liveryMethods } from '../src/entities/livery.js';
import { voicesOf } from '../src/audio/monsterSounds.js';

/** The parts of the game that the Livery touches when it has got somebody. */
const player = (over = {}) => {
  const log = [];
  return {
    log, isAlive: true, godmode: false, mercy: 0, isHiding: false, playerPos: { x: 0, z: -400 }, multiplayer: { myId: 'me' },
    race: Object.assign(createRace(), { running: true, pairs: 3, pause: 0, z: -400.5 }),
    tryCrucifixBanish: () => false, tellRace: (used, back) => log.push(`told ${back}`), forgetCloset() { this.isHiding = false; log.push('out of the wardrobe'); }, stopWinding: () => {},
    sound: { playScare: (kind) => log.push(kind) }, triggerJumpscareVisual: () => {}, damagePlayer: (amount, who) => log.push(`${who} ${amount}`), liveryTakes: liveryMethods.liveryTakes, ...over,
  };
};

test('a wardrobe is no help, but god mode and the moments after being helped are', () => {
  const hidden = player({ isHiding: true });
  hidden.liveryTakes();
  assert.deepEqual(hidden.log, ['out of the wardrobe', 'livery', 'The Livery 100']);
  for (const safe of [{ godmode: true }, { mercy: 1 }, { isAlive: false }, { playerPos: { x: 0, z: -500 } }]) { const one = player(safe); one.liveryTakes(); assert.deepEqual(one.log, []); }
});

test('while they stand and ring they take nobody', () => {
  const game = player();
  game.race.pause = 1;
  game.liveryTakes();
  assert.deepEqual(game.log, []);
});

test('the sign sends two pairs away and gives you a head start, once for each use', () => {
  const game = player({ tryCrucifixBanish: () => true });
  game.liveryTakes();
  assert.equal(game.race.pairs, 1);
  assert.equal(game.race.z, -400 + RACE.room);
  game.liveryTakes();
  assert.deepEqual(game.log, [`told ${-400 + RACE.room}`], 'they are too far away to take you again at once');
});

test('you hear them before you see them, and louder the nearer they are', () => {
  const level = (away) => voicesOf({ playerPos: { x: 0, z: 0 }, liveryEntity: { mesh: { position: { x: 0, z: away } } } }).find(({ kind }) => kind === 'livery')?.level;
  assert.ok(level(44) > 0.1);
  assert.ok(level(5) > level(20) && level(20) > level(40));
});
