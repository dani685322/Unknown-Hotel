// Three.js r128 rebuilds the shader of every lit material whenever the number of lights in the scene changes,
// which froze the game for about a second at each new door. So the scene always holds the same few real lights,
// and rooms, monsters and players only describe the light they want with a RoomLight. Each frame the real lights
// are lent to the descriptions that matter most from where the player stands.
import * as THREE from 'three';
import { ShadowWatch } from './shadowWatch.js';

/** Takes the same arguments as THREE.PointLight, but costs nothing until the pool lends it a real light. */
export class RoomLight extends THREE.Object3D {
  constructor(color = 0xffffff, intensity = 1, distance = 0, decay = 1) {
    super();
    this.isRoomLight = true;
    this.color = new THREE.Color(color);
    this.intensity = intensity;
    this.distance = distance;
    this.decay = decay;
    this.wantsShadow = false;
    this.priority = 1; // monsters go before lamps when there are not enough real lights
  }
}

const FADE_PER_SECOND = 6;
/** A lamp that has a real light keeps it until another is this much stronger: two equal ones that waver would else swap several times a second. */
const HOLDS = 1.2;
const position = new THREE.Vector3();

export class LightPool {
  /** `size` counts every point light, including the one that can cast shadows. */
  constructor(scene, size = 7) {
    this.scene = scene;
    this.slots = Array.from({ length: size }, (_, index) => {
      const light = new THREE.PointLight(0xffffff, 0, 10, 1);
      if (index === 0) {
        light.castShadow = true;
        light.shadow.mapSize.set(512, 512);
      }
      scene.add(light);
      return { light, source: null, level: 0, casts: index === 0 };
    });
    this.moon = new THREE.DirectionalLight(0x8bb8ff, 0);
    scene.add(this.moon, this.moon.target);
    this.sources = [];
    this.budget = size;
    this.softLamps = true; // lamps with a `soft` look (graphics/lampFeel.js) show it; not on the 'lowest' preset
    this.casting = true; // whether shadows are drawn at all
    this.casters = [];
    this.watches = [new ShadowWatch(this.slots[0].light)];
  }

  /** Another light with shadows (the flashlight), to be redrawn by the same rules. */
  watch(light) {
    this.watches.push(new ShadowWatch(light));
  }

  /** How many lights may be on at once. Each one costs time for every pixel. Returns whether anything changed. */
  setBudget(count) {
    let changed = false;
    this.slots.forEach((slot, index) => {
      const visible = index < count;
      changed ||= slot.light.visible !== visible;
      slot.light.visible = visible;
      if (!visible) slot.source = null;
    });
    this.budget = count;
    return changed;
  }

  /** Moonlight for the courtyard, or null for rooms with a roof. */
  setMoon(room) {
    this.moon.intensity = room ? 0.85 : 0;
    if (!room) return;
    const middle = room.origin.z - room.length / 2;
    this.moon.position.set(6, 12, middle + 4);
    this.moon.target.position.set(0, 0, middle);
  }

  /** Gives every light its place at once, for a new room, where a fade would look like the power coming on. */
  snap() {
    this.slots.forEach((slot) => { slot.source = null; });
    this.snapNext = true;
  }

  collect(object) {
    if (!object.visible) return;
    if (object.isRoomLight) {
      if (!(object.intensity > 0)) return; // also when it is not a number
      object.getWorldPosition(position);
      const away = position.distanceTo(this.viewer);
      object.score = (object.priority * object.intensity) / (1 + Math.max(0, away - object.distance * 0.5) * 0.35);
      this.sources.push(object);
      return;
    }
    if (object.castShadow && object.isMesh && this.casting) this.casters.push(object);
    const { children } = object;
    for (let i = 0; i < children.length; i++) this.collect(children[i]);
  }

  update(viewer, dt) {
    this.viewer = viewer;
    this.sources.length = 0;
    this.casters.length = 0;
    this.collect(this.scene);
    const [front] = this.slots;
    let caster = this.sources.filter((source) => source.wantsShadow).sort((a, b) => b.score - a.score)[0] ?? null;
    // The lamp with the shadows stays the same until another is clearly nearer: flickering alone must not make them swap.
    if (caster && front.source !== caster && this.sources.includes(front.source) && front.source.wantsShadow && caster.score < front.source.score * 2) caster = front.source;
    for (const { source, leaving } of this.slots) if (source && !leaving) source.score *= HOLDS;
    const wanted = new Set(this.sources.filter((source) => source !== caster).sort((a, b) => b.score - a.score).slice(0, this.budget - 1));
    if (caster) wanted.add(caster);
    const present = new Set(this.sources);
    const taken = new Set();
    for (const slot of this.slots) {
      if (slot.source && !present.has(slot.source)) { slot.source = null; slot.level = 0; }
    }
    if (front.source !== caster) { // the new one may be burning in another slot already: then both change places
      const other = this.slots.find((slot) => slot !== front && slot.source && slot.source === caster);
      if (other) [front.source, front.level, other.source, other.level] = [other.source, other.level, front.source, front.level];
      else { front.source = null; front.level = 0; }
    }
    for (const slot of this.slots) if (slot.source) taken.add(slot.source);
    const waiting = [...wanted].filter((source) => !taken.has(source));
    const step = this.snapNext ? 1 : Math.min(1, dt * FADE_PER_SECOND);
    this.snapNext = false;
    for (const slot of this.slots.slice(0, this.budget)) {
      const { light } = slot;
      slot.leaving = Boolean(slot.source && !wanted.has(slot.source)); // from now on it has no head start
      if (slot.leaving) {
        slot.level -= step;
        if (slot.level <= 0) slot.source = null;
      } else if (slot.source) slot.level = Math.min(1, slot.level + step);
      if (!slot.source) {
        const next = waiting.findIndex((source) => (source === caster) === slot.casts);
        if (next >= 0) {
          [slot.source] = waiting.splice(next, 1);
          slot.level = step;
        }
      }
      const { source } = slot;
      const soft = this.softLamps ? source?.soft : undefined;
      light.intensity = source ? source.intensity * (soft?.strength ?? 1) * Math.max(0, slot.level) : 0;
      if (source) {
        source.getWorldPosition(light.position);
        light.color.copy(soft?.color ?? source.color);
        light.distance = source.distance;
        light.decay = soft?.decay ?? source.decay;
      }
    }
    if (this.casting) for (const watch of this.watches) watch.update(this.casters); // six views for a lamp, so only when needed
  }

  /** The real light currently showing a description, if any. */
  lightFor(source) {
    return this.slots.find((slot) => slot.source === source)?.light ?? null;
  }
}
