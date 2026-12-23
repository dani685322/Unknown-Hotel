// What you hold in your right hand, fixed to the camera. The hands and things come from blender/items.py.
import * as THREE from 'three';
import { copyPiece } from './hotelModels.js';
import { createHalo } from '../graphics/Glow.js';
import { tintGlow } from '../graphics/plainSurfaces.js';
import { approach, spring } from '../core/smoothing.js';
import { heldReceipt } from './receiptSlip.js';

/** Where the thing in the hand is (right, up, back, in metres from the eyes) and how it is turned. */
const PLACES = {
  lighter: { at: [0.3, -0.225, -0.56], turn: [0.05, 0.12, -0.05] },
  flashlight: { at: [0.31, -0.235, -0.56], turn: [0.03, 0.06, 0] },
  key: { at: [0.3, -0.19, -0.54], turn: [0.05, 0.1, 0] },
  lockpick: { at: [0.29, -0.185, -0.54], turn: [0.05, 0.15, 0] },
  vitamins: { at: [0.3, -0.215, -0.54], turn: [0.05, 0.1, 0] },
  crucifix: { at: [0.3, -0.26, -0.58], turn: [0, 0.12, 0] },
  receipt: { at: [0.29, -0.2, -0.54], turn: [0.05, 0.12, 0] },
};
/** The receipt has no hand of its own in items.glb: it borrows the room key's, without the key, its tag and the other brass. */
const BORROWS = { receipt: { hand: 'held_key', without: ['brass'] } };
const CHANGE_SECONDS = 0.3;
const LID_OPEN = 1.95;
const ease = (t) => t * t * (3 - 2 * t);

/** Light that thins out toward the wide end of the torch's beam. */
function beamTexture() {
  const canvas = document.createElement('canvas');
  canvas.width = 4;
  canvas.height = 64;
  const pen = canvas.getContext('2d');
  const fade = pen.createLinearGradient(0, 0, 0, 64);
  fade.addColorStop(0, '#ffffff');
  fade.addColorStop(0.35, '#777777');
  fade.addColorStop(1, '#000000');
  pen.fillStyle = fade;
  pen.fillRect(0, 0, 4, 64);
  return new THREE.CanvasTexture(canvas);
}

const beamMaterial = () => new THREE.MeshBasicMaterial({ color: 0xfff4d0, map: beamTexture(), transparent: true, opacity: 0.13, side: THREE.DoubleSide, depthWrite: false, blending: THREE.AdditiveBlending });
/** For the warm-up on the title screen: the torch's beam and the receipt have shaders of their own, which the first would otherwise build. */
export const heldSamples = () => [new THREE.Mesh(new THREE.PlaneGeometry(1, 1), beamMaterial()), heldReceipt()].filter(Boolean);

/** The oval tag of a room key, with the number of its door. */
function keyTag(number) {
  const canvas = document.createElement('canvas');
  canvas.width = 128;
  canvas.height = 88;
  const pen = canvas.getContext('2d');
  pen.fillStyle = '#2a1606';
  pen.font = '800 58px Cinzel, Georgia, serif';
  pen.textAlign = 'center';
  pen.textBaseline = 'middle';
  pen.fillText(number, 64, 47);
  return new THREE.Mesh(new THREE.PlaneGeometry(0.044, 0.03), new THREE.MeshBasicMaterial({ map: new THREE.CanvasTexture(canvas), transparent: true, depthWrite: false }));
}

export class HeldItems {
  constructor(camera) {
    this.root = new THREE.Group();
    camera.add(this.root);
    this.models = {};
    this.shown = null; // what is in the hand
    this.raised = 0; // 0 out of sight, 1 in front of you
    this.lid = 0;
    this.number = null;
    this.jolt = { at: 0, speed: 0 };
  }

  /** The hand dips when you use something, and comes back. */
  dip() {
    this.jolt.speed = -0.9;
  }

  /** Builds a thing the first time it is taken out. Until the models have loaded there is nothing to build. */
  model(id) {
    if (this.models[id] || !PLACES[id]) return this.models[id] ?? null;
    const borrowed = BORROWS[id];
    const piece = copyPiece(borrowed?.hand ?? `held_${id}`);
    if (!piece) return null;
    const holder = new THREE.Group();
    holder.add(piece);
    holder.position.set(...PLACES[id].at);
    holder.rotation.set(...PLACES[id].turn);
    holder.visible = false;
    piece.traverse((part) => {
      if (!part.isMesh) return;
      part.castShadow = false;
      part.frustumCulled = false;
      if (part.material.name.startsWith('glow')) return;
      // So close to the lens hardly any lamp of the room reaches it: a little warm light of its own keeps it readable.
      part.material = part.material.clone();
      part.material.userData = {};
      part.material.emissive.setRGB(1, 0.76, 0.5);
      part.material.emissiveIntensity = 0.34;
      tintGlow(part.material);
    });
    if (id === 'lighter') {
      const flame = piece.getObjectByName('flame');
      if (flame) { const halo = createHalo(0xffa23a, 0.34, 0.75); halo.position.y = 0.03; flame.add(halo); }
      holder.userData = { flame, lid: piece.getObjectByName('lid') };
    }
    if (id === 'flashlight') {
      const beam = new THREE.Mesh(new THREE.ConeGeometry(0.62, 3.6, 18, 1, true), beamMaterial());
      beam.rotation.x = Math.PI / 2;
      beam.position.z = -1.8;
      (piece.getObjectByName('beam') ?? piece).add(beam);
      const lens = piece.getObjectByName('lens');
      const glass = lens?.isMesh ? lens : lens?.children.find((part) => part.isMesh);
      if (glass) { glass.material = glass.material.clone(); glass.material.userData = {}; }
      holder.userData = { beam, glass };
    }
    if (id === 'key') holder.userData = { tag: piece.getObjectByName('tag') };
    if (borrowed) piece.traverse((part) => { if (part.isMesh && borrowed.without.includes(part.material.name)) part.visible = false; });
    if (id === 'receipt') {
      const slip = heldReceipt();
      if (slip) { slip.position.set(-0.03, 0.045, 0.004); slip.rotation.z = 0.22; piece.add(slip); }
    }
    this.root.add(holder);
    this.models[id] = holder;
    return holder;
  }

  /** Writes the door's number on the tag of the key. */
  writeTag(holder, item) {
    const number = /\d+/.exec(item.name ?? '')?.[0] ?? ''; // as it stands on the door
    if (number === this.number || !holder.userData.tag) return;
    this.number = number;
    if (this.label) { this.label.parent?.remove(this.label); this.label.geometry.dispose(); this.label.material.map.dispose(); this.label.material.dispose(); }
    this.label = number ? keyTag(number) : null;
    if (!this.label) return;
    const { tag } = holder.userData;
    tag.updateWorldMatrix(true, true);
    const size = new THREE.Box3();
    tag.traverse((part) => { if (part.isMesh) { part.geometry.computeBoundingBox(); size.union(part.geometry.boundingBox); } });
    if (!size.isEmpty()) this.label.position.set((size.min.x + size.max.x) / 2, (size.min.y + size.max.y) / 2 - 0.002, size.max.z + 0.001);
    tag.add(this.label);
  }

  /** One frame. `sway` moves the hand with your steps and lets it lag behind your turns (see core/cameraFeel.js). */
  update(item, lightOn, busy, time, dt, sway) {
    const wanted = busy || !item || !PLACES[item.id] ? null : item.id;
    if (this.shown !== wanted) { // down with the old thing first, then up with the new one
      this.raised = Math.max(0, this.raised - dt / (CHANGE_SECONDS * 0.6));
      if (this.raised === 0) this.shown = wanted;
    } else if (wanted) this.raised = Math.min(1, this.raised + dt / CHANGE_SECONDS);
    const holder = this.shown ? this.model(this.shown) : null;
    Object.values(this.models).forEach((model) => { model.visible = model === holder; });
    spring(this.jolt, 0, dt, 16, 0.7); // settles after you have used something
    if (!holder) return;
    const down = 1 - ease(this.raised);
    this.root.position.set((sway?.handX ?? 0) + down * 0.05, (sway?.handY ?? 0) - down * 0.36 + this.jolt.at, 0);
    this.root.rotation.set(down * -0.5 + this.jolt.at * 2.5, (sway?.handX ?? 0) * 0.9, (sway?.handX ?? 0) * -0.7);
    const burning = lightOn && item?.id === this.shown && item.charges > 0;
    const { flame, lid, beam, glass } = holder.userData;
    if (this.shown === 'lighter') {
      this.lid = approach(this.lid, burning ? 1 : 0, dt, 16);
      if (lid) lid.rotation.z = LID_OPEN * this.lid;
      if (flame) {
        flame.visible = burning && this.lid > 0.6;
        const flicker = 0.92 + Math.sin(time * 26) * 0.1 + Math.cos(time * 41) * 0.06;
        flame.scale.set(1.02 - (flicker - 0.92) * 0.4, flicker, 1);
        flame.rotation.z = Math.sin(time * 9.3) * 0.04 - (sway?.handX ?? 0) * 5; // it leans back when you turn
      }
    } else if (this.shown === 'flashlight') {
      beam.visible = burning;
      if (glass) glass.material.emissiveIntensity = burning ? 2.2 : 0.04;
    } else if (this.shown === 'key' && item) this.writeTag(holder, item);
  }
}
