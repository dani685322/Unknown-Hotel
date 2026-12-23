// The four rooms with an errand as the game plays them: taking, carrying, bringing, chairs, the party, late joiners and saves.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import test from 'node:test';
import * as THREE from 'three';

const element = () => ({ textContent: '', className: '', style: { setProperty() {} }, classList: { add() {}, remove() {}, toggle() {} }, setAttribute() {}, append() {}, replaceChildren(...all) { this.shown = all.length; } });
const parts = new Map();
globalThis.document = {
  getElementById: (id) => { if (!parts.has(id)) parts.set(id, element()); return parts.get(id); },
  createElement: (kind) => (kind === 'canvas' ? { getContext: () => new Proxy({}, { get: () => () => ({ addColorStop() {} }), set: () => true }) } : element()),
  createElementNS: () => element(),
};
globalThis.Path2D = class {};
const { errandIn, errandMethods } = await import('../src/errandMethods.js');
const { puzzleMethods } = await import('../src/puzzleMethods.js');
const { closeUpMethods } = await import('../src/closeUpMethods.js');
const { BUTLER, WINDING, inTheWay } = await import('../src/core/errandRooms.js');
const { carriedBy, countDone, fits } = await import('../src/core/errands.js');

const layoutOf = (file) => JSON.parse(fs.readFileSync(new URL(`../src/assets/rooms/${file}-layout.json`, import.meta.url), 'utf8'));
const PLANS = Object.fromEntries(['library', 'dining', 'boilerhouse', 'winder'].map((file) => [file, layoutOf(file)]));
const TYPES = { library: ['library', 85], dining: ['dining', 37], boilerhouse: ['library', 77], winder: ['finale', 100] };
const FRAME = 1 / 20;
/** Everything runs on a clock of its own, so that a slow computer changes nothing. */
let clock = 1000;
performance.now = () => clock;

/** Just enough of the game to play such a room. The room starts at z -100, so that nothing works only at 0. */
function createGame(setting, { me = 'Ada', mode = 'solo', seed = 1203 } = {}) {
  const [roomType, roomNum] = TYPES[setting];
  const log = { banners: [], damage: [], spawned: 0, sent: [] };
  const silent = new Proxy({}, { get: () => () => {} });
  const game = Object.assign(Object.create({ ...closeUpMethods, ...puzzleMethods, ...errandMethods }), {
    log, sessionSeed: seed, currentRoomNum: roomNum, hp: 100, isAlive: true, isHiding: false, isCrouching: false, godmode: false, mercy: 0, yaw: 0, pitch: 0, camHeight: 1.72, feel: { handX: 0, handY: 0 },
    playerPos: new THREE.Vector3(0, 1.7, -102), camera: new THREE.PerspectiveCamera(), scene: new THREE.Scene(), viewmodel: { root: new THREE.Group() }, sound: silent, moveState: {}, movingGates: [], hotelRooms: new Map(),
    multiplayer: { myId: me, mode, party: null, remotePlayers: new Map(), botId: 'bot', broadcast: (message) => { log.sent.push(message); game.net?.(message); }, decidesMonsters: () => mode !== 'client' },
    doorNo: String, nextEntityId: (kind) => `${kind}-1`, updateHUD() {}, reachFor() {}, setDoorOpen() {}, triggerJumpscareVisual() {}, tryCrucifixBanish: () => false, coverCatches: () => { log.damage.push(['Clatter', 70]); return false; },
    showBanner: (text) => log.banners.push(text), damagePlayer: (amount, name) => { log.damage.push([name, amount]); game.hp -= amount; }, spawnEyes: () => { log.spawned += 1; }, driveTrain: (room, at) => { log.train = at && { ...at }; },
    ringNews: () => null, restoreRing() {}, wardrobeTaken: () => false, disposeEntityMesh() {},
  });
  build(game, setting, roomType, roomNum);
  return game;
}
function build(game, setting, roomType, roomNum) {
  const plan = setting === 'dining' ? { ...PLANS.dining, wardrobes: [], placements: PLANS.dining.placements.filter((spot) => !inTheWay(spot)) } : PLANS[setting];
  const door = { type: 'door', locked: true, title: '', desc: '' };
  const room = { roomNum, roomType, setting, plan, group: new THREE.Group(), origin: new THREE.Vector3(0, 0, -100), interactables: [door], colliders: [], lift: setting === 'winder' ? { frame: new THREE.Group(), pivot: new THREE.Group() } : null };
  game.setupErrands(room);
  game.hotelRooms.set(roomNum, room);
  game.currentRoomData = room;
  game.enterErrands(room);
  return room;
}
const erOf = (game) => game.currentRoomData.errands;
const standAt = (game, { x, z }) => { game.playerPos.set(x, 1.7, z - 100); game.camera.position.set(x, 1.72, z - 100); };
const frame = (game, dt = FRAME) => { game.updateSeat(dt); game.updateErrands(dt); game.updateCarried(dt); };
const play = (game, seconds) => { for (let t = 0; t < seconds; t += FRAME) { clock += FRAME * 1000; frame(game); } };
const use = (item) => { assert.ok(!item.done, `${item.title} cannot be used`); item.onInteract(item); };
const placeFor = (game, thing) => { const { errand } = erOf(game).room; return errand.places.findIndex((_, place) => fits(errand, thing, place) && errand.now.filter((it) => it.place === place).length < errand.places[place].holds); };
const bring = (game, thing) => { use(erOf(game).things[thing].item); use(erOf(game).places[placeFor(game, thing)].item); };
/** What all of a party must agree on. */
const known = (game) => { const { errand, chairs, fires } = erOf(game).room; return JSON.stringify([errand.now.map(({ n, is, by, place, x, z }) => [n, is, by, place, x, z]), chairs?.map(({ n }) => n), fires?.map(({ n }) => n)]); };

test('four scenes have an errand, and no other', () => {
  assert.deepEqual(['library', 'dining', 'boilerhouse', 'winder', 'lobby', 'checkout', 'constructor'].map(errandIn), ['library', 'dinner', 'boilerhouse', 'winding', null, null, null]);
});

for (const setting of Object.keys(TYPES)) test(`the ${setting} from the first thing to the open exit`, () => {
  const game = createGame(setting);
  const er = erOf(game);
  const all = er.room.errand.things.length;
  assert.equal(game.errandExit(er), false, 'locked at first');
  assert.match(game.log.banners.at(-1), new RegExp(String(all)), 'and it says how much is left');
  for (let thing = 0; thing < all; thing++) {
    use(er.things[thing].item);
    assert.equal(game.carried.thing, thing);
    assert.ok(er.things.every(({ item }) => item.done), 'nobody takes a second thing');
    assert.ok(er.places.some(({ mark }) => mark.visible), 'a light shows where it might belong');
    assert.equal(er.things[thing].mesh.visible, false);
    assert.equal(er.open, false);
    use(er.places[placeFor(game, thing)].item);
    assert.equal(game.carried, null);
    assert.equal(er.things[thing].mesh.visible, true, 'it stands where it belongs');
    assert.ok(!er.places.some(({ mark }) => mark.visible));
  }
  if (setting === 'winder') {
    assert.equal(game.errandExit(er), false, 'the cage is still on its way');
    const before = er.lift.frame.position.y;
    play(game, WINDING.cageIn / 2);
    assert.ok(er.lift.frame.position.y > before && er.lift.frame.position.y < 0 && !er.open);
    play(game, WINDING.cageIn / 2 + 0.2);
    assert.equal(er.lift.frame.position.y, 0);
  }
  assert.equal(game.errandExit(er), true);
  assert.equal(er.exit.locked, false);
});

test('a wrong book falls down, and only the first one brings the Gazelier', () => {
  const game = createGame('library');
  const er = erOf(game);
  const wrong = (thing) => er.room.errand.places.findIndex((_, place) => !fits(er.room.errand, thing, place));
  for (let i = 0; i < 2; i++) {
    use(er.things[0].item);
    use(er.places[wrong(0)].item);
    assert.equal(game.log.spawned, 1);
    assert.equal(er.room.errand.now[0].is, 'down');
    assert.ok(er.things[0].item.worldPos.y < 0.5 && !er.things[0].item.done, 'it can be taken up again');
  }
});

test('nobody climbs into a wardrobe with something in their hands, and E away from everything puts it down', () => {
  const game = createGame('boilerhouse');
  const er = erOf(game);
  use(er.things[2].item);
  standAt(game, er.room.layout.things[2].stand);
  game.toggleClosetHide({ x: 0, z: 0, rotY: 0 });
  assert.equal(game.isHiding, false);
  assert.equal(game.carried, null);
  assert.equal(er.room.errand.now[2].is, 'down');
  assert.equal(game.dropErrand(), false, 'there is nothing more to put down');
  assert.equal(game.putDownPrompt(), null);
  use(er.things[1].item);
  assert.equal(game.putDownPrompt(), null, 'with keys nobody needs to be told all the time');
  game.touchUIVisible = true;
  game.putDownPrompt().onInteract();
  assert.equal(game.carried, null, 'and on a touch screen a tap does it');
});

test('the Butler shows you out: 35 damage, back at the entrance, the dish on the sideboard, and he leaves a seated guest alone', () => {
  const game = createGame('dining');
  const er = erOf(game);
  const { staff } = er.room;
  use(er.things[0].item);
  standAt(game, er.room.layout.ground.near({ x: staff.x - 3, z: staff.z }));
  play(game, 6);
  assert.deepEqual(game.log.damage, [['The Butler', BUTLER.damage]]);
  assert.deepEqual([game.playerPos.x, game.playerPos.z], [0, -101.5]);
  assert.equal(er.room.errand.now[0].is, 'home');
  assert.equal(game.carried, null);
  assert.ok(game.log.banners.includes(er.texts.notices) || game.log.banners.some((text) => text.includes(er.texts.notices)), 'and he has warned you');

  const guest = createGame('dining');
  const at = erOf(guest);
  const chair = at.room.layout.chairs.reduce((best, one, i, all) => (Math.hypot(one.x - at.room.staff.x, one.z - at.room.staff.z) < Math.hypot(all[best].x - at.room.staff.x, all[best].z - at.room.staff.z) ? i : best), 0);
  standAt(guest, at.room.layout.chairs[chair].stand);
  use(at.chairs[chair].item);
  play(guest, 20);
  assert.deepEqual(guest.log.damage, []);
  assert.ok(Math.abs(guest.camera.position.y - 1.15) < 0.01, 'the eyes are lower');
  assert.equal(guest.seat.chair, chair);
  guest.seat.item.onInteract();
  play(guest, 0.6);
  assert.equal(guest.seat, null);
  assert.deepEqual([guest.playerPos.x, guest.playerPos.z + 100].map((v) => +v.toFixed(2)), [at.room.layout.chairs[chair].stand.x, at.room.layout.chairs[chair].stand.z].map((v) => +v.toFixed(2)));
  use(at.chairs[chair].item);
  assert.equal(guest.seat, null, 'each chair once');
});

test('the sign sends him away, and the dish stays in your hands', () => {
  const game = createGame('dining');
  game.tryCrucifixBanish = () => true;
  const er = erOf(game);
  use(er.things[1].item);
  standAt(game, er.room.layout.ground.near({ x: er.room.staff.x - 3, z: er.room.staff.z }));
  play(game, 6);
  assert.deepEqual(game.log.damage, []);
  assert.equal(game.carried?.thing, 1);
  assert.ok(game.playerPos.z < -110, 'and you stay where you are');
});

test('nobody is bothered in god mode, and without the Butler nothing walks', () => {
  const game = createGame('dining');
  game.godmode = true;
  standAt(game, erOf(game).room.layout.ground.near({ x: erOf(game).room.staff.x - 2, z: erOf(game).room.staff.z }));
  play(game, 5);
  assert.deepEqual(game.log.damage, []);
  game.godmode = false;
  game.figureEntity = null; // an administrator has sent him away
  const { x, z } = erOf(game).room.staff;
  play(game, 3);
  assert.deepEqual([erOf(game).room.staff.x, erOf(game).room.staff.z], [x, z]);
  game.spawnFigure();
  assert.ok(game.figureEntity);
});

test('an open fire door keeps the Stoker busy, then it is too hot for a while', () => {
  const game = createGame('boilerhouse');
  const er = erOf(game);
  standAt(game, { x: 0, z: -2 });
  use(er.fires[2].item);
  assert.ok(er.fires[2].fire.visible && er.fires[2].light.intensity > 0);
  play(game, 1);
  assert.ok(er.fires[2].hinge.rotation.y < -1.5, 'the leaf has swung open');
  play(game, 25);
  assert.equal(er.room.fires[2].n, 2);
  assert.ok(!er.fires[2].fire.visible && er.fires[2].iron.emissiveIntensity > 0.1);
  use(er.fires[2].item);
  assert.equal(game.log.banners.at(-1), er.texts.hot);
});

test('the train: a warning first, a hit on the rails, none beside them, and none after the pan is full', () => {
  const on = createGame('winder');
  standAt(on, { x: 0, z: -12 });
  const seen = new Set();
  for (let t = 0; t < 15; t += FRAME) { frame(on); if (on.log.train) seen.add(on.log.train.mode); if (on.log.damage.length) assert.ok(seen.has('hums')); }
  assert.deepEqual([...seen], ['hums', 'runs']);
  assert.deepEqual(on.log.damage, [['Clatter', 70]]);
  const beside = createGame('winder');
  standAt(beside, { x: 4, z: -12 });
  play(beside, 15);
  assert.deepEqual(beside.log.damage, []);
  [0, 1, 2, 3].forEach((thing) => bring(beside, thing));
  play(beside, 1);
  standAt(beside, { x: 0, z: -12 });
  let shown = 0;
  for (let t = 0; t < 30; t += FRAME) { frame(beside); if (beside.log.train) shown += 1; }
  assert.equal(shown, 0);
  assert.deepEqual(beside.log.damage, []);
});

// ---------------------------------------------------------------- together
/** A party in one room. Messages are copied as text, as the server does, and may be held back. */
function createParty(setting, names, { seed = 1203 } = {}) {
  const party = { games: new Map(), queue: [], live: true };
  const leader = names[0];
  for (const me of names) join(party, setting, me, leader, seed);
  party.deliver = () => { for (let left = 500; party.queue.length && left; left--) { const { to, from, text } = party.queue.shift(); party.games.get(to)?.receivePuzzle(JSON.parse(text), from); } };
  party.step = (seconds) => { for (let t = 0; t < seconds; t += FRAME) { clock += FRAME * 1000; party.games.forEach((game) => { see(party, game); frame(game); }); if (party.live) party.deliver(); } };
  return party;
}
function join(party, setting, me, leader, seed) {
  const game = createGame(setting, { me, mode: me === leader ? 'host' : 'client', seed });
  game.multiplayer.party = { leader, send: (message, to) => party.queue.push({ to, from: me, text: JSON.stringify(message) }) };
  game.net = (message) => { const text = JSON.stringify(message); assert.ok(text.length < 4096, `${text.length} letters are too many`); for (const to of party.games.keys()) if (to !== me) party.queue.push({ to, from: me, text }); };
  game.multiplayer.decidesMonsters = () => me === game.multiplayer.party.leader;
  party.games.set(me, game);
  return game;
}
/** Everybody sees where the others are. */
function see(party, game) {
  const { remotePlayers, myId } = game.multiplayer;
  for (const id of [...remotePlayers.keys()]) if (!party.games.has(id)) remotePlayers.delete(id);
  for (const [id, other] of party.games) {
    if (id === myId) continue;
    const avatar = remotePlayers.get(id) ?? { id, group: new THREE.Group(), targetPos: new THREE.Vector3() };
    Object.assign(avatar, { hp: other.hp, roomNum: other.currentRoomNum, hiding: other.isHiding });
    avatar.targetPos.copy(other.playerPos);
    avatar.group.position.copy(other.playerPos);
    remotePlayers.set(id, avatar);
  }
}

test('a party carries together: everybody sees the same, and the exit opens for all', () => {
  for (const setting of Object.keys(TYPES)) {
    const party = createParty(setting, ['Ada', 'Ben', 'Cyd']);
    const games = [...party.games.values()];
    games.forEach((game) => standAt(game, { x: 4, z: -3 }));
    party.step(0.3);
    const all = erOf(games[0]).room.errand.things.length;
    for (let thing = 0; thing < all; thing++) {
      const game = games[(thing + 1) % 3];
      game.godmode = true;
      use(erOf(game).things[thing].item);
      party.step(0.1);
      assert.ok(games.every((one) => one === game || (erOf(one).things[thing].mesh.visible && erOf(one).things[thing].item.done)), 'the others see it in front of their friend');
      use(erOf(game).places[placeFor(game, thing)].item);
      party.step(0.1);
    }
    party.step(6);
    assert.equal(new Set(games.map(known)).size, 1, setting);
    assert.ok(games.every((game) => erOf(game).open), setting);
  }
});

test('two who take the same dish in the same moment agree, and one of them is told', () => {
  const party = createParty('dining', ['Ada', 'Ben']);
  const [ada, ben] = [...party.games.values()];
  party.step(0.2);
  party.live = false;
  use(erOf(ada).things[0].item);
  use(erOf(ben).things[0].item);
  party.live = true;
  party.step(0.3);
  assert.equal([ada, ben].filter((game) => game.carried).length, 1);
  assert.equal(known(ada), known(ben));
  assert.equal([ada, ben].filter((game) => game.log.banners.includes('Somebody else was quicker.')).length, 1);
});

test('the leader moves the Butler, and a guest who is caught hears it from him', () => {
  const party = createParty('dining', ['Ada', 'Ben']);
  const [ada, ben] = [...party.games.values()];
  standAt(ada, { x: 0, z: -1 });
  use(erOf(ben).things[0].item);
  const { staff } = erOf(ada).room;
  standAt(ben, erOf(ben).room.layout.ground.near({ x: staff.x - 3, z: staff.z }));
  for (let t = 0; t < 8 && !ben.log.damage.length; t += FRAME) party.step(FRAME);
  assert.deepEqual(ben.log.damage, [['The Butler', 35]]);
  assert.deepEqual(ada.log.damage, []);
  party.step(0.3);
  assert.equal(ben.carried, null);
  assert.equal(ben.playerPos.z, -101.5);
  assert.equal(known(ada), known(ben));
  const [a, b] = [ada, ben].map((game) => game.figureEntity.mesh.position);
  assert.ok(Math.hypot(a.x - b.x, a.z - b.z) < 1.2, 'both see him in the same place');
  assert.equal(ben.log.sent.filter(({ what }) => what === 'errands').length, 0, 'only the leader tells how the room stands');
});

test('whoever comes late sees what has been done', () => {
  const party = createParty('winder', ['Ada', 'Ben']);
  const [ada, ben] = [...party.games.values()];
  party.step(8);
  bring(ada, 0);
  use(erOf(ben).things[1].item);
  party.step(0.2);
  const cyd = join(party, 'winder', 'Cyd', 'Ada', 1203);
  cyd.restorePuzzles(JSON.parse(JSON.stringify(ada.puzzleState())), 'Ada');
  assert.equal(known(cyd), known(ada));
  assert.equal(erOf(cyd).room.errand.now[1].is, 'held', 'what a friend carries stays in his hands');
  assert.ok(Math.abs(erOf(cyd).room.time - erOf(ada).room.time) < 0.1, 'and Clatter comes at the same time');
  party.step(0.3);
  assert.equal(known(ben), known(cyd));
});

test('whoever comes late sees the Butler where he is, and the leader does not talk too much', () => {
  const party = createParty('dining', ['Ada']);
  const ada = party.games.get('Ada');
  party.step(6);
  const before = ada.log.sent.length;
  party.step(5);
  assert.ok(ada.log.sent.length - before <= 5 * 6, `${ada.log.sent.length - before} messages in five seconds`);
  const ben = join(party, 'dining', 'Ben', 'Ada', 1203);
  ben.restorePuzzles(JSON.parse(JSON.stringify(ada.puzzleState())), 'Ada');
  for (let t = 0; t < 1.5; t += FRAME) {
    party.step(FRAME);
    const [a, b] = [ada, ben].map((game) => game.figureEntity.mesh.position);
    if (t > 0.21) assert.ok(Math.hypot(a.x - b.x, a.z - b.z) < 1.2, `${Math.hypot(a.x - b.x, a.z - b.z).toFixed(1)} metres apart after ${t.toFixed(2)} s`);
  }
});

test('somebody leaves with a shovel: it lies where he was; the leader leaves: the next one lets the Stoker walk on', () => {
  const party = createParty('boilerhouse', ['Ada', 'Ben', 'Cyd']);
  const [ada, ben, cyd] = [...party.games.values()];
  [ada, cyd].forEach((game) => standAt(game, { x: 1, z: -1 }));
  use(erOf(ben).things[1].item);
  standAt(ben, erOf(ben).room.layout.things[1].stand);
  party.step(1);
  party.games.delete('Ben');
  party.step(1);
  assert.equal(erOf(ada).room.errand.now[1].is, 'down');
  assert.equal(known(ada), known(cyd));
  use(erOf(cyd).fires[0].item);
  party.step(0.2);
  party.games.delete('Ada');
  Object.assign(cyd.multiplayer, { mode: 'host' });
  cyd.multiplayer.party.leader = 'Cyd';
  party.step(26);
  assert.equal(erOf(cyd).room.fires[0].n, 2, 'he has shut the door that stood open');
});

test('when nothing is heard from the leader, the Butler walks for everybody on their own', () => {
  const party = createParty('dining', ['Ada', 'Ben']);
  const ben = party.games.get('Ben');
  party.step(0.5);
  assert.equal(erOf(ben).steps, false);
  erOf(ben).heardAt -= 9000;
  const { x, z } = erOf(ben).room.staff;
  frame(ben);
  play(ben, 1);
  assert.ok(Math.hypot(erOf(ben).room.staff.x - x, erOf(ben).room.staff.z - z) > 2);
});

test('nonsense and lies from the network change nothing', () => {
  const party = createParty('dining', ['Ada', 'Ben']);
  const [ada, ben] = [...party.games.values()];
  party.step(0.2);
  const before = known(ada);
  const where = JSON.stringify(erOf(ada).room.staff);
  for (const msg of [
    {}, { what: 'errand' }, { what: 'errand', news: null }, { what: 'errand', news: { what: 'thing', thing: 0, n: 1, is: 'held', by: 'Ada' } }, { what: 'errand', news: { what: 'staff', type: 'hit', who: 'Ada' } },
    { what: 'errands', state: { kind: 'dinner', time: 5, staff: { x: 0, z: -1, next: 0, mode: 'comes', after: 'Ada' } } }, { what: 'errands', state: 'x' }, { what: 'errand', news: { what: 'chair', chair: '__proto__', n: 1 } },
  ]) ada.receivePuzzle({ type: 'puzzle', room: 37, ...msg }, 'Ben');
  assert.equal(known(ada), before);
  assert.equal(JSON.stringify(erOf(ada).room.staff), where);
  assert.deepEqual(ada.log.damage, []);
  ada.receivePuzzle({ type: 'puzzle', what: 'errand', room: 30, news: { what: 'thing', thing: 0, n: 1, is: 'held', by: 'Ben' } }, 'Ben');
  assert.equal(known(ada), before, 'another room');
  assert.doesNotThrow(() => ben.restorePuzzles({ errands: { kind: 'library' } }, 'Ada'));
});

// ---------------------------------------------------------------- saves and teleports
test('a saved run goes on in the middle, and a finished room is open', () => {
  for (const setting of Object.keys(TYPES)) {
    const game = createGame(setting);
    game.godmode = true;
    bring(game, 1);
    use(erOf(game).things[0].item);
    if (setting === 'dining') { standAt(game, erOf(game).room.layout.chairs[4].stand); use(erOf(game).chairs[4].item); }
    const saved = JSON.parse(JSON.stringify(game.errandState()));
    const later = createGame(setting, { me: 'local-new' });
    later.restoreErrands(saved, { saved: true });
    const { now } = erOf(later).room.errand;
    assert.deepEqual([now[0].is, now[1].is], ['home', 'put'], setting);
    assert.equal(later.carried ?? null, null);
    if (setting === 'dining') assert.equal(erOf(later).room.chairs[4].n, 2);
    assert.equal(erOf(later).open, false);
    erOf(later).things.forEach((_, thing) => { if (now[thing].is !== 'put') bring(later, thing); });
    play(later, 6);
    const done = createGame(setting, { me: 'local-newer' });
    done.restoreErrands(JSON.parse(JSON.stringify(later.errandState())), { saved: true });
    play(done, 6);
    assert.equal(erOf(done).open, true, setting);
    assert.equal(done.errandExit(erOf(done)), true);
  }
});

test('whoever is teleported away or falls lets go of everything', () => {
  const party = createParty('dining', ['Ada', 'Ben']);
  const [ada, ben] = [...party.games.values()];
  party.step(0.2);
  const { chairs } = erOf(ben).room.layout;
  standAt(ben, chairs[0].stand);
  use(erOf(ben).things[2].item);
  use(erOf(ben).chairs[0].item);
  party.step(0.2);
  ben.leaveSeat();
  ben.leaveErrands(null);
  party.step(0.2);
  assert.deepEqual([ben.seat, ben.carried], [null, null]);
  assert.equal(erOf(ada).room.chairs[0].n, 2);
  assert.equal(erOf(ada).room.errand.now[2].is, 'down');
});

test('an administrator can finish every room at once, also with something in the hands', () => {
  for (const setting of Object.keys(TYPES)) {
    const game = createGame(setting);
    use(erOf(game).things[1].item);
    game.solveRoom();
    assert.equal(countDone(erOf(game).room.errand), erOf(game).room.errand.things.length);
    assert.equal(game.errandExit(erOf(game)), true, setting);
    assert.equal(carriedBy(erOf(game).room.errand, 'Ada'), -1);
    assert.equal(game.carried, null);
  }
});

test('what you hold is built once and used again', () => {
  const game = createGame('winder');
  use(erOf(game).things[0].item);
  const { model } = game.carried;
  game.dropErrand();
  assert.equal(game.camera.children.length, 0);
  use(erOf(game).things[1].item);
  assert.equal(game.carried.model, model);
});
