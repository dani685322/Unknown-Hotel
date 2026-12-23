// What the Drizzle paints: its rain, the streams off the umbrellas, the splashes on the floor, the two cords they hang from, the drops that fall
// from them, the wet footprints of whoever has been soaked, and the drops that run down your own eyes. No real light anywhere, and nothing flashes.
// Everything that stays is made once and used again (userData.shared), so that nothing has to be built while you run.
import * as THREE from 'three';
import { DRIZZLE } from './drizzleRules.js';
import { hasPage } from './coverDrawing.js';

const once = (make) => { let made = null; return () => (made ??= make()); };
const shared = (thing) => { thing.userData.shared = true; return thing; };
/** A colour as written on screen, turned into the light the shaders add up. */
const light = (hex) => new THREE.Color(hex).convertSRGBToLinear();

// ---------------------------------------------------------------- the rain in the hall, and the streams off the rims
const STREAKS = 1800; // over the whole hall
const PER_STREAM = 9; // streaks that fall round each of the seven umbrellas
const STREAKS_LONG = 0.42;
export const SPLASHES = 300;

/** Two ends for every streak. `position` holds three random numbers of the hall's own rain; a stream knows its canopy and its angle round it. */
const rainShape = once(() => {
  const streams = 7 * PER_STREAM;
  const places = [];
  const ends = [];
  const canopies = [];
  const angles = [];
  for (let i = 0; i < STREAKS + streams; i++) {
    const stream = i >= STREAKS;
    const [u, v, w] = [Math.random(), Math.random(), Math.random()];
    const canopy = stream ? Math.floor((i - STREAKS) / PER_STREAM) : -1;
    const angle = stream ? (((i - STREAKS) % PER_STREAM) / PER_STREAM + Math.random() * 0.08) * Math.PI * 2 : 0;
    for (const end of [0, 1]) { places.push(u, v, w); ends.push(end); canopies.push(canopy); angles.push(angle); }
  }
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(places, 3));
  geometry.setAttribute('aEnd', new THREE.Float32BufferAttribute(ends, 1));
  geometry.setAttribute('aCanopy', new THREE.Float32BufferAttribute(canopies, 1));
  geometry.setAttribute('aAngle', new THREE.Float32BufferAttribute(angles, 1));
  return shared(geometry);
});

/** One flat square per splash, turned up toward the ceiling; where it lies and when it comes stands in `aPlace`. */
const splashShape = once(() => {
  const plane = new THREE.PlaneGeometry(1, 1);
  plane.rotateX(-Math.PI / 2);
  const geometry = new THREE.InstancedBufferGeometry();
  geometry.index = plane.index;
  geometry.setAttribute('position', plane.attributes.position);
  geometry.setAttribute('uv', plane.attributes.uv);
  geometry.setAttribute('aPlace', new THREE.InstancedBufferAttribute(new Float32Array(Array.from({ length: SPLASHES * 3 }, () => Math.random())), 3));
  geometry.instanceCount = SPLASHES;
  return shared(geometry);
});

/** The hall the rain falls in, shared by both of its shaders. Places are in the world. */
const rainUniforms = once(() => ({
  uTime: { value: 0 }, uFog: { value: 0.05 }, uOpacity: { value: 0 },
  uBox: { value: new THREE.Vector4(0, 5, -1, -2) }, // middle and half width across, then from and to along the hall
  uTop: { value: 4.8 }, uDry: { value: new THREE.Vector4(0, 0, 0, 0) }, // the open canopies: x, z, and below which height no rain falls there
  uUnder: { value: new THREE.Vector2(DRIZZLE.under.half, DRIZZLE.under.deep) },
  uCanopy: { value: Array.from({ length: 7 }, () => new THREE.Vector4()) }, // each umbrella: x, z, height of its rim, its radius
}));

const FOG = 'vFog = exp(-uFog * uFog * dot(mv.xyz, mv.xyz));';
const rainMaterial = once(() => shared(new THREE.ShaderMaterial({
  uniforms: { ...rainUniforms(), uColor: { value: light(0x9fb4c8) } },
  vertexShader: `
    uniform float uTime, uTop, uFog; uniform vec4 uBox, uCanopy[7];
    attribute float aEnd, aCanopy, aAngle;
    varying vec3 vPlace; varying float vStream, vFog, vEnd;
    void main() {
      vec3 p;
      vStream = step(-0.5, aCanopy);
      vEnd = aEnd;
      if (aCanopy < -0.5) { // the rain of the hall, with a little slant
        float y = uTop - mod(position.y * uTop + uTime * 7.5, uTop);
        p = vec3(uBox.x + (position.x * 2.0 - 1.0) * uBox.y + (uTop - y) * 0.04, y + aEnd * ${STREAKS_LONG.toFixed(2)}, mix(uBox.z, uBox.w, position.z));
        p.x -= aEnd * ${(STREAKS_LONG * 0.04).toFixed(4)};
      } else { // a stream off the rim of one umbrella
        vec4 rim = uCanopy[int(aCanopy + 0.5)];
        float top = max(rim.z, 0.05);
        float y = top - mod(position.y * top + uTime * 4.6, top);
        p = vec3(rim.x + cos(aAngle) * rim.w, min(top, y + aEnd * 0.2), rim.y + sin(aAngle) * rim.w);
        if (rim.z < 0.1) p.y = -9.0;
      }
      vPlace = p;
      vec4 mv = viewMatrix * vec4(p, 1.0);
      ${FOG}
      gl_Position = projectionMatrix * mv;
    }`,
  fragmentShader: `
    uniform float uOpacity; uniform vec3 uColor; uniform vec4 uDry; uniform vec2 uUnder;
    varying vec3 vPlace; varying float vStream, vFog, vEnd;
    void main() {
      // Right under the open canopies it stays dry, and looks it. The streams keep to the outside of the dry floor.
      if (vStream < 0.5) { if (abs(vPlace.x - uDry.x) < 1.35 && abs(vPlace.z - uDry.y) < 0.6 && vPlace.y < uDry.z) discard; }
      else if (abs(vPlace.x - uDry.x) < uUnder.x && abs(vPlace.z - uDry.y) < uUnder.y) discard;
      gl_FragColor = vec4(uColor, uOpacity * vFog * (1.0 - 0.65 * vEnd) * (vStream < 0.5 ? 1.0 : 1.5));
    }`,
  transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
})));

const splashMaterial = once(() => shared(new THREE.ShaderMaterial({
  uniforms: { ...rainUniforms(), uColor: { value: light(0xc8d8e6) } },
  vertexShader: `
    uniform float uTime, uFog; uniform vec4 uBox;
    attribute vec3 aPlace;
    varying vec2 vUv; varying vec3 vPlace; varying float vAge, vFog;
    void main() {
      float cycle = uTime / 0.25 + aPlace.z;
      float age = fract(cycle);
      vec2 spot = fract(aPlace.xy + floor(cycle) * vec2(0.7548776662, 0.5698402911)); // somewhere else every time
      vec3 middle = vec3(uBox.x + (spot.x * 2.0 - 1.0) * uBox.y, 0.03, mix(uBox.z, uBox.w, spot.y));
      float size = 2.0 * mix(0.04, 0.12, age);
      vec3 p = middle + vec3(position.x * size, 0.0, position.z * size);
      vUv = uv; vPlace = middle; vAge = age;
      vec4 mv = viewMatrix * vec4(p, 1.0);
      ${FOG}
      gl_Position = projectionMatrix * mv;
    }`,
  fragmentShader: `
    uniform float uOpacity; uniform vec3 uColor; uniform vec4 uDry;
    varying vec2 vUv; varying vec3 vPlace; varying float vAge, vFog;
    void main() {
      if (abs(vPlace.x - uDry.x) < 1.35 && abs(vPlace.z - uDry.y) < 0.6) discard;
      float d = length(vUv - 0.5) * 2.0;
      float ring = smoothstep(0.55, 0.78, d) * (1.0 - smoothstep(0.86, 1.0, d));
      if (ring < 0.01) discard;
      gl_FragColor = vec4(uColor, ring * (1.0 - vAge) * uOpacity * 1.5 * vFog);
    }`,
  transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
})));

/** The rain of one hall. There is only ever one, so it is made once and moved where it is wanted. */
export const rainfall = once(() => {
  const rain = new THREE.LineSegments(rainShape(), rainMaterial());
  const splashes = new THREE.Mesh(splashShape(), splashMaterial());
  const group = new THREE.Group();
  for (const part of [rain, splashes]) { part.frustumCulled = false; part.renderOrder = 3; group.add(part); }
  group.visible = false;
  return {
    group,
    uniforms: rainUniforms(),
    /** Where it falls: the hall between its two end strips, and the dry floor under the umbrellas. */
    place({ x = 0, halfWidth, from, to, ceiling, spot }) {
      const uniforms = rainUniforms();
      uniforms.uBox.value.set(x, halfWidth, from, to);
      uniforms.uTop.value = ceiling;
      uniforms.uDry.value.set(spot.x, spot.z, ceiling - 0.9, 0);
    },
    /** The rims of the umbrellas as they hang open: [{ x, y, z, r }]. */
    rims(list) {
      rainUniforms().uCanopy.value.forEach((value, i) => { const rim = list[i]; if (rim) value.set(rim.x, rim.z, rim.y, rim.r); else value.set(0, 0, 0, 0); });
    },
    /** `strength` from 0 (dry, and nothing is drawn) to 1. */
    show(strength, time, fog) {
      group.visible = strength > 0.005;
      const uniforms = rainUniforms();
      uniforms.uTime.value = time % 1000;
      uniforms.uFog.value = fog;
      uniforms.uOpacity.value = 0.3 * strength;
    },
  };
});

// ---------------------------------------------------------------- the cords they hang from
/** Two lines from wall to wall under the ceiling, `rows` metres either side of its middle. It owns its geometry and material, which go with it. */
export function createCords(width, x, rows) {
  const group = new THREE.Group();
  if (!hasPage()) return group;
  const geometry = new THREE.CylinderGeometry(0.011, 0.011, width - 0.06, 5, 1, true);
  geometry.rotateZ(Math.PI / 2);
  const material = new THREE.MeshStandardMaterial({ color: 0x4a3823, roughness: 0.9, metalness: 0 });
  material.color.convertSRGBToLinear();
  group.userData.material = material;
  for (const z of rows) {
    const cord = new THREE.Mesh(geometry, material);
    cord.position.set(-x, -0.018, z);
    group.add(cord);
  }
  return group;
}

// ---------------------------------------------------------------- drops that fall, and wet footprints
const DROPS = 96;
const PRINTS = 128;
const DRIES = 8; // seconds until a footprint has gone

const dropShape = once(() => shared(new THREE.SphereGeometry(0.011, 6, 5).scale(1, 2.4, 1)));
const dropMaterial = once(() => shared(new THREE.ShaderMaterial({
  uniforms: { uNow: { value: 0 }, uFog: { value: 0.05 }, uColor: { value: light(0xbcd4e4) } },
  vertexShader: `
    uniform float uNow, uFog; attribute float aBorn; varying float vFog;
    void main() {
      float age = uNow - aBorn;
      vec4 place = modelMatrix * instanceMatrix * vec4(position, 1.0);
      float fall = 4.9 * age * age;
      float middle = instanceMatrix[3].y - fall;
      place.y -= fall;
      vec4 mv = viewMatrix * place;
      ${FOG}
      gl_Position = (age < 0.0 || age > 2.0 || middle < 0.03) ? vec4(2.0, 2.0, 2.0, 1.0) : projectionMatrix * mv;
    }`,
  fragmentShader: 'uniform vec3 uColor; varying float vFog; void main() { gl_FragColor = vec4(uColor, 0.75 * vFog); }',
  transparent: true, depthWrite: false,
})));

/** The sole of a shoe, flat on the floor: red where it is wet. Its tread lets the floor through. (No gleam of its own: two shiny ovals read as beads.) */
function solePicture() {
  const canvas = document.createElement('canvas');
  canvas.width = 64;
  canvas.height = 128;
  const pen = canvas.getContext('2d');
  pen.fillStyle = '#000';
  pen.fillRect(0, 0, 64, 128);
  pen.fillStyle = '#f00';
  pen.beginPath(); // the front: a round toe, widest under the ball, straight across where the arch lifts off the floor
  pen.moveTo(16, 76);
  pen.bezierCurveTo(5, 52, 8, 8, 33, 6);
  pen.bezierCurveTo(56, 6, 60, 36, 50, 62);
  pen.bezierCurveTo(47, 68, 46, 72, 46, 78);
  pen.quadraticCurveTo(31, 72, 16, 76);
  pen.fill();
  pen.beginPath(); // the heel: straight across the front, round behind
  pen.moveTo(17, 93);
  pen.quadraticCurveTo(31, 89, 46, 93);
  pen.bezierCurveTo(50, 112, 44, 123, 31, 123);
  pen.bezierCurveTo(18, 123, 13, 111, 17, 93);
  pen.fill();
  pen.strokeStyle = 'rgba(0, 0, 0, 0.6)';
  pen.lineWidth = 2.5;
  for (const [y, half] of [[26, 17], [38, 19], [50, 17], [62, 13]]) { pen.beginPath(); pen.moveTo(32 - half, y); pen.lineTo(32 - half * 0.2, y + 5); pen.lineTo(32 + half * 0.6, y - 2); pen.stroke(); }
  return new THREE.CanvasTexture(canvas);
}
/** Its toe points toward +z, like a figure with rotation.y 0. */
const printShape = once(() => shared(new THREE.PlaneGeometry(0.135, 0.3).rotateX(-Math.PI / 2).rotateY(Math.PI)));
const printMaterial = once(() => shared(new THREE.ShaderMaterial({
  uniforms: { uNow: { value: 0 }, uFog: { value: 0.05 }, uSole: { value: solePicture() }, uColor: { value: light(0x1a2028).lerp(light(0x9eb0bf), 0.1) } },
  vertexShader: `
    uniform float uNow, uFog; attribute float aBorn; varying vec2 vUv; varying float vFog, vLeft;
    void main() {
      vUv = uv;
      vLeft = clamp(1.0 - (uNow - aBorn) / ${DRIES.toFixed(1)}, 0.0, 1.0);
      vec4 mv = modelViewMatrix * instanceMatrix * vec4(position, 1.0);
      ${FOG}
      gl_Position = vLeft <= 0.0 ? vec4(2.0, 2.0, 2.0, 1.0) : projectionMatrix * mv;
    }`,
  fragmentShader: `
    uniform sampler2D uSole; uniform vec3 uColor; varying vec2 vUv; varying float vFog, vLeft;
    void main() {
      float wet = texture2D(uSole, vUv).r;
      if (wet < 0.05) discard;
      gl_FragColor = vec4(uColor, wet * 0.78 * min(1.0, vLeft * 2.0) * vFog);
    }`,
  transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -4,
})));

/** A ring of instances: the oldest is written over by the newest. */
function pool(shape, material, count) {
  const geometry = shape.clone(); // its own list of births
  geometry.userData.shared = true;
  const born = new THREE.InstancedBufferAttribute(new Float32Array(count).fill(-1e6), 1);
  geometry.setAttribute('aBorn', born);
  const mesh = new THREE.InstancedMesh(geometry, material, count);
  mesh.frustumCulled = false;
  mesh.renderOrder = 2;
  const spot = new THREE.Object3D();
  let next = 0;
  let latest = -1e6;
  mesh.visible = false; // nothing is drawn until something is there
  return {
    mesh,
    add(x, y, z, rotY, now) {
      spot.position.set(x, y, z);
      spot.rotation.set(0, rotY, 0);
      spot.updateMatrix();
      mesh.setMatrixAt(next, spot.matrix);
      born.setX(next, now);
      mesh.instanceMatrix.needsUpdate = born.needsUpdate = true;
      next = (next + 1) % count;
      latest = now;
      mesh.visible = true;
    },
    /** Once all of them have gone, it is left out of the picture again. */
    age(now, lasts) { if (mesh.visible && now - latest > lasts) mesh.visible = false; },
    clear() { born.array.fill(-1e6); born.needsUpdate = true; mesh.visible = false; latest = -1e6; },
  };
}

let water = null;
/** The drops and footprints of the whole house, in two draws. */
export function wetness() {
  if (water) return water;
  const drops = pool(dropShape(), dropMaterial(), DROPS);
  const prints = pool(printShape(), printMaterial(), PRINTS);
  const group = new THREE.Group();
  group.add(prints.mesh, drops.mesh);
  water = {
    group,
    drop: (x, y, z, now) => drops.add(x, y, z, 0, now),
    print: (x, y, z, rotY, now) => prints.add(x, y, z, rotY, now),
    tick(now, fog) {
      for (const material of [dropMaterial(), printMaterial()]) { material.uniforms.uNow.value = now; material.uniforms.uFog.value = fog; }
      drops.age(now, 2.2);
      prints.age(now, DRIES);
    },
    clear() { drops.clear(); prints.clear(); },
  };
  return water;
}
/** Wipes them all away, if there ever were any. */
export const wipeWetness = () => water?.clear();

// ---------------------------------------------------------------- the puddles
/** Clear water on whatever floor it falls: the carpet shows through and the lamps glint on it. The corridor's puddle piece is painted dark, for tiles. */
export const puddleWater = once(() => shared(new THREE.MeshStandardMaterial({ color: light(0x14202a), emissive: light(0x0b141b), roughness: 0.1, metalness: 0.35, transparent: true, opacity: 0.52, depthWrite: false })));

// ---------------------------------------------------------------- the drops on your own eyes
let screen = null;
/** Drops run down the picture for 1.2 seconds, never more than a third opaque. Nothing flashes. */
export function screenDrops() {
  if (!hasPage() || !document.body) return;
  if (!screen) {
    screen = document.createElement('div');
    screen.id = 'wet-screen';
    screen.setAttribute('aria-hidden', 'true');
    screen.style.backgroundImage = Array.from({ length: 46 }, () => {
      const [x, y, wide] = [Math.random() * 100, Math.random() * 94, 3 + Math.random() * 8];
      return `radial-gradient(ellipse ${wide.toFixed(1)}px ${(wide * (1.1 + Math.random() * 1.6)).toFixed(1)}px at ${x.toFixed(1)}% ${y.toFixed(1)}%, rgba(214, 232, 244, 0.95) 0, rgba(150, 180, 205, 0.5) 50%, rgba(120, 150, 180, 0) 100%)`;
    }).join(', ');
    document.body.append(screen);
  }
  screen.classList.remove('is-running');
  void screen.offsetWidth; // so that the run begins again from the top
  screen.classList.add('is-running');
}
export const dryScreen = () => screen?.classList.remove('is-running');

const sampleShapes = once(() => [dropShape(), printShape()].map((shape) => {
  const geometry = shared(shape.clone());
  geometry.setAttribute('aBorn', new THREE.InstancedBufferAttribute(new Float32Array(1), 1));
  return geometry;
}));
/** One of everything, for the warm-up on the title screen. */
export function drizzleSamples() {
  if (!hasPage()) return [];
  const [drop, print] = sampleShapes();
  return [new THREE.LineSegments(rainShape(), rainMaterial()), new THREE.Mesh(splashShape(), splashMaterial()), new THREE.InstancedMesh(drop, dropMaterial(), 1), new THREE.InstancedMesh(print, printMaterial(), 1), new THREE.Mesh(drop, puddleWater())];
}
