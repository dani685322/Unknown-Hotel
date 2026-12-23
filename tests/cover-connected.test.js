// The Rosace, Clatter, the Girandole and the Gazelier in the game: called, moved, hitting, told to the party and cleared away.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import test from 'node:test';
import * as THREE from 'three';
import { legacyEntityMethods } from '../src/entities/LegacyEntitySystem.js';
import { coverMethods, gentleLine } from '../src/entities/coverMethods.js';
import { measureRoute, placeAlong } from '../src/entities/chase.js';
import { createWalkGrid, findPath } from '../src/entities/pathing.js';
import { CLATTER, COVER_WORDS, GAZELIER, GIRANDOLE, ROSACE, awayFrom, gazelierAt, hasRails } from '../src/entities/coverRules.js';
import { chooseEntityEncounter, createRoomPlan, visitorFits } from '../src/world/legacyRoomGeneration.js';
import { layOutHotel } from '../src/world/hotelLayout.js';
import { planHallway } from '../src/world/hallway.js';
import { castOf, placeOf, seedForFloor } from '../src/world/floors.js';
import { footOf } from '../src/world/furnishings.js';

const element = () => ({ classList: { add() {}, remove() {}, toggle() {} } });
globalThis.document = { getElementById: element };
const railway = JSON.parse(fs.readFileSync(new URL('../src/assets/rooms/railway-layout.json', import.meta.url), 'utf8'));
const FRAME = 1 / 60;

/** As much of the game as these four need, in a real building. */
function enter(seed, roomNum, over = {}) {
  const hotel = layOutHotel(seed);
  const log = { hits: [], banners: [], sounds: [], sent: [] };
  const game = Object.assign(Object.create({ ...coverMethods, ...legacyEntityMethods }), {
    log, hotel, sessionSeed: seed, currentRoomNum: roomNum, firstOpenRoom: roomNum, hotelRooms: new Map(), activeRooms: [], interactables: [],
    scene: new THREE.Scene(), camera: new THREE.PerspectiveCamera(), playerPos: new THREE.Vector3(), moveState: {}, inventory: [], selectedSlot: 0, screenShake: 0, isHiding: false, isAlive: true, difficulty: { warning: 1, damage: 1 },
    sound: new Proxy({}, { get: (_, name) => () => { log.sounds.push(name); } }),
    multiplayer: { mode: 'solo', party: null, remotePlayers: new Map(), broadcast: (message) => log.sent.push(message), decidesMonsters: () => true },
    nextEntityId: (kind) => `entity-${kind}`, showBanner: (text) => log.banners.push(text), updateHUD() {}, triggerJumpscareVisual: (kind) => { log.scare = kind; },
    damagePlayer(amount, who, tip) { log.hits.push([who, amount]); log.tip = tip; },
    tellPuzzle(what, more) { this.multiplayer.broadcast({ type: 'puzzle', what, room: this.currentRoomNum, ...more }); },
    openRooms() { return hotel.slice(this.firstOpenRoom, this.currentRoomNum + 1); },
    updateHotelView() { this.interactables = this.activeRooms.flatMap((room) => room.interactables); },
    createRoom(number) {
      if (this.hotelRooms.has(number)) return this.hotelRooms.get(number);
      const plan = createRoomPlan(number, seed);
      const { originZ, entranceX, exitX } = hotel[number];
      const origin = new THREE.Vector3(0, 0, originZ);
      const ordinary = ['standard', 'dark', 'locked', 'dupe'].includes(plan.roomType);
      const hall = ordinary ? planHallway({ ...plan, seed, entranceX, exitDoors: plan.roomType === 'dupe' ? [-2.4, 2.4] : [exitX] }) : null;
      const colliders = [...(hall?.colliders ?? []), ...(hall?.furniture ?? []).map(footOf)].map(({ minX, maxX, minZ, maxZ }) => ({ minX, maxX, minZ: minZ + originZ, maxZ: maxZ + originZ }));
      const lamp = { group: new THREE.Group(), light: new THREE.Object3D(), dim: 1 };
      lamp.group.position.set(0, 4.7, -plan.length / 2);
      const room = { ...plan, roomNum: number, origin, colliders, interactables: [], roomLights: [lamp], group: new THREE.Group(), mainDoorPivot: { userData: {} }, plan: plan.roomType === 'railway' ? railway : null };
      room.group.position.copy(origin);
      this.hotelRooms.set(number, room);
      this.layRails(room);
      return room;
    },
    go(number) { this.currentRoomNum = number; this.currentRoomData = this.createRoom(number); this.activeRooms = this.openRooms().map((one) => this.createRoom(one.roomNum)); return this.currentRoomData; },
    stand(x, z) { this.playerPos.set(x, 1.7, this.currentRoomData.origin.z + z); return this; },
    run(seconds, step = FRAME, each = null) { for (let t = 0; t < seconds; t += step) { this.clock = (this.clock ?? 0) + step; each?.(); this.updateEntities(step, this.clock, new THREE.Vector3(0, 0, -1)); } return this; },
  }, over);
  game.go(roomNum);
  return game;
}
/** The first room of a floor that is as wanted. */
const find = (seed, wanted) => layOutHotel(seed).find((room) => wanted({ ...room, variation: createRoomPlan(room.roomNum, seed).variation }))?.roomNum;
const HOTEL = 1203;
const CELLARS = seedForFloor(1203, 2);
// The landmarks by their places on the floors, so that the tests stay right when a building gets more doors.
const COURTYARD = placeOf('courtyard', HOTEL);
const RAILWAY = placeOf('railway', CELLARS);
const raiseSign = (game) => { game.tryCrucifixBanish = (name) => { game.log.signUsed = (game.log.signUsed ?? 0) + 1; game.log.sign = name; return true; }; return game; };
const count = (game) => game.log.hits.length;

// ---------------------------------------------------------------- the Rosace
const plainHall = () => find(HOTEL, ({ roomType, variation, roomNum }) => roomType === 'standard' && variation === 'corridor' && roomNum > 4);

test('the Rosace takes 70 from whoever stands in the open, once, and flies on', () => {
  const game = enter(HOTEL, plainHall());
  game.stand(1, -game.currentRoomData.length / 2);
  game.spawnRushOrAmbush(false);
  assert.equal(game.log.banners[0], `⚡ ${COVER_WORDS.rosace.warning}`);
  assert.deepEqual(game.log.sent, [{ type: 'spawnEntity', entityType: 'rush', room: game.currentRoomNum }]);
  assert.equal(game.rushEntity.mesh.visible, false, 'nothing is seen before it breaks out');
  game.run(2.9);
  assert.equal(count(game), 0, 'three seconds of warning');
  game.run(0.2);
  assert.equal(game.rushEntity.mesh.visible, true);
  assert.ok(Math.abs(game.rushEntity.mesh.position.y - (game.currentRoomData.height - 0.8)) < 1e-6, '0.8 m under the ceiling');
  let after = 0;
  game.run(4, FRAME, () => { if (count(game) && game.rushEntity) after++; });
  assert.deepEqual(game.log.hits, [['The Rosace', ROSACE.damage]]);
  assert.equal(game.log.tip, COVER_WORDS.rosace.tip);
  assert.equal(game.log.scare, 'rush');
  assert.ok(after > 10, 'it does not vanish when it has hit somebody');
  assert.equal(game.rushEntity, null);
  assert.equal(game.log.banners.at(-1), COVER_WORDS.rosace.gone);
});

test('a door frame, a wardrobe and god mode are safe from the Rosace, and the sign sends it away', () => {
  const at = (prepare) => { const game = enter(HOTEL, plainHall()); game.stand(1, -game.currentRoomData.length / 2); prepare(game); game.spawnRushOrAmbush(false); game.run(8); return game; };
  assert.equal(count(at((game) => game.stand(0.4, -game.currentRoomData.length + 1))), 0, 'before the way out');
  assert.equal(count(at((game) => game.stand(0.4, -0.8))), 0, 'where you came in');
  assert.equal(count(at((game) => { game.isHiding = true; })), 0);
  assert.equal(count(at((game) => { game.godmode = true; })), 0);
  assert.equal(count(at((game) => { game.mercy = 60; })), 0, 'just helped up');
  const sent = at(raiseSign);
  assert.deepEqual([count(sent), sent.log.signUsed, sent.log.sign], [0, 1, 'the Rosace']);
  assert.equal(sent.rushEntity, null);
  assert.equal(sent.scene.children.length, 0, 'and its body is gone in the end');
});

test('whoever lies on the floor is left alone, but nothing waits for them: it flies on and is gone when they are helped up', () => {
  for (const [ambush, floor] of [[false, HOTEL], [true, HOTEL], [false, CELLARS]]) {
    const game = raiseSign(enter(floor, floor === CELLARS ? cellarHall() : plainHall()));
    game.stand(0, -game.currentRoomData.length / 2);
    game.spawnRushOrAmbush(ambush);
    game.isAlive = false;
    for (let t = 0; t < 40 && game.rushEntity; t += FRAME) game.updateCover(FRAME, t); // all that animate() does for them
    assert.equal(game.rushEntity, null);
    assert.deepEqual([count(game), game.log.signUsed], [0, undefined]);
  }
  const lit = raiseSign(enter(HOTEL, plainHall()));
  lit.spawnEyes(lit.currentRoomData);
  lit.playerPos.set(lit.eyesEntity.spot.x, 1.7, lit.eyesEntity.spot.z + 3);
  lit.isAlive = false;
  for (let t = 0; t < 20; t += FRAME) lit.updateCover(FRAME, t);
  assert.deepEqual([count(lit), lit.log.signUsed, Boolean(lit.eyesEntity)], [0, undefined, true]);
  const animate = fs.readFileSync(new URL('../src/legacyGame.js', import.meta.url), 'utf8').match(/if \(this\.multiplayer\.party && this\.currentRoomData\) \{[^\n]*\}/)[0];
  for (const one of ['updateKeyRing', 'updateErrands', 'updateConcierge', 'updateBoard', 'updateCover', 'updateLeavingEntities']) assert.ok(animate.includes(`this.${one}(`), one);
});

test('the Rosace: lamps swing and come to rest, none of them flickers or dims', () => {
  const game = enter(HOTEL, plainHall());
  game.stand(0, -game.currentRoomData.length + 1);
  const [lamp] = game.currentRoomData.roomLights;
  let [widest, darkest] = [0, 1];
  game.spawnRushOrAmbush(false);
  game.run(8, FRAME, () => { widest = Math.max(widest, Math.abs(lamp.group.rotation.z)); darkest = Math.min(darkest, lamp.dim); });
  assert.ok(widest > 0.2, `${widest}`);
  assert.equal(darkest, 1);
  game.run(14);
  assert.equal(lamp.group.rotation.z, 0);
  assert.equal(lamp.light.position.x, 0);
  assert.equal(game.lampsSwing, false);
});

test('it comes through the halls standing open behind you, never through a courtyard, and covers hold in all of them', () => {
  const first = plainHall();
  const game = enter(HOTEL, first - 1);
  game.go(first);
  game.stand(0, game.currentRoomData.length > 0 ? 6 : 0); // still in the hall before
  game.spawnRushOrAmbush(false);
  assert.ok(game.rushEntity.state.at > game.currentRoomData.origin.z + 10, 'it starts behind you');
  game.stand(0, 0.8);
  game.run(9);
  assert.equal(count(game), 0, 'the other side of the same door frame');
  const yard = enter(HOTEL, COURTYARD);
  yard.go(COURTYARD + 1);
  yard.spawnRushOrAmbush(false);
  assert.ok(yard.rushEntity.state.at <= yard.currentRoomData.origin.z + 1.5 + 1e-9, 'there is no ceiling over the courtyard');
});

// ---------------------------------------------------------------- Clatter
const cellarHall = () => find(CELLARS, ({ roomType, variation }) => roomType === 'standard' && variation === 'corridor');

test('Clatter: hit on the track, unhurt beside it, and only where rails lie', () => {
  for (const [x, hits] of [[0, 1], [1.9, 0], [-1.9, 0]]) {
    const game = enter(CELLARS, cellarHall());
    game.stand(x, -game.currentRoomData.length / 2);
    game.spawnRushOrAmbush(false);
    assert.equal(game.rushEntity.kind, 'clatter');
    game.run(2.4);
    assert.equal(count(game), 0);
    assert.ok(game.log.sounds.includes('playRails') && game.log.banners.includes(`⚡ ${COVER_WORDS.clatter.warning}`));
    game.run(3);
    assert.equal(count(game), hits, `${x} m beside the track`);
    if (hits) assert.deepEqual(game.log.hits, [['Clatter', CLATTER.damage]]);
    assert.equal(game.rushEntity, null);
    assert.equal(game.log.banners.at(-1), COVER_WORDS.clatter.gone);
    assert.equal(game.scene.children.length, 0);
  }
  const chamber = enter(CELLARS, find(CELLARS, ({ variation }) => variation === 'salon'));
  chamber.spawnRushOrAmbush(false);
  assert.equal(chamber.rushEntity, undefined, 'something stands in the middle of a chamber');
  assert.deepEqual(chamber.log.sent, [], 'and nobody is told to expect it');
});

test('every hall it can come through has rails, before two doors they end between them, and are thrown when the right one opens', () => {
  const seed = CELLARS;
  const two = find(seed, ({ roomType }) => roomType === 'dupe');
  const game = enter(seed, two);
  const endOf = (room) => { const last = room.rails.children.at(-1); return last.position.x + Math.sin(last.rotation.y) * 1.6; };
  assert.ok(Math.abs(endOf(game.currentRoomData)) < 0.4);
  game.currentRoomData.mainDoorPivot.userData.opened = true;
  const hall = game.currentRoomData;
  game.go(two + 1);
  game.run(0.05);
  assert.ok(Math.abs(endOf(hall) - game.hotel[two].exitX) < 0.4, 'through the door that stands open');
  for (const { roomNum } of game.hotel.slice(1, 40)) { const room = game.createRoom(roomNum); assert.equal(Boolean(room.rails), hasRails(room), `Door ${roomNum}`); }
  assert.equal(enter(HOTEL, plainHall()).currentRoomData.rails, undefined, 'none in the hotel');
});

test('the Old Railway: a train every 14 seconds without being called, and time to look round for whoever comes in', () => {
  const door = RAILWAY;
  assert.equal(createRoomPlan(door, CELLARS).roomType, 'railway');
  const game = enter(CELLARS, door);
  const at = railway.route[20];
  game.stand(at.x, at.z);
  let about = 0;
  game.run(60, FRAME, () => { if (game.rushEntity) about += FRAME; });
  assert.ok(count(game) >= 4 && count(game) <= 5, `${count(game)} trains`);
  assert.ok(about > 15 && about < 40, `somebody is about only while the rails hum or it runs: ${about.toFixed(0)} s of 60`);
  for (let run = 1; run < 60; run++) assert.equal(chooseEntityEncounter({ roomType: 'railway', variation: 'straight', roomNum: door, sessionSeed: seedForFloor(run, 2), lastEntityRoom: -10, chance: 3 }), null, 'the train is enough');
  // Whoever walks in while it runs is not touched before they have heard it hum.
  const late = enter(CELLARS, door);
  late.stand(0, 6);
  late.run(11.2);
  assert.equal(late.log.banners.length, 0, 'no warning for somebody who is not in there');
  late.stand(railway.route[1].x, railway.route[1].z).run(2.4);
  assert.equal(count(late), 0);
  // The sign takes this train away, and the next one comes all the same.
  const holds = raiseSign(enter(CELLARS, door));
  holds.stand(at.x, at.z).run(30);
  assert.ok(holds.log.signUsed >= 2 && count(holds) === 0);
});

test('the Old Railway: the train keeps to the rails you see, and from everywhere on them you get aside in time', () => {
  const line = measureRoute(gentleLine(railway.route));
  for (const point of railway.route) assert.ok(awayFrom(line, point) < 0.8);
  const grid = createWalkGrid({ origin: { x: 0, z: 0 }, ...railway.size, colliders: railway.colliders }, 0.4);
  const spots = [...grid.open.keys()].filter((cell) => grid.open[cell]).map((cell) => ({ x: grid.minX + (cell % grid.cols) * 0.4, z: grid.minZ + Math.floor(cell / grid.cols) * 0.4 })).filter((spot) => awayFrom(line, spot) > CLATTER.safe + 0.1);
  for (let along = 1; along < line.total - 1; along += 1) {
    const from = placeAlong(line, along);
    const away = (at, to = from) => Math.hypot(at.x - to.x, at.z - to.z);
    const near = spots.filter((spot) => away(spot) < 6).sort((a, b) => away(a) - away(b)).slice(0, 60); // the nearest may lie behind the platform
    const best = Math.min(...near.map((spot) => { const path = findPath(grid, from, spot); return path.length && away(path.at(-1), spot) < 0.5 ? path.reduce((sum, at, i) => sum + away(at, path[i - 1] ?? from), 0) : Infinity; }));
    assert.ok(0.6 + best / 6.25 < CLATTER.hum * CLATTER.least, `at ${along} m: ${best.toFixed(1)} m to go`);
  }
});

test('a train that other rules drive is shown, warns, and is gone when they say so', () => {
  const game = enter(CELLARS, RAILWAY);
  const room = game.currentRoomData;
  game.driveTrain(room, null, FRAME);
  assert.equal(game.rushEntity, undefined);
  game.driveTrain(room, { mode: 'hums', left: 2 }, FRAME);
  assert.ok(game.rushEntity.delayTimer > 0 && game.log.sounds.includes('playRails'));
  game.driveTrain(room, { mode: 'runs', x: 0, z: -10, way: Math.PI }, FRAME);
  assert.ok(game.rushEntity.mesh.visible && Math.abs(game.rushEntity.mesh.position.z - (room.origin.z - 8.9)) < 1e-6);
  game.driveTrain(room, null, FRAME);
  assert.equal(game.rushEntity, null);
});

// ---------------------------------------------------------------- the Girandole
const mirrorsOf = (game) => game.currentRoomData.interactables.filter(({ type }) => type === 'mirror');

test('the Girandole: two mirrors to turn, hot while it waits inside, and gone with the second one', () => {
  const game = enter(HOTEL, plainHall());
  game.stand(3.4, -game.currentRoomData.length + 1.2);
  game.isHiding = true;
  game.spawnRushOrAmbush(true);
  const { state } = game.rushEntity;
  const mirrors = mirrorsOf(game);
  assert.equal(mirrors.length, 2);
  assert.ok(mirrors.every((mirror) => !mirror.done && game.interactables.includes(mirror)), 'E and the touch button reach them');
  assert.equal(game.currentRoomData.colliders.filter(({ minX, maxX }) => Math.abs(maxX - minX - 0.9) < 1e-9).length >= 2, true, 'nobody walks through them');
  const inside = state.at;
  mirrors[inside].onInteract();
  assert.equal(game.log.banners.at(-1), COVER_WORDS.girandole.hot);
  mirrors[1 - inside].onInteract();
  assert.deepEqual([state.turned[1 - inside], state.turned[inside]], [true, false]);
  game.run(2.6);
  assert.equal(state.mode, 'flies');
  assert.equal(mirrors[1 - inside].done, true);
  assert.ok(Math.abs(game.currentRoomData.mirrors[1 - inside].glass.rotation.y - Math.PI) < 1e-6, 'its back is all you see');
  mirrors[inside].onInteract();
  assert.equal(game.rushEntity, null);
  assert.equal(game.log.banners.at(-1), `✨ ${COVER_WORDS.girandole.turned}`);
  assert.ok(mirrors.every((mirror) => mirror.done));
  game.run(2);
  assert.ok(Math.abs(game.currentRoomData.mirrors[inside].glass.rotation.y - Math.PI) < 1e-6, 'the last turn is carried out as well');
  assert.equal(count(game), 0);
});

test('the Girandole: 55 for whoever stands still, once for each flight, and at most four of them', () => {
  const game = enter(HOTEL, plainHall());
  game.stand(1.2, -game.currentRoomData.length / 2);
  game.spawnRushOrAmbush(true);
  const flames = [];
  game.run(25, FRAME, () => { const now = game.rushEntity?.state.candles; if (now !== undefined && flames.at(-1) !== now) flames.push(now); });
  assert.deepEqual(game.log.hits, Array.from({ length: GIRANDOLE.candles }, () => ['The Girandole', GIRANDOLE.damage]));
  assert.deepEqual(flames, [4, 3, 2, 1, 0]);
  assert.equal(game.log.banners.at(-1), `✨ ${COVER_WORDS.girandole.burnt}`);
  assert.equal(game.log.banners.filter((text) => text.includes(COVER_WORDS.girandole.aims)).length, 1, 'said once, shown on the floor every time');
  assert.ok(mirrorsOf(game).every(({ done }) => done), 'the mirrors stay as furniture');
  game.spawnRushOrAmbush(true);
  assert.equal(mirrorsOf(game).length, 2, 'and serve again');
  assert.ok(mirrorsOf(game).every(({ done }) => !done));
});

test('the Girandole: whoever steps aside is not touched, and neither is whoever has gone on into the next hall', () => {
  const game = enter(HOTEL, plainHall());
  const middle = -game.currentRoomData.length / 2;
  game.stand(0, middle);
  game.spawnRushOrAmbush(true);
  game.run(1.6);
  assert.ok(game.rushEntity.state.path, 'it has aimed');
  game.stand(3.6, middle);
  game.run(1.6);
  assert.equal(count(game), 0);
  game.go(game.currentRoomNum + 1);
  game.stand(0, -4);
  game.run(20);
  assert.equal(count(game), 0);
  assert.equal(game.rushEntity, null, 'it burns out behind you');
});

// ---------------------------------------------------------------- the Gazelier
test('the Gazelier: 20 a second in a beam, nothing in the dark, wherever you look', () => {
  const game = enter(HOTEL, plainHall());
  game.spawnEyes(game.currentRoomData);
  const { spot, state, mesh } = game.eyesEntity;
  assert.ok(mesh.position.y > 2.6, 'over your head');
  const beside = (away, turn) => () => { const { angle } = gazelierAt(state); game.playerPos.set(spot.x + Math.sin(angle + turn) * away, 1.7, spot.z + Math.cos(angle + turn) * away); };
  game.run(0.9, FRAME, beside(3, 0));
  assert.equal(count(game), 0, 'it hurts nobody while it comes down');
  game.run(0.2);
  game.log.hits.length = 0;
  game.run(2, FRAME, beside(3, 0));
  const burnt = game.log.hits.reduce((sum, [, amount]) => sum + amount, 0);
  assert.ok(Math.abs(burnt - 2 * GAZELIER.damage) < 1, `${burnt.toFixed(1)} in two seconds`);
  assert.equal(game.log.hits[0][0], 'The Gazelier');
  game.log.hits.length = 0;
  for (const place of [beside(3, Math.PI / 4), beside(0.5, 0), beside(6, 0)]) game.run(1, FRAME, place);
  assert.equal(count(game), 0);
  game.isHiding = true;
  game.run(1, FRAME, beside(3, 0));
  assert.equal(count(game), 0);
  game.isHiding = false;
  raiseSign(game);
  game.run(0.1, FRAME, beside(3, 0));
  assert.deepEqual([game.eyesEntity, game.log.signUsed, count(game)], [null, 1, 0]);
});

test('the Gazelier goes when the next door opens, and hangs where a room wants it', () => {
  const game = enter(HOTEL, plainHall());
  game.currentRoomData.gazelierAt = { x: 2, z: -9 };
  game.spawnEyes(game.currentRoomData);
  assert.deepEqual([game.eyesEntity.spot.x, game.eyesEntity.spot.z], [2, game.currentRoomData.origin.z - 9]);
  game.clearRoomBoundEntities();
  assert.equal(game.eyesEntity, null);
  assert.equal(game.scene.children.length, 0);
});

// ---------------------------------------------------------------- who comes where
test('nobody is called into a room that does not suit them', () => {
  const met = new Set();
  for (let run = 1; run <= 160; run++) for (const floor of [1, 2, 3]) {
    const seed = seedForFloor(run * 37, floor);
    for (const { roomNum, roomType } of layOutHotel(seed)) {
      const { variation } = createRoomPlan(roomNum, seed);
      const kind = chooseEntityEncounter({ roomType, variation, roomNum, sessionSeed: seed, lastEntityRoom: -10, chance: 1.7 });
      if (kind !== 'rush' && kind !== 'ambush') continue;
      met.add(kind === 'rush' ? castOf('rush', seed) : kind);
      if (kind === 'ambush') assert.ok(!['bedrooms', 'lake', 'railway', 'seek'].includes(roomType), `the Girandole in ${roomType}`);
      else if (floor === 2) assert.ok(hasRails({ roomType, variation }), `Clatter without rails in ${roomType} ${variation}`);
      else assert.ok(!['courtyard', 'glasshouse', 'lake'].includes(roomType), `the Rosace in ${roomType}`);
    }
  }
  assert.deepEqual([...met].sort(), ['ambush', 'clatter', 'rush']);
  assert.equal(visitorFits('rush', { roomType: 'courtyard' }), false);
  const yard = enter(HOTEL, COURTYARD);
  yard.spawnRushOrAmbush(false, true);
  assert.equal(yard.rushEntity, undefined, 'not from the terminal or the party either');
});

// ---------------------------------------------------------------- the party
/** Two games in one building whose messages reach each other. The first one leads. */
function together(seed, roomNum) {
  const games = [0, 1].map(() => enter(seed, roomNum));
  games.forEach((game, i) => {
    const other = games[1 - i];
    const names = ['Ada', 'Ben'];
    Object.assign(game.multiplayer, {
      mode: i ? 'client' : 'host', party: { leader: 'Ada' }, decidesMonsters: () => i === 0, isApart: () => false,
      broadcast: (message) => { game.log.sent.push(message); const copy = JSON.parse(JSON.stringify(message)); if (copy.type === 'puzzle') other.hearCover(copy, names[i]); else if (copy.type === 'spawnEntity') { if (copy.entityType === 'eyes') other.spawnEyes(other.currentRoomData, true); else other.spawnRushOrAmbush(copy.entityType === 'ambush', true); } },
    });
    game.multiplayer.remotePlayers.set(names[1 - i], { hp: 100, hiding: false, targetPos: other.playerPos });
  });
  return games;
}
const both = (games, seconds) => { for (let t = 0; t < seconds; t += FRAME) games.forEach((game, i) => game.run(FRAME * 0.9, FRAME * (i ? 0.99 : 1))); };

test('in a party the Girandole flies the same way for both, whoever turns a mirror turns it for all, and the leader may leave', () => {
  const games = together(HOTEL, plainHall());
  const [ada, ben] = games;
  ada.stand(3.6, -3); ben.stand(-2.5, -ada.currentRoomData.length / 2);
  ada.isHiding = true;
  ada.spawnRushOrAmbush(true);
  assert.ok(ben.rushEntity?.mirrors, 'the other one has it as well');
  both(games, 1.7);
  assert.ok(ben.rushEntity.state.aim, 'only the leader looks round, and has told the other');
  assert.deepEqual(ben.rushEntity.state.path.marks, ada.rushEntity.state.path.marks);
  both(games, 1.6);
  assert.deepEqual(ben.log.hits, [['The Girandole', 55]], 'it went for the one it saw');
  assert.equal(count(ada), 0);
  const free = 1 - ben.rushEntity.state.at;
  mirrorsOf(ben)[free].onInteract();
  both(games, 0.7);
  assert.equal(ada.rushEntity.state.turned[free], true);
  assert.equal(mirrorsOf(ada)[free].done, true);
  // The leader is gone: from now on Ben's own game looks round.
  Object.assign(ben.multiplayer, { mode: 'host', party: { leader: 'Ben' }, decidesMonsters: () => true });
  ben.multiplayer.remotePlayers.clear();
  ben.run(30);
  assert.equal(ben.rushEntity, null);
  assert.ok(ben.log.hits.length >= 2);
});

test('the clocks of the Gazelier and of the trains follow the leader, and nonsense changes nothing', () => {
  const games = together(CELLARS, RAILWAY);
  const [ada, ben] = games;
  [ada, ben].forEach((game) => game.stand(9, -20));
  ben.run(3); // behind by some seconds
  both(games, 20);
  const time = (game) => game.currentRoomData.timetable.state.time;
  assert.ok(Math.abs(time(ada) - time(ben)) < 0.4, `${time(ada)} and ${time(ben)}`);
  const before = time(ben);
  for (const [message, from] of [[{ what: 'train', room: RAILWAY, time: 'x' }, 'Ada'], [{ what: 'train', room: RAILWAY, time: -4 }, 'Ada'], [{ what: 'train', room: RAILWAY, time: 500 }, 'Eve'], [{ what: 'train', room: '__proto__', time: 5 }, 'Ada'], [{ what: 'beams', room: RAILWAY, age: 5 }, 'Ada'], [{ what: 'mirrors', room: RAILWAY, state: null }, 'Ada']]) assert.equal(ben.hearCover(message, from), true);
  assert.equal(time(ben), before);
  assert.equal(ben.hearCover({ what: 'lever' }, 'Ada'), false, 'meant for somebody else');
  const halls = together(HOTEL, plainHall());
  halls.forEach((game) => game.stand(0, -1));
  halls[0].spawnEyes(halls[0].currentRoomData);
  halls[1].run(2);
  both(halls, 8);
  assert.ok(Math.abs(halls[0].eyesEntity.state.age - halls[1].eyesEntity.state.age) < 0.2);
  halls[1].hearCover({ what: 'beams', room: halls[1].currentRoomNum, age: 77 }, 'Eve');
  assert.ok(halls[1].eyesEntity.state.age < 20, 'only the leader sets it');
});

test('whoever comes later finds what is there as far as it has got, and is not hit by what they could not hear', () => {
  const door = plainHall();
  const send = (game) => JSON.parse(JSON.stringify(game.coverState()));
  const here = enter(HOTEL, door);
  here.stand(0, -1);
  here.spawnRushOrAmbush(true);
  here.run(3);
  mirrorsOf(here)[1 - here.rushEntity.state.at].onInteract();
  const late = enter(HOTEL, door);
  late.stand(0, -2.5);
  late.restoreCover(send(here), 'Ada');
  assert.deepEqual(late.rushEntity.state.turned, here.rushEntity.state.turned);
  assert.equal(late.rushEntity.state.candles, here.rushEntity.state.candles);

  const cracks = enter(HOTEL, door);
  cracks.stand(0, -1);
  cracks.spawnRushOrAmbush(false);
  cracks.run(3.6);
  const late2 = enter(HOTEL, door);
  late2.stand(0, -2.5);
  late2.restoreCover(send(cracks), 'Ada');
  assert.equal(late2.rushEntity.state.mode, 'flies');
  assert.ok(Math.abs(late2.rushEntity.state.at - cracks.rushEntity.state.at) < 1e-6);
  late2.run(3);
  assert.equal(count(late2), 0);

  const lit = enter(HOTEL, door);
  lit.spawnEyes(lit.currentRoomData);
  lit.stand(0, -1).run(5);
  const late3 = enter(HOTEL, door);
  late3.restoreCover(send(lit), 'Ada');
  assert.deepEqual(gazelierAt(late3.eyesEntity.state), gazelierAt(lit.eyesEntity.state));

  const train = enter(CELLARS, RAILWAY);
  train.stand(9, -20).run(12);
  const late4 = enter(CELLARS, RAILWAY);
  late4.restoreCover(send(train), 'Ada');
  assert.equal(late4.currentRoomData.timetable.state.time, train.currentRoomData.timetable.state.time);

  // It had gone before they came: their own game had called it from the seed, and puts it away again.
  const early = enter(HOTEL, door);
  early.multiplayer.party = { leader: 'Ada' };
  early.spawnRushOrAmbush(false, true);
  early.askAfterCover();
  assert.equal(early.log.sent.at(-1).what, 'ask');
  early.restoreCover({ called: null, beams: null, train: null }, 'Ada');
  assert.equal(early.rushEntity, null);
  for (const nonsense of [null, 5, 'x', {}, { called: 7, beams: 'a', train: [] }, { called: { kind: 'dragon', time: 2, room: door } }, { called: { kind: 'rush', time: 'x', room: door } }]) late3.restoreCover(nonsense, 'Eve');
});

test('clearing leaves nothing behind, and somebody else may send them away at any moment', () => {
  const game = enter(HOTEL, plainHall());
  game.stand(0, -5);
  game.spawnRushOrAmbush(true);
  game.spawnEyes(game.currentRoomData);
  game.run(2);
  game.clearAllEntities();
  assert.deepEqual([game.rushEntity, game.eyesEntity], [null, null]);
  assert.equal(game.scene.children.length, 0);
  assert.ok(mirrorsOf(game).every(({ done }) => done));
  game.run(1);
  game.spawnRushOrAmbush(true);
  game.run(0.5);
  game.disposeEntityMesh(game.rushEntity.mesh);
  game.rushEntity = null; // as the shop door or a helping teammate does
  game.run(0.1);
  assert.ok(mirrorsOf(game).every(({ done }) => done), 'nothing is left to turn');
  const trains = enter(CELLARS, RAILWAY);
  trains.stand(9, -20).run(8);
  assert.equal(trains.rushEntity?.timetable, true);
  trains.clearAllEntities();
  trains.run(0.5);
  assert.equal(trains.rushEntity, null, 'this train has been sent away');
  trains.run(14);
  assert.equal(trains.rushEntity?.timetable, true, 'the next one comes');
});
