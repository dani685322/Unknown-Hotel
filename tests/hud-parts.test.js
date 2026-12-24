import assert from 'node:assert/strict';
import fs from 'node:fs';
import test from 'node:test';
import { fuelLevel, iconFor, playerCount, readMessage, slotNote } from '../src/ui/hudParts.js';
import { roomKey } from '../src/core/runRules.js';
import { COVER_WORDS } from '../src/entities/coverRules.js';
import { SMALL_WORDS } from '../src/entities/smallRules.js';

test('a party of one is one player, not one players', () => {
  assert.deepEqual([1, 2, 4].map(playerCount), ['1 Player', '2 Players', '4 Players']);
});

test('messages show their kind instead of an emoji', () => {
  const { warning } = COVER_WORDS.rosace;
  assert.deepEqual(readMessage(`⚡ ${warning}`), { kind: 'danger', words: warning });
  assert.deepEqual(readMessage('🕯️ The lamps are dying, one by one.'), { kind: 'danger', words: 'The lamps are dying, one by one.' });
  assert.deepEqual(readMessage(`🚪 ${SMALL_WORDS.miscount.again(10)}`), { kind: 'info', words: '“Counted twice.” The Miscount has written you down again. That costs 10 gold.' });
  assert.deepEqual(readMessage('🗝️ A pass key.'), { kind: 'good', words: 'A pass key.' });
  assert.deepEqual(readMessage('🔕 A DO NOT DISTURB sign!'), { kind: 'good', words: 'A DO NOT DISTURB sign!' });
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
    'library-books-found', 'puzzle-title', 'hud-hour', 'run-clock', 'crosshair', 'screech-indicator', 'event-banner', 'interact-prompt', 'interact-title', 'interact-desc', 'chat-feed', 'inventory-bar', 'death-modal',
    'death-header', 'death-cause', 'death-portrait', 'end-advice', 'run-end-stamp', 'btn-revive', 'btn-death-shop', 'btn-restart']) assert.equal(page.split(`id="${id}"`).length, 2, id);
});

test('whatever the code asks the page for is there, or the code makes it itself', () => {
  const root = new URL('../src/', import.meta.url);
  const code = fs.readdirSync(root, { recursive: true }).filter((name) => name.endsWith('.js') && !/(roomtest|^game[\\/])/.test(name)).map((name) => [name, fs.readFileSync(new URL(name.replaceAll('\\', '/'), root), 'utf8')]);
  // RModel is a page of its own (rmodel.html), with its own parts; everything else belongs to the game's page.
  const own = (name) => (/^rmodel[\\/]/.test(name) ? 'rmodel' : 'index');
  const all = Object.fromEntries(['index', 'rmodel'].map((pageName) => [pageName, `${fs.readFileSync(new URL(`../${pageName}.html`, import.meta.url), 'utf8')}${code.filter(([name]) => own(name) === pageName).map(([, text]) => text).join('')}`]));
  const older = ['mobile-controls-wrapper', 'btn-touch-toggle', 'btn-download-start', 'btn-copy-start', 'admin-room-value', 'admin-hp-value', 'admin-entity-value']; // only used if a page has them
  const missing = [];
  let asked = 0;
  for (const [name, text] of code) for (const [, id] of text.matchAll(/(?:getElementById|byId)\('([\w-]+)'\)/g)) {
    asked++;
    if (older.includes(id)) continue;
    if (!new RegExp(`(?:id="|id: '|\\.id = '|create\\w*\\([^)]*')${id}["']`).test(all[own(name)])) missing.push(`${name}: ${id}`);
  }
  assert.ok(asked > 150, `${asked}`);
  assert.deepEqual([...new Set(missing)], []);
});
