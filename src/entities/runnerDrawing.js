// What is painted for the Runner: the carpet that lies down the middle of its hall, in the red and gold of blender/runner.py, with a fringe at both
// ends and small gold tassels along both edges. One picture, one material and one strand and tassel are shared by every Runner; the plane of each hall
// is its own and goes with its room. Its fringe and tassels hide by their count, never by `visible`: the game's culling of rooms sets that.
import * as THREE from 'three';
import { weave } from '../graphics/weave.js';

const HALF = 0.95; // half the width of the carpet
const PERIOD = 0.4; // metres of its length after which the pattern repeats
const TOOTH = 0.04; // one tooth of its dog-tooth border
const STEP = 0.1; // one row of its plane
const GAP = 0.2; // between two tassels
const TAIL = 2; // metres at the far end that stir
const STRANDS = 58; // of the fringe at each end, as on the roll
/** Just below the tongue of the roll (0.016 high), which lies over its end. */
export const CARPET_Y = 0.012;

const [RED, WINE, GOLD, OLDGOLD, CREAM, INK] = ['#b3202a', '#5a0d18', '#e3a93a', '#8a5a1c', '#f0dcae', '#22080c'];

/** The pattern from the middle to the edge, as runner.py weaves it: [where it ends, colour]. q: 1 in the middle of a lozenge, 0 between two. */
function bands(q, tooth) {
  const loz = (o) => Math.max(0, 0.44 * (q - o));
  const side = (o) => 0.62 - Math.max(0, 0.34 * (1 - q - o));
  return [[loz(0.74), CREAM], [loz(0.56), WINE], [loz(0.36), GOLD], [loz(0.28), INK], [loz(0.1), RED], [Math.max(loz(0.1), loz(0.06)), GOLD], [side(0.42), RED], [side(0.56), GOLD],
    [0.62, WINE], [0.638, GOLD], [0.71 - 0.052 * tooth, INK], [0.71 + 0.052 * tooth, GOLD], [0.782, INK], [0.8, GOLD], [0.9, RED], [HALF, OLDGOLD]];
}

function paint() {
  const [wide, high] = [512, 128];
  const canvas = document.createElement('canvas');
  canvas.width = wide; canvas.height = high;
  const pen = canvas.getContext('2d');
  for (let j = 0; j < high; j++) {
    const s = ((j + 0.5) / high) * PERIOD;
    const rows = bands(1 - Math.abs(((s / PERIOD) % 1) - 0.5) * 2, Math.round(s / TOOTH) % 2);
    let [from, last] = [0, null]; // runs of one colour across this row
    for (let i = 0; i <= wide; i++) {
      const x = Math.abs(((i + 0.5) / wide) * HALF * 2 - HALF);
      const colour = i < wide ? (rows.find(([end]) => end >= x)?.[1] ?? OLDGOLD) : null;
      if (colour === last) continue;
      if (last) { pen.fillStyle = last; pen.fillRect(from, j, i - from, 1); }
      [from, last] = [i, colour];
    }
  }
  // worn pale in the middle, where a hundred years of guests have walked
  const wear = pen.createLinearGradient(0, 0, wide, 0);
  wear.addColorStop(0.2, 'rgba(124,106,90,0)'); wear.addColorStop(0.5, 'rgba(124,106,90,0.3)'); wear.addColorStop(0.8, 'rgba(124,106,90,0)');
  pen.fillStyle = wear; pen.fillRect(0, 0, wide, high);
  let seed = 7;
  const random = () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647; };
  for (let i = 0; i < 2600; i++) { pen.fillStyle = random() > 0.6 ? 'rgba(255,220,180,0.06)' : 'rgba(10,3,5,0.22)'; pen.fillRect(Math.floor(random() * wide), Math.floor(random() * high), 2, 2); }
  weave({ color: pen }, 'carpet');
  const map = new THREE.CanvasTexture(canvas);
  map.wrapT = THREE.RepeatWrapping;
  map.anisotropy = 8;
  map.encoding = THREE.sRGBEncoding;
  return map;
}

const shared = (thing) => { thing.userData.shared = true; return thing; };
const once = (make) => { let made = null; return () => (made ??= make()); };
const carpetMaterial = once(() => shared(new THREE.MeshStandardMaterial({ map: paint(), vertexColors: true, roughness: 0.96, metalness: 0.02 })));
const goldMaterial = once(() => shared(new THREE.MeshStandardMaterial({ color: new THREE.Color(0xd39a32).convertSRGBToLinear(), roughness: 0.55, metalness: 0.3 })));
const strandShape = once(() => { const box = new THREE.BoxGeometry(0.007, 0.003, 1); box.translate(0, 0, 0.5); return shared(box); }); // as long as it is scaled, toward +z
const tasselShape = once(() => {
  const lathe = new THREE.LatheGeometry([[0.0022, 0], [0.0052, 0.013], [0.0028, 0.02], [0.0076, 0.064], [0.0001, 0.05]].map(([r, y]) => new THREE.Vector2(r, y)), 4);
  lathe.rotateZ(-Math.PI / 2); // lying on the floor, toward +x
  lathe.scale(1, 0.6, 1.9); // flat and spread
  return shared(lathe);
});

const spot = new THREE.Matrix4();
const turn = new THREE.Quaternion();
const UP = new THREE.Vector3(0, 1, 0);
const place = new THREE.Vector3();
const size = new THREE.Vector3();
const set = (mesh, i, x, y, z, yaw, long = 1) => mesh.setMatrixAt(i, spot.compose(place.set(x, y, z), turn.setFromAxisAngle(UP, yaw), size.set(1, 1, long)));

function instanced(geometry, count) {
  const mesh = new THREE.InstancedMesh(geometry, goldMaterial(), Math.max(1, count));
  mesh.count = count;
  mesh.frustumCulled = false; // three.js r128 would judge all copies by the place of the first one
  return mesh;
}

/**
 * The carpet of one hall, in the room's own measure (z counts from `originZ`, the room's start). `near` and `far` are its ends in the world,
 * `y` how high it lies. Returns { group, show(start), stir(phase, height) }.
 */
export function createCarpet({ near, far }, originZ, y = CARPET_Y) {
  const [top, end] = [near - originZ, far - originZ];
  const rows = Math.max(1, Math.ceil((top - end) / STEP - 1e-6));
  const zOf = (i) => Math.max(end, top - i * STEP);
  const position = [];
  const normal = [];
  const uv = [];
  const colour = [];
  const index = [];
  for (let i = 0; i <= rows; i++) {
    const z = zOf(i);
    const worn = 0.9 + 0.07 * Math.sin(z * 1.7) + 0.03 * Math.sin(z * 4.9 + 1); // a little darker here and there
    for (const x of [-HALF, HALF]) {
      position.push(x, y, z);
      normal.push(0, 1, 0);
      uv.push(x < 0 ? 0 : 1, (top - z) / PERIOD);
      colour.push(worn, worn, worn);
    }
    if (i < rows) { const a = i * 2; index.push(a, a + 1, a + 3, a, a + 3, a + 2); }
  }
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(position, 3));
  geometry.setAttribute('normal', new THREE.Float32BufferAttribute(normal, 3));
  geometry.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  geometry.setAttribute('color', new THREE.Float32BufferAttribute(colour, 3));
  geometry.setIndex(index);
  const flat = new THREE.Mesh(geometry, carpetMaterial());
  flat.receiveShadow = true;

  let seed = 3;
  const random = () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647; };
  const strands = Array.from({ length: STRANDS }, (_, k) => ({ x: -HALF + 0.012 + (k / (STRANDS - 1)) * (HALF * 2 - 0.024), yaw: (random() - 0.5) * 0.5 + 0.1 * Math.sin(k * 0.7), long: 0.062 + random() * 0.033 }));
  const [nearFringe, farFringe] = [instanced(strandShape(), STRANDS), instanced(strandShape(), STRANDS)];
  strands.forEach(({ x, yaw, long }, k) => {
    set(nearFringe, k, x, y + 0.002, top - 0.004, yaw, long);
    set(farFringe, k, x, y + 0.002, end + 0.004, Math.PI + yaw, long);
  });
  // tassels along both edges, two for every place, counted from the near end: so the roll takes them in order
  const pairs = [];
  for (let z = top - GAP / 2; z >= end; z -= GAP) pairs.push({ z, turns: [(random() - 0.5) * 0.56, (random() - 0.5) * 0.56] });
  const tassels = instanced(tasselShape(), pairs.length * 2);
  const hang = (i, lift = 0) => {
    const { z, turns } = pairs[i];
    set(tassels, i * 2, -HALF + 0.002, y + 0.004 + lift, z, Math.PI + turns[0]);
    set(tassels, i * 2 + 1, HALF - 0.002, y + 0.004 + lift, z, turns[1]);
  };
  pairs.forEach((_, i) => hang(i));
  const group = new THREE.Group();
  group.add(flat, nearFringe, farFringe, tassels);

  let stirring = false;
  const at = geometry.attributes.position;
  return {
    group,
    /** The flat part that lies from `start` (in the world) to the near end: what the roll has not taken. */
    show(start) {
      const local = start - originZ;
      const count = local >= top ? 0 : Math.min(rows, Math.ceil((top - local) / STEP - 1e-6));
      geometry.setDrawRange(0, count * 6);
      nearFringe.count = count ? STRANDS : 0;
      farFringe.count = local <= end + 0.01 ? STRANDS : 0;
      let shown = 0;
      while (shown < pairs.length && pairs[shown].z >= local) shown++;
      tassels.count = shown * 2;
    },
    /** Stirs its far end: `phase` in radians moves the ripples, `height` how high they lift (0 lays it flat again). */
    stir(phase, height) {
      if (!(height > 0) && !stirring) return;
      stirring = height > 0;
      const lift = (d) => (height > 0 ? height * (1 - d / TAIL) * Math.max(0, Math.sin(phase - d * 6)) : 0);
      for (let i = rows; i >= 0 && zOf(i) - end <= TAIL; i--) {
        const d = zOf(i) - end;
        at.setY(i * 2, y + lift(d));
        at.setY(i * 2 + 1, y + lift(d));
      }
      at.needsUpdate = true;
      strands.forEach(({ x, yaw, long }, k) => set(farFringe, k, x, y + 0.002 + lift(0) * (0.8 + 0.2 * Math.sin(k)), end + 0.004, Math.PI + yaw, long));
      farFringe.instanceMatrix.needsUpdate = true;
      for (let i = pairs.length - 1; i >= 0 && pairs[i].z - end <= TAIL; i--) hang(i, lift(pairs[i].z - end));
      tassels.instanceMatrix.needsUpdate = true;
    },
  };
}

/** One of each, for the warm-up on the title screen. */
export function runnerSamples() {
  if (typeof document === 'undefined') return [];
  const carpet = createCarpet({ near: 0, far: -0.4 }, 0);
  return carpet.group.children;
}
