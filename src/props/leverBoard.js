// The lever board that hides in the fuse box behind Door 100: four knife switches of brass and porcelain on a slate
// panel, each with its own lamp, a roller shutter over them, and a brass catch across the main lever. Built from code,
// in the fuse box's own metres. Everything here belongs to one room and is thrown away with it.
import * as THREE from 'three';
import { LAYOUT, LEVERS, knifeAngle, leverX } from '../core/leverBoard.js';

const SHUTTER = { low: 0.625, high: 0.927, slats: 8, z: 0.25 };

const paint = (hex, more) => new THREE.MeshStandardMaterial({ color: new THREE.Color(hex).convertSRGBToLinear(), ...more });

/** A digit on a small brass plate. */
function numberPlate(digit) {
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = 64;
  const pen = canvas.getContext('2d');
  pen.fillStyle = '#c99a48';
  pen.fillRect(0, 0, 64, 64);
  pen.strokeStyle = '#6b4a18';
  pen.lineWidth = 6;
  pen.strokeRect(3, 3, 58, 58);
  pen.fillStyle = '#23140a';
  pen.font = 'bold 46px Georgia, serif';
  pen.textAlign = 'center';
  pen.textBaseline = 'middle';
  pen.fillText(String(digit), 32, 35);
  const map = new THREE.CanvasTexture(canvas);
  map.encoding = THREE.sRGBEncoding;
  return new THREE.MeshStandardMaterial({ map, roughness: 0.45, metalness: 0.2, userData: { disposeMap: true } });
}

/** Builds the board, shut and with every lever down. */
export function buildLeverBoard() {
  const group = new THREE.Group();
  group.name = 'leverboard';
  const brass = paint(0xd2a24a, { metalness: 0.75, roughness: 0.32 });
  const oldBrass = paint(0x94702f, { metalness: 0.7, roughness: 0.45 });
  const porcelain = paint(0xe8e0cc, { metalness: 0.05, roughness: 0.22 });
  const slate = paint(0x2b2a2c, { metalness: 0.1, roughness: 0.65 });
  const bakelite = paint(0x6a1712, { metalness: 0.15, roughness: 0.3 });

  const block = (parent, w, h, d, material, x, y, z) => {
    const mesh = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), material);
    mesh.position.set(x, y, z);
    parent.add(mesh);
    return mesh;
  };
  /** A round bar or disc lying along `axis`. */
  const rod = (parent, radius, length, material, x, y, z, axis = 'x') => {
    const mesh = new THREE.Mesh(new THREE.CylinderGeometry(radius, radius, length, 16), material);
    mesh.position.set(x, y, z);
    if (axis === 'x') mesh.rotation.z = Math.PI / 2;
    if (axis === 'z') mesh.rotation.x = Math.PI / 2;
    parent.add(mesh);
    return mesh;
  };

  // the panel in its brass frame
  block(group, 0.98, 0.3, 0.02, slate, 0, 0.775, 0.105);
  for (const y of [0.625, 0.925]) block(group, 1.0, 0.012, 0.03, oldBrass, 0, y, 0.11);
  for (const x of [-0.496, 0.496]) block(group, 0.012, 0.31, 0.03, oldBrass, x, 0.775, 0.11);

  const knives = [];
  const lamps = [];
  for (let i = 0; i < LEVERS; i++) {
    const x = leverX(i);
    block(group, 0.092, 0.135, 0.022, porcelain, x, 0.78, 0.126); // the porcelain the switch stands on
    for (const y of [0.722, 0.838]) block(group, 0.072, 0.03, 0.024, porcelain, x, y, 0.126);
    for (const side of [-1, 1]) { // the jaws that take the blade, and the cheeks it turns in
      block(group, 0.008, 0.034, 0.034, brass, x + side * 0.014, 0.832, 0.154);
      block(group, 0.008, 0.026, 0.028, brass, x + side * 0.016, LAYOUT.hinge, 0.15);
      rod(group, 0.008, 0.006, oldBrass, x + side * 0.033, 0.78, 0.14, 'z'); // screws
    }
    rod(group, 0.008, 0.056, oldBrass, x, LAYOUT.hinge, 0.152);

    const knife = new THREE.Group();
    knife.position.set(x, LAYOUT.hinge, 0.155);
    block(knife, 0.016, 0.106, 0.009, brass, 0, 0.053, 0);
    const handle = new THREE.Group();
    handle.position.set(0, 0.104, 0);
    rod(handle, 0.008, 0.056, brass, 0, 0, 0);
    rod(handle, 0.01, 0.02, bakelite, 0, 0.014, 0, 'y'); // the grip goes on from the blade, so it shows up or down
    const knob = new THREE.Mesh(new THREE.SphereGeometry(0.015, 14, 10), bakelite);
    knob.position.set(0, 0.029, 0);
    handle.add(knob);
    knife.add(handle);
    knife.rotation.x = knifeAngle(0);
    group.add(knife);
    knives.push({ knife, handle });

    rod(group, 0.023, 0.014, porcelain, x, LAYOUT.lamp, 0.122, 'z');
    const bulb = new THREE.Mesh(new THREE.SphereGeometry(0.016, 14, 10), paint(0x4a3a28, { metalness: 0.1, roughness: 0.15 }));
    bulb.position.set(x, LAYOUT.lamp, 0.136);
    group.add(bulb);
    lamps.push(bulb);

    const plate = new THREE.Mesh(new THREE.PlaneGeometry(0.032, 0.032), numberPlate(i + 1));
    plate.position.set(x + 0.058, LAYOUT.lamp, 0.117);
    group.add(plate);
  }

  // the roller shutter and the drum it rolls up into, of brass gone dull, so that a lighter does not dazzle
  const dull = paint(0x6d5426, { metalness: 0.45, roughness: 0.68 });
  const duller = paint(0x4a3919, { metalness: 0.45, roughness: 0.7 });
  rod(group, 0.015, 1.04, dull, 0, SHUTTER.high + 0.008, 0.238);
  for (const x of [-0.518, 0.518]) block(group, 0.016, 0.315, 0.012, duller, x, 0.775, SHUTTER.z);
  const tall = (SHUTTER.high - SHUTTER.low) / SHUTTER.slats;
  const slats = Array.from({ length: SHUTTER.slats }, (_, i) => {
    const slat = new THREE.Group();
    slat.position.set(0, SHUTTER.low + (i + 0.5) * tall, SHUTTER.z);
    slat.userData.from = slat.position.y;
    block(slat, 1.02, tall - 0.005, 0.006, i % 2 ? dull : duller, 0, 0, 0);
    if (i === 0) rod(slat, 0.006, 0.11, porcelain, 0, 0, 0.002);
    group.add(slat);
    return slat;
  });

  // the catch: a bar across the main lever's grip, on two posts
  const catchBar = new THREE.Group();
  catchBar.position.set(-0.19, LAYOUT.bar, 0.222);
  block(catchBar, 0.4, 0.022, 0.015, brass, 0.19, 0, 0);
  rod(catchBar, 0.019, 0.022, porcelain, 0, 0, 0.002, 'z');
  rod(catchBar, 0.014, 0.022, bakelite, 0.385, 0, 0.002, 'z');
  group.add(catchBar);
  for (const x of [-0.19, 0.19]) rod(group, 0.011, 0.125, oldBrass, x, LAYOUT.bar - (x > 0 ? 0.02 : 0), 0.152, 'z');

  return { group, knives, lamps, slats, catchBar };
}

/** A main lever of our own, for when the modelled box has not arrived. Turns like the modelled one. */
export function plainMainLever() {
  const arm = new THREE.Group();
  arm.name = 'switch';
  arm.position.set(0, 0.4, 0.31);
  const rodMesh = new THREE.Mesh(new THREE.BoxGeometry(0.03, 0.14, 0.03), paint(0xd2a24a, { metalness: 0.75, roughness: 0.32 }));
  rodMesh.position.set(0, 0.07, 0);
  const grip = new THREE.Mesh(new THREE.BoxGeometry(0.2, 0.05, 0.05), paint(0x8a1f17, { roughness: 0.3 }));
  grip.position.set(0, 0.14, 0);
  arm.add(rodMesh, grip);
  return arm;
}

/** `up` from 0 (drawn over the board) to 1 (rolled away). */
export function rollShutter({ slats }, up) {
  const way = up * (SHUTTER.high - SHUTTER.low + 0.02);
  for (const slat of slats) {
    slat.position.y = slat.userData.from + way;
    slat.visible = slat.position.y < SHUTTER.high;
  }
}

/** The small lamp over one lever. */
export function lightLamp({ lamps }, index) {
  const { material } = lamps[index];
  material.color.setHex(0xffb347).convertSRGBToLinear();
  material.emissive.setHex(0xff8a14).convertSRGBToLinear();
  material.emissiveIntensity = 2.1;
}
