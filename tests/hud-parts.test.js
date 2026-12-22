import assert from 'node:assert/strict';
import fs from 'node:fs';
import test from 'node:test';
import { fuelLevel, iconFor, readMessage, slotNote } from '../src/ui/hudParts.js';
import { roomKey } from '../src/core/runRules.js';

test('messages show their kind instead of an emoji', () => {
  assert.deepEqual(readMessage('⚡ The lights flickered... Hide!'), { kind: 'danger', words: 'The lights flickered... Hide!' });
  assert.deepEqual(readMessage('👁️ Eyes appeared! Look down!'), { kind: 'danger', words: 'Eyes appeared! Look down!' });
  assert.deepEqual(readMessage('🚪 THAT WAS A FAKE DUPE DOOR! (-42 Vitality)'), { kind: 'danger', words: 'THAT WAS A FAKE DUPE DOOR! (-42 Vitality)' });
  assert.deepEqual(readMessage('🗝️ Found a Lockpick!'), { kind: 'good', words: 'Found a Lockpick!' });
  assert.deepEqual(readMessage('This drawer is already empty.'), { kind: 'info', words: 'This drawer is already empty.' });
  assert.deepEqual(readMessage('👥 5 friends'), { kind: 'info', words: '5 friends' });
  assert.deepEqual(readMessage('5 books left'), { kind: 'info', words: '5 books left' }, 'numbers are not emoji');
  assert.deepEqual(readMessage(undefined), { kind: 'info', words: '' });
});

test('slots show fuel, door numbers and counts', () => {
  assert.equal(fuelLevel({ id: 'lighter', charges: 50, maxCharges: 100 }), 0.5);
  assert.equal(fuelLevel({ id: 'flashlight', charges: 250, maxCharges: 100 }), 1);
  assert.equal(fuelLevel({ id: 'crucifix', charges: 1, maxCharges: 1 }), null);
  assert.equal(slotNote(roomKey(52)), '052');
  assert.equal(slotNote({ id: 'vitamins', charges: 2, maxCharges: 3 }), '×2');
  assert.equal(slotNote({ id: 'lockpick', charges: 50, maxCharges: 50 }), '×50');
  assert.equal(slotNote({ id: 'lighter', charges: 80, maxCharges: 100 }), '');
});

test('an icon is always one of the fixed drawings, whatever a save or another player calls an item', () => {
  for (const id of ['lighter', 'flashlight', 'key', 'lockpick', 'vitamins', 'crucifix']) assert.notEqual(iconFor(id), iconFor('something new'));
  for (const id of ['__proto__', 'constructor', '<img src=x onerror=alert(1)>', undefined]) assert.equal(iconFor(id), iconFor('something new'));
});

test('every part of the screens that the game fills is in the page', () => {
  const page = fs.readFileSync(new URL('../index.html', import.meta.url), 'utf8');
  for (const id of ['hud-layer', 'hp-text', 'hp-bar', 'stamina-track', 'stamina-bar', 'gold-count', 'crouch-badge', 'speed-badge', 'coop-hud-list', 'room-number-hud', 'room-subtitle',
    'autosave-indicator', 'btn-coop-toggle', 'btn-gfx-toggle', 'btn-fullscreen', 'btn-admin-toggle', 'btn-vscode-guide', 'btn-download-hud', 'library-hud', 'library-code-display',
    'library-books-found', 'crosshair', 'screech-indicator', 'event-banner', 'interact-prompt', 'interact-title', 'interact-desc', 'chat-feed', 'inventory-bar', 'death-modal',
    'death-header', 'death-cause', 'guiding-light-tip', 'run-end-stamp', 'btn-revive', 'btn-death-shop', 'btn-restart']) assert.equal(page.split(`id="${id}"`).length, 2, id);
});
