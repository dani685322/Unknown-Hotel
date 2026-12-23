// What an administrator types: the words are the names players know, and each of them does what it says.
import assert from 'node:assert/strict';
import test from 'node:test';
import { registerHotelCommands } from '../src/hotelAdminCommands.js';
import { ROOM_KEYWORDS, resolveRoomTarget } from '../src/core/roomTarget.js';
import { createRoomPlan } from '../src/world/legacyRoomGeneration.js';
import { fuelLevel, iconFor } from '../src/ui/hudParts.js';
import { ITEM_NAMES } from '../src/data/itemNames.js';

const SEED = 1203;

/** A terminal and as much of the game as the commands ask for. */
function createTerminal(roomNum = 5) {
  const log = { calls: [], banners: [] };
  const spawns = (name, slot) => (...args) => { log.calls.push(name); if (slot) game[slot] = { id: `entity-${name}`, isAmbush: args[0] === true, mesh: null }; };
  const game = {
    sessionSeed: SEED, currentRoomNum: roomNum, currentRoomData: {}, isAlive: true, inventory: [], gold: 0, hp: 100, interactables: [], race: null, timeScale: 1,
    multiplayer: { myId: 'HuNao', party: null, mode: 'solo', remotePlayers: new Map(), broadcast() {} }, accountMenu: {},
    addItem(item) { this.inventory.push(item); }, legacyRoomPlan: (room) => createRoomPlan(room, SEED), hasAnnouncedMonster: () => false, showBanner: (text) => log.banners.push(text), updateHUD() {},
    spawnRushOrAmbush: spawns('rushOrAmbush', 'rushEntity'), spawnScreech: spawns('screech', 'screechEntity'), spawnEyes: spawns('eyes', 'eyesEntity'), spawnGloam: spawns('gloam', 'gloamEntity'),
    spawnGuest(kind) { log.calls.push(kind); this[`${kind}Entity`] = { id: `entity-${kind}` }; }, sendConcierge: spawns('concierge', 'conciergeEntity'), spawnFigure: spawns('figure', 'figureEntity'), takeMasterKey: spawns('seek', 'seekEntity'),
    spawnDrizzle: spawns('drizzle', 'drizzleEntity'), spawnWakeup: spawns('wakeup', 'wakeupEntity'), spawnAuditor: spawns('auditor', 'auditorEntity'), layRunner: spawns('runner', 'runnerEntity'),
    warpToRoom(room) { this.currentRoomNum = room; return true; },
  };
  const commands = {};
  const admin = { game, commands, register: (name, help, run, more) => { commands[name] = { help, run, ...more }; }, close() {}, can: () => true, available: () => Object.keys(commands), sendTo: () => true };
  registerHotelCommands(admin);
  return { game, log, commands, type: (line) => { const [name, ...args] = line.split(' '); return commands[name].run(args); } };
}

test('give puts the real thing into the bag, whatever it is called on the terminal', () => {
  const { game, type } = createTerminal();
  for (const [word, id] of [['lighter', 'lighter'], ['torch', 'flashlight'], ['coffee', 'vitamins'], ['hairpin', 'lockpick'], ['sign', 'crucifix'], ['key', 'key']]) {
    assert.match(type(`give ${word}`), /^Added /, word);
    const item = game.inventory.at(-1);
    assert.equal(item.id, id, word);
    assert.notEqual(iconFor(item.id), iconFor('something new'), `${word} has a picture`);
    if (id !== 'key') assert.equal(item.name, ITEM_NAMES[id], 'and the name it has everywhere');
  }
  assert.equal(fuelLevel(game.inventory[1]), 1, 'a torch that shines');
  assert.match(type('give torch'), /Already carrying/);
  assert.equal(type('give crucifix').startsWith('Usage: give <lighter|torch|coffee|hairpin|sign|key|receipt>'), true, 'the old words are gone');
  const fresh = createTerminal();
  assert.equal(fresh.type('give receipt'), 'Added Paid receipt.');
  assert.deepEqual([fresh.game.inventory[0].id, fresh.game.inventory[0].name, fresh.game.inventory[0].charges], ['receipt', ITEM_NAMES.receipt, 2]);
  assert.notEqual(iconFor('receipt'), iconFor('something new'), 'and it has a picture');
});

test('spawn knows every guest by name and sends for the right one', () => {
  const who = { rosace: 'rushOrAmbush', girandole: 'rushOrAmbush', latchling: 'screech', gazelier: 'eyes', gloam: 'gloam', porter: 'porter', linen: 'linen', sitter: 'sitter', concierge: 'concierge', butler: 'figure', latchkey: 'seek', clatter: 'rushOrAmbush', stoker: 'figure', drizzle: 'drizzle', wakeup: 'wakeup', alarm: 'wakeup', auditor: 'auditor', runner: 'runner' };
  for (const [name, call] of Object.entries(who)) {
    const { game, log, type } = createTerminal();
    assert.match(type(`spawn ${name}`), new RegExp(`Here comes the ${name}`), name);
    assert.deepEqual(log.calls, [call], name);
    if (name === 'girandole') assert.equal(game.rushEntity.isAmbush, true);
    assert.equal(game.assisted, true, 'no badges in such a run');
  }
});

test('rooms are listed and found by the words on the terminal, and no key of the code is shown', () => {
  const { type } = createTerminal();
  const all = type('rooms all');
  assert.equal(all.split('\n').length, 101, 'a hundred doors and the way out');
  assert.doesNotMatch(all, /\b(dupe|seek)\b/);
  assert.match(all, /^ {2}071 {2}chase/m, 'the Long Way Round is at Door 071');
  const two = type('rooms miscount');
  assert.ok(two.split('\n').length > 1 && two.split('\n').every((line) => line.includes('miscount')));
  const planAt = (room) => createRoomPlan(room, SEED);
  assert.equal(planAt(resolveRoomTarget('miscount', { current: 5, planAt })).roomType, 'dupe');
  for (const word of ['dupe', 'seek']) assert.ok(!ROOM_KEYWORDS.includes(word), word);
  for (const { help } of Object.values(createTerminal().commands)) assert.doesNotMatch(help, /\b(dupe|seek|rush|ambush|screech|figure|crucifix|vitamins|lockpick)\b/i);
});
