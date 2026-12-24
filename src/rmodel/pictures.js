// The pictures that the game draws by code instead of loading them: wallpaper, carpets, signs, cracks and the rest.
// Each one is drawn by the game's own code, and only when it is chosen.
import * as THREE from 'three';
import * as paper from '../graphics/wallpaper.js';
import * as glow from '../graphics/Glow.js';
import * as water from '../graphics/water.js';
import * as grain from '../graphics/woodGrain.js';
import * as threads from '../graphics/weave.js';
import * as weather from '../graphics/weather.js';
import * as tags from '../props/luggageTag.js';
import * as slips from '../props/receiptSlip.js';
import * as numbers from '../props/doorNumbers.js';
import * as doors from '../props/Props.js';
import * as errand from '../props/errandPieces.js';
import * as lever from '../props/leverBoard.js';
import * as lobby from '../props/lobbyPieces.js';
import * as held from '../props/heldItems.js';
import * as covers from '../entities/coverDrawing.js';
import * as drizzle from '../entities/drizzleDrawing.js';
import * as runner from '../entities/runnerDrawing.js';
import * as lamps from '../entities/callLamps.js';
import * as bubbles from '../ui/chatBubble.js';
import * as race from '../raceMethods.js';
import { WINGS, DEPTHS } from '../world/wings.js';

const LABELS = { map: 'Colour', bumpMap: 'Relief', emissiveMap: 'Glow', normalMap: 'Relief', roughnessMap: 'Roughness', alphaMap: 'Cut-out' };

function canvas(width, height) {
  const made = document.createElement('canvas');
  made.width = width;
  made.height = height;
  return made;
}

/** A copy of a texture's picture on a canvas of its own, or null. */
function copyOf(image) {
  if (!image || !image.width) return null;
  const copy = canvas(image.width, image.height);
  const pen = copy.getContext('2d');
  if (image.data) pen.putImageData(new globalThis.ImageData(new Uint8ClampedArray(image.data.buffer, image.data.byteOffset, image.width * image.height * 4), image.width, image.height), 0, 0);
  else pen.drawImage(image, 0, 0);
  return copy;
}

/** Every picture in a texture, a material, an object of meshes or { map, bumpMap }: [{ label, canvas, repeats }]. */
export function canvasesOf(thing) {
  const list = [];
  const seen = new Set();
  const texture = (one, label) => {
    if (!one?.isTexture || seen.has(one)) return;
    seen.add(one);
    const made = copyOf(one.image);
    if (made) list.push({ label, canvas: made, repeats: one.wrapS === THREE.RepeatWrapping || one.wrapT === THREE.RepeatWrapping });
  };
  const material = (one) => {
    for (const [key, label] of Object.entries(LABELS)) texture(one[key], label);
    for (const [key, { value }] of Object.entries(one.uniforms ?? {})) texture(value, key.replace(/^u/, '') || key);
  };
  if (thing?.isTexture) texture(thing, 'Colour');
  else if (thing?.isMaterial) material(thing);
  else if (thing?.isObject3D || Array.isArray(thing)) for (const root of [thing].flat()) root.traverse((part) => { if (part.isMesh) [part.material].flat().forEach(material); });
  else material(thing ?? {});
  for (const label of new Set(list.map((one) => one.label))) {
    const same = list.filter((one) => one.label === label);
    if (same.length > 1) same.forEach((one, i) => { one.label = `${label} ${i + 1}`; }); // the four plates of the lever board
  }
  return list;
}

/** The grain of the wood is kept as numbers: red holds the fine pores, green the broad figure. Each is shown as a grey picture. */
function grainPictures() {
  const material = new THREE.MeshStandardMaterial();
  material.name = 'wood';
  grain.addGrain(material);
  const shader = { uniforms: {}, vertexShader: '', fragmentShader: '' };
  material.onBeforeCompile(shader);
  material.dispose();
  const made = copyOf(shader.uniforms.grainPicture?.value.image);
  if (!made) return [];
  return [['Fine pores', 0], ['Broad figure', 1]].map(([label, channel]) => {
    const one = canvas(made.width, made.height);
    const pixels = made.getContext('2d').getImageData(0, 0, made.width, made.height);
    for (let i = 0; i < pixels.data.length; i += 4) pixels.data.fill(pixels.data[i + channel], i, i + 3);
    one.getContext('2d').putImageData(pixels, 0, 0);
    return { label, canvas: one, repeats: true };
  });
}

function weavePicture(kind) {
  const one = canvas(64, 64);
  const pen = one.getContext('2d');
  pen.fillStyle = '#7d6a55'; // a plain ground, so that the light and the dark threads are both seen
  pen.fillRect(0, 0, 64, 64);
  threads.weave({ color: pen }, kind);
  return [{ label: 'Colour', canvas: one, repeats: true }];
}

function receipt() {
  const one = canvas(240, 340);
  slips.drawReceipt(one.getContext('2d'), 4, 4, 232, 332);
  return [{ label: 'Colour', canvas: one }];
}

/** The face of the clock that hangs on every door of the Back Stairs: how many coats are behind you. The game paints it during a race. */
function doorClock() {
  const game = { raceFace: race.raceMethods.raceFace, paintRace: race.raceMethods.paintRace, face: null, race: { pairs: 3 } };
  try {
    game.paintRace();
  } catch (error) {
    if (!game.face?.shown) throw error; // after the face it writes the same words on the game's own screen, which is not here
  }
  return canvasesOf(game.face.material);
}

/** The entries of the Pictures shelf that are drawn by code. `draw()` returns what canvasesOf returns. */
export function drawnPictures() {
  const list = [];
  const add = (group, name, file, draw, swatch = ['#2c1a0d', '#c79a4b', '#f0d493']) => {
    const id = `pictures/drawn/${name.toLowerCase().replace(/[^a-z0-9]+/g, '-')}`;
    list.push({ id, cat: 'pictures', kind: 'drawn', name, group, sub: file, swatch, draw });
  };
  const wall = (name, file, make, swatch) => add('Wallpaper and walls', name, file, () => canvasesOf(make()), swatch);
  const floor = (name, make, swatch) => add('Carpets and floors', name, 'graphics/wallpaper.js', () => canvasesOf(make()), swatch);
  for (const [wing, { name, paper: tones, carpet }] of Object.entries(WINGS)) {
    wall(`${name}: wallpaper`, 'graphics/wallpaper.js', () => paper.wallpaperOf(wing), tones);
    wall(`${name}: wallpaper of the dark rooms`, 'graphics/wallpaper.js', () => paper.wallpaperOf(wing, true), tones);
    floor(`${name}: carpet`, () => paper.carpetOf(wing), carpet);
    floor(`${name}: long rug`, () => paper.runnerOf(wing), carpet);
  }
  for (const [depth, { name, tones, soil }] of Object.entries(DEPTHS)) {
    wall(`${name}: wall`, 'graphics/cellarWalls.js', () => paper.wallpaperOf(depth), tones);
    wall(`${name}: wall of the dark rooms`, 'graphics/cellarWalls.js', () => paper.wallpaperOf(depth, true), tones);
    floor(`${name}: ground`, () => paper.groundOf(depth), soil);
  }
  wall('Painted plaster behind the scenes', 'graphics/wallpaper.js', () => paper.plasterOf(), ['#8a8064', '#4b4535']);
  wall('Painted plaster, dark rooms', 'graphics/wallpaper.js', () => paper.plasterOf(true), ['#4b4535', '#1a150e']);
  floor('Herringbone parquet', () => paper.floorOfKind('wood'), ['#5b341b', '#72462a', '#1c0f08']);
  floor('Cement tiles', () => paper.floorOfKind('stone'), ['#76725f', '#2a3a32']);
  add('Carpets and floors', 'A rug of the halls', 'props/Props.js', () => canvasesOf(doors.PropLibrary.prototype.rug.call({}, 1.6, 3.2)), ['#4a1218', '#c9a24c', '#6a1c24']);

  const sign = (name, file, draw) => add('Signs, numbers and labels', name, file, draw);
  sign('Numbers on the guest doors', 'props/doorNumbers.js', () => canvasesOf(numbers.createDoorNumbers([{ text: '000', x: 0, y: 0, z: 0, rotY: 0 }])));
  sign('A door plate', 'props/Props.js', () => canvasesOf(doors.PropLibrary.prototype.numberPlate.call({}, '042', false)));
  sign('A door plate before something big', 'props/Props.js', () => canvasesOf(doors.PropLibrary.prototype.numberPlate.call({}, '100', true)));
  sign('Signs of the errand rooms', 'props/errandPieces.js', () => canvasesOf(errand.signPlate('key')));
  sign('Numbers of the lever board', 'props/leverBoard.js', () => canvasesOf(lever.buildLeverBoard().group));
  sign('Name plates of the switchboard', 'props/lobbyPieces.js', () => canvasesOf(lobby.nightBoard().group));
  sign('The guest book on the desk', 'props/lobbyPieces.js', () => { lobby.writeNames(['A new guest']); return canvasesOf(lobby.bookPage()); });
  sign('Tag of a lost thing', 'props/luggageTag.js', () => canvasesOf(tags.luggageTag()));
  sign('A paid receipt', 'props/receiptSlip.js', receipt);
  sign('The clock over a door, down the Back Stairs', 'raceMethods.js', doorClock);
  sign('Glass of the call lamps', 'entities/callLamps.js', () => canvasesOf(lamps.callSamples()));
  sign('Face of a standing clock', 'props/Props.js', () => canvasesOf(doors.PropLibrary.prototype.grandfatherClock.call({})));
  sign('What a friend says, over their head', 'ui/chatBubble.js', () => canvasesOf(bubbles.bubbleSprite('Good evening.').material));

  const other = (name, file, draw, swatch) => add('Light, water and wear', name, file, draw, swatch);
  other('Glow of a lamp', 'graphics/Glow.js', () => canvasesOf(glow.createHalo().material), ['#000000', '#ffc66b', '#fff4dc']);
  other('Shaft of light', 'graphics/Glow.js', () => canvasesOf(glow.createLightShaft().material), ['#000000', '#ffb85c']);
  other('Ripples on water', 'graphics/water.js', () => canvasesOf(water.createWater({ x: 0, z: 0, width: 1, length: 1 }).material), ['#0c1a1c', '#808080']);
  other('Grain of the wood', 'graphics/woodGrain.js', grainPictures, ['#555555', '#999999']);
  other('Weave of the carpet', 'graphics/weave.js', () => weavePicture('carpet'), ['#7d6a55', '#4a3a2c']);
  other('Weave of the paper', 'graphics/weave.js', () => weavePicture('paper'), ['#7d6a55', '#6a5846']);
  other('Cracks in the ceiling', 'entities/coverDrawing.js', () => canvasesOf(covers.coverSamples()[0]), ['#000000', '#ffff00', '#ff0000']);
  other('Rain on a window', 'graphics/weather.js', () => canvasesOf(weather.createWindowRain([{ x: 0, z: 0 }])), ['#101a2c', '#86a0c8']);
  other('Wet footprint', 'entities/drizzleDrawing.js', () => canvasesOf(drizzle.drizzleSamples()), ['#000000', '#ff0000']);
  other('Carpet of the Runner', 'entities/runnerDrawing.js', () => canvasesOf(runner.runnerSamples()[0].material), ['#6e1c26', '#c79a4b']);
  other('Beam of the torch', 'props/heldItems.js', () => canvasesOf(held.heldSamples()[0].material), ['#000000', '#fff4d0']);
  return list;
}
