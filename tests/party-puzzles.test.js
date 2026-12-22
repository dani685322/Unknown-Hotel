import assert from 'node:assert/strict';
import fs from 'node:fs';
import test from 'node:test';

// The methods use the browser and Three.js, so the rules are cut out of the source and run on a small stand-in for the game.
const source = fs.readFileSync(new URL('../src/puzzleMethods.js', import.meta.url), 'utf8').replace(/\r\n/g, '\n');
const cut = (name) => { const start = source.indexOf(`\n  ${name}(`); return source.slice(start, source.indexOf('\n  },\n', start) + 5); };
const methods = new Function(`return {${['receivePuzzle', 'tellPuzzle', 'raiseGate'].map(cut).join('')}}`)();

function game(room, roomType = 'standard') {
  const calls = [];
  const lever = { type: 'lever' };
  const rooms = new Map([[room, { roomType, gate: { open: false }, interactables: [lever] }], [100, { roomType: 'finale', interactables: [] }]]);
  return {
    ...methods, calls, lever, currentRoomNum: room, isAlive: true, hotelRooms: rooms, movingGates: [], fuses: { items: new Map([[0, 1]]), taken: new Set() },
    sound: { playGate: () => calls.push('gate') }, multiplayer: { broadcast: (message) => calls.push(message.what) },
    fillFuseBox: () => calls.push('fill'), throwSwitch: () => calls.push('switch'), takeFuse: () => calls.push('fuse'), restorePuzzles: () => calls.push('restore'),
  };
}

test('nobody can solve the puzzle of a room the party is not in', () => {
  const g = game(12);
  for (const what of ['switch', 'fuses', 'fuse', 'lever']) g.receivePuzzle({ what, room: 100, index: 0 }, 'Eve');
  assert.deepEqual(g.calls, []);
});

test('a lever that a teammate pulled is pulled for everybody', () => {
  const g = game(12);
  g.receivePuzzle({ what: 'lever', room: 12 }, 'Max');
  assert.deepEqual(g.calls, ['gate']);
  assert.equal(g.lever.done, true, 'nobody is told to pull it again');
});

test('what has been done is only believed right after asking for it', () => {
  const g = game(12);
  g.receivePuzzle({ what: 'state', room: 12, puzzles: { gate: true } }, 'Eve');
  assert.deepEqual(g.calls, []);
  g.tellPuzzle('ask');
  g.receivePuzzle({ what: 'state', room: 12, puzzles: { gate: true } }, 'Max');
  assert.deepEqual(g.calls, ['ask', 'restore']);
});
