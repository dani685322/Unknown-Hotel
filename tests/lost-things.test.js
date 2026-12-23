import assert from 'node:assert/strict';
import fs from 'node:fs';
import test from 'node:test';
import { LOST, MISTER_LOST, ON_THE_HOUSE, createLostBag, creditsOf, findThing, handOver, lostState, lostThings, readLostBag, shopRoom, takeWare, thingIn } from '../src/core/lostThings.js';
import { DRAWERS, fillDrawers } from '../src/core/closeUp.js';
import { createRoomPlan, createSeededRng } from '../src/world/legacyRoomGeneration.js';
import { DUPE_DOOR_X, layOutHotel } from '../src/world/hotelLayout.js';
import { planHallway } from '../src/world/hallway.js';
import { seedForFloor } from '../src/world/floors.js';
import { createWalkGrid, findPath } from '../src/entities/pathing.js';
import { footOf } from '../src/world/furnishings.js';

const [WALK, REACTION] = [6.25, 0.6];
const COUNTER = ['bandage', 'battery', 'lockpick', 'flashlight', 'vitamins', 'crucifix']; // six places
const FLOORS = [[1, 5], [2, 3]];
const everySeed = (count, check) => { for (const [floor, things] of FLOORS) for (let i = 1; i <= count; i++) check(seedForFloor(i * 7717, floor), things, floor); };
/** The drawers of a hall as the game fills them. */
const contents = (seed, room, dresser) => fillDrawers(createSeededRng((seed ^ 0x51ed270b) + room * 7919 + dresser * 104729), createRoomPlan(room, seed).roomType === 'locked' && dresser === room % 2 ? room + 1 : null);

test('five things in the hotel and three in the Cellars, always in halls before the shop', () => {
  everySeed(150, (seed, things, floor) => {
    const list = lostThings(seed);
    const shop = shopRoom(seed);
    assert.equal(list.length, things, `seed ${seed}`);
    assert.equal(new Set(list.map(({ id }) => id)).size, things, 'no thing is lost twice');
    assert.equal(new Set(list.map(({ room }) => room)).size, things, 'never two in one hall');
    for (const { id, room, dresser, drawer, drawerIndex } of list) {
      assert.ok(room >= 1 && room < shop, `Door ${room}, shop ${shop}, floor ${floor}`);
      assert.ok(Object.hasOwn(LOST, id) && [0, 1].includes(dresser) && drawer >= 0 && drawer < DRAWERS.length && drawerIndex === dresser * 4 + drawer);
      assert.ok(['standard', 'locked', 'dupe', 'dark'].includes(createRoomPlan(room, seed).roomType));
      assert.deepEqual(thingIn(seed, room, drawerIndex)?.id, id);
      assert.equal(thingIn(seed, room, (drawerIndex + 1) % 8), null);
    }
  });
  assert.deepEqual(lostThings(seedForFloor(5, 3)), [], 'nobody has time for that on the Back Stairs');
});

test('the same seed gives the same places, and another seed others', () => {
  const many = Array.from({ length: 40 }, (_, i) => JSON.stringify(lostThings(i + 1)));
  many.forEach((list, i) => assert.equal(JSON.stringify(lostThings(i + 1)), list));
  assert.ok(new Set(many).size > 38);
});

test('no lost thing takes the place of a key, hardly ever that of another find, and none lies in the dark if there is light', () => {
  let instead = 0; let dark = 0; let all = 0;
  everySeed(400, (seed) => lostThings(seed).forEach(({ room, dresser, drawer }) => {
    const { find } = contents(seed, room, dresser)[drawer];
    assert.notEqual(find?.kind, 'roomkey', `seed ${seed}, Door ${room}: the next door would stay shut`);
    all += 1;
    if (find && find.kind !== 'receipt') instead += 1; // a receipt counts as nothing: before there were any, these drawers were empty
    if (createRoomPlan(room, seed).roomType === 'dark') dark += 1;
  }));
  assert.ok(instead / all < 0.01, `${instead} of ${all}`);
  assert.ok(dark / all < 0.02, `${dark} of ${all} in the dark`);
  const game = fs.readFileSync(new URL('../src/closeUpMethods.js', import.meta.url), 'utf8');
  assert.ok(game.includes('(this.sessionSeed ^ 0x51ed270b) + roomNum * 7919 + index * 104729'), 'the game fills its drawers in another way now: lostThings.js has to follow');
});

test('they are spread over the whole way: whoever starts to look halfway still finds some', () => {
  let bunched = 0;
  everySeed(400, (seed, things, floor) => {
    const rooms = lostThings(seed).map(({ room }) => room);
    assert.deepEqual(rooms, [...rooms].sort((a, b) => a - b));
    const late = rooms.filter((room) => room > shopRoom(seed) / 2).length;
    assert.ok(late < things, `seed ${seed}: ${rooms} before ${shopRoom(seed)}`);
    if (floor === 1) assert.ok(late >= 1, `seed ${seed}: ${rooms} before ${shopRoom(seed)}`);
    else if (!late) bunched += 1; // the Cellars have only nine doors before the shop, and now and then no lit hall among the last of them
  });
  assert.ok(bunched <= 8, `${bunched} of 400 cellars`);
});

/** Walks from the entrance of a hall to its exit, with or without going to a dresser, and says how many seconds more that takes. */
function detour(seed, hotel, { room, dresser }) {
  const plan = createRoomPlan(room, seed);
  const { entranceX, exitX } = hotel[room];
  const hall = planHallway({ ...plan, seed, entranceX, exitDoors: plan.roomType === 'dupe' ? [-DUPE_DOOR_X, DUPE_DOOR_X] : [exitX] });
  const furniture = [...hall.colliders, ...hall.wardrobes.map(({ x, z }) => ({ minX: x - 0.72, maxX: x + 0.72, minZ: z - 1.02, maxZ: z + 1.02 })), ...hall.dressers.map(({ x, z }) => ({ minX: x - 0.6, maxX: x + 0.6, minZ: z - 1.16, maxZ: z + 1.16 })), ...hall.furniture.map(footOf)];
  const grid = createWalkGrid({ origin: { x: 0, z: 0 }, width: plan.width, length: plan.length, colliders: furniture }, 0.35);
  const [start, end] = [{ x: entranceX, z: -0.8 }, { x: exitX, z: -plan.length + 1.2 }];
  const { x, z, rotY } = hall.dressers[dresser];
  const front = { x: x + Math.sin(rotY) * 1.3, z: z + Math.cos(rotY) * 1.3 };
  const long = (from, to) => findPath(grid, from, to).reduce((sum, point, i, path) => { const last = i ? path[i - 1] : from; return sum + Math.hypot(point.x - last.x, point.z - last.z); }, 0);
  const near = findPath(grid, start, front).at(-1);
  assert.ok(Math.hypot(near.x - x, near.z - z) < 2.4, `seed ${seed}, Door ${room}: nobody can stand before that dresser`);
  return (long(start, front) + long(front, end) - long(start, end)) / WALK;
}

test('every one of them can be reached, and all of them together cost less than half a minute', () => {
  let longest = 0;
  everySeed(40, (seed) => {
    const hotel = layOutHotel(seed);
    // See the tag, pull the drawer, take the thing.
    const seconds = lostThings(seed).reduce((sum, thing) => sum + Math.max(0, detour(seed, hotel, thing)) + REACTION + 0.5 + REACTION, 0);
    longest = Math.max(longest, seconds);
  });
  assert.ok(longest < 30, `${longest.toFixed(1)} s`);
});

/** Somebody goes to the shop. `opens` says which drawers they look into. */
function visit(seed, opens) {
  const bag = createLostBag();
  for (let room = 1; room < shopRoom(seed); room++) for (let drawer = 0; drawer < 8; drawer++) if (opens(room, drawer)) { const thing = thingIn(seed, room, drawer); if (thing) assert.ok(findThing(bag, seed, thing.id)); }
  const given = handOver(bag);
  return { bag, given, wares: COUNTER.filter((ware) => takeWare(bag, ware).ok).length };
}

test('looking pays: nothing found is one ware, half the drawers a few, and all of them the whole counter', () => {
  const roll = createSeededRng(4);
  let half = 0; let runs = 0;
  everySeed(60, (seed, things) => {
    assert.equal(visit(seed, () => false).wares, ON_THE_HOUSE, 'doing nothing is worth one present and no more');
    assert.equal(visit(seed, () => true).wares, things + 1);
    if (things === 5) { half += visit(seed, () => roll() < 0.5).wares; runs += 1; }
  });
  assert.ok(half / runs > 3 && half / runs < 4, `${(half / runs).toFixed(1)} wares`);
  assert.equal(5 + ON_THE_HOUSE, COUNTER.length, 'nobody brings something for nothing');
});

test('two things give three wares; each ware is there once, and a second visit gives no second present', () => {
  const bag = createLostBag();
  const [first, second, third] = lostThings(9);
  assert.equal(findThing(bag, 9, first.id), LOST[first.id].found);
  assert.equal(findThing(bag, 9, first.id), null, 'a thing counts once');
  assert.ok(findThing(bag, 9, second.id));
  assert.equal(creditsOf(bag), 1, 'things count when he has them, not in your bag');
  assert.deepEqual(handOver(bag), [first, second].map(({ id }) => ({ id, name: LOST[id].name, says: LOST[id].thanks })));
  assert.deepEqual(handOver(bag), []);
  assert.equal(findThing(bag, 9, first.id), null, 'and not again after he has it');
  assert.equal(creditsOf(bag), 3);
  assert.deepEqual(takeWare(bag, 'bandage'), { ok: true, left: 2 });
  assert.deepEqual(takeWare(bag, 'bandage'), { ok: false, why: MISTER_LOST.gone });
  takeWare(bag, 'battery'); takeWare(bag, 'lockpick');
  assert.equal(takeWare(bag, 'crucifix').bare, true);
  assert.equal(creditsOf(bag), 0);
  findThing(bag, 9, third.id); handOver(bag); // found later, brought back
  assert.deepEqual(takeWare(bag, 'crucifix'), { ok: true, left: 0 });
  assert.equal(findThing(bag, 9, 'crown'), null);
});

test('a save gives back exactly what you had, and nothing that is made up', () => {
  const seed = 31;
  const shop = shopRoom(seed);
  const [first, second] = lostThings(seed);
  const bag = createLostBag();
  findThing(bag, seed, first.id); handOver(bag); findThing(bag, seed, second.id); takeWare(bag, 'bandage');
  assert.deepEqual(readLostBag(JSON.parse(JSON.stringify(lostState(bag))), seed, { room: shop, wares: COUNTER }), bag);

  const empty = createLostBag();
  for (const bad of [null, undefined, 7, 'glove', [], { found: 'glove' }, { found: [null, {}, '__proto__', 'crown'], brought: 5, taken: ['gold'] }]) assert.deepEqual(readLostBag(bad, seed, { room: shop, wares: COUNTER }), empty);
  const greedy = readLostBag({ found: Object.keys(LOST), brought: [first.id, first.id], taken: [...COUNTER, 'bandage'] }, seed, { room: shop, wares: COUNTER });
  assert.deepEqual([greedy.brought, greedy.taken.length, creditsOf(greedy), greedy.found.includes(first.id)], [[first.id], 2, 0, false]);
  const early = readLostBag({ found: Object.keys(LOST), brought: Object.keys(LOST), taken: COUNTER }, seed, { room: first.room, wares: COUNTER });
  assert.deepEqual(early, { found: [first.id], brought: [], taken: [] }, 'nobody has been in the shop before its door');
  const cellar = seedForFloor(31, 2);
  const missing = Object.keys(LOST).filter((id) => !lostThings(cellar).some((thing) => thing.id === id));
  assert.equal(missing.length, 2);
  assert.deepEqual(readLostBag({ found: missing }, cellar).found, [], 'not lost in this run');
});

test('the words are whole sentences, each of its own', () => {
  const lines = Object.values(LOST).flatMap(({ found, thanks }) => [found, thanks]);
  assert.equal(new Set(lines).size, 10);
  lines.forEach((line) => { assert.match(line, /[.!]”?$/); assert.ok(line.split(' ').length <= 16, line); });
  assert.deepEqual([3, 1].map(MISTER_LOST.choose), ['You may take 3 things.', 'You may take one thing.']);
  assert.ok([...lines, ...Object.values(MISTER_LOST).map(String)].every((line) => !/gold|price|buy/i.test(line)), 'gold plays no part in it');
});
