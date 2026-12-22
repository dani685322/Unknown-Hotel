// The Drip in the Cellars: water falls from it, and if you walk beneath it, so does it. Its rules are in dripRules.js.
// Every player has their own, as with the vines of the winter garden. Added to the game's class.
import * as THREE from 'three';
import { createCreature } from './monsterModels.js';
import { createSeededRng } from '../world/legacyRoomGeneration.js';
import { CEILING, DRIP, dripSpots, dripStep } from './dripRules.js';

const HEAD = 1.75;
/** How far before your eyes it holds on, and how much lower than them. */
const BEFORE_EYES = { away: 0.44, down: 0.02 };
let dropShape = null;
let dropLook = null;

export const dripMethods = {
  /** Hangs them up while a hall is built. */
  hangDrips(room, hall, kit, exitX, entranceX) {
    if (room.roomNum < DRIP.from) return;
    const rng = createSeededRng((this.sessionSeed * 13 + room.roomNum * 7177) >>> 0);
    dropShape ??= Object.assign(new THREE.SphereGeometry(0.022, 6, 5).scale(1, 1.7, 1), { userData: { shared: true } });
    dropLook ??= Object.assign(new THREE.MeshBasicMaterial({ color: 0xcfe6e4, transparent: true, opacity: 0.8 }), { userData: { shared: true } });
    room.drips = dripSpots({ ...hall, width: room.width, length: room.length, entranceX, exitX }, rng).map(({ x, z, rotY }, i) => {
      const creature = createCreature('drip');
      const top = CEILING[kit] ?? 4.2;
      creature.mesh.position.set(x, top, z);
      creature.mesh.rotation.y = rotY;
      creature.play('hang');
      const own = creature.mesh.getObjectByName('drop');
      if (own) own.visible = false; // the game lets its own drops fall, all the way to the floor
      const drop = new THREE.Mesh(dropShape, dropLook);
      drop.position.set(x, top - 1.15, z);
      room.group.add(creature.mesh, drop);
      return { creature, drop, top, state: {}, x: room.origin.x + x, z: room.origin.z + z, next: i * 0.5 + 0.4, falling: 0 };
    });
  },

  updateDrips(dt) {
    for (const room of this.activeRooms) {
      for (const drip of room.drips ?? []) {
        if (drip.state.mode === 'gone') continue;
        const { creature, state } = drip;
        const away = Math.hypot(drip.x - this.playerPos.x, drip.z - this.playerPos.z);
        this.updateWaterDrop(drip, dt, away);
        const safe = this.godmode || this.hasAnnouncedMonster() || this.noclip || this.isHiding || Boolean(this.hideView) || !this.isAlive || Boolean(this.clinging) || this.atPeace?.();
        const news = dripStep(state, dt, { away, safe });
        creature.update(dt);
        if (news === 'noticed') { creature.mesh.rotation.y = Math.atan2(this.playerPos.x - drip.x, this.playerPos.z - drip.z); creature.play('twitch', { fade: 0.08, next: '' }); this.sound.playSnap?.(); this.meet?.('drip'); }
        else if (news === 'falls') creature.play('drop', { fade: 0.05, next: '' });
        else if (news === 'caught') this.dripClings(drip);
        else if (news === 'missed') { creature.play('leave', { fade: 0.05, next: '' }); this.sound.playDrop?.(1); }
        else if (news === 'released') this.dripLetsGo();
        else if (news === 'gone') { creature.mesh.visible = false; drip.drop.visible = false; }
        if (state.mode === 'drop') { const fall = Math.min(1, state.time / DRIP.fall); creature.mesh.position.y = drip.top - (drip.top - HEAD - 0.35) * fall * fall; }
        else if (state.mode === 'leave' && this.clinging !== drip) creature.mesh.position.y = Math.max(0.5, creature.mesh.position.y - dt * 3.4);
      }
    }
    const held = this.clinging;
    if (!held) return;
    if (!this.activeRooms.some((room) => room.drips?.includes(held))) { this.forgetDrip(); return; } // its clock has stopped with its room
    if (this.hasAnnouncedMonster() && held.state.time > 1.2) { this.dripLetsGo(); return; } // not a death sentence when something is on its way
    held.holder.position.set(Math.sin(held.state.time * 23) * 0.008, -BEFORE_EYES.down + Math.sin(held.state.time * 17) * 0.008, -BEFORE_EYES.away);
    this.damagePlayer(DRIP.perSecond * dt, 'The Drip', 'Water that falls from the ceiling falls from something. Walk round it, or stop when it twitches.');
    if (!this.isAlive) this.forgetDrip();
  },

  /** The drop that gathers at its tip and falls: you hear and see where not to walk. */
  updateWaterDrop(drip, dt, away) {
    const { drop, state } = drip;
    drip.next -= dt;
    if (state.mode && state.mode !== 'hang') { drop.visible = false; return; }
    if (drip.next > 0) { drop.visible = drip.next < 0.45; drop.position.y = drip.top - 1.15; drip.falling = 0; return; }
    drop.visible = true;
    drip.falling += dt * 9.8;
    drop.position.y -= drip.falling * dt;
    if (drop.position.y > 0.03) return;
    drip.next = DRIP.every * (0.75 + Math.random() * 0.5);
    if (away < 11) this.sound.playDrop?.(1 - away / 11);
  },

  dripClings(drip) {
    const { creature } = drip;
    this.clinging = drip;
    const holder = new THREE.Group();
    holder.add(creature.mesh);
    creature.mesh.position.set(0, 0, 0);
    creature.mesh.rotation.set(0, 0, 0);
    creature.play('cling', { fade: 0 }); // posed for the eyes, not for the ceiling: no blending between the two
    holder.traverse((part) => { part.frustumCulled = false; });
    this.camera.add(holder);
    drip.holder = holder;
    this.viewmodel.root.visible = false;
    this.screenShake = Math.max(this.screenShake, 0.2);
    this.sound.playScare?.('screech');
    if (!this.hasAnnouncedMonster()) this.showBanner('Something wet is on your face! Press E again and again to tear it off!', 2600);
    this.damagePlayer(DRIP.bite, 'The Drip', 'Water that falls from the ceiling falls from something. Walk round it, or stop when it twitches.');
  },
  dripLetsGo() {
    const drip = this.clinging;
    if (!drip) return;
    drip.state.mode = 'leave';
    drip.state.time = 0;
    this.clinging = null;
    this.camera.remove(drip.holder);
    if (!this.jumpscare) this.viewmodel.root.visible = true;
    const room = this.activeRooms.find((one) => one.drips?.includes(drip));
    if (!room) return;
    const { mesh } = drip.creature;
    room.group.add(mesh);
    mesh.position.set(this.playerPos.x - room.origin.x - Math.sin(this.yaw) * 0.7, 1.5, this.playerPos.z - room.origin.z - Math.cos(this.yaw) * 0.7);
    mesh.rotation.y = this.yaw;
    drip.creature.play('leave', { fade: 0, next: '' });
    this.sound.playDrop?.(1);
  },
  /** Every press of E pulls. Returns whether the key was used up by it. */
  tearDrip() {
    const drip = this.clinging;
    if (!drip) return false;
    drip.state.time += DRIP.tear;
    this.sound.playRustle?.(1);
    this.screenShake = Math.max(this.screenShake, 0.06);
    return true;
  },
  /** Takes it off your face at once: a new run, a teleport, the end. */
  forgetDrip() {
    if (!this.clinging) return;
    this.camera.remove(this.clinging.holder);
    this.clinging.state.mode = 'gone';
    this.clinging = null;
    if (!this.jumpscare) this.viewmodel.root.visible = true;
  },
};
