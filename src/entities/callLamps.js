// The lamps of the midnight round: a sign with a number folds out of the wall over a guest door and burns until the Concierge rings again.
// It hangs clear of the pillars and faces both ways along the corridor, so that it can be read from 24 metres. There are only two of them,
// made once and hung over whatever door is called. The number on the screen stands here as well.
import * as THREE from 'three';
import { BufferGeometryUtils } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { createHalo } from '../graphics/Glow.js';
import { RoomLight } from '../graphics/LightPool.js';
import { hasPage } from './coverDrawing.js';
import { CALLS } from './callRules.js';

const GREEN = 0x58a141; // looks like 0x9fd08a on the screen: three.js r128 takes the numbers of a light as they are
/** Metres. `wall`: where the hinge sits, from the middle of the corridor; `out`: from there to the middle of the glass. */
const SIGN = { wall: 3.72, out: 1.42, y: 2.84, width: 1.16, height: 0.88, digit: 0.54, tall: 0.82 };
const FOLDS = 0.22; // seconds
const STAYS = 1.5; // seconds a lamp still burns when he has rung again

const once = (make) => { let made = null; return () => (made ??= make()); };
const shared = (thing) => { thing.userData.shared = true; return thing; };
/** three.js r128 takes plain numbers for light, so colours of surfaces have to be darkened first. */
const paint = (hex) => new THREE.Color(hex).convertSRGBToLinear();

// ---------------------------------------------------------------- the glass with the number
const CELLS = { count: 12, blank: 10 }; // ten digits and plain glass, side by side in one picture
const glass = once(() => {
  const canvas = document.createElement('canvas');
  canvas.width = 2048;
  canvas.height = 256;
  const cell = canvas.width / CELLS.count;
  const pen = canvas.getContext('2d');
  pen.fillStyle = '#e2efc6';
  pen.fillRect(0, 0, canvas.width, canvas.height);
  pen.fillStyle = '#10190b';
  pen.font = 'bold 262px Arial, "Helvetica Neue", Helvetica, sans-serif'; // the plainest digits are the ones you can read from far away
  pen.textAlign = 'center';
  pen.textBaseline = 'alphabetic';
  for (let i = 0; i < 10; i++) pen.fillText(String(i), cell * (i + 0.5), 222);
  const map = new THREE.CanvasTexture(canvas);
  map.encoding = THREE.sRGBEncoding;
  map.anisotropy = 8; // it is seen at a slant
  return shared(new THREE.MeshBasicMaterial({ map, fog: false })); // it shines through the mist
});

/** Both sides of the glass: plain glass with two digits before it. Which digits they are is written in by `write`. */
function createGlass() {
  const geometry = shared(new THREE.BufferGeometry());
  const quads = 6;
  geometry.setAttribute('position', new THREE.BufferAttribute(new Float32Array(quads * 18), 3));
  geometry.setAttribute('uv', new THREE.BufferAttribute(new Float32Array(quads * 12), 2));
  const mesh = new THREE.Mesh(geometry, glass());
  mesh.frustumCulled = false;
  return mesh;
}
const CORNERS = [[0, 0], [1, 0], [1, 1], [0, 0], [1, 1], [0, 1]];
function writeQuad({ position, uv }, quad, { side, left, width, height, z, cell }) {
  CORNERS.forEach(([right, top], i) => {
    const at = quad * 6 + i;
    position.setXYZ(at, side * (left + right * width), (top - 0.5) * height, side * z); // from behind it is written the other way round
    uv.setXY(at, (cell + right) / CELLS.count, top);
  });
}
function write(mesh, number) {
  const { attributes } = mesh.geometry;
  const digits = String(number);
  [1, -1].forEach((side, face) => {
    writeQuad(attributes, face * 3, { side, left: -SIGN.width / 2, width: SIGN.width, height: SIGN.height, z: 0.036, cell: CELLS.blank });
    for (let i = 0; i < 2; i++) {
      const missing = i >= digits.length; // a single digit stands in the middle, and the other one has no width
      writeQuad(attributes, face * 3 + 1 + i, { side, left: missing ? 0 : (i - digits.length / 2) * SIGN.digit, width: missing ? 0 : SIGN.digit, height: SIGN.tall, z: 0.04, cell: missing ? CELLS.blank : Number(digits[i]) });
    }
  });
  attributes.position.needsUpdate = true;
  attributes.uv.needsUpdate = true;
}

// ---------------------------------------------------------------- what it hangs from
const iron = once(() => shared(new THREE.MeshStandardMaterial({ color: paint(0x8a6a34), metalness: 0.7, roughness: 0.42 })));
const bracket = once(() => {
  const box = (w, h, d, x, y) => new THREE.BoxGeometry(w, h, d).translate(x, y, 0);
  const top = SIGN.y + SIGN.height / 2;
  const far = SIGN.out + SIGN.width / 2;
  const hangs = SIGN.width / 2 - 0.12;
  return shared(BufferGeometryUtils.mergeBufferGeometries([
    box(far, 0.05, 0.05, far / 2, top + 0.17), box(0.05, 0.4, 0.09, 0.02, top + 0.06), // the arm, and the plate on the wall
    box(0.025, 0.14, 0.025, SIGN.out - hangs, top + 0.09), box(0.025, 0.14, 0.025, SIGN.out + hangs, top + 0.09),
    box(SIGN.width + 0.1, SIGN.height + 0.1, 0.06, SIGN.out, SIGN.y), // the frame round the glass
    box(0.16, 0.05, 0.16, SIGN.out, top + 0.21),
  ]));
});
const bulb = once(() => shared(new THREE.MeshBasicMaterial({ color: GREEN, fog: false })));
const bulbShape = once(() => shared(new THREE.SphereGeometry(0.1, 14, 10).translate(SIGN.out, SIGN.y + SIGN.height / 2 + 0.32, 0)));
/** A round of light on the carpet, with an edge: exactly where you have to stand. */
const pool = once(() => shared(BufferGeometryUtils.mergeBufferGeometries([new THREE.CircleGeometry(CALLS.reach, 40), new THREE.RingGeometry(CALLS.reach - 0.07, CALLS.reach, 40)].map((flat) => flat.rotateX(-Math.PI / 2)))));

/** One lamp. light(door) hangs it over a door, goOut() lets it fold back, step(dt) moves it. */
function createLamp() {
  const root = new THREE.Group();
  const sign = new THREE.Group();
  const digits = createGlass();
  digits.position.set(SIGN.out, SIGN.y, 0);
  const halo = createHalo(GREEN, 1.7, 0.8);
  shared(halo.material).fog = false;
  halo.userData.isGlow = false; // it says where to go, so it stays when lamp glow is turned off
  halo.position.set(SIGN.out, SIGN.y + SIGN.height / 2 + 0.32, 0);
  sign.add(new THREE.Mesh(bracket(), iron()), digits, new THREE.Mesh(bulbShape(), bulb()), halo);
  const floor = new THREE.Mesh(pool(), shared(new THREE.MeshBasicMaterial({ color: 0x3c8f30, transparent: true, opacity: 0, blending: THREE.AdditiveBlending, depthWrite: false, fog: false })));
  floor.position.set(SIGN.wall - CALLS.stand, 0.045, 0);
  const light = new RoomLight(GREEN, 0, 9);
  light.priority = 5;
  light.position.set(SIGN.wall - 2.5, 2.2, 0);
  root.add(sign, floor, light);
  root.visible = false;
  let share = 0; let burns = false; let left = 0;
  const show = () => {
    const eased = share * share * (3 - 2 * share);
    sign.rotation.y = (1 - eased) * (Math.PI / 2 - 0.03);
    halo.material.opacity = 0.8 * share;
    floor.material.opacity = 0.36 * share;
    light.intensity = 3.4 * share;
    root.visible = share > 0;
  };
  return {
    root,
    light(room, { side, z, number }) {
      write(digits, number);
      room.group.add(root);
      root.position.set(side * SIGN.wall, 0, z);
      root.rotation.y = side > 0 ? Math.PI : 0; // the arm always points into the corridor
      burns = true;
      share = 0.001;
      show();
    },
    /** `stays`: this was the right one, and it burns a little longer. */
    goOut(stays = false) { if (burns) { burns = false; left = stays ? STAYS : 0; } },
    put() { burns = false; left = 0; share = 0; show(); root.parent?.remove(root); },
    step(dt) {
      if (!root.visible) return;
      if (!burns && left > 0) { left -= dt; return; }
      if (burns && share === 1) return;
      share = Math.max(0, Math.min(1, share + (burns ? dt : -dt) / FOLDS));
      show();
    },
    get burns() { return burns; },
  };
}
const lamps = once(() => [createLamp(), createLamp()]);
/** Both lamps, or none where nothing can be drawn (in the tests of the rules). */
export const callLamps = () => (hasPage() ? lamps() : []);
/** One of each for the warm-up on the title screen, so that the first call does not make the picture stand still. */
export const callSamples = () => [new THREE.Mesh(bulbShape(), glass()), new THREE.Mesh(bulbShape(), bulb()), new THREE.Mesh(bulbShape(), iron())];

// ---------------------------------------------------------------- the number on the screen
const STEPS = 40;
/** The number he has called, with the time that is left under it. */
export const callCard = {
  shown: -1,
  show(number) {
    if (!hasPage()) return;
    let card = document.getElementById('call-card');
    if (!card) {
      card = document.createElement('div');
      card.id = 'call-card';
      card.setAttribute('role', 'status');
      const [word, digits, bar] = ['span', 'b', 'i'].map((tag) => document.createElement(tag));
      word.textContent = 'Number';
      bar.append(document.createElement('u'));
      card.append(word, digits, bar);
      (document.getElementById('hud-layer') ?? document.body).append(card);
    }
    card.querySelector('b').textContent = String(number);
    card.classList.add('is-shown');
    this.shown = -1;
  },
  /** `share` is what is left of the time, from 1 to 0. The page is only touched when the bar has really moved. */
  tick(share) {
    const step = Math.ceil(Math.max(0, Math.min(1, share)) * STEPS);
    if (step === this.shown || !hasPage()) return;
    this.shown = step;
    const card = document.getElementById('call-card');
    if (!card) return;
    card.querySelector('u').style.transform = `scaleX(${step / STEPS})`;
    card.classList.toggle('is-late', step <= STEPS * 0.3);
  },
  hide() { if (hasPage()) document.getElementById('call-card')?.classList.remove('is-shown'); },
};
