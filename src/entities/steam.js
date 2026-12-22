// Leaking steam pipes in the Cellars. The rules are in steamRules.js. Every player has their own. Added to the game's class.
import * as THREE from 'three';
import { createSeededRng } from '../world/legacyRoomGeneration.js';
import { STEAM, steamAt, steamBurns, steamSpots } from './steamRules.js';

const PUFFS = 15;
let puffPicture = null;

/** A soft ragged cloud, drawn once. */
function puffTexture() {
  if (puffPicture) return puffPicture;
  const size = 128;
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = size;
  const pen = canvas.getContext('2d');
  for (let i = 0; i < 14; i++) {
    const angle = (i / 14) * Math.PI * 2;
    const [x, y, r] = [size / 2 + Math.cos(angle) * 17 * (i % 3), size / 2 + Math.sin(angle) * 17 * (i % 3), 22 + (i % 4) * 5];
    const cloud = pen.createRadialGradient(x, y, 0, x, y, r);
    cloud.addColorStop(0, 'rgba(255,255,255,0.2)');
    cloud.addColorStop(1, 'rgba(255,255,255,0)');
    pen.fillStyle = cloud;
    pen.fillRect(0, 0, size, size);
  }
  puffPicture = new THREE.CanvasTexture(canvas);
  return puffPicture;
}

export const steamMethods = {
  /** Lets some pipes of a hall leak while it is built. */
  leakSteam(room, hall) {
    const rng = createSeededRng((this.sessionSeed * 17 + room.roomNum * 5231) >>> 0);
    const spots = steamSpots({ length: room.length, colliders: hall.colliders }, rng);
    if (!spots.length) return;
    room.steam = spots.map(({ z, side, phase }) => {
      const material = new THREE.SpriteMaterial({ map: puffTexture(), color: 0xdfe8e4, transparent: true, opacity: 0, depthWrite: false });
      const cloud = new THREE.Group();
      cloud.position.set((side * room.width) / 2 - side * 0.35, STEAM.height, z);
      const puffs = Array.from({ length: PUFFS }, (_, i) => {
        const puff = new THREE.Sprite(material);
        puff.userData.at = i / PUFFS;
        cloud.add(puff);
        return puff;
      });
      cloud.visible = false;
      room.group.add(cloud);
      return { cloud, puffs, material, side, phase, reach: room.width - 1.6, z: room.origin.z + z, mode: 'rests' };
    });
  },

  updateSteam(dt, elapsed) {
    this.steamHurt = Math.max(0, (this.steamHurt ?? 0) - dt);
    const calm = this.hasAnnouncedMonster(); // the pressure falls when something is on its way: running must stay possible
    for (const room of this.activeRooms) {
      for (const jet of room.steam ?? []) {
        const now = calm ? { mode: 'rests', strength: 0 } : steamAt(elapsed, jet.phase);
        const away = Math.abs(jet.z - this.playerPos.z);
        if (now.mode !== jet.mode) {
          jet.mode = now.mode;
          if (now.mode !== 'rests' && away < 14) this.sound.playSteam?.(1 - away / 14, now.mode === 'blows' ? STEAM.blows : STEAM.warns);
        }
        jet.cloud.visible = now.strength > 0.01;
        if (jet.cloud.visible) {
          jet.material.opacity = 0.62 * now.strength;
          for (const puff of jet.puffs) {
            puff.userData.at = (puff.userData.at + dt * 1.9) % 1;
            const { at } = puff.userData;
            puff.position.set(-jet.side * at * jet.reach * (0.25 + 0.75 * now.strength), Math.sin(at * 9 + jet.phase) * 0.07 * at + at * at * 0.35, Math.sin(at * 23) * 0.16 * at);
            puff.scale.setScalar(0.5 + at * 1.15);
          }
        }
        if (this.steamHurt || this.godmode || this.noclip || this.isHiding || this.hideView || !steamBurns(jet, { z: this.playerPos.z, crouching: this.isCrouching }, now)) continue;
        this.steamHurt = STEAM.again;
        this.playerPos.z += (this.playerPos.z >= jet.z ? 1 : -1) * 0.55; // out of it, on the side you came from
        this.screenShake = Math.max(this.screenShake, 0.08);
        if (!this.steamTold) { this.steamTold = true; this.showBanner('Steam! Wait until it stops, or crouch [C] and go under it.', 3600); }
        this.damagePlayer(STEAM.damage, 'Steam', 'The pipes hiss before they blow. Wait until the steam stops, or crouch [C] and go under it.');
      }
    }
  },
};
