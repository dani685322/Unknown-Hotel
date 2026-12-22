import assert from 'node:assert/strict';
import test from 'node:test';
import {
  CLOSET_IN_SECONDS, CLOSET_OUT_SECONDS, DRAWERS, PEEK, chooseTarget, climbIn, climbOut, closetSpots, fillDrawers, findLabel, turnBetween,
} from '../src/core/closeUp.js';
import { createSeededRng } from '../src/world/legacyRoomGeneration.js';

test('climbing into a wardrobe: doors open first, then you are inside, then only a gap is left', () => {
  assert.deepEqual(climbIn(0), { doors: 0, inside: 0, turned: 0, done: false });
  const middle = climbIn(CLOSET_IN_SECONDS * 0.5);
  assert.equal(middle.doors, 1);
  assert.ok(middle.inside > 0.5 && middle.turned > 0.2);
  const hidden = climbIn(CLOSET_IN_SECONDS);
  assert.ok(Math.abs(hidden.doors - PEEK) < 1e-9 && hidden.inside === 1 && hidden.turned === 1 && hidden.done);
  for (let time = 0, before = 0; time <= CLOSET_IN_SECONDS; time += 0.02) { // never through a door that is still shut
    const { inside, doors } = climbIn(time);
    assert.ok(inside >= before);
    if (inside > 0.02 && inside < 0.98) assert.ok(doors > 0.7, `inside ${inside.toFixed(2)} with doors at ${doors.toFixed(2)}`);
    before = inside;
  }
});

test('climbing out leaves the doors shut and you outside', () => {
  assert.ok(Math.abs(climbOut(0).doors - PEEK) < 1e-9 && climbOut(0).inside === 1);
  const out = climbOut(CLOSET_OUT_SECONDS);
  assert.ok(out.doors < 1e-9 && out.inside < 1e-9 && out.done);
});

test('from inside you look out of the front, and you come out in front of the doors', () => {
  for (const rotY of [0, Math.PI / 2, -Math.PI / 2, Math.PI]) {
    const { front, eyes, yaw } = closetSpots({ x: 4, z: -9, rotY });
    const look = { x: -Math.sin(yaw), z: -Math.cos(yaw) };
    assert.ok((front.x - eyes.x) * look.x + (front.z - eyes.z) * look.z > 1.3);
  }
  assert.ok(Math.abs(turnBetween(3, -3, 1) - (2 * Math.PI - 3)) < 1e-9, 'turns the short way round');
});

test('drawers are the same for everyone in a run, and the key is always in exactly one of them', () => {
  for (let seed = 1; seed < 400; seed++) {
    const drawers = fillDrawers(createSeededRng(seed), 52);
    assert.deepEqual(drawers, fillDrawers(createSeededRng(seed), 52));
    assert.equal(drawers.length, DRAWERS.length);
    assert.equal(drawers.filter(({ find }) => find?.kind === 'roomkey' && find.door === 52).length, 1);
    drawers.forEach(({ junk }, i) => {
      assert.ok(junk.length <= (DRAWERS[i].wide ? 4 : 2));
      assert.equal(new Set(junk.map(({ kind }) => kind)).size, junk.length, 'no two of the same junk side by side');
    });
    assert.ok(fillDrawers(createSeededRng(seed)).every(({ find }) => find?.kind !== 'roomkey'));
  }
});

test('a room is worth searching without making anyone rich', () => {
  const totals = {};
  let gold = 0;
  const dressers = 6000;
  for (let seed = 0; seed < dressers; seed++) for (const { find } of fillDrawers(createSeededRng(seed * 31 + 7))) if (find) { totals[find.kind] = (totals[find.kind] ?? 0) + 1; gold += find.gold ?? 0; }
  const perRoom = (kind) => (totals[kind] * 2) / dressers;
  assert.ok(Object.values(totals).reduce((sum, n) => sum + n, 0) * 2 / dressers > 3, 'about half of the eight drawers hold something');
  assert.ok(perRoom('crucifix') > 0.05 && perRoom('crucifix') < 0.11, `crucifixes ${perRoom('crucifix')}`);
  assert.ok(gold * 2 / dressers > 8 && gold * 2 / dressers < 18, `gold per room ${gold * 2 / dressers}`);
  assert.equal(findLabel({ kind: 'roomkey', door: 7 }), 'Key to Door 007');
  assert.equal(findLabel(null), '');
});

test('E uses what you look at, not only what is nearest', () => {
  const eyes = { x: 0, y: 1.7, z: 0 };
  const at = (x, y, z, more = {}) => ({ worldPos: { x, y, z }, ...more });
  const look = (to) => { const d = Math.hypot(to.x, to.y - 1.7, to.z); return { x: to.x / d, y: (to.y - 1.7) / d, z: to.z / d }; };
  const top = at(0, 1.0, -1.2, { near: true });
  const bottom = at(0, 0.42, -1.2, { near: true });
  const door = at(1.5, 1.5, 1.5);
  const items = [top, bottom, door];
  assert.equal(chooseTarget(eyes, look(top.worldPos), items), top);
  assert.equal(chooseTarget(eyes, look(bottom.worldPos), items), bottom);
  assert.equal(chooseTarget(eyes, look(door.worldPos), items), door);
  assert.equal(chooseTarget(eyes, look({ x: 0, y: 1.7, z: 5 }), [top]), null, 'drawers behind you do not count');
  assert.equal(chooseTarget(eyes, look({ x: 0, y: 1.7, z: 5 }), [at(0, 1.5, -1)])?.worldPos.z, -1, 'a door behind you still does');
  assert.equal(chooseTarget(eyes, look(top.worldPos), [{ ...top, done: true }]), null);
  assert.equal(chooseTarget(eyes, { x: 0, y: 0, z: -1 }, [at(0, 1.5, -4)]), null, 'out of reach');
});
