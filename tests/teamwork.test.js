import assert from 'node:assert/strict';
import test from 'node:test';
import { GESTURES, HELP_REACH, HELP_SECONDS, canWaitForHelp, downSeconds, gestureFromChat, stepDown, stepHelp } from '../src/core/teamwork.js';
import { AVATAR_ACTIONS } from '../src/entities/avatarMoves.js';

test('you only wait for help when a real teammate can still come', () => {
  const here = { inParty: true, room: 12 };
  assert.ok(canWaitForHelp(here, [{ hp: 80, room: 12 }]));
  assert.ok(canWaitForHelp(here, [{ hp: 80, room: 13 }]), 'one door further is near enough');
  assert.ok(!canWaitForHelp(here, [{ hp: 0, room: 12 }]), 'they are down too');
  assert.ok(!canWaitForHelp(here, [{ hp: 80, room: 40 }]));
  assert.ok(!canWaitForHelp(here, [{ hp: 100, room: 12, bot: true }]), 'the hotel buddy cannot help');
  assert.ok(!canWaitForHelp({ inParty: false, room: 12 }, []));
});

test('the time on the floor gets shorter with every fall and ends when nobody is left', () => {
  assert.deepEqual([1, 2, 3, 4, 9].map(downSeconds), [28, 20, 14, 10, 10]);
  const wait = (down, alive) => { let time = 0; while (stepDown(down, 0.1, alive) === 'waiting') time += 0.1; return time; };
  assert.ok(Math.abs(wait({ left: 28 }, true) - 28) < 0.3);
  assert.ok(wait({ left: 28 }, false) < 2, 'no use in waiting when everyone is down');
});

test('helping needs you to stay close and still until the end', () => {
  const near = { distance: 1.2, moving: false, stillDown: true };
  const help = { time: 0 };
  let steps = 0;
  while (stepHelp(help, 0.1, near) === 'helping') steps++;
  assert.ok(Math.abs(steps * 0.1 - HELP_SECONDS) < 0.2);
  assert.equal(stepHelp({ time: 1 }, 0.1, { ...near, moving: true }), 'stopped');
  assert.equal(stepHelp({ time: 1 }, 0.1, { ...near, distance: HELP_REACH + 1 }), 'stopped');
  assert.equal(stepHelp({ time: 1 }, 0.1, { ...near, stillDown: false }), 'stopped');
});

test('gestures come from their keys and from the chat, and every one has a movement', () => {
  assert.equal(gestureFromChat('/e dance'), 'dance');
  assert.equal(gestureFromChat(' /emote Point '), 'point');
  assert.equal(gestureFromChat('/wave'), 'wave');
  assert.equal(gestureFromChat('/tp 50'), null);
  assert.equal(gestureFromChat('dance with me'), null);
  assert.equal(gestureFromChat('/e constructor'), null);
  GESTURES.forEach(({ clip }) => assert.ok(AVATAR_ACTIONS[clip] > 0.5, clip));
});
