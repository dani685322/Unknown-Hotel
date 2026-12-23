// What the two lobbies need besides their furniture: the revolving door, the page of the guest book you write on, the laundry chute,
// and the night switchboard. The models come from blender/lobby_room.py and blender/errands.py. Without them plain blocks stand in their place.
import * as THREE from 'three';
import { ROOMS, SOCKETS } from '../core/switchboard.js';
import { createHalo } from '../graphics/Glow.js';
import { RoomLight } from '../graphics/LightPool.js';
import { copyPiece } from './hotelModels.js';

export const AMBER = 0xffb45a;
/** A colour as it looks on a screen, for materials: three.js r128 takes plain numbers for light. */
const paint = (hex) => new THREE.Color(hex).convertSRGBToLinear();
const box = (w, h, d, color) => new THREE.Mesh(new THREE.BoxGeometry(w, h, d), new THREE.MeshStandardMaterial({ color: paint(color), roughness: 0.6 }));
const once = (make) => { let made = null; return () => (made ??= make()); };

// ---------------------------------------------------------------- the revolving door
/** It turns in a drum before the wall: where the middle of the drum is, its radius, and how far from its middle you walk through it. */
export const DRUM = { z: 1.72, radius: 1.36, walk: 0.66 };
/** One of its four leaves stands at this angle, so the middle of a gap between two of them is 45 degrees further. */
const LEAF = (22 * Math.PI) / 180;
/** How the leaves have to stand so that somebody at the angle `way` in the drum walks between two of them. Angles count from the room side. */
export const leavesFor = (way) => way - Math.PI * 0.25 - LEAF;

const FALLS_IN = 0.55;
const STREET = { night: new THREE.Color(0.024, 0.062, 0.139), dawn: new THREE.Color(0.7, 0.3, 0.13) }; // as they shine

/** In the model a chain hangs before the door and luggage is piled up against it, all in one mesh. Where a triangle is says what it belongs to. */
function belongsTo(x, y, z) {
  const out = z - DRUM.z;
  const away = Math.hypot(x, out);
  const front = DRUM.z + DRUM.radius;
  if (Math.abs(x) < 0.15 && y > 0.9 && y < 1.4 && z > front + 0.04 && z < front + 0.2) return 'chain'; // its lock
  if (z > 3 && y < 1.75 && away > DRUM.radius + 0.14) return 'luggage';
  if (y < 0.6 || y > 1.9) return 'door';
  return away > DRUM.radius + 0.025 && away < DRUM.radius + 0.12 && Math.abs(Math.atan2(x, out)) < 0.861 ? 'chain' : 'door';
}
const parted = new WeakMap(); // the geometry of the model → { door, chain }, which share its points
function partDoor(geometry) {
  if (parted.has(geometry)) return parted.get(geometry);
  const { attributes: { position }, index } = geometry;
  const lists = { door: [], chain: [], luggage: [] };
  for (let i = 0; i < index.count; i += 3) {
    const corners = [index.getX(i), index.getX(i + 1), index.getX(i + 2)];
    const middle = (axis) => corners.reduce((sum, corner) => sum + position[axis](corner), 0) / 3;
    lists[belongsTo(middle('getX'), middle('getY'), middle('getZ'))].push(...corners);
  }
  const cut = (list) => {
    const part = new THREE.BufferGeometry();
    Object.entries(geometry.attributes).forEach(([name, points]) => part.setAttribute(name, points));
    part.setIndex(list);
    part.userData.shared = true;
    return part;
  };
  parted.set(geometry, { door: cut(lists.door), chain: lists.chain.length ? cut(lists.chain) : null });
  return parted.get(geometry);
}

function plainDoor() {
  const door = new THREE.Group();
  for (const side of [-1, 1]) { const post = box(0.2, 2.6, 0.2, 0x5a2f16); post.position.set(side * 1.1, 1.3, DRUM.z + 0.9); door.add(post); }
  const wings = new THREE.Group();
  wings.name = 'wings';
  wings.position.z = DRUM.z;
  for (const turn of [0, 1]) { const leaf = box(2.4, 2.4, 0.05, 0x8a5a2a); leaf.position.y = 1.25; leaf.rotation.y = LEAF + turn * Math.PI / 2; wings.add(leaf); }
  door.add(wings);
  return door;
}

/**
 * The revolving door, facing +z. `chained`: with the chain before it, and with a street behind it on which the day can break.
 * turn(angle) sets its leaves, step(dt) lets the chain fall once `falls` is true, light(share) goes from night (0) to dawn (1).
 */
export function revolvingDoor(chained = false) {
  const group = new THREE.Group();
  const model = copyPiece('lobby:entrance') ?? plainDoor();
  const wings = model.getObjectByName('wings');
  const chains = [];
  const own = {};
  const rain = [];
  model.traverse((part) => {
    if (!part.isMesh || !part.geometry.index) return;
    const { name } = part.material;
    if (name === 'walnut' && part.geometry.userData.shared) {
      const parts = partDoor(part.geometry);
      part.geometry = parts.door;
      if (chained && parts.chain) chains.push(new THREE.Mesh(parts.chain, part.material));
    } else if (chained && name === 'glow-night') {
      own.sky ??= part.material.clone();
      own.sky.userData = {}; // it goes with this room
      own.sky.emissiveIntensity = 1;
      part.material = own.sky;
    } else if (chained && name === 'glow-rain') rain.push(part);
  });
  const chain = new THREE.Group();
  if (chained && !chains.length) { const bar = box(2.2, 0.07, 0.07, 0x8d877c); bar.position.set(0, 1.25, DRUM.z + DRUM.radius + 0.1); chains.push(bar); }
  chains.forEach((part) => { part.castShadow = true; chain.add(part); });
  group.add(model, chain);
  return {
    group, wings, chain, falls: false, fallen: 0,
    turn(angle) { if (wings) wings.rotation.y = angle; },
    step(dt) {
      if (!this.falls || this.fallen >= FALLS_IN) return;
      this.fallen = Math.min(FALLS_IN, this.fallen + dt);
      const share = (this.fallen / FALLS_IN) ** 2;
      chain.scale.y = 1 - 0.97 * share; // it falls into a heap on the floor
      chain.position.y = 0.02 * share;
    },
    light(share) {
      if (own.sky) own.sky.emissive.lerpColors(STREET.night, STREET.dawn, share);
      rain.forEach((part) => { part.visible = share < 0.5; });
    },
  };
}

// ---------------------------------------------------------------- the guest book
/** Where the open book lies on the front desk, seen from the desk itself, and how it is turned: spot(-.86, -.36, -4) in blender/lobby_room.py. */
const BOOK = { x: -0.7812, y: 1.121, z: -0.4546, turn: -0.261, tilt: 0.2269 };
/** The free part of the right page, in metres from the middle of the book: from the left, from below. The paper is highest in the middle. */
const PAGE = { left: 0.022, middle: 0.14, right: 0.28, low: -0.182, high: 0.03, edge: 0.0312, back: 0.0512 };
const INK = { wide: 520, high: 424, lines: 4, from: 30, long: 390 }; // so long a name may be: beside it lies the pen

const page = once(() => {
  const canvas = document.createElement('canvas');
  canvas.width = INK.wide;
  canvas.height = INK.high;
  const map = new THREE.CanvasTexture(canvas);
  map.anisotropy = 4;
  const material = new THREE.MeshBasicMaterial({ map, transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -1 });
  const geometry = new THREE.PlaneGeometry(1, 1, 2, 1);
  const { position } = geometry.attributes;
  const across = [[PAGE.left, PAGE.edge], [PAGE.middle, PAGE.back], [PAGE.right, PAGE.edge]];
  for (let i = 0; i < 6; i++) { const [x, y] = across[i % 3]; position.setXYZ(i, x, y, i < 3 ? -PAGE.high : -PAGE.low); }
  geometry.computeVertexNormals();
  geometry.userData.shared = material.userData.shared = true;
  return { canvas, map, mesh: new THREE.Mesh(geometry, material) };
});
/** Writes the names under each other. They come from players, so they are only ever drawn as text. */
export function writeNames(names) {
  const { canvas, map } = page();
  const pen = canvas.getContext('2d');
  pen.clearRect(0, 0, canvas.width, canvas.height);
  pen.fillStyle = pen.strokeStyle = '#101a38';
  pen.lineWidth = 2.5;
  pen.textBaseline = 'alphabetic';
  const high = canvas.height / INK.lines;
  names.slice(-INK.lines).forEach((name, i) => {
    const line = [...String(name)].slice(0, 24).join('');
    let size = 92;
    const hand = () => { pen.font = `italic 700 ${size}px 'Segoe Script', 'Brush Script MT', 'Snell Roundhand', 'Apple Chancery', cursive`; };
    for (hand(); size > 24 && pen.measureText(line).width > INK.long; hand()) size -= 4;
    pen.fillText(line, INK.from, high * (i + 0.72));
    pen.strokeText(line, INK.from, high * (i + 0.72)); // a broad nib: it is read from a metre away
    pen.fillRect(INK.from - 8, high * (i + 0.87), INK.long + 20, 2);
  });
  map.needsUpdate = true;
}
/** The page for the names, to be hung into a group that stands where the desk stands. */
export function bookPage() {
  const { mesh } = page();
  mesh.position.set(BOOK.x, BOOK.y, BOOK.z);
  mesh.rotation.set(BOOK.tilt, BOOK.turn, 0, 'YXZ');
  return mesh;
}
/** Where you look when you sign, seen from the desk. */
export const BOOK_AT = new THREE.Vector3(BOOK.x + 0.1, BOOK.y + 0.04, BOOK.z);

// ---------------------------------------------------------------- the laundry chute
/** The mouth of the chute high up in the wall of the Lower Reception, and the basket that somebody has pushed a step too far to the side. Faces +z. */
export const CHUTE = { y: 4.62, size: 1.5 };
export const LINEN = { x: 1.95, z: -1.35, half: 0.6 };
export const linenBasket = () => { const basket = copyPiece('laundry:basket') ?? box(1, 0.8, 0.75, 0xcfc4ac).translateY(0.4); basket.scale.multiplyScalar(1.15); return basket; };
export function laundryChute() {
  const group = new THREE.Group();
  const mouth = copyPiece('service:chute') ?? box(0.9, 1, 0.4, 0x3a3f42).translateY(1.36);
  const holder = new THREE.Group();
  holder.position.y = CHUTE.y - 0.84 * CHUTE.size;
  holder.scale.setScalar(CHUTE.size);
  holder.add(mouth);
  group.add(holder);
  return group;
}

// ---------------------------------------------------------------- the night switchboard
/** Where its parts are when the model is not there: the same places as in blender/errands.py. */
const socketAt = (i) => [-0.545 + 0.3 * (i % 4), i < 4 ? 0.905 : 0.6, 0.105];
function plainBoard() {
  const board = new THREE.Group();
  const body = box(1.42, 1.22, 0.28, 0x3a2212);
  body.position.set(0, 0.61, -0.04);
  board.add(body);
  const add = (name, mesh, x, y, z) => { mesh.name = name; mesh.position.set(x, y, z); board.add(mesh); };
  SOCKETS.forEach((_, i) => {
    const [x, y, z] = socketAt(i);
    add(`socket_${i}`, box(0.06, 0.06, 0.02, 0xc79a4b), x, y, z);
    add(`lamp_${i}`, box(0.04, 0.04, 0.02, 0x6a5a48), x, y + 0.09, z);
    add(`plate_${i}`, box(0.16, 0.05, 0.006, 0xeadfc4), x + 0.13, y, z);
  });
  add('receiver', box(0.07, 0.2, 0.07, 0x1a1512), -0.485, 0.34, 0.15);
  add('cord', box(0.03, 0.12, 0.05, 0x8a1f18), 0, 0.345, 0.12);
  return board;
}

/** All eight names in one picture, and one mesh that lays each of them on its plate. Made once for the whole visit. */
const PLATE = { wide: 0.152, high: 0.044, cell: [512, 148] };
const plateInk = once(() => {
  const [w, h] = PLATE.cell;
  const canvas = document.createElement('canvas');
  canvas.width = w * 2;
  canvas.height = h * 4;
  const pen = canvas.getContext('2d');
  pen.fillStyle = '#20130b';
  pen.textAlign = 'center';
  pen.textBaseline = 'middle';
  SOCKETS.forEach((id, i) => {
    let size = 82;
    const type = () => { pen.font = `700 ${size}px Georgia, 'Times New Roman', serif`; };
    for (type(); size > 30 && pen.measureText(ROOMS[id].name).width > w - 24; type()) size -= 4;
    pen.fillText(ROOMS[id].name, w * (i % 2 + 0.5), h * (Math.floor(i / 2) + 0.52));
  });
  const map = new THREE.CanvasTexture(canvas);
  map.anisotropy = 8;
  const material = new THREE.MeshBasicMaterial({ map, transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -1 });
  material.userData.shared = true;
  return material;
});
function plateNames(places) {
  const points = [];
  const uvs = [];
  const index = [];
  places.forEach(({ x, y, z }, i) => {
    const [left, top] = [(i % 2) / 2, 1 - Math.floor(i / 2) / 4];
    for (const [right, up] of [[0, 0], [1, 0], [1, 1], [0, 1]]) {
      points.push(x + (right - 0.5) * PLATE.wide, y + (up - 0.5) * PLATE.high, z + 0.002);
      uvs.push(left + right / 2, top - (1 - up) / 4);
    }
    index.push(...[0, 1, 2, 0, 2, 3].map((corner) => i * 4 + corner));
  });
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(points, 3));
  geometry.setAttribute('uv', new THREE.Float32BufferAttribute(uvs, 2));
  geometry.setIndex(index);
  return new THREE.Mesh(geometry, plateInk());
}

/** The two lights a lamp can show: a guest is calling, or this one has been answered. */
const lampLights = once(() => {
  const lamp = (glow) => { const material = new THREE.MeshStandardMaterial({ color: paint(0x2a1a0c), emissive: paint(glow), emissiveIntensity: 1, roughness: 0.4 }); material.userData.shared = true; return material; };
  return { calls: lamp(AMBER), done: lamp(0xa9e2a0) };
});
const meshIn = (part) => { let found = null; part?.traverse((one) => { found ??= one.isMesh ? one : null; }); return found; };
/** The receiver in your left hand, beside your ear. Its place is seen from the eyes. */
const AT_EAR = { at: [-0.37, -0.13, -0.5], turn: [0.35, 0.5, -0.42] };

/**
 * The night switchboard, facing +z. Everything that moves or lights up: lamps, cord and receiver.
 * show({ ringing, answered, socket, inHand }) sets it to a state, step(dt, hurry, away) lets the lamps breathe. From afar it glows, or nobody would find it.
 */
export function nightBoard() {
  const group = new THREE.Group();
  const model = copyPiece('errands:cordboard') ?? plainBoard();
  const part = (name) => model.getObjectByName(name);
  const lamps = SOCKETS.map((_, i) => meshIn(part(`lamp_${i}`)));
  const off = lamps[0].material;
  const { calls, done } = lampLights();
  const cord = part('cord');
  const home = cord.position.clone();
  const receiver = part('receiver');
  const ear = new THREE.Group();
  const held = receiver.clone(true);
  held.position.set(0, 0, 0);
  ear.add(held);
  ear.position.set(...AT_EAR.at);
  ear.rotation.set(...AT_EAR.turn);
  ear.traverse((one) => { one.frustumCulled = false; if (one.isMesh) one.castShadow = false; });
  const halo = createHalo(AMBER, 2.4, 0);
  halo.userData.isGlow = false; // it shows the way, so it stays on when lamp glow is turned off
  halo.position.set(0, 0.85, 0.35);
  const light = new RoomLight(AMBER, 0.9, 6);
  light.position.set(0, 1.5, 0.95);
  light.priority = 2;
  group.add(model, plateNames(SOCKETS.map((_, i) => part(`plate_${i}`).position)), halo, light);
  let rings = false;
  let beat = 0;
  return {
    group, ear, cord, receiver,
    /** Where you look to use a socket, and the receiver, seen from the board. */
    socketSpot: (i) => part(`socket_${i}`).position.clone().lerp(part(`plate_${i}`).position, 0.5),
    receiverSpot: () => receiver.position.clone(),
    show({ ringing, answered, socket, inHand }) {
      if (ringing !== rings) beat = 0;
      rings = ringing;
      lamps.forEach((mesh, i) => { mesh.material = answered.includes(SOCKETS[i]) ? done : ringing ? calls : off; });
      cord.position.copy(socket >= 0 ? part(`socket_${socket}`).position : home);
      receiver.visible = !inHand;
      if (!ringing) { halo.material.opacity = 0; light.intensity = 0.9; }
    },
    step(dt, hurry, away) {
      if (!rings) return;
      beat += dt * (hurry ? 1.9 : 0.8); // never as much as three times a second
      const level = 0.5 - 0.5 * Math.cos(beat * Math.PI * 2);
      calls.emissiveIntensity = 0.35 + 2 * level;
      halo.material.opacity = (0.3 + 0.65 * level) * Math.max(0, Math.min(1, (away - 2.6) / 3)); // close by it would hide the names
      halo.scale.setScalar(2.4 + Math.min(16, away) * 0.2);
      light.intensity = 1 + 0.5 * level;
    },
  };
}
