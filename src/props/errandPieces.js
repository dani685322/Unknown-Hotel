// What the four rooms with an errand need besides their furniture: things to carry, signs, free hooks, fire doors and the pan of the counterweight.
// The models come from blender/errands.py. Without them plain blocks stand in their place, so that nobody is stuck.
import * as THREE from 'three';
import { SIGNS } from '../core/errandRooms.js';
import { SYMBOLS } from '../core/puzzles.js';
import { createHalo } from '../graphics/Glow.js';
import { RoomLight } from '../graphics/LightPool.js';
import { tintGlow } from '../graphics/plainSurfaces.js';
import { copyPiece } from './hotelModels.js';

export const AMBER = 0xffb45a;
/** A colour as it looks on a screen, for materials: three.js r128 takes plain numbers for light, and everything would come out pale. */
const paint = (hex) => new THREE.Color(hex).convertSRGBToLinear();
const BRASS = { color: paint(0xd0a24a), metalness: 0.75, roughness: 0.34 };
const IRON = { color: paint(0x4a484c), metalness: 0.5, roughness: 0.62 };
const once = (make) => { let made = null; return () => (made ??= make()); };
const shared = (thing) => { thing.userData.shared = true; return thing; };

const PIECES = { book: () => 'returned_book', dish: (sign) => `dish_${sign}`, shovel: () => 'shovel', sack: () => 'sack' };
const BLOCKS = { book: [0.1, 0.32, 0.24, 0x6b3414], dish: [0.4, 0.22, 0.4, 0xbfb8a8], shovel: [0.22, 1, 0.06, 0x7a4a22], sack: [0.44, 0.45, 0.3, 0xa87c46] };
function piece(kind, sign) {
  const model = copyPiece(`errands:${PIECES[kind](sign)}`);
  if (model) return model;
  const [w, h, d, color] = BLOCKS[kind];
  return new THREE.Group().add(new THREE.Mesh(new THREE.BoxGeometry(w, h, d).translate(0, h / 2, 0), new THREE.MeshStandardMaterial({ color: paint(color), roughness: 0.6 })));
}

// ---------------------------------------------------------------- signs
/** All signs side by side in one picture, drawn once for the whole visit. */
const signInk = once(() => {
  const cell = 128;
  const canvas = document.createElement('canvas');
  canvas.width = cell * SIGNS.length;
  canvas.height = cell;
  const pen = canvas.getContext('2d');
  pen.fillStyle = '#2a1408';
  SIGNS.forEach((name, i) => {
    pen.save();
    pen.translate(cell * (i + 0.1), cell * 0.1);
    pen.scale((cell * 0.8) / 24, (cell * 0.8) / 24);
    pen.fill(new Path2D(SYMBOLS[name]), 'evenodd');
    pen.restore();
  });
  const map = new THREE.CanvasTexture(canvas);
  map.anisotropy = 4;
  return shared(new THREE.MeshBasicMaterial({ map, transparent: true, depthWrite: false }));
});
function signPlane(sign, size) {
  const plane = new THREE.Mesh(new THREE.PlaneGeometry(size, size), signInk());
  showSign(plane, sign);
  return plane;
}
function showSign(plane, sign) {
  const { uv } = plane.geometry.attributes;
  const cell = SIGNS.indexOf(sign);
  for (let i = 0; i < 4; i++) uv.setX(i, (cell + (i % 2)) / SIGNS.length); // two corners on the left, two on the right
  uv.needsUpdate = true;
}
/** Puts the sign on the empty patch on the spine of a book. */
function labelBook(book, sign) {
  const patch = book.getObjectByName('sign');
  const plane = signPlane(sign, 0.058);
  if (patch) { plane.position.z = 0.003; patch.add(plane); } else { plane.position.set(0, 0.16, 0.124); book.add(plane); }
  return plane;
}
/** A brass plate with a sign, for the red panel behind a gap. */
export function signPlate(sign) {
  const plate = new THREE.Group();
  const brass = new THREE.Mesh(new THREE.BoxGeometry(0.24, 0.24, 0.014), new THREE.MeshStandardMaterial(BRASS));
  brass.receiveShadow = true;
  const ink = signPlane(sign, 0.19);
  ink.position.z = 0.0085;
  plate.add(brass, ink);
  return plate;
}

// ---------------------------------------------------------------- things
/** The shovels on the boards are longer than the one from errands.py. `hangs`: from the hook down to the end of its blade. */
export const SHOVEL = { size: 1.35, hangs: 1.32 };
/** A thing as it lies about in the room. */
export function errandThing({ kind, sign }) {
  const mesh = piece(kind, sign);
  mesh.rotation.order = 'YXZ'; // first tilted, then turned
  if (kind === 'book') labelBook(mesh, sign);
  if (kind === 'shovel') mesh.scale.setScalar(SHOVEL.size);
  if (kind !== 'dish') { // they stand in dark corners, or between a thousand other books
    const light = new RoomLight(AMBER, 0.75, 4);
    light.position.set(0, kind === 'book' ? 0.3 : 0.7, kind === 'sack' ? 0 : 0.5);
    mesh.add(light);
    mesh.userData.light = light;
  }
  return mesh;
}

/** Where a thing is while you carry it (right, up, back, in metres from the eyes), how it is turned, and how large it looks. */
const IN_HAND = {
  book: { at: [-0.24, -0.3, -0.62], turn: [0.16, 0.3, 0.06] },
  dish: { at: [-0.2, -0.33, -0.68], turn: [0.12, 0.5, 0] },
  shovel: { at: [-0.44, -0.6, -0.8], turn: [-0.2, 0.5, -0.45] },
  sack: { at: [-0.24, -0.55, -0.74], turn: [0.16, 0.3, 0.05], size: 0.8 },
};
/** The left hand is under it or behind it, never before it. */
const HAND = { book: [-0.25, -0.33, -0.64], dish: [-0.21, -0.37, -0.62], shovel: [-0.31, -0.29, -0.74], sack: [-0.33, -0.4, -0.7] };
const inHand = new Map(); // each of them is built once and then kept, like everything else you hold
/** The same thing in your hands. */
export function carriedThing({ kind, sign }) {
  const key = PIECES[kind](sign);
  if (!inHand.has(key)) {
    const holder = new THREE.Group();
    const model = piece(kind, sign);
    const { at, turn, size = 1 } = IN_HAND[kind];
    model.position.set(...at);
    model.rotation.set(...turn);
    model.scale.setScalar(size);
    const label = kind === 'book' ? labelBook(model, sign) : null;
    const arm = copyPiece('arm');
    if (arm) {
      arm.position.set(...HAND[kind]);
      arm.position.z += 0.55;
      arm.position.y -= 0.02;
      arm.rotation.set(0.1, -0.12, 0);
      const open = arm.getObjectByName('handOpen');
      if (open) open.visible = false;
      holder.add(arm);
    }
    holder.add(model);
    const own = new Map();
    holder.traverse((part) => {
      if (!part.isMesh) return;
      part.castShadow = false;
      part.frustumCulled = false;
      if (!part.material.isMeshStandardMaterial) return;
      // So close to the eyes hardly any lamp of the room reaches it: a little light of its own keeps it readable.
      if (!own.has(part.material)) {
        const material = part.material.clone();
        material.userData = {};
        material.emissive.setRGB(1, 0.76, 0.5);
        material.emissiveIntensity = 0.3;
        tintGlow(material);
        own.set(part.material, material);
      }
      part.material = own.get(part.material);
    });
    holder.userData.label = label;
    inHand.set(key, holder);
  }
  const holder = inHand.get(key);
  if (holder.userData.label) showSign(holder.userData.label, sign);
  return holder;
}

/** A small light at every place where what you carry might belong. */
export function errandMark(size = 0.7) {
  const mark = createHalo(AMBER, size, 0.5);
  mark.userData.isGlow = false; // it shows the way, so it stays on when lamp glow is turned off
  mark.visible = false;
  return mark;
}

// ---------------------------------------------------------------- the Library's help: shining books and an arrow to the gap
/** A soft glow round an overdue book, with a faint glint of it that shows through the bookcases, so that nobody searches for ever. */
export function bookGlow() {
  const glow = new THREE.Group();
  const near = createHalo(AMBER, 0.85, 0.8);
  const far = createHalo(0xffd98a, 0.06, 0.85);
  far.material.depthTest = false;
  far.material.sizeAttenuation = false; // a small spark, as large from across the room as from beside it
  far.renderOrder = 8;
  near.userData.isGlow = far.userData.isGlow = false; // it shows the way, so it stays on when lamp glow is turned off
  glow.add(near, far);
  return glow;
}

/** A gold arrow pointing down, drawn once. */
const arrowInk = once(() => {
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = 128;
  const pen = canvas.getContext('2d');
  const light = pen.createRadialGradient(64, 62, 8, 64, 62, 64); // a glow of its own, so that no brass behind it hides it
  light.addColorStop(0, 'rgba(255,214,120,0.9)');
  light.addColorStop(1, 'rgba(255,214,120,0)');
  pen.fillStyle = light;
  pen.fillRect(0, 0, 128, 128);
  pen.beginPath();
  [[46, 10], [82, 10], [82, 62], [108, 62], [64, 116], [20, 62], [46, 62]].forEach(([x, y], i) => pen[i ? 'lineTo' : 'moveTo'](x, y));
  pen.closePath();
  pen.lineJoin = 'round';
  pen.lineWidth = 14;
  pen.strokeStyle = '#1c0d04';
  pen.stroke();
  pen.fillStyle = '#fff4cc';
  pen.fill();
  const map = new THREE.CanvasTexture(canvas);
  // As large on the screen from the other end of the room as from beside it, and seen through the bookcases.
  return shared(new THREE.SpriteMaterial({ map, transparent: true, depthTest: false, depthWrite: false, sizeAttenuation: false, fog: false }));
});
/** Hangs over the gap where the book in your hands belongs; its point is where it stands. */
export function gapArrow() {
  const arrow = new THREE.Sprite(arrowInk());
  arrow.center.set(0.5, 0.1);
  arrow.scale.set(0.15, 0.15, 1);
  arrow.renderOrder = 9;
  arrow.frustumCulled = false;
  arrow.visible = false;
  return arrow;
}

/** A white cloth over the back of every chair that is still free: it can be seen from behind as well. */
export function chairLinen(chairs) {
  const linen = new THREE.InstancedMesh(new THREE.BoxGeometry(0.35, 0.32, 0.1).translate(0, 0.98, -0.25), new THREE.MeshStandardMaterial({ color: paint(0xf2e9d6), roughness: 0.95 }), chairs.length);
  const spot = new THREE.Object3D();
  chairs.forEach(({ x, z, rotY }, i) => { spot.position.set(x, 0, z); spot.rotation.y = rotY; spot.updateMatrix(); linen.setMatrixAt(i, spot.matrix); });
  linen.frustumCulled = false; // three.js r128 would judge all of them by the place of the first one
  linen.castShadow = linen.receiveShadow = true;
  return linen;
}

// ---------------------------------------------------------------- the boards in the Boiler House
export function freeHook() {
  const hook = new THREE.Group();
  const brass = new THREE.MeshStandardMaterial(BRASS);
  const rod = new THREE.Mesh(new THREE.CylinderGeometry(0.014, 0.014, 0.2, 8), brass);
  rod.rotation.x = Math.PI / 2;
  rod.position.z = -0.09;
  const bend = new THREE.Mesh(new THREE.TorusGeometry(0.035, 0.012, 6, 10, Math.PI), brass);
  bend.rotation.set(0, Math.PI / 2, Math.PI);
  bend.position.set(0, 0.035, 0.035);
  const tag = new THREE.Mesh(new THREE.CylinderGeometry(0.055, 0.055, 0.012, 14), new THREE.MeshStandardMaterial({ color: paint(0xeadfc4), roughness: 0.5 }));
  tag.rotation.x = Math.PI / 2;
  tag.position.set(0, 0.17, -0.02);
  hook.add(rod, bend, tag);
  return hook;
}

/** An iron leaf over one of the two windows in the front of a boiler: shut it hides the fire, open it lets it out. */
export const FIRE_DOOR = { y: 1.96, half: 0.35, low: -0.34, high: 0.12, back: 0.2 }; // back: how far the window lies behind the place in the rules
const leafShape = () => {
  const { half, low, high } = FIRE_DOOR;
  const shape = new THREE.Shape();
  shape.moveTo(0, low);
  shape.lineTo(half * 2, low);
  shape.lineTo(half * 2, high);
  shape.absarc(half, high, half, 0, Math.PI, false);
  return shape;
};
const leafGeometry = once(() => shared(new THREE.ExtrudeGeometry(leafShape(), { depth: 0.035, bevelEnabled: false, curveSegments: 10 })));
const fireGeometry = once(() => shared(new THREE.ShapeGeometry(leafShape(), 10)));
export function fireDoor() {
  const { half } = FIRE_DOOR;
  const group = new THREE.Group();
  const hinge = new THREE.Group();
  hinge.position.set(-half, 0, 0.03);
  const iron = new THREE.MeshStandardMaterial({ color: paint(0x7a3322), metalness: 0.35, roughness: 0.6, emissive: paint(0xff4a18), emissiveIntensity: 0 });
  const leaf = new THREE.Mesh(leafGeometry(), iron);
  leaf.castShadow = true;
  const brass = new THREE.MeshStandardMaterial(BRASS);
  const latch = new THREE.Mesh(new THREE.BoxGeometry(0.2, 0.035, 0.03), brass);
  latch.position.set(half * 2 - 0.13, -0.05, 0.055);
  const ring = new THREE.Mesh(new THREE.TorusGeometry(0.055, 0.012, 6, 14), brass);
  ring.position.set(half * 2 - 0.16, -0.12, 0.06);
  const dark = new THREE.MeshStandardMaterial(IRON);
  const straps = [-0.2, 0.12].map((y) => { const strap = new THREE.Mesh(new THREE.BoxGeometry(0.4, 0.045, 0.012), dark); strap.position.set(0.2, y, 0.04); return strap; });
  hinge.add(leaf, latch, ring, ...straps);
  const fire = new THREE.Mesh(fireGeometry(), new THREE.MeshBasicMaterial({ color: paint(0xff8b2e) }));
  fire.position.set(-half, 0, 0.02);
  fire.visible = false;
  const halo = createHalo(0xff7a2a, 2.4, 0.5);
  halo.position.set(0, 0, 0.35);
  halo.visible = false;
  const light = new RoomLight(0xff6a1e, 0, 10);
  light.position.set(0, 0.1, 0.9);
  group.add(hinge, fire, halo, light);
  return { group, hinge, iron, fire, halo, light, open: 0 };
}

// ---------------------------------------------------------------- the counterweight in the Winding House
/** Where four sacks lie in the pan, one beside the other and two on top. */
export const IN_PAN = [[-0.19, 0.03, 0.02, 0.2], [0.2, 0.03, -0.03, 2.9], [0.02, 0.4, 0.12, 1.4], [-0.02, 0.42, -0.16, 4.5]];
export function coalPan(half) {
  const group = new THREE.Group();
  const iron = new THREE.MeshStandardMaterial({ ...IRON, side: THREE.DoubleSide });
  const wall = new THREE.Mesh(new THREE.CylinderGeometry(half, half * 0.82, 0.2, 18, 1, true), iron);
  wall.position.y = 0.1;
  const floor = new THREE.Mesh(new THREE.CircleGeometry(half * 0.83, 18), iron);
  floor.rotation.x = -Math.PI / 2;
  const rim = new THREE.Mesh(new THREE.TorusGeometry(half, 0.018, 6, 24), new THREE.MeshStandardMaterial(BRASS));
  rim.rotation.x = Math.PI / 2;
  rim.position.y = 0.2;
  const top = 1.55;
  const chain = Math.hypot(half, top - 0.2);
  const chains = new THREE.InstancedMesh(new THREE.CylinderGeometry(0.013, 0.013, chain, 6), new THREE.MeshStandardMaterial(IRON), 4);
  const spot = new THREE.Object3D();
  for (let i = 0; i < 4; i++) {
    const turn = Math.PI / 4 + (i * Math.PI) / 2;
    spot.position.set((Math.cos(turn) * half) / 2, (top + 0.2) / 2, (Math.sin(turn) * half) / 2);
    spot.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), new THREE.Vector3(-Math.cos(turn) * half, top - 0.2, -Math.sin(turn) * half).normalize());
    spot.updateMatrix();
    chains.setMatrixAt(i, spot.matrix);
  }
  const rope = new THREE.Mesh(new THREE.CylinderGeometry(0.022, 0.022, 6, 7), new THREE.MeshStandardMaterial(IRON));
  rope.position.y = top + 3;
  [wall, floor, rim].forEach((part) => { part.castShadow = part.receiveShadow = true; });
  group.add(wall, floor, rim, chains, rope);
  return group;
}

/** One of everything that is drawn here, for the warm-up on the title screen. */
export const errandSamples = () => [signPlate(SIGNS[0]), freeHook(), fireDoor().group, coalPan(0.4), errandMark(), bookGlow(), gapArrow()];
