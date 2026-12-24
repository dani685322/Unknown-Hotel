// The Porter, Linen and the Sitter in the hotel: spawning, moving, sounds and what happens when they reach you.
// Their rules are in guestRules.js. Added to the game's class next to the older monsters.
import * as THREE from 'three';
import { createCreature } from './monsterModels.js';
import { RoomLight } from '../graphics/LightPool.js';
import { createHalo } from '../graphics/Glow.js';
import { suitsShape } from '../world/hallShapes.js';
import { createSeededRng } from '../world/legacyRoomGeneration.js';
import { LINEN, PORTER, SITTER, inSight, linenStep, porterStep, sitterPose, sitterStep } from './guestRules.js';
import { approach } from '../core/smoothing.js';
import { underCover } from './coverRules.js';

/** Which rooms they can walk through: the ordinary hallways, never a big scene. Only the Porter also comes to the last room, to complain at the switchboard. */
const HALLWAYS = new Set(['standard', 'locked', 'dupe', 'dark']);
export const GUESTS = {
  porter: { slot: 'porterEntity', name: 'the Porter' },
  linen: { slot: 'linenEntity', name: 'Linen' },
  sitter: { slot: 'sitterEntity', name: 'the Sitter' },
};

/** On which side of the lamps Linen crawls in this hall. */
export const linenLeft = (seed, roomNum) => createSeededRng((seed + roomNum * 7919 + 0x11e3) >>> 0)() < 0.5;
const flat = (a, b) => Math.hypot(a.x - b.x, a.z - b.z);
const near = (distance, reach) => Math.max(0, 1 - distance / reach);

export const guestMethods = {
  /** Lets one of them in. Returns whether the room suits them. */
  spawnGuest(kind, fromNetwork = false) {
    const room = this.currentRoomData;
    const { slot } = GUESTS[kind];
    if (!room || this[slot] || !(HALLWAYS.has(room.roomType) || (kind === 'porter' && room.board)) || (kind === 'linen' && room.roomType === 'dark') || !suitsShape(kind, room.variation, this.floorNow)) return false;
    if (!fromNetwork) this.multiplayer.broadcast({ type: 'spawnEntity', entityType: kind, room: this.currentRoomNum });
    const creature = createCreature(kind);
    const mesh = new THREE.Group();
    mesh.add(creature.mesh);
    const end = room.origin.z - room.length;
    const entity = { id: this.nextEntityId(kind), mesh, creature, room, state: {}, sound: 0 };
    if (kind === 'porter') {
      creature.play('walk');
      mesh.position.set(0, 0, end + 1.6);
      const lamp = new RoomLight(0xffb45a, 1.5, 8);
      lamp.position.set(0, 2.4, 1.2);
      lamp.priority = 5;
      mesh.add(lamp);
      this.showBanner('⚡ Squeaking wheels. The Porter is on his round: keep walking, and do not hide!', 5000);
    } else if (kind === 'linen') {
      creature.play('crawl');
      const beside = ['screens', 'columns'].includes(room.variation) ? 1.5 : 2.3; // beside the chandeliers, and free of what stands up to the ceiling
      entity.side = linenLeft(this.sessionSeed, room.roomNum) ? -beside : beside; // the same for the whole party
      entity.reach = { screens: 1.6, columns: 1.6 }[room.variation] ?? Math.min(3.4, room.width / 2 - 1.1);
      mesh.position.set(entity.side, 0, end + 1.6);
      this.showBanner('⚡ Something rustles on the ceiling. Put out your light [F] until she has passed!', 5000);
    } else {
      creature.play('pose_1');
      const side = room.roomType === 'dupe' ? 0 : 3.4;
      const frame = createCreature('sitterFrame');
      frame.mesh.position.set(side, 0, end + 0.12);
      entity.frame = frame.mesh;
      this.scene.add(frame.mesh);
      mesh.position.set(side, 0, end + 1.1);
      const shine = createHalo(0xe8c980, 0.5, 0.35);
      shine.position.set(0, 1.95, 0.35);
      shine.userData.isGlow = false; // it is how you find her in the dark
      const light = new RoomLight(0xd8c08a, 1.1, 5);
      light.position.set(0, 2.1, 1.1);
      light.priority = 4;
      mesh.add(shine, light);
      this.showBanner('⚡ A portrait is empty. Do not take your eyes off the lady, and walk backwards to the door!', 5500);
    }
    this.scene.add(mesh);
    this[slot] = entity;
    this.maybeShowHint?.(kind);
    this.updateHUD();
    return true;
  },

  clearGuest(kind) {
    const { slot } = GUESTS[kind];
    const entity = this[slot];
    if (!entity) return;
    this.disposeEntityMesh(entity.mesh);
    if (entity.frame) this.disposeEntityMesh(entity.frame);
    this[slot] = null;
  },

  clearGuests() { Object.keys(GUESTS).forEach((kind) => this.clearGuest(kind)); },

  /** They got you, or the crucifix got them. Returns true when they are gone. */
  guestCatches(kind, amount, advice) {
    const { slot, name } = GUESTS[kind];
    const entity = this[slot];
    if (this.godmode || this.atPeace?.()) return false; // customers are left alone
    if (this.tryCrucifixBanish(name)) {
      if (entity.frame) { this.disposeEntityMesh(entity.frame); entity.frame = null; }
      this.sendOff(slot, kind);
      return true;
    }
    if (this.isHiding) this.forgetCloset?.();
    this.sound.playScare(kind);
    this.triggerJumpscareVisual(kind);
    this.screenShake = 0.3;
    this.damagePlayer(amount, name[0].toUpperCase() + name.slice(1), advice);
    return false;
  },

  updateGuests(dt, lookDir) {
    const player = this.playerPos;
    const last = this.guestLast ?? { x: player.x, z: player.z };
    const step = Math.hypot(player.x - last.x, player.z - last.z) / Math.max(dt, 0.001);
    this.guestLast = { x: player.x, z: player.z };
    // Smoothed, so that one stumbling frame does not count as standing still. A teleport counts as nothing at all.
    this.guestSpeed = step > 25 ? 0 : approach(this.guestSpeed ?? 0, step, dt, 8);
    if (this.porterEntity) this.updatePorter(dt);
    if (this.linenEntity) this.updateLinen(dt);
    if (this.sitterEntity) this.updateSitter(dt, lookDir);
  },

  updatePorter(dt) {
    const p = this.porterEntity;
    const at = p.mesh.position;
    const { origin } = p.room;
    const distance = flat(at, this.playerPos);
    // Whoever shelters from the Rosace or Gloam as their warnings say (in a wardrobe, a doorway or under an arch) is not luggage: the
    // Porter may come at the same time.
    const rosace = this.rushEntity?.kind === 'rush' ? this.rushEntity : null;
    const sheltering = (Boolean(this.isHiding) && (Boolean(rosace) || Boolean(this.gloamEntity))) || Boolean(rosace?.cover && underCover(this.playerPos, rosace.cover));
    const speed = porterStep(p.state, dt, { playerSpeed: this.guestSpeed, hiding: this.isHiding, distance, here: !sheltering && this.playerPos.z < origin.z + 1 });
    const mode = p.state.mode;
    if (mode !== p.shown) {
      p.creature.play(mode === 'rush' ? 'rush' : mode === 'notice' ? 'notice' : 'walk', mode === 'notice' ? { next: 'walk' } : { fade: 0.25 });
      if (mode === 'notice') { this.sound.playSqueak?.(1, true); this.screenShake = Math.max(this.screenShake, 0.05); }
      p.shown = mode;
    }
    const before = { x: at.x, z: at.z };
    const prey = this.hideView && this.isHiding ? { ...this.hideView.spots.front } : { x: this.playerPos.x, z: this.playerPos.z };
    // Behind the entrance you are out of his room: he comes as far as the doorway, not through the wall beside it.
    const outside = prey.z > origin.z - 0.5; // inside the room nobody stands closer to its wall than 0.55
    const doorX = this.hotel?.[p.room.roomNum]?.entranceX ?? 0;
    const goal = outside ? { x: doorX, z: origin.z - 0.7 } : prey;
    if (mode === 'rush') this.walkFigure(p, goal, speed, dt);
    else if (mode === 'walk' && ['salon', 'arches', 'screens', 'columns'].includes(p.room.variation) && at.z < origin.z - 1.6) this.walkFigure(p, { x: doorX, z: origin.z - 0.8 }, speed, dt); // round the furniture
    else if (mode === 'walk') { // along the line from door to door
      const plan = this.hotel?.[p.room.roomNum];
      const share = Math.max(0, Math.min(1, (at.z - origin.z + p.room.length) / p.room.length));
      const from = p.room.roomType === 'dupe' ? 0 : plan?.exitX ?? 0;
      at.z += speed * dt;
      at.x = approach(at.x, from + (doorX - from) * share, dt, 1.6);
    }
    const aim = mode === 'notice' ? goal : { x: at.x + (at.x - before.x), z: at.z + (at.z - before.z || 0.001) };
    const turn = Math.atan2(aim.x - at.x, aim.z - at.z) - p.mesh.rotation.y;
    p.mesh.rotation.y += Math.atan2(Math.sin(turn), Math.cos(turn)) * (1 - Math.exp(-dt * 6));
    p.creature.update(dt);
    p.sound -= dt * Math.max(0.4, speed / PORTER.walk);
    if (p.sound <= 0 && speed > 0) { p.sound = 0.62; this.sound.playSqueak?.(near(distance, 24)); }
    const safe = sheltering || this.atPeace?.() || (outside && Math.abs(prey.x - doorX) > 0.9);
    if (mode === 'rush' && !safe && flat(at, prey) < PORTER.reach) {
      if (this.guestCatches('porter', PORTER.damage, 'The Porter collects whatever stands still, and he looks into wardrobes. Keep walking until his wheels have gone.')) return;
      Object.assign(p.state, { mode: 'walk', done: true, still: 0 }); // he has what he came for
    }
    // Through the room and on into the dark behind you.
    const open = this.openRooms?.() ?? [];
    const end = open.length > 1 ? Math.min(origin.z + 14, open[0].originZ - 1) : origin.z - 0.8;
    if (at.z > end) { this.clearGuest('porter'); this.showBanner('The squeaking dies away.'); }
  },

  updateLinen(dt) {
    const l = this.linenEntity;
    const at = l.mesh.position;
    const lamp = this.inventory[this.selectedSlot];
    const lit = Boolean(this.itemLightOn && lamp && ['lighter', 'flashlight'].includes(lamp.id) && lamp.charges > 0 && !(lamp.id === 'lighter' && this.lighterWet > 0));
    const distance = flat(at, this.playerPos);
    const before = l.state.mode;
    const speed = linenStep(l.state, dt, { lit, hiding: this.isHiding, distance });
    const { mode } = l.state;
    if (mode !== before && before) {
      if (mode === 'listen') l.creature.play('listen', { next: 'crawl' });
      if (mode === 'drop') { l.creature.play('drop', { next: 'crawl' }); l.dropAt = { x: this.playerPos.x, z: this.playerPos.z }; this.sound.playRustle?.(); }
    }
    if (mode === 'crawl') {
      at.z += speed * dt;
      const over = l.state.drawn > 0.2 ? this.playerPos.x : l.side;
      at.x = approach(at.x, Math.max(-l.reach, Math.min(l.reach, over)), dt, 1.1);
    } else if (mode === 'drop' && l.dropAt) {
      at.x = approach(at.x, l.dropAt.x, dt, 9);
      at.z = approach(at.z, l.dropAt.z, dt, 9);
      if (!l.hit && l.state.time > LINEN.dropSeconds * 0.6) {
        l.hit = true;
        if (!this.isHiding && flat(l.dropAt, this.playerPos) < LINEN.width * 0.75 && this.guestCatches('linen', LINEN.damage, 'Linen is drawn to a light in your hand. Put it out [F] when something rustles overhead, and wait until she has crawled past.')) return;
      }
    }
    l.creature.update(dt, mode === 'crawl' ? speed : null);
    l.sound -= dt;
    if (l.sound <= 0) { l.sound = 0.7 + Math.random() * 0.5; if (distance < 16) this.sound.playRustle?.(near(distance, 16)); }
    // The lamps go out over her head and come back behind her.
    l.room.roomLights?.forEach((entry) => { if (!entry.dead && Math.abs(l.room.origin.z + (entry.group?.position.z ?? 0) - at.z) < 4.5) entry.dim = Math.min(entry.dim ?? 1, 0.12); });
    if (at.z > l.room.origin.z - 0.8) { this.clearGuest('linen'); this.showBanner('The rustling is gone. You can light your lamp again.'); }
  },

  updateSitter(dt, lookDir) {
    const s = this.sitterEntity;
    const at = s.mesh.position;
    const distance = flat(at, this.playerPos);
    // Climbing out of a wardrobe you cannot look round yet: she waits that long.
    const seen = Boolean(this.hideView?.leaving) || (!this.isHiding && inSight(this.playerPos, lookDir, at));
    const speed = sitterStep(s.state, dt, { seen });
    if (speed > 0) {
      const { x, z } = at;
      this.walkFigure(s, { x: this.playerPos.x, z: Math.min(this.playerPos.z, s.room.origin.z - 0.7) }, Math.min(speed, Math.max(0, distance - 0.9) / Math.max(dt, 0.001)), dt);
      if (Math.hypot(at.x - x, at.z - z) > 0.001) {
        s.moved = (s.moved ?? 0) + Math.hypot(at.x - x, at.z - z);
        if (s.moved > 0.9) { s.moved = 0; this.sound.playCreep?.(near(distance, 18)); }
      }
      s.mesh.rotation.y = Math.atan2(this.playerPos.x - at.x, this.playerPos.z - at.z);
      const pose = sitterPose(distance);
      if (pose !== s.pose) { s.creature.play(pose, { fade: 0 }); s.pose = pose; }
    }
    s.creature.update(dt);
    if (s.state.unseen > SITTER.blink && !this.isHiding && s.state.time > SITTER.wakes && distance < SITTER.reach) {
      if (this.guestCatches('sitter', SITTER.damage, 'The Sitter only moves when nobody looks at her. Keep your eyes on her and walk backwards to the door.')) return;
      this.clearGuest('sitter');
    }
  },
};
