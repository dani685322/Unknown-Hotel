// What the four of coverMethods.js leave on ceilings and floors: cracks and falling plaster, candle light on the way of the Girandole,
// the beams of the Gazelier, and Clatter's rails. Everything is made once and used again, so that nothing has to be built while you run.
import * as THREE from 'three';
import { copyPiece, hasSetPieces, placeSetPieces } from '../props/hotelModels.js';
import { GAZELIER, GIRANDOLE } from './coverRules.js';

/** Without a page (in the tests) nothing can be painted. The rules do not need it. */
export const hasPage = () => typeof document !== 'undefined' && typeof document.createElement === 'function';
const shared = (thing) => { thing.userData.shared = true; return thing; };
const once = (make) => { let made = null; return () => (made ??= make()); };

// ---------------------------------------------------------------- cracks
const CRACK_METRES = 7.5; // one picture covers this much of a ceiling

/**
 * Cracks that branch, on a picture that repeats without a seam. Red: how early a piece breaks open, from 1 at the root to 0 at the tip.
 * Green: where the plaster is broken. Blue: the dark gap in the middle. Red counts as a share of green, so blurring does not change it.
 */
function paintCracks() {
  const size = 512;
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = size;
  const pen = canvas.getContext('2d');
  pen.fillStyle = '#000';
  pen.fillRect(0, 0, size, size);
  pen.lineCap = 'round';
  let roll = 41;
  const next = () => { roll = (roll * 16807) % 2147483647; return roll / 2147483647; };
  const pieces = [];
  const grow = (x, y, angle, early, wide, long) => {
    for (let i = 0; i < long && early > 0.04; i++) {
      angle += (next() - 0.5) * 1.15;
      const step = 9 + next() * 15;
      const [toX, toY] = [x + Math.cos(angle) * step, y + Math.sin(angle) * step];
      pieces.push([x, y, toX, toY, early, wide]);
      if (next() < 0.17 && wide > 2) grow(toX, toY, angle + (next() < 0.5 ? -1 : 1) * (0.6 + next() * 0.7), early * 0.86, wide * 0.6, long * 0.55);
      [x, y] = [toX, toY];
      early -= 0.032;
      wide = Math.max(1.6, wide * 0.965);
    }
  };
  for (let i = 0; i < 4; i++) { const angle = next() * 7; for (const back of [0, Math.PI]) grow(((i % 2) + 0.2 + next() * 0.6) * (size / 2), ((i >> 1) + 0.2 + next() * 0.6) * (size / 2), angle + back, 1, 8, 24); }
  for (const gap of [false, true]) for (const [x, y, toX, toY, early, wide] of pieces) {
    const red = Math.round(early * 255);
    pen.strokeStyle = `rgb(${red}, 255, ${gap ? 255 : 0})`;
    pen.lineWidth = gap ? Math.max(1.4, wide * 0.42) : wide;
    for (const dx of [-size, 0, size]) for (const dy of [-size, 0, size]) {
      if (Math.max(x, toX) + dx < -12 || Math.min(x, toX) + dx > size + 12 || Math.max(y, toY) + dy < -12 || Math.min(y, toY) + dy > size + 12) continue;
      pen.beginPath();
      pen.moveTo(x + dx, y + dy);
      pen.lineTo(toX + dx, toY + dy);
      pen.stroke();
    }
  }
  const texture = new THREE.CanvasTexture(canvas);
  texture.wrapS = texture.wrapT = THREE.RepeatWrapping;
  texture.anisotropy = 4;
  return texture;
}

const grown = { value: 0 }; // how far the cracks have got, from 0 to 1
const crackMaterial = once(() => {
  const material = shared(new THREE.MeshBasicMaterial({ map: paintCracks(), transparent: true, depthWrite: false }));
  material.onBeforeCompile = (shader) => {
    shader.uniforms.uGrown = grown;
    shader.vertexShader = shader.vertexShader.replace('#include <uv_vertex>', `vUv = (modelMatrix * vec4(position, 1.0)).xz / ${CRACK_METRES.toFixed(1)};`);
    shader.fragmentShader = `uniform float uGrown;\n${shader.fragmentShader.replace('#include <map_fragment>', `
      vec3 crack = texture2D(map, vUv).rgb;
      float early = crack.g > 0.02 ? crack.r / crack.g : 0.0;
      float broken = min(1.0, crack.g * 1.5) * smoothstep(1.0 - uGrown, 1.14 - uGrown, early);
      diffuseColor = vec4(mix(vec3(0.27, 0.225, 0.17), vec3(0.012, 0.009, 0.007), min(1.0, crack.b / max(crack.g, 0.02) * 1.2)) * diffuse, broken * opacity);`)}`;
  };
  return material;
});
const sheet = once(() => { const plane = new THREE.PlaneGeometry(1, 1); plane.rotateX(Math.PI / 2); return shared(plane); }); // seen from below
const floorSheet = once(() => { const plane = new THREE.PlaneGeometry(1, 1); plane.rotateX(-Math.PI / 2); return shared(plane); });

/** A sheet of cracks under a ceiling. `at` is { x, y, z, width, length } in the world. */
export function hangCracks({ x = 0, y, z, width, length }) {
  const mesh = new THREE.Mesh(sheet(), crackMaterial());
  mesh.position.set(x, y, z);
  mesh.scale.set(width, 1, length);
  mesh.renderOrder = 1;
  return mesh;
}
/** All sheets grow together: `share` from 0 to 1, and how clear they are. */
export function growCracks(share, opacity = 1) {
  grown.value = share;
  crackMaterial().opacity = opacity;
}

// ---------------------------------------------------------------- crumbs of plaster
const CRUMBS = 150;
const crumbMaterial = once(() => shared(new THREE.PointsMaterial({ color: 0xcbbda2, size: 0.05, transparent: true, opacity: 0.85 })));

/** Plaster that trickles down. step() lets it fall; where new crumbs come from stands in `from`. */
export class Crumbs {
  constructor() {
    this.places = new Float32Array(CRUMBS * 3).fill(-9);
    this.speeds = new Float32Array(CRUMBS);
    const geometry = shared(new THREE.BufferGeometry());
    geometry.setAttribute('position', new THREE.BufferAttribute(this.places, 3));
    this.points = new THREE.Points(geometry, crumbMaterial());
    this.points.frustumCulled = false;
    this.next = 0;
    this.from = { x: 0, y: 4, z: 0, wide: 4, deep: 7, perSecond: 0 };
  }

  /** Returns whether anything is still in the air. */
  step(dt) {
    const { places, speeds, from } = this;
    let falling = false;
    for (let i = 0; i < CRUMBS; i++) {
      const y = i * 3 + 1;
      if (places[y] < 0.02) continue;
      speeds[i] = Math.min(9, speeds[i] + 9.8 * dt);
      places[y] -= speeds[i] * dt;
      falling = true;
    }
    this.owed = Math.min(CRUMBS, (this.owed ?? 0) + from.perSecond * dt);
    for (; this.owed >= 1; this.owed -= 1) {
      const i = this.next = (this.next + 1) % CRUMBS;
      if (places[i * 3 + 1] > 0.5) continue; // still on its way
      places[i * 3] = from.x + (Math.random() - 0.5) * from.wide;
      places[i * 3 + 1] = from.y;
      places[i * 3 + 2] = from.z + (Math.random() - 0.5) * from.deep;
      speeds[i] = Math.random() * 1.6;
      falling = true;
    }
    this.points.geometry.attributes.position.needsUpdate = true;
    return falling;
  }
  /** Nothing hangs in the air any more. */
  clear() { this.places.fill(-9); this.from.perSecond = 0; this.owed = 0; }
}

// ---------------------------------------------------------------- candle light on the floor
/** The way of the Girandole, exactly as wide as it is dangerous. One sheet; the picture is worked out from the way itself. */
export const candleWay = once(() => {
  const uniforms = {
    uA: { value: new THREE.Vector2() }, uB: { value: new THREE.Vector2() }, uC: { value: new THREE.Vector2() },
    uFar: { value: 0 }, uTime: { value: 0 }, uOpacity: { value: 0 }, uColor: { value: new THREE.Color(0xffb866) },
  };
  const material = shared(new THREE.ShaderMaterial({
    uniforms,
    vertexShader: 'varying vec2 vPlace; void main() { vec4 place = modelMatrix * vec4(position, 1.0); vPlace = place.xz; gl_Position = projectionMatrix * viewMatrix * place; }',
    fragmentShader: `
      uniform vec2 uA, uB, uC; uniform float uFar, uTime, uOpacity; uniform vec3 uColor; varying vec2 vPlace;
      const float REACH = ${GIRANDOLE.reach.toFixed(2)};
      vec2 beside(vec2 from, vec2 to, float before) {
        vec2 way = to - from; float along = max(length(way), 0.001);
        float share = clamp(dot(vPlace - from, way) / (along * along), 0.0, clamp((uFar - before) / along, 0.0, 1.0));
        return vec2(length(vPlace - from - way * share), before + along * share);
      }
      void main() {
        float first = length(uB - uA);
        vec2 near = beside(uA, uB, 0.0);
        if (uFar > first) { vec2 other = beside(uB, uC, first); if (other.x < near.x) near = other; }
        float inside = 1.0 - smoothstep(REACH - 0.07, REACH, near.x);
        float middle = 1.0 - near.x / REACH;
        float rim = smoothstep(REACH - 0.3, REACH - 0.12, near.x) * inside;
        float flow = 0.5 + 0.5 * sin(near.y * 1.7 - uTime * 5.5); // runs the way it will fly
        float light = inside * (0.2 + 0.26 * middle + 0.16 * flow) + rim * 0.4;
        if (light < 0.004) discard;
        gl_FragColor = vec4(uColor, light * uOpacity);
      }`,
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
  }));
  const mesh = new THREE.Mesh(floorSheet(), material);
  mesh.frustumCulled = false;
  mesh.renderOrder = 2;
  mesh.visible = false;
  return {
    mesh, uniforms,
    /** Lays it along a line of two or three marks, a little above the floor. */
    lay({ marks }, y) {
      const [a, b, c = b] = marks;
      uniforms.uA.value.set(a.x, a.z); uniforms.uB.value.set(b.x, b.z); uniforms.uC.value.set(c.x, c.z);
      const [left, right] = [Math.min(a.x, b.x, c.x) - GIRANDOLE.reach, Math.max(a.x, b.x, c.x) + GIRANDOLE.reach];
      const [front, back] = [Math.min(a.z, b.z, c.z) - GIRANDOLE.reach, Math.max(a.z, b.z, c.z) + GIRANDOLE.reach];
      mesh.position.set((left + right) / 2, y, (front + back) / 2);
      mesh.scale.set(right - left, 1, back - front);
    },
  };
});

// ---------------------------------------------------------------- the beams of the Gazelier
const beamGlow = { value: 0 };
const beamMaterial = once(() => shared(new THREE.ShaderMaterial({
  uniforms: { uOpacity: beamGlow, uColor: { value: new THREE.Color(0xffc261) } },
  vertexShader: 'varying vec2 vPlace; void main() { vPlace = position.xz * vec2(length(modelMatrix[0].xyz), length(modelMatrix[2].xyz)); gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
  fragmentShader: `
    uniform float uOpacity; uniform vec3 uColor; varying vec2 vPlace;
    const float TURN = ${((Math.PI * 2) / GAZELIER.beams).toFixed(6)};
    void main() {
      float away = length(vPlace);
      float off = abs(mod(atan(vPlace.x, vPlace.y) + TURN * 0.5, TURN) - TURN * 0.5);
      float side = (${GAZELIER.half.toFixed(3)} - off) * away; // metres to the edge
      float inside = smoothstep(0.0, 0.05, side) * smoothstep(${GAZELIER.under.toFixed(2)}, ${(GAZELIER.under + 0.06).toFixed(2)}, away) * (1.0 - smoothstep(${(GAZELIER.reach - 0.08).toFixed(2)}, ${GAZELIER.reach.toFixed(2)}, away));
      float light = inside * (0.62 + 0.3 * (1.0 - away / ${GAZELIER.reach.toFixed(2)}) - 0.2 * smoothstep(0.05, 0.4, side));
      if (light < 0.004) discard;
      gl_FragColor = vec4(uColor, light * uOpacity);
    }`,
  transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
})));
const hazeMaterial = once(() => shared(new THREE.MeshBasicMaterial({ color: 0xffc261, vertexColors: true, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide, fog: false })));
const hazes = new Map(); // height → geometry; there are only a few heights

/** Thin sheets of light from each pair of globes down to its beam, brightest at the glass. */
function hazeGeometry(height) {
  const key = height.toFixed(2);
  if (hazes.has(key)) return hazes.get(key);
  const places = [];
  const colors = [];
  const corner = (angle, out, y, light) => { places.push(Math.sin(angle) * out, y, Math.cos(angle) * out); colors.push(light, light, light); };
  for (let beam = 0; beam < GAZELIER.beams; beam++) for (const aside of [-1, 0, 1]) {
    const middle = (beam * Math.PI * 2) / GAZELIER.beams;
    const angle = middle + aside * GAZELIER.half;
    corner(middle + aside * 0.12, 0.82, height, 0.34);
    corner(angle, GAZELIER.under, 0, 0.03);
    corner(angle, GAZELIER.reach, 0, 0);
  }
  const geometry = shared(new THREE.BufferGeometry());
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(places, 3));
  geometry.setAttribute('color', new THREE.Float32BufferAttribute(colors, 3));
  hazes.set(key, geometry);
  return geometry;
}

/** The four beams, to be hung under the Gazelier so that they turn with it. `height`: metres from the floor to its middle. */
export function createBeams(height, floor = 0.045) {
  const group = new THREE.Group();
  const light = new THREE.Mesh(floorSheet(), beamMaterial());
  light.scale.set(GAZELIER.reach * 2, 1, GAZELIER.reach * 2);
  light.position.y = floor - height;
  light.renderOrder = 2;
  const haze = new THREE.Mesh(hazeGeometry(height - 0.2), hazeMaterial());
  haze.position.y = -height;
  haze.renderOrder = 3;
  group.add(light, haze);
  group.traverse((part) => { part.frustumCulled = false; });
  return group;
}
export function lightBeams(share) {
  beamGlow.value = share;
  hazeMaterial().opacity = share * 0.38;
}

// ---------------------------------------------------------------- rails
const PIECE = 3.25; // metres of track in one piece of the kit
/** Clatter stands on top of the rails: so high they are above the ground they lie on. */
export const RAIL_TOP = 0.03;
const plainRail = once(() => shared(new THREE.MeshStandardMaterial({ color: 0x9a9388, metalness: 0.7, roughness: 0.35 })));

/** Two rails along a line of marks, in the coordinates of the room. */
export function layTrack({ marks }, y = 0) {
  const spots = [];
  for (let i = 1; i < marks.length; i++) {
    const [a, b] = [marks[i - 1], marks[i]];
    const count = Math.max(1, Math.round((b.along - a.along) / PIECE));
    const rotY = Math.atan2(b.x - a.x, b.z - a.z);
    for (let k = 0; k < count; k++) { const share = (k + 0.5) / count; spots.push({ piece: 'track', x: a.x + (b.x - a.x) * share, y, z: a.z + (b.z - a.z) * share, rotY, sz: (b.along - a.along) / count / PIECE }); }
  }
  if (hasSetPieces('luggage')) return placeSetPieces('luggage', spots);
  const group = new THREE.Group(); // the kit did not load: the rails must be seen all the same
  spots.forEach(({ x, z, rotY, sz }) => {
    const piece = new THREE.Group();
    for (const side of [-0.5, 0.5]) { const rail = new THREE.Mesh(new THREE.BoxGeometry(0.08, RAIL_TOP, PIECE * sz), plainRail()); rail.position.set(side, RAIL_TOP / 2, 0); piece.add(rail); }
    piece.position.set(x, y, z);
    piece.rotation.y = rotY;
    group.add(piece);
  });
  return group;
}

/** A tall mirror on its foot; `glass` turns round. */
export function createMirror() {
  const mirror = copyPiece('errands:mirror');
  if (mirror) return { mirror, glass: mirror.getObjectByName('glass') ?? mirror };
  const plain = new THREE.Group();
  const glass = new THREE.Mesh(new THREE.BoxGeometry(0.74, 1.76, 0.06), new THREE.MeshStandardMaterial({ color: 0xaab4b8, metalness: 0.7, roughness: 0.2 }));
  glass.position.y = 1.03;
  plain.add(glass);
  return { mirror: plain, glass };
}

/** One of everything, for the warm-up on the title screen. */
export function coverSamples() {
  const way = new THREE.Mesh(floorSheet(), candleWay().mesh.material);
  return [new THREE.Mesh(sheet(), crackMaterial()), new Crumbs().points, way, createBeams(2.9)];
}
