// Soft shadows where things and people touch the floor, darker corners, and the light of wall lamps on the wallpaper.
// All of it is flat see-through sheets with one small shader: no real lights, no shadow maps, a few draws per room.
// Contact shadows: every preset but 'lowest'. Corners and lamp light: 'medium' and 'high' only.
import * as THREE from 'three';
import { setWoodGrain } from './woodGrain.js';
import { cornerShade, isFloor } from './floorMap.js';

/** How far the shadow under a creature reaches, in metres. Those that fly or hang have none. */
const FEET = { explorer: 0.55, porter: 0.8, concierge: 0.7, keeper: 0.65, figure: 0.85, hush: 0.85, turnkey: 1.1, seek: 0.85, stoker: 0.95, clatter: 0.8, sitter: 0.55, watcher: 0.55, creeper: 0.5, auditor: 0.55, wakeup: 0.3 };
export const footRadius = (name) => FEET[name] ?? 0;

/** Above the carpet, the runner and the boards beside it. */
const FLOOR_LIFT = 0.026;

const VERTEX = `
attribute vec2 aLocal;
attribute vec4 aShape;
varying vec2 vLocal;
varying vec4 vShape;
#include <fog_pars_vertex>
void main() {
  vLocal = aLocal;
  vShape = aShape;
  vec4 at = vec4( position, 1.0 );
  #ifdef USE_INSTANCING
    at = instanceMatrix * at;
  #endif
  vec4 mvPosition = modelViewMatrix * at;
  gl_Position = projectionMatrix * mvPosition;
  #include <fog_vertex>
}`;

// uEncode: 1 when the picture is still linear light, 1 / 2.2 when this is drawn straight to the screen.
const HEAD = `
uniform float uEncode;
varying vec2 vLocal;
varying vec4 vShape;
#include <fog_pars_fragment>
float thinned() {
  #if defined( USE_FOG ) && defined( FOG_EXP2 )
    return exp( - fogDensity * fogDensity * fogDepth * fogDepth ); // the fog takes the effect away as it takes the thing away
  #else
    return 1.0;
  #endif
}`;

// A rounded box: vShape is half its width, half its depth, how far it fades and how dark it is.
const SHADOW = `${HEAD}
void main() {
  vec2 q = abs( vLocal ) - vShape.xy;
  float d = length( max( q, 0.0 ) ) + min( max( q.x, q.y ), 0.0 );
  float faded = 1.0 - clamp( d / vShape.z, 0.0, 1.0 );
  float dark = vShape.w * ( d > 0.0 ? faded * sqrt( faded ) : 1.0 + min( - d / vShape.z, 0.25 ) ) * thinned();
  gl_FragColor = vec4( 0.0, 0.0, 0.0, 1.0 - pow( 1.0 - min( dark, 0.9 ), uEncode ) );
}`;

// vLocal is metres from the bulb, across and up. A lamp with a shade throws most of its light up and down.
const WASH = `${HEAD}
void main() {
  float far = abs( vLocal.y );
  float across = vLocal.x / ( 0.3 + far * 0.7 );
  float light = exp( - across * across * 1.6 ) * smoothstep( 0.02, 0.32, far ) * exp( - far * ( vLocal.y > 0.0 ? 1.5 : 2.2 ) ) * 2.6
    + exp( - dot( vLocal, vLocal ) * 3.0 ) * 1.0;
  vec2 rim = abs( vLocal ) / vShape.xy;
  light *= ( 1.0 - smoothstep( 0.6, 1.0, max( rim.x, rim.y ) ) ) * vShape.w * thinned();
  // Added as a share of what is there, so the pattern of the paper stays, as in real light.
  gl_FragColor = vec4( pow( 1.0 + light * vec3( 1.0, 0.74, 0.44 ), vec3( uEncode ) ) - 1.0, 1.0 );
}`;

function sheetMaterial(fragmentShader, more) {
  const material = new THREE.ShaderMaterial({
    uniforms: THREE.UniformsUtils.merge([THREE.UniformsLib.fog, { uEncode: { value: 1 } }]),
    vertexShader: VERTEX,
    fragmentShader,
    fog: true,
    transparent: true,
    depthWrite: false,
    side: THREE.DoubleSide,
    polygonOffset: true,
    polygonOffsetFactor: -2,
    polygonOffsetUnits: -2,
    ...more,
  });
  material.userData.shared = true;
  return material;
}

// The big rooms from Blender have walls, pillars and counters of their own: the floor darkens softly towards all of them.
const REACH = 0.7; // metres
const NEAR_VERTEX = `
attribute float aNear;
varying float vNear;
#include <fog_pars_vertex>
void main() {
  vNear = aNear;
  vec4 mvPosition = modelViewMatrix * vec4( position, 1.0 );
  gl_Position = projectionMatrix * mvPosition;
  #include <fog_vertex>
}`;
const NEAR = `
uniform float uEncode;
varying float vNear;
#include <fog_pars_fragment>
void main() {
  float faded = 1.0 - clamp( vNear / ${REACH.toFixed(2)}, 0.0, 1.0 );
  float dark = 0.6 * faded * sqrt( faded );
  #if defined( USE_FOG ) && defined( FOG_EXP2 )
    dark *= exp( - fogDensity * fogDensity * fogDepth * fogDepth );
  #endif
  gl_FragColor = vec4( 0.0, 0.0, 0.0, 1.0 - pow( 1.0 - dark, uEncode ) );
}`;

const contact = sheetMaterial(SHADOW);
const walking = sheetMaterial(SHADOW); // for the instanced copies: three.js r128 would swap programs all the time if they shared one
const corner = sheetMaterial(SHADOW);
// No push by the slope here (polygonOffsetFactor): seen flat from far off it would reach metres and shine through walls.
const occlusion = sheetMaterial(NEAR, { vertexShader: NEAR_VERTEX, side: THREE.FrontSide, polygonOffsetFactor: 0, polygonOffsetUnits: -4 });
const wash = sheetMaterial(WASH, { blending: THREE.CustomBlending, blendSrc: THREE.DstColorFactor, blendDst: THREE.OneFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor });

/** Called whenever the graphics settings change. */
export function setDetail({ plain, shadows, bloom, grain }) {
  const rich = !plain && Boolean(shadows || bloom || grain);
  contact.visible = walking.visible = !plain;
  corner.visible = wash.visible = occlusion.visible = rich;
  for (const material of [contact, walking, corner, occlusion, wash]) material.uniforms.uEncode.value = bloom || grain ? 1 : 1 / 2.2;
  setWoodGrain(rich);
}

const shaded = new WeakMap(); // floor map → the sheet of its corner shade, one for every room built from that plan
/** A new mesh of the corner shade of a big room, or null when nothing stands on its floor. */
function cornerMesh(map) {
  const geometry = prepareCornerShade(map);
  if (!geometry) return null;
  const mesh = new THREE.Mesh(geometry, occlusion);
  mesh.renderOrder = -3; // under the furniture's shadows
  return mesh;
}

/** The sheet itself, made once per floor map; also ahead of time, in a quiet moment on the title screen. */
export function prepareCornerShade(map) {
  if (!shaded.has(map)) {
    const { position, near, index } = cornerShade(map, REACH, FLOOR_LIFT + 0.002);
    let geometry = null;
    if (index.length) {
      geometry = new THREE.BufferGeometry();
      geometry.setAttribute('position', new THREE.Float32BufferAttribute(position, 3));
      geometry.setAttribute('aNear', new THREE.Float32BufferAttribute(near, 1));
      geometry.setIndex(index);
      geometry.userData.shared = true;
    }
    shaded.set(map, geometry);
  }
  return shaded.get(map);
}

/** Gathers flat four-cornered sheets into one geometry. */
class Sheets {
  constructor() { this.position = []; this.local = []; this.shape = []; this.index = []; }

  add(corners, locals, shape) {
    const first = this.position.length / 3;
    for (let i = 0; i < 4; i++) { this.position.push(...corners[i]); this.local.push(...locals[i]); this.shape.push(...shape); }
    this.index.push(first, first + 1, first + 2, first, first + 2, first + 3);
  }

  mesh(material) {
    if (!this.index.length) return null;
    const geometry = new THREE.BufferGeometry();
    geometry.setAttribute('position', new THREE.Float32BufferAttribute(this.position, 3));
    geometry.setAttribute('aLocal', new THREE.Float32BufferAttribute(this.local, 2));
    geometry.setAttribute('aShape', new THREE.Float32BufferAttribute(this.shape, 4));
    geometry.setIndex(this.index);
    const mesh = new THREE.Mesh(geometry, material);
    mesh.renderOrder = -2; // before the haloes and the glass
    return mesh;
  }
}

/** Metres: how finely a shadow is cut where water or a drop lies beside it. */
const CUT = 0.12;
/** The part of one shadow that lies over floor, in strips. `place` turns the shadow's own measure into the room's. */
function overFloor(sheets, map, ex, ez, place, shape) {
  const across = Math.ceil((2 * ex) / CUT);
  const along = Math.ceil((2 * ez) / CUT);
  const lx = (i) => -ex + (2 * ex * i) / across;
  const lz = (j) => -ez + (2 * ez * j) / along;
  // A little square counts only when its middle and all its corners (drawn in a bit) stand on floor: no shadow on water.
  const floored = (i, j) => [[0.5, 0.5], [0.1, 0.1], [0.9, 0.1], [0.1, 0.9], [0.9, 0.9]].every(([a, b]) => {
    const [x, , z] = place(lx(i + a), lz(j + b));
    return isFloor(map, x, z);
  });
  for (let j = 0; j < along; j++) {
    let from = -1;
    for (let i = 0; i <= across; i++) {
      if (i < across && floored(i, j)) { if (from < 0) from = i; continue; }
      if (from < 0) continue;
      const locals = [[lx(from), lz(j)], [lx(i), lz(j)], [lx(i), lz(j + 1)], [lx(from), lz(j + 1)]];
      sheets.add(locals.map(([a, b]) => place(a, b)), locals, shape);
      from = -1;
    }
  }
}

/** The dark under one piece of furniture. `box` is its foot in its own measure; the rest says where it stands. */
function footprint(sheets, box, { x, z, rotY = 0, sx = 1, sz = 1 }, longest, ground) {
  const wide = ((box.max.x - box.min.x) * sx) / 2;
  const deep = ((box.max.z - box.min.z) * sz) / 2;
  // Panels and doors are too thin to need one, and whole walls of shelves or arches are no single thing.
  if (box.max.y < 0.25 || Math.min(wide, deep) < 0.09 || Math.max(wide, deep) * 2 > longest || wide * deep * 4 > 14) return;
  const cx = ((box.max.x + box.min.x) * sx) / 2;
  const cz = ((box.max.z + box.min.z) * sz) / 2;
  const cos = Math.cos(rotY);
  const sin = Math.sin(rotY);
  // Door casings, end walls with their doorway and arches only stand beside the way through: the one box around
  // their two sides would lay a black band over the floor you walk on. Nothing thin across that way gets a shadow.
  const across = Math.abs(cos) * wide + Math.abs(sin) * deep;
  const along = Math.abs(sin) * wide + Math.abs(cos) * deep;
  if (along < 0.6 && across > 0.8 && Math.abs(x + cx * cos + cz * sin) - across < 1.1) return;
  const soft = Math.min(0.62, 0.3 + Math.min(wide, deep) * 0.45);
  const ex = wide + soft;
  const ez = deep + soft;
  const place = (lx, lz) => [x + (cx + lx) * cos + (cz + lz) * sin, FLOOR_LIFT, z - (cx + lx) * sin + (cz + lz) * cos];
  const shape = [wide, deep, soft, 0.78];
  if (ground) { overFloor(sheets, ground, ex, ez, place, shape); return; }
  const locals = [[-ex, -ez], [ex, -ez], [ex, ez], [-ex, ez]];
  sheets.add(locals.map(([lx, lz]) => place(lx, lz)), locals, shape);
}

const solid = (part) => part.isMesh && !part.userData.isGlow && !part.material.transparent && part.geometry.type !== 'PlaneGeometry';
const onFloor = (y) => y > -0.2 && y < 0.2;
const bounds = (geometry) => { if (!geometry.boundingBox) geometry.computeBoundingBox(); return geometry.boundingBox; };

/** Finds everything that stands on the floor of a room and hands its foot on. */
function eachFoot(group, found) {
  const part = new THREE.Box3();
  const own = new THREE.Matrix4();
  for (const thing of group.children) {
    if (thing.userData.footShadow) continue; // a creature brings its shadow with it
    if (thing.children[0]?.userData.spots) { // many copies of the pieces of a set, see placeSetPieces
      const pieces = new Map();
      for (const copies of thing.children) {
        const { piece, spots, base } = copies.userData;
        if (!spots || !solid(copies)) continue;
        part.copy(bounds(copies.geometry)).applyMatrix4(base);
        if (!pieces.has(piece)) pieces.set(piece, { box: new THREE.Box3(), spots, low: Infinity });
        const entry = pieces.get(piece);
        entry.low = Math.min(entry.low, part.min.y);
        if (part.min.y < 0.2) entry.box.union(part);
      }
      pieces.forEach(({ box, spots, low }) => spots.forEach((spot) => { if (onFloor(low + (spot.y ?? 0))) found(box, spot); }));
      continue;
    }
    thing.updateWorldMatrix(true, true);
    const back = new THREE.Matrix4().copy(thing.matrixWorld).invert();
    const box = new THREE.Box3();
    let low = Infinity;
    thing.traverse((piece) => {
      if (!solid(piece) || piece.isInstancedMesh) return;
      part.copy(bounds(piece.geometry)).applyMatrix4(own.multiplyMatrices(back, piece.matrixWorld));
      low = Math.min(low, part.min.y);
      if (part.min.y < 0.2) box.union(part);
    });
    if (onFloor(low + thing.position.y)) found(box, { x: thing.position.x, z: thing.position.z, rotY: thing.rotation.y, sx: thing.scale.x, sz: thing.scale.z });
  }
}

/** A strip that is darkest along the line from `a` to `b` and fades towards `inward`. */
function strip(sheets, a, b, inward, reach, dark) {
  const off = (point) => point.map((value, i) => value + inward[i] * reach);
  sheets.add([a, b, off(b), off(a)], [[0, 0], [0, 0], [reach, 0], [reach, 0]], [0, 1000, reach, dark]);
}

/** Where walls meet the floor, the ceiling and each other, less light arrives. */
function cornersOf(sheets, { width, length, height, floor, ceiling }) {
  const half = width / 2;
  // The end walls have doorways in them, so on the floor only the side walls are darkened.
  const levels = [...(floor ? [[FLOOR_LIFT, 1.25, 0.72, false]] : []), ...(ceiling ? [[height - 0.015, 1.1, 0.6, true]] : [])];
  for (const [y, reach, dark, ends] of levels) {
    strip(sheets, [-half, y, 0], [-half, y, -length], [1, 0, 0], reach, dark);
    strip(sheets, [half, y, -length], [half, y, 0], [-1, 0, 0], reach, dark);
    if (!ends) continue;
    strip(sheets, [-half, y, -length], [half, y, -length], [0, 0, 1], reach, dark);
    strip(sheets, [half, y, 0], [-half, y, 0], [0, 0, -1], reach, dark);
  }
  for (const side of [-1, 1]) for (const [z, along] of [[0, -1], [-length, 1]]) {
    const x = side * (half - 0.012);
    strip(sheets, [x, 0, z], [x, height, z], [0, 0, along], 0.75, 0.55);
    strip(sheets, [side * half, 0, z + along * 0.012], [side * half, height, z + along * 0.012], [-side, 0, 0], 0.75, 0.55);
  }
}

function lampLight(sheets, { x, y, z, rotY }) {
  const [wide, high] = [1.25, 1.65];
  const sin = Math.sin(rotY);
  const cos = Math.cos(rotY);
  const locals = [[-wide, -high], [wide, -high], [wide, high], [-wide, high]];
  // Just in front of the pilaster the lamp hangs on.
  sheets.add(locals.map(([across, up]) => [x + sin * 0.025 + cos * across, y + 0.17 + up, z + cos * 0.025 - sin * across]), locals, [wide, high, 0, 0.85]);
}

/**
 * Gives a room that has just been built its shadows and lamp light. `walls`: a plain box of a room, whose corners can be
 * darkened. `floor`: false where nothing can lie on the floor, as in a flooded hall. `lamps`: the wall lamps of the floor plan.
 * For the big rooms from Blender (floorMap.js): `map` gets the floor darkened towards what stands on it, and where `drop` says
 * that water or a drop lies under your feet somewhere, the shadows are cut to the floor there is.
 */
export function shadeRoom(group, { width, length, height, walls = true, floor = true, ceiling = true, lamps = [], map = null, drop = false }) {
  const feet = new Sheets();
  const edges = new Sheets();
  const light = new Sheets();
  if (floor) eachFoot(group, (box, spot) => footprint(feet, box, spot, walls ? 4.5 : 8, drop ? map : null));
  if (walls) cornersOf(edges, { width, length, height, floor, ceiling });
  lamps.forEach((lamp) => lampLight(light, lamp));
  const meshes = [feet.mesh(contact), edges.mesh(corner), light.mesh(wash), map && cornerMesh(map)];
  if (meshes[2]) meshes[2].userData.lampWash = true; // goes out with the lamps, see entities/lamps.js
  for (const mesh of meshes) if (mesh) group.add(mesh);
}

const MOST = 24;
const at = new THREE.Vector3();
const still = new THREE.Quaternion();
const size = new THREE.Vector3();
const spot = new THREE.Matrix4();
let walkers = null;

function walkerSheet(count) {
  const sheets = new Sheets();
  const flat = [[-0.5, -0.5], [0.5, -0.5], [0.5, 0.5], [-0.5, 0.5]];
  sheets.add(flat.map(([x, z]) => [x, 0, z]), flat, [0.16, 0.16, 0.34, 0.8]);
  const mesh = new THREE.InstancedMesh(sheets.mesh(walking).geometry, walking, count);
  mesh.geometry.userData.shared = true;
  mesh.frustumCulled = false; // three.js r128 would judge all copies by the place of the first one
  mesh.renderOrder = -1;
  return mesh;
}

/** Puts a shadow under everybody who stands on the floor. Call once before each frame is drawn. */
export function updateContactShadows(scene) {
  walkers ??= walkerSheet(MOST);
  if (walkers.parent !== scene) scene.add(walkers);
  let count = 0;
  const place = (thing) => {
    const radius = thing.userData.footShadow;
    if (!radius || !thing.visible || count >= MOST) return;
    thing.getWorldPosition(at);
    if (!onFloor(at.y - 0.1)) return;
    at.y = Math.max(0, at.y) + 0.03;
    walkers.setMatrixAt(count++, spot.compose(at, still, size.set(radius * 2, 1, radius * 2)));
  };
  // Creatures hang in the scene itself, or one step down: in a group of their own or in their room.
  for (const top of scene.children) {
    if (!top.visible || top.isCamera) continue;
    place(top);
    for (const child of top.children) place(child);
  }
  walkers.count = count;
  if (count) walkers.instanceMatrix.needsUpdate = true;
}

/** One of each, for the warm-up on the title screen. */
export function shadeSamples() {
  const sheets = new Sheets();
  const flat = [[0, 0], [1, 0], [1, 1], [0, 1]];
  sheets.add(flat.map(([x, z]) => [x, 0, z]), flat, [0.1, 0.1, 0.2, 0.2]);
  const { geometry } = sheets.mesh(contact);
  const copies = walkerSheet(1);
  const near = geometry.clone();
  near.setAttribute('aNear', new THREE.Float32BufferAttribute([0, 0, 0, 0], 1));
  return [contact, corner, wash].map((material) => new THREE.Mesh(geometry, material)).concat(new THREE.Mesh(near, occlusion), copies);
}
