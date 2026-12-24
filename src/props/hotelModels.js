// Furniture and whole rooms modelled in Blender (see blender/furniture_*.py, library.py, courtyard.py and so on).
// Everything is loaded once on the title screen. Every copy shares geometry and materials with the original.
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { BufferGeometryUtils } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { addSky } from '../graphics/weather.js';
import { addGrain, findGrain, hasGrain } from '../graphics/woodGrain.js';
import { patiently } from './patiently.js';

const FILES = {
  wood: new URL('../assets/rooms/furniture-wood.glb', import.meta.url).href,
  decor: new URL('../assets/rooms/furniture-decor.glb', import.meta.url).href,
  live: new URL('../assets/rooms/furniture-live.glb', import.meta.url).href, // opens and holds things, and replaces its older namesakes
  more: new URL('../assets/rooms/furniture-more.glb', import.meta.url).href, // the newer pieces that stand about (world/furnishings.js)
  arrival: new URL('../assets/rooms/arrival.glb', import.meta.url).href, // the lift of the house, which stands shut
  items: new URL('../assets/rooms/items.glb', import.meta.url).href, // hands, and the pieces of the puzzles
  fusebox: new URL('../assets/rooms/fusebox.glb', import.meta.url).href, // the fuse box of the last rooms and its fuses (both floors)
  errands: new URL('../assets/rooms/errands.glb', import.meta.url).href, // what you carry, and the night switchboard
  library: new URL('../assets/rooms/library.glb', import.meta.url).href,
  courtyard: new URL('../assets/rooms/courtyard.glb', import.meta.url).href,
  exit: new URL('../assets/rooms/exit.glb', import.meta.url).href, // Door 100, the Power House
  seek: new URL('../assets/rooms/seek.glb', import.meta.url).href,
  hall: new URL('../assets/rooms/hall.glb', import.meta.url).href,
  lobby: new URL('../assets/rooms/lobby.glb', import.meta.url).href,
  dining: new URL('../assets/rooms/dining.glb', import.meta.url).href,
  kitchen: new URL('../assets/rooms/kitchen.glb', import.meta.url).href,
  hats: new URL('../assets/creatures/hats.glb', import.meta.url).href,
  dawn: new URL('../assets/rooms/dawn.glb', import.meta.url).href,
  parts: new URL('../assets/rooms/parts.glb', import.meta.url).href,
  service: new URL('../assets/rooms/service.glb', import.meta.url).href,
  lostproperty: new URL('../assets/rooms/lostproperty.glb', import.meta.url).href,
  longhall: new URL('../assets/rooms/longhall.glb', import.meta.url).href,
  bedrooms: new URL('../assets/rooms/bedrooms.glb', import.meta.url).href,
  laundry: new URL('../assets/rooms/laundry.glb', import.meta.url).href,
  bath: new URL('../assets/rooms/bath.glb', import.meta.url).href,
  ballroom: new URL('../assets/rooms/ballroom.glb', import.meta.url).href,
  theatre: new URL('../assets/rooms/theatre.glb', import.meta.url).href,
  glasshouse: new URL('../assets/rooms/glasshouse.glb', import.meta.url).href,
  keyoffice: new URL('../assets/rooms/keyoffice.glb', import.meta.url).href,
};
/** The second floor. Loaded when somebody wants to go down there, so the hotel starts as fast as before. */
const CELLAR_FILES = {
  vault: new URL('../assets/rooms/vault.glb', import.meta.url).href,
  works: new URL('../assets/rooms/works.glb', import.meta.url).href,
  luggage: new URL('../assets/rooms/luggage.glb', import.meta.url).href,
  lowerlobby: new URL('../assets/rooms/lowerlobby.glb', import.meta.url).href,
  winehall: new URL('../assets/rooms/winehall.glb', import.meta.url).href,
  cistern: new URL('../assets/rooms/cistern.glb', import.meta.url).href,
  icehouse: new URL('../assets/rooms/icehouse.glb', import.meta.url).href,
  cavern: new URL('../assets/rooms/cavern.glb', import.meta.url).href,
  workshop: new URL('../assets/rooms/workshop.glb', import.meta.url).href,
  lake: new URL('../assets/rooms/lake.glb', import.meta.url).href,
  railway: new URL('../assets/rooms/railway.glb', import.meta.url).href,
  boilerhouse: new URL('../assets/rooms/boilerhouse.glb', import.meta.url).href,
  winder: new URL('../assets/rooms/winder.glb', import.meta.url).href,
};
/** The Back Stairs: both ends, the clocks, the time on the doors, and what stands about in the passages. */
const STAIR_FILES = {
  backhall: new URL('../assets/rooms/backhall.glb', import.meta.url).href,
  timeoffice: new URL('../assets/rooms/timeoffice.glb', import.meta.url).href,
  winding: new URL('../assets/rooms/winding.glb', import.meta.url).href,
  doorclock: new URL('../assets/rooms/doorclock.glb', import.meta.url).href,
  backstairs: new URL('../assets/rooms/backstairs.glb', import.meta.url).href,
};
const BY_FLOOR = { 1: FILES, 2: CELLAR_FILES, 3: STAIR_FILES };
const SETS = [...Object.keys(CELLAR_FILES), ...Object.keys(STAIR_FILES), 'errands', 'library', 'courtyard', 'exit', 'seek', 'hall', 'lobby', 'bath', 'ballroom', 'theatre', 'dining', 'kitchen', 'lostproperty', 'dawn', 'hats', 'longhall', 'bedrooms', 'laundry', 'glasshouse', 'keyoffice', 'parts', 'service']; // these keep their own names apart, as "lobby:desk"
/** The furniture file still holds the older versions of these; the ones in items.glb are ours. */
const FROM_ITEMS = new Set(['crucifix', 'vitamins', 'lockpicks']);
/** Waxed floors: these pieces of a set get wood of their own that catches the lamps a little, with this roughness. */
const POLISHED = { ballroom: [['floor', 'ground', 'dais'], 0.44], dining: [['floor'], 0.46], theatre: [['boards'], 0.48] };

/** Gives the floor pieces of a set their own copy of the wood, a little glossier than the furniture's. */
function polish(scene, [names, roughness]) {
  const copies = new Map();
  scene.children.filter((piece) => names.includes(piece.name)).forEach((piece) => piece.traverse((part) => {
    if (!part.isMesh || !hasGrain(part.material)) return;
    let copy = copies.get(part.material);
    if (!copy) {
      copy = part.material.clone(); // the userData comes along, so it is shared like the one it is made from
      copy.roughness = roughness;
      addGrain(copy);
      copies.set(part.material, copy);
    }
    part.material = copy;
  }));
}
const pieces = new Map();
const loading = new Map(); // floor → promise
const arrived = new Set(); // files

/**
 * The newer pieces stand still, only the record on the gramophone turns: their other loose parts (a drawer, a crank,
 * the wings of the mirror) become one with them, so that each costs one draw for each material and no more.
 * The record casts no shadow: turning, it would have the shadow lamp's map drawn again every few frames for as long as
 * it is in reach (graphics/shadowWatch.js).
 */
export function gathered(piece) {
  piece.updateMatrixWorld(true);
  const toPiece = piece.matrixWorld.clone().invert();
  const byMaterial = new Map();
  const loose = [];
  const turns = (part) => { for (let at = part; at; at = at.parent) if (at.name === 'gramophoneDisc') return true; return false; };
  piece.traverse((part) => {
    if (part.isMesh && turns(part)) part.castShadow = false;
    if (!part.isMesh || turns(part)) return;
    loose.push(part);
    const list = byMaterial.get(part.material) ?? [];
    list.push(part.geometry.clone().applyMatrix4(toPiece.clone().multiply(part.matrixWorld)));
    byMaterial.set(part.material, list);
  });
  const whole = [...byMaterial].map(([material, list]) => {
    const geometry = BufferGeometryUtils.mergeBufferGeometries(list);
    if (!geometry) return null;
    geometry.userData.shared = true;
    const mesh = new THREE.Mesh(geometry, material);
    mesh.castShadow = mesh.receiveShadow = !material.name.startsWith('glow');
    return mesh;
  });
  if (whole.some((mesh) => !mesh)) return; // they stay as they came
  loose.forEach((mesh) => mesh.parent.remove(mesh));
  piece.add(...whole);
}

/**
 * Loads every piece of a floor once. A file that fails to load only means the simpler built-in props are used.
 * Tells whether everything has arrived; if not, the next call asks again for what is missing.
 */
export function loadHotelModels(level = 1) {
  const files = Object.entries(BY_FLOOR[level] ?? {});
  if (!loading.has(level)) loading.set(level, Promise.all(files.filter(([file]) => !arrived.has(file)).map(async ([file, url]) => {
    try {
      const { scene } = await patiently(() => new GLTFLoader().loadAsync(url));
      scene.updateMatrixWorld(true);
      scene.traverse((part) => {
        if (!part.isMesh) return;
        const glows = part.material.name.startsWith('glow');
        part.castShadow = !glows;
        part.receiveShadow = !glows;
        part.geometry.userData.shared = true;
        part.geometry.computeBoundingBox(); // now, while loading: the floor shadows and the doorway test read it in every room
        part.material.userData.shared = true;
        if (glows) part.material.emissiveIntensity = 2.2;
        if (part.material.name === 'glow-guide') { part.material.color.setRGB(1, 0.46, 0.1); part.material.emissive.setRGB(1, 0.46, 0.1); } // lamps that show the way burn oil
        if (/^glow-(chill|petrol)/.test(part.material.name)) for (const light of [part.material.color, part.material.emissive]) light.setRGB(light.b * 0.75, light.g, light.r); // the Long Corridor burns green gas now, not blue
        if (/^glow-(moon|sky|night)/.test(part.material.name)) addSky(part.material);
        if (hasGrain(part.material)) {
          findGrain(part.geometry, part.matrixWorld.getMaxScaleOnAxis());
          addGrain(part.material);
        }
      });
      if (POLISHED[file]) polish(scene, POLISHED[file]);
      [...scene.children].forEach((piece) => {
        if (file === 'live' && FROM_ITEMS.has(piece.name)) return;
        if (file === 'more') gathered(piece);
        const name = SETS.includes(file) ? `${file}:${piece.name}` : piece.name;
        if (file === 'live' || !pieces.get(name)?.userData.opens) pieces.set(name, piece);
        if (file === 'live') piece.userData.opens = true;
      });
      arrived.add(file);
    } catch (error) {
      console.error(`The ${file} models could not be loaded:`, error);
    }
  })).then(() => {
    const complete = files.every(([file]) => arrived.has(file));
    if (!complete) loading.delete(level);
    return complete;
  }));
  return loading.get(level);
}

/** A new copy of a piece, or null when it is not there (then the caller builds the simple version). */
export const copyPiece = (name) => pieces.get(name)?.clone(true) ?? null;
const setPieces = (file) => [...pieces.keys()].filter((name) => name.startsWith(`${file}:`));
export const hasSetPieces = (file) => setPieces(file).length > 0;

const spot = new THREE.Matrix4();
const place = new THREE.Vector3();
const turn = new THREE.Quaternion();
const size = new THREE.Vector3(1, 1, 1);
const up = new THREE.Vector3(0, 1, 0);

/** Draws many copies of a room's pieces at once. `placements` is [{ piece, x, y, z, rotY, sx, sz }] in room coordinates; sx and sz stretch a piece. */
export function placeSetPieces(file, placements) {
  const group = new THREE.Group();
  const byPiece = new Map();
  placements.forEach((at) => byPiece.set(at.piece, [...(byPiece.get(at.piece) ?? []), at]));
  byPiece.forEach((spots, name) => {
    pieces.get(`${file}:${name}`)?.traverse((part) => {
      if (!part.isMesh) return;
      const copies = new THREE.InstancedMesh(part.geometry, part.material, spots.length);
      spots.forEach(({ x, y = 0, z, rotY = 0, sx = 1, sz = 1 }, i) => {
        spot.compose(place.set(x, y, z), turn.setFromAxisAngle(up, rotY), size.set(sx, 1, sz));
        copies.setMatrixAt(i, spot.multiply(part.matrixWorld));
      });
      copies.userData = { piece: name, spots, base: part.matrixWorld }; // graphics/contactShade.js finds their feet by these
      copies.castShadow = part.castShadow;
      copies.receiveShadow = part.receiveShadow;
      copies.frustumCulled = false; // three.js r128 would judge all copies by the place of the first one
      group.add(copies);
    });
  });
  return group;
}

/** One of everything for the warm-up on the title screen, so no piece has to be prepared during a run. `sets` names the scenes, or all that are there. */
export const CELLAR_SETS = Object.keys(CELLAR_FILES);
export const hotelModelSamples = (sets = null) => [
  ...[...pieces].filter(([name]) => !sets || sets.includes(name.split(':')[0])).map(([, piece]) => piece.clone(true)),
  ...(sets ?? SETS).map((file) => placeSetPieces(file, setPieces(file).map((name) => ({ piece: name.slice(file.length + 1), x: 0, z: 0 })))),
];
