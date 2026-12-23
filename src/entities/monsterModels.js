// 3D creatures modelled and animated in Blender (see blender/ for the scripts that build them).
// Each .glb is loaded once. Every spawn is a light copy that shares geometry and materials with the original.
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { patiently } from '../props/patiently.js';
import { footRadius } from '../graphics/contactShade.js';
import { stepFades } from './clipFades.js';

const FILES = {
  rush: new URL('../assets/creatures/rosace.glb', import.meta.url).href,
  ambush: new URL('../assets/creatures/girandole.glb', import.meta.url).href,
  screech: new URL('../assets/creatures/latchling.glb', import.meta.url).href,
  eyes: new URL('../assets/creatures/eyes.glb', import.meta.url).href,
  figure: new URL('../assets/creatures/figure.glb', import.meta.url).href,
  seek: new URL('../assets/creatures/latchkey.glb', import.meta.url).href,
  explorer: new URL('../assets/creatures/explorer.glb', import.meta.url).href,
  porter: new URL('../assets/creatures/porter.glb', import.meta.url).href,
  linen: new URL('../assets/creatures/linen.glb', import.meta.url).href,
  sitter: new URL('../assets/creatures/sitter.glb', import.meta.url).href,
  sitterFrame: new URL('../assets/creatures/sitter_frame.glb', import.meta.url).href,
  concierge: new URL('../assets/creatures/concierge.glb', import.meta.url).href,
  creeper: new URL('../assets/creatures/creeper.glb', import.meta.url).href,
  occupied: new URL('../assets/creatures/occupied.glb', import.meta.url).href,
  watcher: new URL('../assets/creatures/watcher.glb', import.meta.url).href,
  keeper: new URL('../assets/creatures/keeper.glb', import.meta.url).href,
  timothy: new URL('../assets/creatures/timothy.glb', import.meta.url).href,
  dupe: new URL('../assets/creatures/dupe.glb', import.meta.url).href,
  hide: new URL('../assets/creatures/hide.glb', import.meta.url).href,
  gloam: new URL('../assets/creatures/gloam.glb', import.meta.url).href,
};
/** Who lives in the Cellars. Loaded together with their rooms. */
const CELLAR_FILES = {
  clatter: new URL('../assets/creatures/clatter.glb', import.meta.url).href,
  stoker: new URL('../assets/creatures/stoker.glb', import.meta.url).href,
  drip: new URL('../assets/creatures/drip.glb', import.meta.url).href,
};
/** Metres covered by one cycle of each walking clip, so feet keep pace with the ground at any speed. */
const STRIDE = { prowl: 4.6, charge: 4.0, run: 4.3, reach: 4.3, walk: 1.9, sneak: 1.9, crawl: 3.52 };
/** Where a creature's legs are shorter than that: the players' avatar (a run also has a moment in the air). */
const OWN_STRIDE = { explorer: { run: 2.8, walk: 1.45, sneak: 1.6 } };
/** The last clip of a beaten monster, and how long it takes in seconds. The Figure gets up again afterwards. */
export const SEND_OFF = {
  rush: { clip: 'banish', seconds: 1.0 }, ambush: { clip: 'banish', seconds: 1.0 }, eyes: { clip: 'banish', seconds: 1.1 },
  screech: { clip: 'flee', seconds: 0.55 }, seek: { clip: 'banish', seconds: 1.2 }, figure: { clip: 'banish', seconds: 2.4 },
  porter: { clip: 'banish', seconds: 1.2 }, linen: { clip: 'banish', seconds: 1.3 }, sitter: { clip: 'banish', seconds: 1.3 },
  concierge: { clip: 'turn', seconds: 0.7 },
  clatter: { clip: 'banish', seconds: 1.0 }, stoker: { clip: 'banish', seconds: 2.4 },
};
const loaded = new Map();
const loading = new Map(); // floor → promise

/** Loads every model once. A model that fails to load is replaced by a plain dark shape, never by nothing. Tells whether all have arrived; if not, the next call asks again. */
export function loadMonsterModels(level = 1) {
  const files = Object.entries(level === 2 ? CELLAR_FILES : FILES);
  if (!loading.has(level)) loading.set(level, Promise.all(files.filter(([name]) => !loaded.has(name)).map(async ([name, url]) => {
    try {
      const { scene, animations } = await patiently(() => new GLTFLoader().loadAsync(url));
      scene.traverse((part) => {
        if (!part.isMesh) return;
        part.castShadow = !part.material.name.startsWith('glow');
        part.geometry.userData.shared = true;
        part.material.userData.shared = true;
        // glTF stores glow up to 1; the hotel's bloom needs a little more to catch it.
        if (part.material.name.startsWith('glow')) part.material.emissiveIntensity = name === 'eyes' ? 1.4 : 2.4;
      });
      loaded.set(name, { scene, animations });
    } catch (error) {
      console.error(`The ${name} model could not be loaded:`, error);
    }
  })).then(() => {
    const complete = files.every(([name]) => loaded.has(name));
    if (!complete) loading.delete(level);
    return complete;
  }));
  return loading.get(level);
}

function standIn() {
  const group = new THREE.Group();
  group.add(new THREE.Mesh(new THREE.SphereGeometry(0.6, 16, 12), new THREE.MeshStandardMaterial({ color: 0x14080a, emissive: 0x400808, roughness: 0.5 })));
  return { scene: group, animations: [] };
}

const toward = new THREE.Vector3();
const facing = new THREE.Quaternion();
const upright = new THREE.Matrix4();
const origin = new THREE.Vector3();
const up = new THREE.Vector3(0, 1, 0);

class Creature {
  constructor(name, recolor) {
    const { scene, animations } = loaded.get(name) ?? standIn();
    this.mesh = scene.clone(true);
    this.mesh.userData.footShadow = footRadius(name);
    this.clips = animations;
    this.mixer = new THREE.AnimationMixer(this.mesh);
    this.current = null;
    this.fading = new Set(); // every clip that is heard at all: the one playing and those on their way out
    this.fadeSeconds = 0.18;
    this.stride = OWN_STRIDE[name] ? { ...STRIDE, ...OWN_STRIDE[name] } : STRIDE;
    this.eyes = [];
    const own = new Map();
    this.mesh.traverse((part) => {
      if (/^eye_\d+$/.test(part.name) && !part.isMesh) this.eyes.push(part);
      const color = part.isMesh ? recolor[part.material.name] : undefined;
      if (color === undefined) return;
      if (!own.has(part.material)) { // a colour of its own must not repaint every other copy
        const material = part.material.clone();
        material.userData = {};
        material.color.setHex(color).convertSRGBToLinear();
        own.set(part.material, material);
      }
      part.material = own.get(part.material);
    });
  }

  /** Blends into a clip. `next` plays a clip once and then goes on with another. */
  play(clip, { fade = 0.18, next = null } = {}) {
    if (this.current?.getClip().name === clip) return;
    const found = THREE.AnimationClip.findByName(this.clips, clip);
    if (!found) return;
    const action = this.mixer.clipAction(found);
    const once = next !== null;
    const heard = this.fading.has(action) ? action.weight : null; // still on its way out: take it up from there
    if (heard === null || once) action.reset();
    action.paused = false;
    action.enabled = true;
    action.setLoop(once ? THREE.LoopOnce : THREE.LoopRepeat, once ? 1 : Infinity);
    action.clampWhenFinished = true;
    const before = this.current?.getClip();
    if (this.stride[clip] && this.stride[before?.name]) action.time = (this.current.time / before.duration) * found.duration; // stay in step
    if (!this.current || !fade) {
      this.fading.forEach((other) => { if (other !== action) other.stop(); });
      this.fading.clear();
    }
    action.setEffectiveWeight(!this.current || !fade ? 1 : heard ?? 0);
    this.fadeSeconds = fade;
    this.fading.add(action);
    action.play();
    this.current = action;
    if (!next) return;
    const go = (event) => {
      if (event.action !== action) return;
      this.mixer.removeEventListener('finished', go);
      if (this.current === action) this.play(next, { fade: 0.12 });
    };
    this.mixer.addEventListener('finished', go);
  }

  /** Moves the animation on. Give `metresPerSecond` for walking clips, to match the steps to the speed. */
  update(dt, metresPerSecond = null) {
    const clip = this.current?.getClip();
    const pace = clip && metresPerSecond !== null && this.stride[clip.name] ? (metresPerSecond * clip.duration) / this.stride[clip.name] : 1;
    if (this.current) stepFades(this.fading, this.current, dt, this.fadeSeconds); // in real time, however fast the legs go
    this.mixer.update(dt * Math.min(2.2, Math.max(0.35, pace)));
  }

  /** Turns every eyeball to stare at a point, each a moment late and at its own pace. */
  stareAt(target, time) {
    const frames = Math.min(6, Math.max(0, time - (this.staredAt ?? time - 1 / 60)) * 60); // frames of a sixtieth
    this.staredAt = time;
    this.eyes.forEach((eye, i) => {
      eye.parent.worldToLocal(toward.copy(target)).sub(eye.position).normalize();
      toward.x += Math.sin(time * (5 + i) + i * 2) * 0.03;
      facing.setFromRotationMatrix(upright.lookAt(toward, origin, up));
      eye.quaternion.slerp(facing, 1 - (1 - 0.12 - (i % 3) * 0.05) ** frames);
    });
  }
}

/** A new copy of a creature. `recolor` maps a material name to a colour for this copy only. */
export const createCreature = (name, recolor = {}) => new Creature(name, recolor);

/** Everything the graphics card must know about, for the warm-up on the title screen. */
export const creatureSamples = () => [...loaded.keys()].map((name) => createCreature(name).mesh);
