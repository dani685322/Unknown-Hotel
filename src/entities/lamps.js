// Lamps that burst when something charges past them. Added to the game's class.
import * as THREE from 'three';
import { lampsOut } from '../data/houseRules.js';

const SHARDS = 26;
const SHARD_SECONDS = 1.1;
let shardMaterial = null;

/** Which lamps lie between two places on the way of a charge. Pure, so it can be tested. */
export const lampsPassed = (lamps, from, to) => lamps.filter(({ z }) => z <= Math.max(from, to) && z > Math.min(from, to));

/** Everything that burns or glows in a lamp, by the name of its material. Moon, sky, rain and eyes stay as they are. */
const BURNS = /^(lampGlow|glow-(lamp|flame|shade|bulb|warm|dim|fire))$/;
let coldGlass = null;

export const lampMethods = {
  /** House rule "Lights Out": every lamp of a room is cold, with its glow and the lights that hang on nothing. */
  blowOut(room) {
    coldGlass ??= Object.assign(new THREE.MeshStandardMaterial({ color: 0x2b2620, roughness: 0.5 }), { name: 'cold-glass' });
    coldGlass.userData.shared = true;
    room.roomLights.forEach((entry) => { entry.dim = 0; });
    const hung = new Set(room.roomLights.map((entry) => entry.light));
    const cold = [];
    room.group.traverse((part) => {
      if (part.isMesh && BURNS.test(part.material.name ?? '')) part.material = coldGlass;
      else if (part.userData.lampWash) part.visible = false; // the light on the wallpaper
      else if (part.isSprite && part.userData.isGlow) cold.push(part);
      else if (part.isRoomLight && part.userData.nook && !hung.has(part)) part.intensity = 0;
    });
    cold.forEach((halo) => halo.parent.remove(halo));
  },

  /** Called while Rush or Ambush moves from one z to another. Only lamps with flames of their own can break. */
  breakLamps(from, to) {
    for (const room of this.activeRooms ?? []) {
      const lamps = room.roomLights.filter((entry) => !entry.dead && entry.breaks).map((entry) => ({ entry, z: room.origin.z + entry.group.position.z }));
      lampsPassed(lamps, from, to).forEach(({ entry }) => {
        entry.dead = true;
        entry.dim = lampsOut(this.difficulty?.rules, room.roomType) ? 0 : 1.6; // one last flare, then it fades out by itself
        entry.group.traverse((part) => { if (part.isMesh && part.material.name?.startsWith('glow')) part.visible = false; });
        const { x, y, z } = entry.group.position;
        this.burstGlass(room, { x, y: Math.max(y, 3.9), z }); // some lamps are modelled where they hang and stand at 0
        this.sound.playGlass?.();
      });
    }
  },

  burstGlass(room, at) {
    const points = new Float32Array(SHARDS * 3);
    const speeds = Array.from({ length: SHARDS }, (_, i) => {
      const angle = Math.random() * Math.PI * 2;
      const out = 0.6 + Math.random() * 2.2;
      points.set([at.x, at.y - 0.6 - Math.random() * 0.4, at.z], i * 3);
      return [Math.cos(angle) * out, 0.6 + Math.random() * 2.2, Math.sin(angle) * out];
    });
    const geometry = new THREE.BufferGeometry();
    geometry.setAttribute('position', new THREE.BufferAttribute(points, 3));
    shardMaterial ??= new THREE.PointsMaterial({ color: 0xffe2a8, size: 0.055, transparent: true, opacity: 0.9 });
    const shards = new THREE.Points(geometry, shardMaterial);
    shards.frustumCulled = false;
    room.group.add(shards);
    (this.flyingGlass ??= []).push({ shards, speeds, left: SHARD_SECONDS });
  },

  updateGlass(dt) {
    if (!this.flyingGlass?.length) return;
    this.flyingGlass = this.flyingGlass.filter((burst) => {
      burst.left -= dt;
      if (burst.left <= 0) { burst.shards.parent?.remove(burst.shards); burst.shards.geometry.dispose(); return false; }
      const { position } = burst.shards.geometry.attributes;
      burst.speeds.forEach((speed, i) => {
        speed[1] -= 9.8 * dt;
        const y = position.getY(i) + speed[1] * dt;
        if (y < 0.03) { position.setY(i, 0.03); speed[0] *= 0.6; speed[2] *= 0.6; speed[1] = 0; } else position.setY(i, y);
        position.setX(i, position.getX(i) + speed[0] * dt);
        position.setZ(i, position.getZ(i) + speed[2] * dt);
      });
      position.needsUpdate = true;
      return true;
    });
  },
};
