import assert from 'node:assert/strict';
import fs from 'node:fs';
import test from 'node:test';
import {
  BODY, BOILER, BUTLER, DINNER, DISHES, EYES, LIBRARY, REACH, SIGNS, STOKER, WINDING,
  bringThing, clatterAt, createErrandRoom, dropThing, hearRoom, inTheWay, isOpen, leaveRoom, mergeRoom, openFire, readRoom, restoreRoom, rise, roomNews, roomState, seatOf, sit, stepErrandRoom, takeOver, takeThing,
} from '../src/core/errandRooms.js';
import { carriedBy, countDone, errandState, fits, isDone, roomLeft, whereIs } from '../src/core/errands.js';
import { SYMBOLS } from '../src/core/puzzles.js';
import { createWalkGrid, findPath, lineClear, walkPath } from '../src/entities/pathing.js';

const FILES = { library: 'library', dinner: 'dining', boilerhouse: 'boilerhouse', winding: 'winder' };
const PLANS = Object.fromEntries(Object.entries(FILES).map(([kind, file]) => [kind, JSON.parse(fs.readFileSync(new URL(`../src/assets/rooms/${file}-layout.json`, import.meta.url), 'utf8'))]));
const make = (kind, seed = 7) => createErrandRoom(kind, seed, PLANS[kind]);
const laid = new Map(); // layouts never change, so every test may look at the same ones
const layoutOf = (kind, seed = 7) => { const key = `${kind} ${seed}`; if (!laid.has(key)) laid.set(key, make(kind, seed).layout); return laid.get(key); };
const SEEDS = Array.from({ length: 25 }, (_, i) => 1000 + i * 77);
const gap = (a, b) => Math.hypot(a.x - b.x, a.z - b.z);
const types = (events) => events.map(({ type }) => type);
const DT = 1 / 20;
const [WALK, SPRINT, REACTS] = [6.25, 8.8, 0.6];

/**
 * Plays a room with one player and tells how it went. style: 'sensible' looks where he walks, and after 0.6 s goes to a chair, a fire door, or away;
 * 'careless' knows every place by heart and minds nobody; 'idle' stands where he came in.
 */
function play(kind, seed, { style = 'sensible', limit = 300 } = {}) {
  const room = make(kind, seed);
  const { errand, layout, staff, rules } = room;
  const { colliders, spots } = layout.ground;
  const grid = createWalkGrid({ origin: { x: 0, z: 0 }, ...PLANS[kind].size, colliders }, BODY);
  const me = { id: 'Ann', x: 0, z: -1.5 };
  const out = { hits: 0, chairs: 0, crossings: 0, t: 0 };
  let [path, goal, alarm, refuge] = [null, null, null, null];
  const way = (to) => { if (!goal || gap(goal, to) > 0.05) { path = findPath(grid, me, to); goal = { ...to }; } return path; };
  const go = (to) => walkPath(me, way(to), WALK * DT);
  // Would he catch me on this way, if he came for me now?
  const safe = (to) => {
    const [he, i, rest] = [{ x: staff.x, z: staff.z }, { x: me.x, z: me.z }, findPath(grid, me, to)];
    let wait = staff.mode === 'comes' ? 0 : staff.mode === 'stops' ? rules.stops - staff.time : rules.stops;
    for (let k = 0; k < 80; k++) {
      const there = walkPath(i, rest, WALK * 0.1);
      const away = gap(he, i);
      if ((wait -= 0.1) <= 0) { he.x += ((i.x - he.x) / away) * rules.comes * 0.1; he.z += ((i.z - he.z) / away) * rules.comes * 0.1; }
      if (gap(he, i) < rules.reach + 0.4) return false;
      if (there) break;
    }
    return true;
  };
  const nearest = (list) => list.sort((a, b) => gap(a.to, me) - gap(b.to, me));
  const hideout = () => {
    const chairs = kind === 'dinner' ? nearest(layout.chairs.map((chair, i) => ({ chair: i, to: chair.stand })).filter(({ chair }) => room.chairs[chair].n === 0)).slice(0, 5) : [];
    const fires = kind === 'boilerhouse' ? nearest(layout.doors.map((door, fire) => ({ fire, to: door.stand })).filter(({ fire, to }) => !isOpen(room, fire) && !room.fires[fire].hot && gap(to, me) < 14)).slice(0, 2) : [];
    const corners = spots.filter((spot) => gap(spot, me) > 4 && gap(spot, me) < 9).sort((a, b) => gap(b, staff) - gap(a, staff)).slice(0, 12).map((to) => ({ to }));
    return [...chairs, ...fires, ...corners].find(({ to }) => safe(to)) ?? { to: layout.ground.near({ x: 2 * me.x - staff.x, z: 2 * me.z - staff.z }) };
  };
  while (out.t < limit && !isDone(errand)) {
    out.t += DT;
    for (const event of stepErrandRoom(room, DT, [me])) {
      if (event.type === 'hit') { out.hits += 1; Object.assign(me, event.to ?? {}); [goal, alarm, refuge] = [null, null, null]; }
      if (event.type === 'notices' || event.type === 'hums') [alarm, refuge] = [out.t + REACTS, null];
      if (event.type === 'loses' || event.type === 'quiet') [alarm, refuge] = [null, null];
    }
    if (style === 'idle') continue;
    const has = carriedBy(errand, me.id);
    const sensible = style === 'sensible';
    if (seatOf(room, me.id) >= 0) { // sits until he is well away
      if (gap(staff, me) > (has >= 0 ? rules.loaded : rules.notices) + 2 && !['stops', 'comes'].includes(staff.mode)) { rise(room, me.id); goal = null; }
      continue;
    }
    if (sensible && alarm !== null && out.t >= alarm) {
      if (kind === 'winding') { // off the track, and not back onto it
        if (Math.abs(me.x) < WINDING.line + 0.2) { me.x += (me.x < 0 ? -1 : 1) * WALK * DT; goal = null; continue; }
        if (path?.[0] && path[0].x < 0 !== me.x < 0) continue;
      } else {
        refuge ??= hideout();
        if (!go(refuge.to)) continue;
        if (refuge.chair !== undefined) out.chairs += sit(room, me.id, refuge.chair).length;
        if (refuge.fire !== undefined && openFire(room, refuge.fire).length) alarm = null;
        [goal, refuge] = [null, null];
        continue;
      }
    }
    const [next] = nearest(has < 0 ? errand.now.map(({ is, x, z }, i) => ({ i, is, to: is === 'home' ? errand.things[i].stand : { x, z } })).filter(({ is }) => is === 'home' || is === 'down')
      : errand.places.map(({ stand }, i) => ({ i, to: stand })).filter(({ i }) => fits(errand, has, i) && roomLeft(errand, i) > 0));
    if (sensible && staff && ['round', 'called'].includes(staff.mode) && (has < 0 || kind === 'boilerhouse')) { // does my way lead past him? Then I wait a moment
      const [ahead] = way(next.to);
      const share = Math.min(1, 4 / (gap(ahead, me) || 1));
      const soon = { x: me.x + (ahead.x - me.x) * share, z: me.z + (ahead.z - me.z) * share };
      if (gap(staff, soon) < rules.notices + 0.8 && gap(staff, soon) < gap(staff, me) && (!rules.sees || lineClear(colliders, staff, soon))) continue;
    }
    const side = Math.sign(me.x);
    if (go(next.to)) { if (has < 0) takeThing(room, me.id, next.i); else bringThing(room, me.id, next.i); goal = null; }
    if (side && Math.sign(me.x) === -side) out.crossings += 1;
  }
  return { ...out, done: isDone(errand) };
}
const games = (kind, options) => SEEDS.map((seed) => play(kind, seed, options));
const share = (all, wanted) => all.filter(wanted).length / all.length;

// ---------------------------------------------------------------- where everything stands
test('every thing, place, chair and fire door can be walked to from the door, and is within reach there', () => {
  for (const kind of Object.keys(FILES)) for (const seed of SEEDS) {
    const layout = layoutOf(kind, seed);
    const { colliders } = layout.ground;
    const grid = createWalkGrid({ origin: { x: 0, z: 0 }, ...PLANS[kind].size, colliders }, BODY);
    const all = [...layout.things, ...layout.places, ...(layout.chairs ?? []).map((chair) => ({ ...chair, y: 0.5 })), ...(layout.doors ?? [])];
    for (const { x, y, z, stand } of all) {
      const end = findPath(grid, { x: 0, z: -1.5 }, stand).at(-1);
      assert.ok(gap(end, stand) < 0.05, `${kind} ${seed}: nobody gets to ${stand.x}, ${stand.z}`);
      assert.ok(Math.hypot(gap(stand, { x, z }), EYES.standing - y) <= REACH, `${kind} ${seed}: ${x}, ${z} is out of reach`);
    }
  }
});

test('the same seed gives everybody the same room, and another seed another one', () => {
  for (const kind of Object.keys(FILES)) {
    const said = (seed) => { const { things, places, chairs } = make(kind, seed).layout; return JSON.stringify([things, places, chairs]); };
    assert.equal(said(5), said(5));
    assert.ok(new Set(SEEDS.map(said)).size > 3, kind);
  }
});

test('nothing lies in a wall or a machine: it lies on the floor, or on top of the right piece', () => {
  const within = (box, { x, z }) => x > box.minX && x < box.maxX && z > box.minZ && z < box.maxZ;
  for (const seed of SEEDS) {
    for (const kind of ['boilerhouse', 'winding']) for (const thing of layoutOf(kind, seed).things) {
      assert.equal(thing.y, 0);
      assert.ok(!layoutOf(kind, seed).ground.colliders.some((box) => within(box, thing)), `${kind} ${seed}: ${thing.x}, ${thing.z}`);
    }
    const { things: books, places: gaps } = layoutOf('library', seed);
    // The books stand among others on the shelves. A gap is the empty place at the end of a bookcase, so there is room for a book and for the plate above it.
    for (const book of books) assert.ok(PLANS.library.placements.some((it) => /^bookcase_/.test(it.piece) && Math.abs(gap(it, book)) < 1.3) && [1.145, 1.625].includes(book.y), 'on a shelf');
    for (const place of gaps) assert.ok(PLANS.library.placements.some((it) => it.piece === 'endcap' && gap(it, place) < 0.5) && place.y < 1.2, 'at the end of a bookcase, with the plate at 1.62 m above it');
    assert.equal(new Set(books.map(({ x, z }) => `${x < 0} ${z < -23}`)).size, 4, 'one in every quarter of the room');
    const { things: dishes, places } = layoutOf('dinner', seed);
    for (const dish of dishes) assert.ok(dish.x - 0.2 > 11.08 && dish.x + 0.2 < 11.54 && dish.z - 0.2 > -28.55 && dish.z + 0.2 < -25.05, 'the whole plate on the sideboard');
    // Every plate has room: napkins and candles stand further away than half of both. The napkins on the sideboard have to go.
    const small = PLANS.dinner.placements.filter((it) => ['napkin', 'candelabrum'].includes(it.piece) && !inTheWay(it));
    for (const spot of [...dishes, ...places]) for (const it of small) assert.ok(gap(spot, it) > 0.32, `a dish at ${spot.x}, ${spot.z} stands in the ${it.piece} at ${it.x}, ${it.z}`);
    for (const place of places) assert.ok(PLANS.dinner.placements.some((it) => it.piece === 'round_table' && gap(it, place) + 0.2 < 1 && gap(it, place.card) < 0.9), 'on the table');
  }
  assert.equal(PLANS.dinner.placements.filter(inTheWay).length, 10);
  // The pan hangs in the space that the plan of the Winding House keeps free, even when all the sacks are in.
  const { x, y, z, half, sinks } = WINDING.pan;
  assert.ok(x - half > 3.23 && x + half < 4.57 && z - half > -27.41 && z + half < -25.1 && y - sinks * WINDING.sacks > 0.86);
  assert.ok(!PLANS.winding.colliders.some((box) => box.minX < x + half && box.maxX > x - half && box.minZ < z + half && box.maxZ > z - half));
});

test('where a thing is put down it can always be fetched again', () => {
  for (const kind of Object.keys(FILES)) {
    const { ground } = layoutOf(kind);
    const grid = createWalkGrid({ origin: { x: 0, z: 0 }, ...PLANS[kind].size, colliders: ground.colliders }, BODY);
    const { width, length } = PLANS[kind].size;
    for (let x = -width / 2; x <= width / 2; x += 1.7) for (let z = -length; z <= 0; z += 2.3) {
      const spot = ground.near({ x, z });
      assert.ok(gap(findPath(grid, { x: 0, z: -1.5 }, spot).at(-1), spot) < 0.05 && ground.gap(spot) >= BODY - 0.001, `${kind}: put down at ${x}, ${z}`);
    }
  }
});

test('a room is ready at once, so nobody notices it being made', () => {
  for (const kind of Object.keys(FILES)) {
    const times = Array.from({ length: 10 }, (_, i) => { const start = performance.now(); make(kind, i); return performance.now() - start; });
    assert.ok(Math.min(...times) < 250, kind); // it takes 25; the computer may be busy with something else
  }
});

test('texts are short, and say how many are left', () => {
  for (const { texts } of [LIBRARY, DINNER, BOILER, WINDING]) for (const text of Object.values(texts)) {
    const line = typeof text === 'function' ? text(2) : text;
    assert.ok(line.length > 8 && line.length < 105 && /[.!?”]$/.test(line), line);
  }
});

// ---------------------------------------------------------------- the Library
test('the Library: seven gaps with seven signs, four books, and each has one gap of its own', () => {
  SIGNS.forEach((sign) => assert.ok(SYMBOLS[sign], sign));
  for (const seed of SEEDS) {
    const { things, places } = layoutOf('library', seed);
    assert.equal(new Set(places.map(({ sign }) => sign)).size, 7);
    assert.equal(new Set(places.map(({ x, z }) => `${x} ${z}`)).size, 7);
    assert.equal(new Set(things.map(({ sign }) => sign)).size, LIBRARY.overdue);
    for (const { sign } of things) assert.equal(places.filter((place) => place.sign === sign).length, 1);
  }
});

test('the Library: a wrong book falls down, and only the first one brings somebody', () => {
  const room = make('library');
  const wrong = room.errand.places.findIndex(({ sign }) => sign !== room.errand.things[0].sign);
  takeThing(room, 'Ann', 0);
  assert.deepEqual(bringThing(room, 'Ann', wrong).map(({ type, first }) => [type, first]), [['wrong', true]]);
  assert.deepEqual([whereIs(room.errand, 0).y, carriedBy(room.errand, 'Ann')], [0, -1]);
  takeThing(room, 'Ann', 0);
  assert.equal(bringThing(room, 'Ann', wrong)[0].first, false);
});

test('the Library: a walk of a minute at most, and nobody gets out by waiting', () => {
  const all = games('library');
  assert.ok(all.every(({ done, t }) => done && t < 60), `longest ${Math.max(...all.map(({ t }) => t)).toFixed(0)} s`);
  assert.equal(play('library', 7, { style: 'idle', limit: 60 }).done, false);
});

// ---------------------------------------------------------------- Dinner Is Served
test('Dinner: three dishes, three cards, twelve different chairs', () => {
  for (const seed of SEEDS) {
    const { things, places, chairs } = layoutOf('dinner', seed);
    assert.deepEqual(things.map(({ sign }) => sign).sort(), [...DISHES].sort());
    assert.deepEqual(places.map(({ sign }) => sign).sort(), [...DISHES].sort());
    assert.equal(new Set(chairs.map(({ x, z }) => `${x} ${z}`)).size, 12);
    for (const chair of chairs) assert.ok(PLANS.dinner.placements.some((it) => it.piece === 'chair' && it.x === chair.x && it.z === chair.z), 'a chair that really stands there');
  }
});

test('Dinner: from everywhere a chair is less than three seconds away', () => {
  const layout = layoutOf('dinner');
  const grid = createWalkGrid({ origin: { x: 0, z: 0 }, ...PLANS.dinner.size, colliders: layout.ground.colliders }, BODY);
  for (const spot of layout.ground.spots.filter((_, i) => i % 23 === 0)) {
    const ways = [...layout.chairs].sort((a, b) => gap(a, spot) - gap(b, spot)).slice(0, 4).map(({ stand }) => { let [long, at] = [0, spot]; for (const p of findPath(grid, spot, stand)) { long += gap(at, p); at = p; } return long; });
    assert.ok(Math.min(...ways) / WALK < 3, `${spot.x.toFixed(1)}, ${spot.z.toFixed(1)}: ${Math.min(...ways).toFixed(1)} m`);
  }
});

test('Dinner: the Butler can walk his whole round', () => {
  const { colliders } = layoutOf('dinner').ground; // without the wardrobes: one of them would stand in his way
  DINNER.round.forEach((point, i) => {
    const next = DINNER.round[(i + 1) % DINNER.round.length];
    const grid = createWalkGrid({ origin: { x: 0, z: 0 }, ...PLANS.dinner.size, colliders }, 0.6);
    assert.ok(gap(findPath(grid, point, next).at(-1), next) < 0.05, `after point ${i}`);
  });
});

test('Dinner: he never touches a guest who sits, not even one with a dish on his knees', () => {
  for (let chair = 0; chair < DINNER.chairs; chair++) {
    const room = make('dinner');
    if (chair % 2) takeThing(room, 'Ann', 0);
    assert.deepEqual(types(sit(room, 'Ann', chair)), ['sits']);
    const me = { id: 'Ann', ...room.layout.chairs[chair].stand };
    for (let t = 0; t < 60; t += DT) assert.deepEqual(types(stepErrandRoom(room, DT, [me])), [], `chair ${chair}`);
  }
});

test('Dinner: whoever stands about is shown out once, stands at the entrance, and the dish is back', () => {
  const room = make('dinner');
  takeThing(room, 'Ann', 0);
  const me = { id: 'Ann', x: 0, z: -16.8 };
  const seen = [];
  for (let t = 0; t < 40 && !seen.includes('hit'); t += DT) for (const event of stepErrandRoom(room, DT, [me])) {
    seen.push(event.type);
    if (event.type === 'hit') { assert.deepEqual([event.damage, event.by], [35, 'butler']); Object.assign(me, event.to); }
  }
  assert.deepEqual(seen, ['notices', 'hit', 'home']);
  assert.deepEqual([me.x, me.z], [0, -1.5]);
  assert.equal(room.errand.now[0].is, 'home');
  for (let t = 0; t < BUTLER.mercy - 0.2; t += DT) assert.deepEqual(stepErrandRoom(room, DT, [me]), [], 'time to walk away from the door');
});

test('Dinner: nobody can wait it out standing, wherever he stands', () => {
  const spots = layoutOf('dinner').ground.spots.filter((_, i) => i % 41 === 0);
  assert.ok(spots.length > 40);
  for (const spot of spots) {
    const room = make('dinner');
    let caught = false;
    for (let t = 0; t < 45 && !caught; t += DT) caught = types(stepErrandRoom(room, DT, [{ id: 'Ann', ...spot }])).includes('hit');
    assert.ok(caught, `${spot.x.toFixed(1)}, ${spot.z.toFixed(1)}`);
  }
});

test('Dinner: every chair once, and guests do not carry', () => {
  const room = make('dinner');
  sit(room, 'Ann', 3);
  assert.deepEqual([sit(room, 'Ann', 4), sit(room, 'Bob', 3), sit(room, 'Bob', 12), sit(room, 'Bob', 'x'), takeThing(room, 'Ann', 0)], [[], [], [], [], []]);
  assert.deepEqual(rise(room, 'Ann'), [{ type: 'rises', who: 'Ann', chair: 3, ...room.layout.chairs[3].stand }]);
  assert.deepEqual([rise(room, 'Ann'), sit(room, 'Ann', 3)], [[], []]);
  takeThing(room, 'Ann', 0);
  sit(room, 'Ann', 5);
  const right = room.errand.places.findIndex(({ sign }) => sign === room.errand.things[0].sign);
  assert.deepEqual(bringThing(room, 'Ann', right), [], 'first get up');
});

test('Dinner: a dish draws him to its table; there is time to walk away, and with a wrong dish still in your hands time to sit down', () => {
  const { colliders, spots, near } = layoutOf('dinner').ground;
  const grid = createWalkGrid({ origin: { x: 0, z: 0 }, ...PLANS.dinner.size, colliders }, BODY);
  for (const wrong of [false, true]) for (let table = 0; table < 3; table++) {
    const stand = { ...layoutOf('dinner').places[table].stand };
    const ways = wrong ? layoutOf('dinner').chairs.map((chair, i) => ({ ...chair.stand, chair: i })).sort((one, other) => gap(one, stand) - gap(other, stand)).slice(0, 3)
      : spots.filter((spot) => gap(spot, stand) > 13).filter((_, i, all) => i % Math.ceil(all.length / 8) === 0);
    const unhurt = ways.filter((away) => {
      const room = make('dinner');
      const thing = room.errand.things.findIndex(({ sign }) => (sign === room.errand.places[table].sign) !== wrong);
      takeThing(room, 'Ann', thing);
      assert.deepEqual(types(bringThing(room, 'Ann', table)), [wrong ? 'wrong' : 'right']);
      assert.equal(carriedBy(room.errand, 'Ann'), wrong ? thing : -1, 'a wrong dish stays in your hands');
      const me = { id: 'Ann', ...stand };
      const path = findPath(grid, me, away);
      const long = gap(path[0], me);
      Object.assign(room.staff, near({ x: me.x - ((path[0].x - me.x) / long) * 5, z: me.z - ((path[0].z - me.z) / long) * 5 })); // he is near already, on the other side
      const seen = [];
      for (let t = 0; t < 30 && !seen.includes('finishes'); t += DT) {
        if (t > REACTS && walkPath(me, path, WALK * DT) && wrong) sit(room, 'Ann', away.chair);
        seen.push(...types(stepErrandRoom(room, DT, [me])));
      }
      assert.ok(seen.includes('arrives'), 'he does look at the table');
      return !seen.includes('hit');
    });
    assert.ok(unhurt.length >= (wrong ? 1 : ways.length * 0.6), `table ${table}: ${unhurt.length} of ${ways.length} ways lead away from him`);
  }
});
test('whoever notices that he is noticed gets away, at a walk, and at a sprint before the breath is gone', () => {
  for (const rules of [BUTLER, STOKER]) for (const sprints of [false, true]) {
    let [he, me, breath, time] = [0, 2.2, 100, 0]; // only 2.2 m apart when he turns round, and he comes straight behind
    while (me - he < rules.loaded + rules.gives && time < 30) {
      time += DT;
      if (time > rules.stops) he += rules.comes * DT;
      if (time > REACTS) { const runs = sprints && breath > 0; me += (runs ? SPRINT : sprints ? 5 : WALK) * DT; if (runs) breath -= 20 * DT; } // out of breath you only jog
      assert.ok(me - he > rules.reach, `caught after ${time.toFixed(1)} s`);
    }
    assert.ok(time < 13 && (!sprints || breath > 0), `${time.toFixed(1)} s, breath ${breath.toFixed(0)}`);
  }
});
test('Dinner: a sensible guest gets through unhurt, a careless one always meets the Butler, an idle one serves nothing', () => {
  const sensible = games('dinner');
  assert.ok(sensible.every(({ done, t }) => done && t < 180));
  assert.ok(share(sensible, ({ hits }) => hits === 0) >= 0.95 && sensible.every(({ hits }) => hits <= 1), `unhurt ${share(sensible, ({ hits }) => hits === 0)}`);
  assert.ok(sensible.reduce((sum, { chairs }) => sum + chairs, 0) / sensible.length < 6, 'half of the chairs are enough');
  assert.ok(games('dinner', { style: 'careless' }).every(({ hits }) => hits >= 1));
  const idle = play('dinner', 7, { style: 'idle', limit: 90 });
  assert.ok(idle.hits >= 3 && !idle.done);
});

test('Dinner: when all have been served he bows, and touches nobody any more', () => {
  const room = make('dinner');
  room.errand.things.forEach(({ sign }, thing) => { takeThing(room, 'Ann', thing); bringThing(room, 'Ann', room.errand.places.findIndex((place) => place.sign === sign)); });
  assert.equal(room.staff.mode, 'done');
  for (let t = 0; t < 30; t += DT) assert.deepEqual(stepErrandRoom(room, DT, [{ id: 'Ann', x: room.staff.x, z: room.staff.z }]), []);
});

// ---------------------------------------------------------------- the Boiler House
test('the Boiler House: a shovel in every quarter, four hooks on three boards, four fire doors', () => {
  for (const seed of SEEDS) {
    const { things, places, doors } = layoutOf('boilerhouse', seed);
    assert.equal(new Set(things.map(({ x, z }) => `${x < 0} ${z < -23}`)).size, 4);
    assert.deepEqual([places.length, doors.length], [4, 4]);
    const boards = PLANS.boilerhouse.placements.filter(({ piece }) => piece === 'shovels');
    for (const place of places) assert.ok(boards.some((board) => gap(board, place) < 1.2), 'on a board');
    for (const door of doors) assert.ok(PLANS.boilerhouse.placements.some((it) => it.piece === 'boiler' && Math.abs(gap(it, door) - Math.hypot(0.7, 2.95)) < 0.01), 'on the front of a boiler');
  }
});

test('the Boiler House: an open fire door keeps him busy for twelve seconds, wherever he is, even with somebody right beside him', () => {
  for (let fire = 0; fire < 4; fire++) for (const from of PLANS.boilerhouse.patrol.filter((_, i) => i % 6 === 0)) {
    const room = make('boilerhouse');
    Object.assign(room.staff, { x: from.x, z: from.z });
    assert.deepEqual(types(openFire(room, fire)), ['opened']);
    assert.deepEqual(openFire(room, fire), [], 'it is open already');
    let shutAt = null;
    for (let t = 0; t < 20 && shutAt === null; t += DT) {
      const events = types(stepErrandRoom(room, DT, [{ id: 'Ann', x: room.staff.x + 0.5, z: room.staff.z }]));
      assert.ok(!events.includes('notices') && !events.includes('hit'));
      if (events.includes('shuts')) shutAt = t;
    }
    assert.ok(shutAt >= 11.9 && shutAt <= 13.5, `door ${fire} from ${from.x}, ${from.z}: ${shutAt}`);
    assert.deepEqual([isOpen(room, fire), openFire(room, fire)], [false, []], 'the latch is hot');
  }
});

test('the Boiler House: an open door saves you even when he is already coming', () => {
  const room = make('boilerhouse');
  const me = { id: 'Ann', x: 0, z: -12 };
  Object.assign(room.staff, { x: 0, z: -18 });
  const seen = [];
  for (let t = 0; t < 1.2; t += DT) seen.push(...types(stepErrandRoom(room, DT, [me])));
  assert.deepEqual([seen, room.staff.mode], [['notices'], 'comes']);
  openFire(room, 0);
  for (let t = 0; t < 10; t += DT) assert.ok(!types(stepErrandRoom(room, DT, [me])).includes('hit'));
});

test('the Boiler House: door after door does not keep him busy for ever', () => {
  const room = make('boilerhouse');
  let free = 0;
  for (let t = 0; t < 240; t += DT) {
    if (!room.staff.calls.length) { free += DT; for (let fire = 0; fire < 4; fire++) if (openFire(room, fire).length) break; }
    stepErrandRoom(room, DT, []);
  }
  assert.ok(free > 15, `only ${free.toFixed(1)} s of 240 without a call`);
});

test('the Boiler House: he takes whoever stands in his way, does not see through a boiler, and minds wardrobes', () => {
  const run = (guest, staff) => { const room = make('boilerhouse'); Object.assign(room.staff, staff); takeThing(room, 'Ann', 0); const seen = []; for (let t = 0; t < 3; t += DT) seen.push(...stepErrandRoom(room, DT, [{ id: 'Ann', ...guest }])); return { seen, room }; };
  const { seen, room } = run({ x: 0, z: -12 }, { x: 0, z: -16.5 });
  assert.deepEqual(seen.map(({ type, damage }) => [type, damage]), [['notices', undefined], ['hit', STOKER.damage], ['down', undefined]]);
  assert.ok(gap(room.errand.now[0], { x: 0, z: -12 }) < 0.5, 'the shovel lies where you stood');
  assert.deepEqual(run({ x: 0, z: -12, hidden: true }, { x: 0, z: -16.5 }).seen, []);
  const behind = make('boilerhouse');
  Object.assign(behind.staff, { x: -10.7, z: -9 });
  const guest = { id: 'Ann', x: -3.9, z: -9 };
  assert.ok(gap(guest, behind.staff) < STOKER.notices);
  assert.deepEqual(stepErrandRoom(behind, DT, [guest]), [], 'a boiler stands between them');
});

test('the Boiler House: careful players get through, and nobody by standing about', () => {
  const sensible = games('boilerhouse');
  assert.ok(sensible.every(({ done, hits, t }) => done && hits <= 1 && t < 120));
  assert.ok(share(sensible, ({ hits }) => hits === 0) >= 0.88, `unhurt ${share(sensible, ({ hits }) => hits === 0)}`);
  const idle = play('boilerhouse', 7, { style: 'idle', limit: 200 });
  assert.ok(!idle.done && idle.hits >= 1);
});

// ---------------------------------------------------------------- the Winding House
test('the Winding House: Clatter is quiet, hums, runs, and is in the same place for everybody', () => {
  assert.deepEqual([0, 9.8].map((time) => clatterAt(time).mode), ['quiet', 'quiet'], 'nobody is run over while he comes in');
  assert.deepEqual([10, 12.3].map((time) => clatterAt(time).mode), ['hums', 'hums']);
  let before = 1;
  for (let time = 12.45; time < 14; time += 0.05) { const { mode, z } = clatterAt(time); assert.ok(mode === 'runs' && z < before && z >= WINDING.to); before = z; }
  assert.deepEqual(clatterAt(3), clatterAt(3 + 5 * WINDING.every));
});

test('the Winding House: from the middle of the track everybody gets off in time, and whoever stays is hit once for every run', () => {
  assert.ok(REACTS + WINDING.line / WALK < WINDING.hum - 1, 'more than a second to spare at a walk');
  const hits = (x) => { const room = make('winding'); const at = []; for (let t = 0; t < 56; t += DT) for (const event of stepErrandRoom(room, DT, [{ id: 'Ann', x, z: -14 }])) if (event.type === 'hit') at.push(event.damage); return at; };
  assert.deepEqual(hits(0), [70, 70, 70, 70]);
  assert.deepEqual([hits(1.75), hits(-1.75)], [[], []]);
});

test('the Winding House: nobody gets round the rails, and a sensible player is never hit', () => {
  for (const seed of SEEDS) assert.equal(layoutOf('winding', seed).things.filter(({ x }) => x < 0).length, 2);
  const all = games('winding');
  assert.ok(all.every(({ done, hits, crossings, t }) => done && hits === 0 && crossings >= 3 && t < 90));
  assert.ok(games('winding', { style: 'careless' }).some(({ hits }) => hits > 0));
  assert.ok(play('winding', 7, { style: 'idle', limit: 60 }).hits >= 4);
});

test('the Winding House: after the last sack the rails are quiet and the cage comes', () => {
  const room = make('winding');
  for (let i = 0; i < 4; i++) { takeThing(room, 'Ann', i); assert.deepEqual(types(bringThing(room, 'Ann', 0)), i < 3 ? ['right'] : ['right', 'done']); }
  let came = null;
  for (let t = 0; t < 40; t += DT) for (const event of stepErrandRoom(room, DT, [{ id: 'Ann', x: 0, z: -14 }])) { assert.equal(event.type, 'cage'); came = t; }
  assert.ok(Math.abs(came - WINDING.cageIn) < 0.2);
});

// ---------------------------------------------------------------- parties, late joiners, saves
test('two on one chair: one gets up again, for both of them the same one', () => {
  const [ann, bob] = [make('dinner'), make('dinner')];
  const [fromAnn, fromBob] = [roomNews(ann, sit(ann, 'Ann', 2)[0]), roomNews(bob, sit(bob, 'Bob', 2)[0])];
  assert.deepEqual(hearRoom(ann, fromBob, 'Bob', 'Ann'), []);
  assert.deepEqual(types(hearRoom(bob, fromAnn, 'Ann', 'Bob')), ['stands', 'sits']);
  assert.deepEqual([seatOf(ann, 'Ann'), seatOf(bob, 'Ann'), seatOf(bob, 'Bob')], [2, 2, -1]);
  assert.deepEqual(types(hearRoom(bob, roomNews(ann, rise(ann, 'Ann')[0]), 'Ann', 'Bob')), ['rises']);
  assert.deepEqual(sit(bob, 'Bob', 2), [], 'used, for him too');
});

test('he goes for whoever is nearest, and leaves the one who sits alone', () => {
  const room = make('dinner');
  Object.assign(room.staff, { x: 0, z: -16.8 });
  sit(room, 'Ann', 0);
  const guests = [{ id: 'Ann', x: 0.5, z: -16.8 }, { id: 'Bob', x: 4, z: -17.4 }, { id: 'Cat', x: -5.5, z: -17.4 }];
  const events = [];
  for (let t = 0; t < 3 && !events.some(({ type }) => type === 'hit'); t += DT) events.push(...stepErrandRoom(room, DT, guests));
  assert.deepEqual(events.map(({ type, who }) => [type, who]), [['notices', 'Bob'], ['hit', 'Bob']]);
});

test('the leader hears what the others bring, and a new leader goes on from there', () => {
  const [host, guest] = [make('dinner'), make('dinner')];
  const { sign } = host.errand.places[0];
  const thing = host.errand.things.findIndex((it) => it.sign === sign);
  hearRoom(host, roomNews(guest, takeThing(guest, 'Bob', thing)[0]), 'Bob', 'Ann');
  const wrong = host.errand.places.findIndex((place) => place.sign !== sign);
  hearRoom(host, roomNews(guest, bringThing(guest, 'Bob', wrong)[0]), 'Bob', 'Ann');
  assert.equal(host.staff.calls.at(-1)?.place, wrong, 'the wrong table');
  assert.deepEqual(types(hearRoom(host, roomNews(guest, bringThing(guest, 'Bob', 0)[0]), 'Bob', 'Ann')), ['right']);
  assert.equal(host.staff.calls.at(-1).place, 0);
  for (let t = 0; t < 5; t += DT) stepErrandRoom(host, DT, []);
  mergeRoom(guest, JSON.parse(JSON.stringify(roomState(host))), { me: 'Bob', fromLeader: true });
  takeOver(guest);
  assert.ok(gap(guest.staff, host.staff) < 0.01 && guest.staff.mode === 'round' && !guest.staff.calls.length);
  const [fires, late] = [make('boilerhouse'), make('boilerhouse')];
  hearRoom(late, roomNews(fires, openFire(fires, 1)[0]), 'Ann', 'Bob');
  assert.ok(isOpen(late, 1));
  takeOver(late);
  assert.deepEqual(late.staff.calls.map(({ fire }) => fire), [1], 'an open door is not forgotten');
});

test('whoever comes late sees the same, and whoever leaves lets go', () => {
  for (const kind of Object.keys(FILES)) {
    const [host, late] = [make(kind), make(kind)];
    takeThing(host, 'Ann', 0); takeThing(host, 'Bob', 1); dropThing(host, 'Bob', { x: 0, z: -9 });
    if (kind === 'dinner') { sit(host, 'Bob', 1); rise(host, 'Bob'); sit(host, 'Bob', 4); }
    if (kind === 'boilerhouse') openFire(host, 2);
    for (let t = 0; t < 4; t += DT) stepErrandRoom(host, DT, []);
    mergeRoom(late, JSON.parse(JSON.stringify(roomState(host))), { me: 'Zoe', fromLeader: true });
    const known = ({ errand, chairs, fires }) => ({ errand, chairs, fires: fires?.map(({ n }) => n) });
    assert.deepEqual(known(roomState(late)), known(roomState(host)), kind);
    leaveRoom(late, ['Zoe'], { Ann: { x: 0, z: -4 }, Bob: { x: Number.NaN, z: 0 } });
    assert.ok(late.errand.now.every(({ is }) => is !== 'held') && (late.chairs ?? []).every(({ n }) => n !== 1), kind);
    assert.ok(gap(whereIs(late.errand, 0), { x: 0, z: -4 }) < 0.5, 'where Ann was seen last');
  }
});

test('a save in the middle of dinner goes on', () => {
  const [old, fresh] = [make('dinner'), make('dinner')];
  const place = (thing) => old.errand.places.findIndex(({ sign }) => sign === old.errand.things[thing].sign);
  takeThing(old, 'me', 0); bringThing(old, 'me', place(0));
  takeThing(old, 'me', 1); sit(old, 'me', 6);
  for (let t = 0; t < 7; t += DT) stepErrandRoom(old, DT, [{ id: 'me', x: 0, z: -9 }]);
  assert.equal(restoreRoom(fresh, JSON.parse(JSON.stringify(roomState(old)))), true);
  assert.deepEqual([countDone(fresh.errand), fresh.errand.now[1].is, fresh.chairs[6].n, seatOf(fresh, 'me')], [1, 'home', 2, -1]);
  assert.ok(gap(fresh.staff, { x: 0, z: -1.5 }) > 20, 'he does not wait at the door');
  for (const thing of [1, 2]) { takeThing(fresh, 'me', thing); bringThing(fresh, 'me', place(thing)); }
  assert.equal(fresh.staff.mode, 'done');
  const [full, again] = [make('winding'), make('winding')];
  for (let i = 0; i < 4; i++) { takeThing(full, 'me', i); bringThing(full, 'me', 0); }
  for (let t = 0; t < 2; t += DT) stepErrandRoom(full, DT, []);
  restoreRoom(again, roomState(full));
  assert.ok(Math.abs(again.cage - (WINDING.cageIn - 2)) < 0.2, 'the cage is still on its way');
});

test('Dinner: hammering E at the wrong table does not keep the Butler there', () => {
  const room = make('dinner');
  const wrong = room.errand.places.findIndex(({ sign }) => sign !== room.errand.things[0].sign);
  takeThing(room, 'Ann', 0);
  for (let i = 0; i < 40; i++) bringThing(room, 'Ann', wrong);
  assert.equal(room.staff.calls.length, 1, 'he has heard it once');
  let time = 0;
  for (; room.staff.calls.length && time < 60; time += DT) stepErrandRoom(room, DT, []);
  assert.ok(time < 12, `${time.toFixed(0)} s`);
  bringThing(room, 'Ann', wrong);
  assert.equal(room.staff.calls.length, 1, 'later he can be called again');
  const other = make('dinner');
  for (let i = 0; i < 9; i++) assert.deepEqual(hearRoom(other, { what: 'thing', thing: 0, tried: i % 3 }, 'Eve', 'Ann'), []);
  assert.equal(other.staff.calls.length, 0, 'and nobody calls him with empty hands');
});

test('what the Butler and the Stoker do reaches the others, but only from the leader, and never more than the rules say', () => {
  for (const [kind, rules, by] of [['dinner', BUTLER, 'butler'], ['boilerhouse', STOKER, 'stoker']]) {
    const [host, guest] = [make(kind), make(kind)];
    const bob = { id: 'Bob', x: 0, z: -14 };
    Object.assign(host.staff, { x: 0, z: -17 });
    hearRoom(host, roomNews(guest, takeThing(guest, 'Bob', 0)[0]), 'Bob', 'Ann');
    const seen = []; const mail = [];
    for (let t = 0; t < 4; t += DT) for (const event of stepErrandRoom(host, DT, [bob])) {
      const news = JSON.parse(JSON.stringify(roomNews(host, event)));
      if (news) { mail.push(news); seen.push(...hearRoom(guest, news, 'Ann', 'Bob', { fromLeader: true })); }
    }
    assert.deepEqual(types(seen).slice(0, 2), ['notices', 'hit'], kind);
    const hit = seen.find(({ type }) => type === 'hit');
    assert.deepEqual([hit.who, hit.damage, hit.by, hit.to], ['Bob', rules.damage, by, kind === 'dinner' ? { x: 0, z: -1.5 } : null]);
    assert.equal(carriedBy(guest.errand, 'Bob'), -1, 'his hands are empty');
    const word = mail.find(({ type }) => type === 'hit');
    assert.deepEqual(hearRoom(guest, word, 'Eve', 'Bob'), [], 'anybody else could say that');
    for (const bad of [{ ...word, type: 'kills' }, { ...word, who: 5 }, { ...word, who: '__proto__' }]) assert.deepEqual(hearRoom(guest, bad, 'Ann', 'Bob', { fromLeader: true }), []);
    assert.equal(hearRoom(guest, { ...word, damage: 1e9 }, 'Ann', 'Bob', { fromLeader: true })[0].damage, rules.damage);
    if (kind === 'dinner') { sit(guest, 'Bob', 3); assert.deepEqual(hearRoom(guest, word, 'Ann', 'Bob', { fromLeader: true }), [], 'he had sat down before the leader knew'); }
  }
});

test('the Boiler House: a hot latch cools down for everybody, not only for the leader', () => {
  const [host, guest] = [make('boilerhouse'), make('boilerhouse')];
  hearRoom(guest, roomNews(host, openFire(host, 0)[0]), 'Ann', 'Bob');
  let shutAt = null;
  for (let t = 0; t < 62; t += DT) {
    for (const event of stepErrandRoom(host, DT, [])) { hearRoom(guest, roomNews(host, event), 'Ann', 'Bob', { fromLeader: true }); if (event.type === 'shuts') shutAt = t; }
    mergeRoom(guest, roomState(host), { me: 'Bob', fromLeader: true });
    if (shutAt !== null && t < shutAt + BOILER.hot - 1) assert.deepEqual(openFire(guest, 0), [], 'still too hot');
  }
  assert.deepEqual(types(openFire(guest, 0)), ['opened']);
});

test('the Boiler House: a finished room stays finished, also when two have hung up the same shovel in the same moment', () => {
  const room = make('boilerhouse');
  const seen = [];
  for (let i = 0; i < 4; i++) { takeThing(room, 'Ann', i); seen.push(...types(bringThing(room, 'Ann', i))); }
  const late = { what: 'thing', ...errandState(room.errand).now[0], thing: 0, n: room.errand.now[0].n + 1, by: 'Bob', place: 1 }; // Bob has hung it on the next hook
  seen.push(...types(hearRoom(room, late, 'Bob', 'Ann')));
  assert.equal(isDone(room.errand), false, 'one of the two on that hook falls down');
  const [thing] = [0, 1, 2, 3].filter((i) => room.errand.now[i].is === 'down');
  takeThing(room, 'Ann', thing);
  seen.push(...types(bringThing(room, 'Ann', [0, 1, 2, 3].find((hook) => roomLeft(room.errand, hook) > 0))));
  assert.ok(isDone(room.errand));
  assert.equal(seen.filter((type) => type === 'done').length, 1, 'he bows once');
  assert.equal(room.staff.mode, 'done');
});

test('the Winding House: the cage is told once to everybody: a slow clock, a late joiner, a save', () => {
  const full = () => { const room = make('winding'); for (let i = 0; i < 4; i++) { takeThing(room, 'Ann', i); bringThing(room, 'Ann', 0); } return room; };
  const pass = (room, seconds) => { const seen = []; for (let t = 0; t < seconds; t += DT) seen.push(...types(stepErrandRoom(room, DT, []))); return seen; };
  const [host, slow, late, saved] = [full(), full(), make('winding'), make('winding')];
  assert.deepEqual(pass(slow, 4.7), []);
  assert.deepEqual(pass(host, 5.2), ['cage']);
  const word = JSON.parse(JSON.stringify(roomState(host)));
  mergeRoom(slow, word, { me: 'Bob', fromLeader: true });
  mergeRoom(late, word, { me: 'Zoe', fromLeader: true });
  restoreRoom(saved, word);
  for (const room of [slow, late, saved]) assert.deepEqual(pass(room, 9), ['cage'], 'or nobody would get out');
});

test('the Library: in a party everybody hears of the first wrong book, and only one is the first', () => {
  const [host, bob, cat] = [make('library'), make('library'), make('library')];
  const send = (from, name, event) => hearRoom(host, JSON.parse(JSON.stringify(roomNews(from, event))), name, 'Ann');
  const wrong = (room, thing) => room.errand.places.findIndex(({ sign }) => sign !== room.errand.things[thing].sign);
  send(bob, 'Bob', takeThing(bob, 'Bob', 0)[0]);
  send(cat, 'Cat', takeThing(cat, 'Cat', 1)[0]);
  const heard = [...send(bob, 'Bob', bringThing(bob, 'Bob', wrong(bob, 0))[0]), ...send(cat, 'Cat', bringThing(cat, 'Cat', wrong(cat, 1))[0])];
  assert.deepEqual(heard.map(({ type, who, first }) => [type, who, first]), [['wrong', 'Bob', true], ['down', 'Bob', undefined], ['wrong', 'Cat', false], ['down', 'Cat', undefined]]);
});

test('nonsense about a room changes nothing', () => {
  for (const kind of Object.keys(FILES)) {
    const room = make(kind);
    takeThing(room, 'Ann', 0);
    const before = JSON.stringify(roomState(room));
    for (const bad of [null, 5, 'x', [], {}, { kind }, { kind: 'cellar', errand: errandState(room.errand) }, { what: 'chair', chair: 99, n: 1 }, { what: 'chair', chair: 1, n: 7 }, { what: 'chair', chair: '__proto__', n: 1 }, { what: 'fire', fire: 0, n: 1e9 }, { what: 'fire', fire: 'x', n: 1 }, { what: 'thing', thing: 77 }, { what: 'boom' }]) {
      assert.deepEqual([hearRoom(room, bad, 'Eve', 'Ann'), mergeRoom(room, bad, { fromLeader: true }), restoreRoom(room, bad)], [[], [], false], `${kind} ${JSON.stringify(bad)}`);
    }
    assert.equal(JSON.stringify(roomState(room)), before);
    for (const x of ['3', null, true, [3], Number.NaN]) assert.equal(readRoom(room, { ...roomState(room), staff: { x, z: -3, next: 0, mode: 'round' } }).staff, null, `he cannot stand at ${JSON.stringify(x)}`);
    assert.equal(readRoom(room, { ...roomState(room), cage: 'x' }).cage, null, 'the cage does not come sooner for it');
    const odd = readRoom(room, { ...roomState(room), time: -4, cage: 'x', chairs: [1, 2], fires: 'no', staff: { x: 1e9, z: 0, next: 0, mode: 'round' } });
    assert.deepEqual([odd.time, odd.staff], [0, null]);
    assert.ok([...(odd.chairs ?? []), ...(odd.fires ?? [])].every((it) => it === null));
  }
});
