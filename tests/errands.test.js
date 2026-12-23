import assert from 'node:assert/strict';
import test from 'node:test';
import {
  carriedBy, countDone, createErrand, dropAbsent, errandState, fits, hearNews, isDone, mergeErrand, newer, newsOf, put, putDown, readErrand, restoreErrand, roomLeft, sendHome, take, whereIs,
} from '../src/core/errands.js';
import { createSeededRng } from '../src/world/legacyRoomGeneration.js';

const at = (x, z) => ({ x, y: 1, z, rotY: 0, stand: { x, z: z + 1 } });
const bounds = { minX: -5, maxX: 5, minZ: -20, maxZ: 0 };
/** Three things with signs, and four places: one for each of the first two signs, one nobody needs, and a wide one for everything. */
const errand = () => createErrand({
  bounds,
  things: [{ sign: 'key', ...at(1, -2) }, { sign: 'bell', ...at(2, -2) }, { sign: 'moon', ...at(3, -2) }],
  places: [{ sign: 'key', wrong: 'falls', ...at(-1, -9) }, { sign: 'bell', wrong: 'stays', ...at(-2, -9) }, { sign: 'crown', wrong: 'falls', ...at(-3, -9) }, { sign: 'moon', holds: 1, ...at(-4, -9) }],
});
const types = (events) => events.map(({ type }) => type);

test('one thing at a time, and nobody takes what somebody else has', () => {
  const e = errand();
  assert.deepEqual(take(e, 'Ann', 0), [{ type: 'taken', who: 'Ann', thing: 0 }]);
  assert.deepEqual(take(e, 'Bob', 0), []);
  assert.deepEqual(take(e, 'Ann', 1), [], 'both hands are full');
  assert.deepEqual(types(take(e, 'Bob', 1)), ['taken']);
  assert.deepEqual([carriedBy(e, 'Ann'), carriedBy(e, 'Bob'), carriedBy(e, 'Cat')], [0, 1, -1]);
  assert.equal(whereIs(e, 0), null, 'it is in her hands');
  assert.deepEqual(whereIs(e, 2), { x: 3, y: 1, z: -2, rotY: 0 });
  for (const bad of ['', null, 7, '__proto__', 'x'.repeat(41)]) assert.deepEqual(take(e, bad, 2), []);
  for (const bad of [3, -1, 1.5, '0', null]) assert.deepEqual(take(e, 'Cat', bad), []);
});

test('a thing stays where it belongs, falls down where it does not, or stays in your hands', () => {
  const e = errand();
  assert.deepEqual(put(e, 'Ann', 0), [], 'empty hands bring nothing');
  take(e, 'Ann', 0);
  assert.ok(fits(e, 0, 0) && !fits(e, 0, 1) && !fits(e, 0, 9));
  assert.deepEqual(put(e, 'Ann', 2), [{ type: 'wrong', who: 'Ann', thing: 0, place: 2, first: true }]);
  assert.deepEqual(whereIs(e, 0), { x: -3, y: 0, z: -8, rotY: 0 }, 'on the floor, where people can stand');
  take(e, 'Ann', 0);
  assert.equal(put(e, 'Ann', 1)[0].first, false);
  assert.equal(carriedBy(e, 'Ann'), 0, 'this place gives it back');
  assert.deepEqual(put(e, 'Ann', 0), [{ type: 'right', who: 'Ann', thing: 0, place: 0, count: 1 }]);
  assert.deepEqual(take(e, 'Bob', 0), [], 'what has been brought stays');
  take(e, 'Bob', 1); put(e, 'Bob', 1);
  take(e, 'Bob', 2);
  assert.deepEqual(types(put(e, 'Bob', 3)), ['right', 'done']);
  assert.ok(isDone(e));
});

test('whoever leaves lets go: where he was last seen, or else it is back where it was at first', () => {
  const e = errand();
  take(e, 'Ann', 0); take(e, 'Bob', 1); take(e, 'Cat', 2);
  assert.deepEqual(dropAbsent(e, ['Cat'], { Ann: { x: 2, z: -5 }, Bob: { x: 99, z: 0 } }), [{ type: 'down', who: 'Ann', thing: 0 }, { type: 'home', who: 'Bob', thing: 1 }]);
  assert.deepEqual([whereIs(e, 0).x, whereIs(e, 1).x, carriedBy(e, 'Cat')], [2, 2, 2]);
  assert.deepEqual(types(take(e, 'Cat', 0)), [], 'she still has hers');
  assert.deepEqual(sendHome(e, 'Cat'), [{ type: 'home', who: 'Cat', thing: 2 }]);
  assert.deepEqual(putDown(e, 'Cat', { x: 0, z: -3 }), []);
  for (const place of [{ x: Number.NaN, z: 1 }, null, {}, { x: '1', z: -1 }]) { take(e, 'Cat', 2); assert.deepEqual(types(putDown(e, 'Cat', place)), ['home']); }
});

test('two who reach for the same thing in the same moment agree about who has it', () => {
  const [ann, bob, cat] = [errand(), errand(), errand()];
  take(ann, 'Ann', 0); take(bob, 'Bob', 0);
  const [fromAnn, fromBob] = [newsOf(ann, 0), newsOf(bob, 0)];
  assert.deepEqual(hearNews(ann, fromBob, 'Bob', 'Ann'), []);
  assert.deepEqual(hearNews(bob, fromAnn, 'Ann', 'Bob'), [{ type: 'lost', who: 'Bob', thing: 0 }, { type: 'taken', who: 'Ann', thing: 0 }]);
  hearNews(cat, fromBob, 'Bob'); hearNews(cat, fromAnn, 'Ann');
  assert.deepEqual([carriedBy(ann, 'Ann'), carriedBy(bob, 'Ann'), carriedBy(cat, 'Ann')], [0, 0, 0]);
  assert.equal(carriedBy(bob, 'Bob'), -1, 'his hands are empty again');
});

test('two who fill the last gap in the same moment: one thing stays, the other lies before it', () => {
  const make = () => createErrand({ bounds, things: [at(1, -2), at(2, -2)], places: [{ holds: 1, ...at(-1, -9) }] }); // any thing fits
  const [ann, bob] = [make(), make()];
  take(ann, 'Ann', 0); take(bob, 'Bob', 1); put(ann, 'Ann', 0); put(bob, 'Bob', 0);
  const [a, b] = [errandState(ann), errandState(bob)];
  mergeErrand(ann, b, 'Ann'); mergeErrand(bob, a, 'Bob');
  assert.deepEqual(errandState(ann), errandState(bob));
  assert.deepEqual([countDone(ann), roomLeft(ann, 0), whereIs(ann, 1).z, isDone(ann)], [1, 0, -8, false]);
});

test('whoever comes late sees the same as everybody else', () => {
  const [host, late] = [errand(), errand()];
  take(host, 'Ann', 0); put(host, 'Ann', 0); take(host, 'Bob', 1); take(host, 'Ann', 2); putDown(host, 'Ann', { x: 0, z: -7 });
  const events = mergeErrand(late, JSON.parse(JSON.stringify(errandState(host))), 'Zoe');
  assert.deepEqual(types(events), ['right', 'taken', 'down']);
  assert.deepEqual(errandState(late), errandState(host));
  assert.deepEqual(mergeErrand(late, errandState(host), 'Zoe'), [], 'nothing new the second time');
  put(host, 'Bob', 1); take(host, 'Bob', 2); put(host, 'Bob', 3);
  assert.deepEqual(types(mergeErrand(late, errandState(host))), ['right', 'right', 'done']);
});

test('a save goes on: what has been brought stays, and nobody holds what he held then', () => {
  const [old, fresh] = [errand(), errand()];
  take(old, 'me', 0); put(old, 'me', 2); take(old, 'me', 1); put(old, 'me', 1); take(old, 'me', 2);
  assert.equal(restoreErrand(fresh, JSON.parse(JSON.stringify(errandState(old)))), true);
  assert.deepEqual([countDone(fresh), fresh.mistakes, carriedBy(fresh, 'me')], [1, 1, -1]);
  assert.deepEqual([whereIs(fresh, 0).y, whereIs(fresh, 2)], [0, { x: 3, y: 1, z: -2, rotY: 0 }]);
  for (const bad of [null, 5, {}, { now: [] }, { now: 'abc' }]) assert.equal(restoreErrand(errand(), bad), false);
});

test('nonsense from the network changes nothing', () => {
  const e = errand();
  take(e, 'Ann', 0);
  const before = JSON.stringify(errandState(e));
  const good = { thing: 1, n: 1, is: 'held', by: 'Bob', place: null, x: 0, z: 0 };
  const nonsense = [null, 5, 'x', [], {}, { ...good, thing: 9 }, { ...good, thing: '1' }, { ...good, n: -1 }, { ...good, n: 1.5 }, { ...good, n: Infinity }, { ...good, n: 5000 }, { ...good, is: 'gone' }, { ...good, is: 'toString' },
    { ...good, by: '__proto__' }, { ...good, by: 7 }, { ...good, is: 'put', place: 0 }, { ...good, is: 'put', place: 99 }, { ...good, is: 'down', x: 400 }, { ...good, is: 'down', x: null }, { ...good, by: 'Cat' }];
  for (const bad of nonsense) assert.deepEqual(hearNews(e, bad, 'Bob', 'Ann'), [], JSON.stringify(bad));
  for (const bad of [null, 5, {}, { now: 5 }, { now: [] }, { now: [good] }, { now: [null, 3, 'x'] }]) assert.deepEqual(mergeErrand(e, bad, 'Ann'), []);
  assert.equal(JSON.stringify(errandState(e)), before);
  assert.deepEqual(readErrand(e, { now: [good, good, { ...good, n: 2 ** 40 }], mistakes: 1e9 }), { now: [{ n: 1, is: 'held', by: 'Bob', place: null, x: 0, z: 0 }, { n: 1, is: 'held', by: 'Bob', place: null, x: 0, z: 0 }, null], mistakes: 99 });
  mergeErrand(e, { now: [null, { ...good }, { ...good }] }, 'Ann');
  assert.equal(e.now.filter(({ by }) => by === 'Bob').length, 1, 'nobody has two things, whatever a message says');
});

test('of two versions exactly one counts, whoever asks', () => {
  const kinds = ['home', 'down', 'held', 'put'];
  const rng = createSeededRng(4);
  const any = () => { const is = kinds[Math.floor(rng() * 4)]; return { n: Math.floor(rng() * 3), is, by: is === 'held' || is === 'put' ? 'AB'[Math.floor(rng() * 2)] : null, place: is === 'put' ? 0 : null, x: is === 'down' ? Math.floor(rng() * 2) : 0, z: 0 }; };
  for (let i = 0; i < 3000; i++) {
    const [a, b, c] = [any(), any(), any()];
    if (JSON.stringify(a) !== JSON.stringify(b)) assert.notEqual(newer(a, b), newer(b, a)); else assert.equal(newer(a, b), false);
    if (newer(a, b) && newer(b, c)) assert.ok(newer(a, c));
  }
});

test('three players with slow lines do whatever they like, and agree in the end', () => {
  for (let seed = 1; seed <= 150; seed++) {
    const rng = createSeededRng(seed);
    const names = ['Ann', 'Bob', 'Cat'];
    const games = names.map(errand);
    const post = names.map(() => names.map(() => [])); // post[from][to]: letters that have not arrived yet, in order
    const deliver = (from, to) => { const letter = post[from][to].shift(); if (letter) hearNews(games[to], letter, names[from], names[to]); };
    for (let step = 0; step < 60; step++) {
      const i = Math.floor(rng() * 3);
      const had = carriedBy(games[i], names[i]);
      const thing = Math.floor(rng() * 3);
      const what = rng();
      const events = what < 0.45 ? take(games[i], names[i], thing) : what < 0.7 ? put(games[i], names[i], Math.floor(rng() * 4)) : putDown(games[i], names[i], { x: Math.floor(rng() * 5), z: -3 });
      if (events.length) names.forEach((_, to) => { if (to !== i) post[i][to].push(newsOf(games[i], had >= 0 ? had : thing)); });
      if (rng() < 0.6) deliver(Math.floor(rng() * 3), Math.floor(rng() * 3));
    }
    names.forEach((_, from) => names.forEach((__, to) => { while (post[from][to].length) deliver(from, to); }));
    for (let turn = 0; turn < 3; turn++) names.forEach((_, from) => names.forEach((__, to) => { if (from !== to) mergeErrand(games[to], errandState(games[from]), names[to]); }));
    assert.deepEqual(errandState(games[1]), errandState(games[0]), `seed ${seed}`);
    assert.deepEqual(errandState(games[2]), errandState(games[0]), `seed ${seed}`);
    names.forEach((name) => assert.ok(games[0].now.filter(({ is, by }) => is === 'held' && by === name).length <= 1));
  }
});
