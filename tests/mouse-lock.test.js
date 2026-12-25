// Pausing when the mouse lets go. A lock that the canvas held and then lost without the game asking for it (Escape, another window)
// freezes a solo night until "Click to go back in", and a party plays on under its plate. The releases the game asks for (a menu,
// the chat, the Admin terminal, the morning) and the lever board closing itself are not losses.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import test from 'node:test';
import { MouseLock, mouseNotice } from '../src/core/mouseLock.js';

const read = (file) => fs.readFileSync(new URL(`../${file}`, import.meta.url), 'utf8').replace(/\r\n/g, '\n');

test('a view that is only dragged never held the mouse, so losing nothing pauses nothing', () => {
  const lock = new MouseLock();
  lock.change(false);
  assert.equal(lock.lost, false);
});

test('Escape or another window taking a held lock is a loss, and the canvas getting it back ends the loss', () => {
  const lock = new MouseLock();
  lock.change(true);
  lock.change(false);
  assert.equal(lock.lost, true);
  lock.change(true);
  assert.equal(lock.lost, false);
});

test('a release the game asks for is not a loss, and the next loss the player causes still is', () => {
  const lock = new MouseLock();
  lock.change(true);
  lock.askToLetGo(); // a menu, the chat, the Admin terminal or the morning is about to open
  lock.change(false);
  assert.equal(lock.lost, false);
  lock.change(true);
  lock.change(false);
  assert.equal(lock.lost, true);
});

test('the lever board closes itself when the lock goes, and the night does not pause for it', () => {
  const lock = new MouseLock();
  lock.change(true);
  lock.change(false, { busy: true });
  assert.equal(lock.lost, false);
});

test('a new night is not frozen by a loss from the night before, and a loss in the new night still is', () => {
  const lock = new MouseLock();
  lock.change(true);
  lock.change(false);
  lock.reset();
  assert.equal(lock.lost, false);
  lock.change(true);
  lock.change(false);
  assert.equal(lock.lost, true);
});

test('the veil shows in a solo night that is alive, the plate in a party, and nothing while the mouse is held', () => {
  assert.equal(mouseNotice({ lost: false, solo: true, alive: true }), null);
  assert.equal(mouseNotice({ lost: false, solo: false, alive: true }), null);
  assert.equal(mouseNotice({ lost: true, solo: true, alive: true }), 'veil');
  assert.equal(mouseNotice({ lost: true, solo: false, alive: true }), 'plate');
});

test('nothing is shown over the down screen, in a solo night or in a party', () => {
  assert.equal(mouseNotice({ lost: true, solo: true, alive: false }), null, 'the down screen has its own');
  assert.equal(mouseNotice({ lost: true, solo: false, alive: false }), null, 'nobody steers from the floor');
});

test('the game freezes a solo night while the mouse is let go, the same way it does behind a menu', () => {
  const game = read('src/legacyGame.js');
  assert.match(game, /isMenuPaused\(\) \{\n\s*return this\.multiplayer\.mode === 'solo' && \(this\.isMenuOpen\(\) \|\| Boolean\(this\.mouseLock\?\.lost\)\);/);
  assert.match(game, /if \(!this\.isAlive \|\| !this\.currentRoomData \|\| this\.isMenuPaused\(\)\) \{/, 'the frame that stops the night for a menu stops it for this too');
  assert.match(game, /if \(this\.isMenuPaused\(\)\) return;/, 'the keys wait while the night does');
  assert.match(game, /this\.watchFrameRate\(frameDelta\);\n\s*this\.syncMouseNotice\(\);/);
  assert.match(game, /this\.isPaused = false;\n\s*this\.mouseLock\?\.reset\(\);/);
});

test('only a release the game made itself counts as asked for, and the lever board keeps its own close', () => {
  const game = read('src/legacyGame.js');
  assert.match(game, /document\.exitPointerLock = \(\) => \{ if \(document\.pointerLockElement\) this\.mouseLock\.askToLetGo\(\); releaseMouse\(\); \};/);
  assert.match(game, /this\.mouseLock\.change\(document\.pointerLockElement === this\.canvas, \{ busy: this\.lockView\?\.kind === 'levers' \}\);/);
  assert.match(game, /getElementById\('mouse-veil'\)\.addEventListener\('click', \(\) => this\.regainMouse\(\)\);/);
  assert.match(game, /const shown = mouseNotice\(\{ lost, solo: this\.multiplayer\.mode === 'solo', alive: this\.isAlive \}\);/);
  assert.match(game, /&& !\(this\.isMenuOpen\(\) \|\| this\.admin\?\.opened \|\| this\.chat\?\.root\?\.classList\.contains\('is-open'\)\)/, 'the veil never covers a menu, the Admin terminal or an open chat');
  assert.match(read('src/leverMethods.js'), /document\.addEventListener\('pointerlockchange', \(\) => \{ if \(!document\.pointerLockElement && viewing\(\)\) this\.closeLockView\(\); \}\);/, 'the lever board is left as it was');
});

test('the veil and the plate are in the page with the words the game shows, and nothing in them moves or blinks', () => {
  const page = read('index.html');
  assert.match(page, /<button id="mouse-veil" type="button" class="hidden"><b>Click to go back in<\/b>/);
  assert.match(page, /<p id="mouse-plate" class="hud-plate hidden" role="status"><b>You are not steering<\/b>/);
  const rules = read('src/ui/hud.css').split('\n').filter((line) => /#mouse-(veil|plate)\b/.test(line));
  assert.ok(rules.length >= 5, `${rules.length} rules`);
  assert.ok(rules.every((line) => !/animation|transition/.test(line)), 'no animation: nothing flashes');
});
