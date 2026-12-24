// The lists of RModel, made from what is really on the disk: nothing is left out, nothing is listed by hand, and everything carries the name players know.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import test from 'node:test';
import { fileURLToPath } from 'node:url';
import { creatureEntries, dataEntries, drawerPieces, fileOf, matches, modelFiles, pictureEntries, pictureOnly, pieceEntries, pieceName, placeNames, roomEntries, roomName } from '../src/rmodel/catalog.js';
import { creatureKeys, creatureName, soundName, playerWords } from '../src/rmodel/names.js';
import { readGltfJson, summarise } from '../src/rmodel/glb.js';
import { BADGES, RESIDENTS } from '../src/data/register.js';
import { ITEM_NAMES } from '../src/data/itemNames.js';
import { SHOP_ITEMS } from '../src/data/shop.js';
import { HATS } from '../src/data/outfits.js';
import { WARES } from '../src/data/lostProperty.js';
import { SPECIAL_ROOMS } from '../src/world/specialRooms.js';
import { DEPTHS } from '../src/world/wings.js';
import { FLOORS } from '../src/world/floors.js';

const root = fileURLToPath(new URL('..', import.meta.url));
const read = (file) => fs.readFileSync(path.join(root, file), 'utf8');
/** What import.meta.glob would find, from the disk. */
const glob = (folder, ends) => Object.fromEntries(fs.readdirSync(path.join(root, 'src/assets', folder), { recursive: true })
  .map((name) => String(name).replaceAll('\\', '/')).filter((name) => ends.test(name)).map((name) => [`../assets/${folder ? `${folder}/` : ''}${name}`, `url:${name}`]));

const creatureFiles = modelFiles(glob('creatures', /\.glb$/));
const roomFiles = modelFiles(glob('rooms', /\.glb$/));
const layouts = glob('rooms', /-layout\.json$/);
const pictures = glob('', /\.(webp|png|jpe?g|gif|svg)$/);
const keys = creatureKeys(read('src/entities/monsterModels.js'));
const places = placeNames(FLOORS);
const heads = new Map([...roomFiles, ...creatureFiles.filter((one) => one.stem === 'hats')].map((one) => {
  const bytes = fs.readFileSync(path.join(root, one.path));
  return [one.path, { ...summarise(readGltfJson(bytes)), bytes: bytes.length }];
}));
const pieces = pieceEntries([...roomFiles, ...creatureFiles.filter((one) => one.stem === 'hats')], heads, {
  items: ITEM_NAMES, wares: WARES, hats: HATS, loot: drawerPieces(read('src/core/closeUp.js')), special: SPECIAL_ROOMS, depths: DEPTHS, places,
});

test('a key of the glob says which file, folder and name it is', () => {
  assert.deepEqual(fileOf('../assets/icons/hats/fez.webp', 'u'), { key: '../assets/icons/hats/fez.webp', ref: 'u', path: 'src/assets/icons/hats/fez.webp', file: 'fez.webp', stem: 'fez', folder: 'icons/hats' });
});

test('every creature file is listed once, under its name in the guest register', () => {
  const list = creatureEntries(creatureFiles, { keys, residents: RESIDENTS });
  assert.deepEqual(list.map((one) => one.file).sort(), creatureFiles.map((one) => one.file).sort());
  assert.equal(new Set(list.map((one) => one.id)).size, list.length);
  const byStem = Object.fromEntries(list.map((one) => [one.stem, one]));
  assert.equal(byStem.rosace.name, 'The Rosace');
  assert.equal(byStem.latchkey.name, 'The Latchkey');
  assert.equal(byStem.figure.name, 'The Butler');
  assert.equal(byStem.keeper.name, 'Mister Lost');
  assert.equal(byStem.sitter_frame.name, 'The Sitter: frame');
  for (const resident of list.filter((one) => one.resident)) assert.equal(resident.name, RESIDENTS.find(({ id }) => id === resident.resident).name);
});

test('a creature that is only sculpted and registered shows up by itself under its register name', () => {
  for (const id of ['turnkey', 'hush']) assert.equal(creatureName(id, keys, RESIDENTS), RESIDENTS.find((one) => one.id === id).name);
  const list = creatureEntries(modelFiles({ '../assets/creatures/turnkey.glb': 'u', '../assets/creatures/brand_new.glb': 'v' }), { keys, residents: RESIDENTS });
  assert.deepEqual(list.map((one) => one.name), ['The Turnkey', 'Brand new']);
});

test('every room file is listed, with its floor plan where there is one, under the name of the place', () => {
  const list = roomEntries(roomFiles, layouts, { special: SPECIAL_ROOMS, depths: DEPTHS, places });
  assert.equal(list.length, roomFiles.length);
  assert.equal(list.filter((one) => one.layout).length, Object.keys(layouts).length);
  const byStem = Object.fromEntries(list.map((one) => [one.stem, one]));
  assert.equal(byStem.lobby.name, 'The Lobby');
  assert.equal(byStem.winder.name, 'The Winding House');
  assert.equal(byStem.exit.name, 'The Power House, Six in the Morning');
  assert.equal(byStem.boilerhouse.name, 'The Boiler House');
  assert.equal(byStem.theatre.name, SPECIAL_ROOMS.theatre.subtitle);
  assert.equal(roomName('something_new'), 'Something new');
});

test('every piece of every kit is on a shelf', () => {
  const all = [...pieces.items, ...pieces.furniture, ...pieces.hats];
  assert.equal(new Set(all.map((one) => one.id)).size, all.length, 'ids are used once');
  for (const [file, head] of heads) {
    for (const { name } of head.roots) assert.ok(all.some((one) => one.path === file && one.piece === name), `${file} ${name}`);
  }
  assert.equal(pieces.hats.length, heads.get('src/assets/creatures/hats.glb').roots.length);
  assert.equal(pieces.hats.find((one) => one.piece === 'keycrown').name, 'Crown of keys');
});

test('rooms come before kits, each in the order of an index; a model put anywhere else among the assets is listed too', () => {
  const list = roomEntries(roomFiles, layouts, { special: SPECIAL_ROOMS, depths: DEPTHS, places });
  const names = (group) => list.filter((one) => one.group === group).map((one) => one.name.replace(/^(The|A) /, ''));
  for (const group of ['Rooms with a floor plan', 'Building kits']) assert.deepEqual(names(group), [...names(group)].sort((a, b) => a.localeCompare(b, 'en')));
  assert.ok(list.findLastIndex((one) => one.layout) < list.findIndex((one) => !one.layout));
  const stray = modelFiles({ '../assets/props/hall.glb': 'u', '../assets/creatures/hush.glb': 'v' });
  const [only, ...more] = roomEntries(stray, {}, { special: SPECIAL_ROOMS, depths: DEPTHS, places });
  assert.equal(more.length, 0, 'a creature is not a room');
  assert.deepEqual([only.id, only.group, only.layout], ['rooms/props/hall', 'Other models', null]);
  const shelved = pieceEntries(stray.slice(1), new Map([['src/assets/props/hall.glb', { roots: [{ name: 'brass_thing', triangles: 2 }] }]]), {});
  assert.deepEqual(shelved.furniture.map((one) => [one.id, one.name]), [['furniture/props/hall/brass_thing', 'Brass thing']]);
});

test('a page of the register is found by what it says', () => {
  const list = dataEntries(RESIDENTS, BADGES);
  assert.ok(list.filter((one) => matches(one, 'crouch')).length > 0);
  for (const resident of RESIDENTS) assert.ok(list.some((one) => one.resident === resident && matches(one, resident.survive.split(' ').slice(0, 3).join(' '))), resident.id);
});

test('what you carry is called as the game calls it', () => {
  assert.equal(pieceName('held_flashlight', { items: ITEM_NAMES }), 'Torch (in your hand)');
  assert.equal(pieceName('vitamins', { items: ITEM_NAMES }), 'Night coffee');
  assert.equal(pieceName('lockpicks', { items: ITEM_NAMES }), 'Hairpin');
  assert.equal(pieceName('roomkey', { items: ITEM_NAMES }), 'Room key');
  const names = pieces.items.map((one) => `${one.group}: ${one.name}`);
  assert.equal(new Set(names).size, names.length, 'no two items of a shelf share a name');
  assert.ok(pieces.items.some((one) => one.piece === 'bandage'));
  assert.ok(!pieces.items.some((one) => one.file === 'exit.glb'), 'the batteries of the Power House are no item');
});

test('what has a picture but no model still stands on its shelf: the oil you buy, and your own cap', () => {
  const listed = pictureEntries(pictures, { residents: RESIDENTS, items: ITEM_NAMES, hats: HATS, shop: SHOP_ITEMS });
  const icons = (folder) => Object.fromEntries(listed.filter((one) => one.folder === folder).map((one) => [one.stem, one.url]));
  const withIcons = pieceEntries([...roomFiles, ...creatureFiles.filter((one) => one.stem === 'hats')], heads, {
    items: ITEM_NAMES, wares: WARES, hats: HATS, loot: drawerPieces(read('src/core/closeUp.js')), icons: icons('icons'), hatIcons: icons('icons/hats'), special: SPECIAL_ROOMS, depths: DEPTHS, places,
  });
  const made = [{ thumb: icons('icons').receipt }]; // the receipt is built by code (rmodel/made.js)
  assert.deepEqual(pictureOnly(listed, 'icons', 'items', [...withIcons.items, ...made]).map((one) => [one.id, one.name]), [['items/picture/revive', 'Oil for the Night Lamp']]);
  assert.deepEqual(pictureOnly(listed, 'icons/hats', 'hats', withIcons.hats).map((one) => [one.id, one.name, one.cat, one.kind]), [['hats/picture/cap', 'Your own cap', 'hats', 'picture']]);
});

test('the drawers are read from the game', () => {
  const found = drawerPieces(read('src/core/closeUp.js'));
  for (const piece of ['crucifix', 'lockpicks', 'vitamins', 'bandage', 'battery', 'coins_small', 'letter', 'matches', 'roomkey']) assert.ok(found.has(piece), piece);
});

test('every picture file is listed once', () => {
  const list = pictureEntries(pictures, { residents: RESIDENTS, items: ITEM_NAMES, hats: HATS, shop: SHOP_ITEMS });
  assert.equal(list.length, Object.keys(pictures).length);
  assert.equal(new Set(list.map((one) => one.id)).size, list.length);
  assert.equal(list.find((one) => one.path === 'src/assets/icons/flashlight.webp').name, 'Torch');
  assert.equal(list.find((one) => one.path === 'src/assets/icons/revive.webp').name, 'Oil for the Night Lamp');
  assert.equal(list.find((one) => one.path === 'src/assets/portraits/eyes.webp').name, 'The Gazelier');
});

test('the register has a page for everybody, and one for the badges', () => {
  const list = dataEntries(RESIDENTS, BADGES);
  assert.equal(list.length, RESIDENTS.length + 1);
  assert.equal(list.at(-1).badges, BADGES);
});

test('the search wants every word, anywhere in the name, the file or the shelf', () => {
  const entry = { name: 'The Rosace', sub: 'rosace.glb', group: 'In the guest register' };
  assert.ok(matches(entry, 'rosace'));
  assert.ok(matches(entry, 'ROSACE register'));
  assert.ok(matches(entry, ''));
  assert.ok(!matches(entry, 'rosace kitchen'));
});

test('sounds are named with the words players know', () => {
  const words = playerWords(RESIDENTS, ITEM_NAMES);
  assert.equal(soundName('playFigureSlam', words), 'Butler: slam');
  assert.equal(soundName('playRunnerRoll', words), 'Runner: roll');
  assert.equal(soundName('playDoorOpen', words), 'Door open');
  assert.equal(soundName('playTorch', words), 'Torch');
});

test('the front of a model file says what is in it, and no more of it is needed', () => {
  for (const one of [...creatureFiles, ...roomFiles]) {
    const bytes = fs.readFileSync(path.join(root, one.path));
    const head = summarise(readGltfJson(bytes));
    assert.ok(head.roots.length > 0 && head.triangles > 0 && head.meshes > 0, one.file);
    const front = 20 + bytes.readUInt32LE(12);
    assert.deepEqual(summarise(readGltfJson(bytes.subarray(0, front))), head, `${one.file} from its front part alone`);
    assert.equal(readGltfJson(bytes.subarray(0, front - 1)), null, `${one.file} needs more`);
  }
  assert.throws(() => readGltfJson(new TextEncoder().encode('<!doctype html><title>no</title>')), /not a GLB/);
});
