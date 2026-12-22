// What went wrong or was wished for while playing together on December 22.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';
import { HEART, heartOf, voicesOf } from '../src/audio/monsterSounds.js';
import { lockAnswer } from '../src/core/puzzles.js';
import { layOutHotel, whereTheyStand, withinReach } from '../src/world/hotelLayout.js';

const hotel = layOutHotel(1203);
const layout = JSON.parse(readFileSync(new URL('../src/assets/rooms/library-layout.json', import.meta.url), 'utf8'));

test('a teammate stands where they really are, however far ahead our own door is', () => {
  const leader = { room: 59, z: hotel[59].originZ - 7 };
  const told = leader.z - hotel[59].originZ; // what the message holds
  const seen = whereTheyStand(hotel, 59, told, hotel[66].originZ); // we have already opened Door 066
  assert.ok(Math.abs(seen - leader.z) < 1e-9);
  assert.ok(withinReach(hotel, 51, 66, seen), 'we can walk to them, so they are shown');
  assert.ok(!withinReach(hotel, 51, 66, hotel[80].originZ - 5), 'too far ahead');
  assert.ok(!withinReach(hotel, 51, 66, hotel[40].originZ - 5), 'behind a door that has shut');
  assert.equal(whereTheyStand(hotel, 101, -3, -200), -203, 'whoever has already left the hotel has no room any more');
  assert.equal(whereTheyStand(undefined, 5, -3, -200), -203);
  assert.equal(withinReach(undefined, 0, 5, -3), false);
});

test('a heartbeat instead of a monster noise: it starts when he comes near and gets faster and louder', () => {
  assert.equal(heartOf(HEART.from + 0.1), null);
  assert.equal(heartOf(NaN), null);
  const beats = [13, 10, 7, 4, 2, 1].map(heartOf);
  beats.slice(1).forEach((beat, i) => assert.ok(beat.gap <= beats[i].gap && beat.level >= beats[i].level));
  assert.ok(beats[0].gap > 1 && beats.at(-1).gap < 0.4 && beats.at(-1).level === 1);
  for (const kind of ['figure', 'stoker']) assert.deepEqual(voicesOf({ playerPos: { x: 0, z: 0 }, figureEntity: { kind, hunting: true, mesh: { position: { x: 0, z: 3 } } } }), [], kind);
});

test('the lock says why it stays shut', () => {
  assert.match(lockAnswer(5, false), /note/);
  assert.match(lockAnswer(3, true), /2 of the books/);
  assert.match(lockAnswer(5, true), /sign/);
});

test('every book in the library stands on a shelf of a bookcase, between the other books', () => {
  const cases = layout.placements.filter(({ piece }) => /^bookcase_[ab]$/.test(piece));
  assert.equal(layout.bookSpots.length, 12);
  for (const spot of layout.bookSpots) {
    assert.ok([1.145, 1.625].includes(spot.y), 'on one of the two shelves around eye level');
    const on = cases.find(({ x, z, rotY = 0 }) => {
      const [dx, dz] = [spot.x - x, spot.z - z];
      const along = Math.abs(dx * Math.cos(rotY) - dz * Math.sin(rotY));
      const out = Math.abs(dx * Math.sin(rotY) + dz * Math.cos(rotY));
      return along < 1.4 && out > 0.35 && out < 0.5;
    });
    assert.ok(on, `the book at ${spot.x}, ${spot.z}`);
  }
});
