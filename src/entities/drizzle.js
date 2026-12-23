// The Drizzle in the game: hung up in its hall, seen and heard, told to the party, and whoever it has soaked. What it may do is decided in
// drizzleRules.js, what is painted for it is in drizzleDrawing.js, its sounds are in audio/drizzleSounds.js. Added to the game's class.
import * as THREE from 'three';
import { createCreature } from './monsterModels.js';
import { copyPiece } from '../props/hotelModels.js';
import { ceilingOf } from './coverMethods.js';
import { innerWalls } from './LegacyEntitySystem.js';
import { hasPage } from './coverDrawing.js';
import { newcomerFits } from '../world/newcomers.js';
import {
  DRIZZLE, DRIZZLE_WORDS, canopyOf, createDrizzle, drizzleAt, drizzleSpot, drizzleState, dryPlaces, fadeOf, lightReaches, mergeDrizzle,
  shelterOf, shineOn, stepDrizzle,
} from './drizzleRules.js';
import { createCords, dryScreen, puddleWater, rainfall, screenDrops, wetness, wipeWetness } from './drizzleDrawing.js';

const near = (distance, reach = 14) => Math.max(0, 1 - distance / reach);
const PUDDLE_Y = 0.021; // just over what covers the floor: a hall's rugs (up to 0.02) and the boards of the track in the Cellars
const CORDS = [-0.315, 0.315]; // the two lines the crooks hang on, either side of its middle
const DOOR = { half: 1.1, top: 3.4 }; // a light from the next hall has to come through the doorway
const LOOK = new THREE.Vector3();
const SPOT = new THREE.Vector3();
const RIM = new THREE.Box3();

/** Its own copies of the materials, so that it can fade without repainting anybody else. The silk catches a little light even in the dark. */
function ownMaterials(mesh) {
  const own = new Map();
  mesh.traverse((part) => {
    if (!part.isMesh) return;
    if (!own.has(part.material)) {
      const copy = part.material.clone();
      copy.userData = {};
      if (part.material.name === 'silk') {
        copy.name = 'wet_cloth';
        copy.emissive.setHex(0x8fa6b8).convertSRGBToLinear();
        copy.emissiveIntensity = 0.05;
      }
      own.set(part.material, copy);
    }
    part.material = own.get(part.material);
  });
  return [...own.values()];
}

export const drizzleMethods = {
  // ---------------------------------------------------------------- called and sent away
  /** Hangs it up in the hall. Returns whether the hall suits it (the hour is the chooser's business: an administrator may call it at any time). */
  spawnDrizzle(room = this.currentRoomData, fromNetwork = false) {
    if (this.drizzleEntity || !room?.hall || !newcomerFits('drizzle', room, this.floorNow)) return false;
    const plan = this.hotel[room.roomNum];
    const hanging = room.hall.hanging.map(({ x, z }) => ({ x: room.origin.x + x, z: room.origin.z + z }));
    const spot = drizzleSpot(plan, room.colliders, hanging);
    if (!spot) return false;
    if (!fromNetwork) this.multiplayer.broadcast({ type: 'spawnEntity', entityType: 'drizzle', room: this.currentRoomNum });
    const state = createDrizzle({ seed: this.sessionSeed, roomNum: room.roomNum, factor: this.difficulty?.warning });
    const ceiling = ceilingOf(room, this.camera);
    const creature = createCreature('drizzle');
    const materials = ownMaterials(creature.mesh);
    const cords = createCords(room.width, spot.x, CORDS);
    if (cords.userData.material) materials.push(cords.userData.material);
    const mesh = new THREE.Group();
    mesh.position.set(spot.x, ceiling, spot.z);
    mesh.rotation.y = spot.rotY;
    mesh.add(creature.mesh, cords);
    creature.play('hang', { fade: 0 });
    this.scene.add(mesh);
    this.drizzleEntity = {
      id: this.nextEntityId('drizzle'), mesh, creature, materials, state, spot, room, ceiling,
      places: dryPlaces(plan, spot), canopy: canopyOf(spot, ceiling), fade: fadeOf(plan, spot), entranceX: plan.entranceX,
      since: 0, drip: 0.4, plink: 0.5, sound: null, rims: false,
    };
    this.maybeShowHint?.('drizzle');
    this.updateHUD();
    return true;
  },
  /** It has flown, or its hall has been left behind (`scatter`: it still flies away), or everything starts afresh. */
  clearDrizzle(scatter = false) {
    const d = this.drizzleEntity;
    if (!d) return;
    this.drizzleEntity = null;
    d.sound?.stop();
    if (hasPage()) rainfall().show(0, 0, 0);
    const { mode, left } = drizzleAt(d.state);
    if (scatter && mode !== 'gone') {
      if (mode !== 'flies') { d.creature.play('scatter', { fade: 0.08, next: '' }); this.sound.playUmbrellasScatter?.(this.drizzleNear(d)); }
      d.left = mode === 'flies' ? left : DRIZZLE.flies;
      (this.drizzleLeaving ??= []).push(d);
      return;
    }
    this.disposeEntityMesh(d.mesh);
  },
  /** Those whose hall was left while they hung in it: they fly on, and are gone. */
  updateScattering(dt) {
    if (!this.drizzleLeaving?.length) return;
    this.drizzleLeaving = this.drizzleLeaving.filter((d) => {
      d.left -= dt;
      if (d.left <= 0) { this.disposeEntityMesh(d.mesh); return false; }
      d.creature.update(dt);
      this.fadeDrizzle(d, DRIZZLE.flies - d.left);
      return true;
    });
  },
  /** They fade out as they fly, before they could reach a wall. */
  fadeDrizzle(d, flown) {
    const { from, to } = d.fade;
    const clear = 1 - Math.max(0, Math.min(1, (flown - from) / Math.max(0.01, to - from)));
    for (const material of d.materials) { material.transparent = clear < 1; material.opacity = clear; }
  },
  /** How loud it is where you are: full near it, never silent in its own hall, faint through the door. */
  drizzleNear(d) {
    const inside = this.playerPos.z <= d.room.origin.z && this.playerPos.z > d.room.origin.z - d.room.length;
    const level = near(Math.hypot(this.playerPos.x - d.spot.x, this.playerPos.z - d.spot.z));
    return inside ? Math.max(0.35, level) : level * 0.6;
  },

  // ---------------------------------------------------------------- every frame
  updateDrizzle(dt) {
    this.updateScattering(dt);
    const d = this.drizzleEntity;
    if (!d) return;
    const { state, room } = d;
    const you = this.playerPos;
    const inside = you.z < room.origin.z && you.z > room.origin.z - room.length;
    d.since = inside ? d.since + dt : 0;
    const shelter = shelterOf({ x: you.x, z: you.z, hiding: this.isHiding || !this.isAlive }, d.places);
    const spared = this.godmode || this.mercy > 0 || this.atPeace?.();
    const held = this.inventory[this.selectedSlot];
    const flame = held?.id === 'lighter' && this.carriesLight();
    const events = stepDrizzle(state, dt, { shelter: spared ? 'spared' : shelter, since: d.since, flame });
    // A light held up at them sends them flying, for the whole party. Nobody needs one.
    if (shineOn(state, dt, this.isAlive && this.lightOnDrizzle(d))) this.tellDrizzle(d);
    for (const event of events) {
      this.drizzleEvent(d, event, shelter);
      if (this.drizzleEntity !== d) return; // gone
    }
    this.drawDrizzle(d, dt, shelter);
  },
  /** Whether the light in your hand reaches the open air under the canopies, from in its hall or through its door. */
  lightOnDrizzle(d) {
    const held = this.inventory[this.selectedSlot];
    if (!this.carriesLight()) return false;
    const eyes = this.camera.position;
    const { room, canopy } = d;
    const look = this.camera.getWorldDirection(LOOK);
    if (eyes.z > room.origin.z) {
      const share = (eyes.z - room.origin.z) / (eyes.z - canopy.z);
      const x = eyes.x + (canopy.x - eyes.x) * share;
      if (Math.abs(x - d.entranceX) > DOOR.half || eyes.y + (canopy.y - eyes.y) * share > DOOR.top) return false;
    } else if (eyes.z < room.origin.z - room.length) return false;
    return lightReaches({ kind: held.id, eyes, look }, canopy, innerWalls(room));
  },
  tellDrizzle(d) { this.tellCover('drizzle', d.room, { state: drizzleState(d.state) }); },
  /** After the first rain two puddles lie under the rims, and stay in the hall when the umbrellas have gone. */
  leavePuddles({ room, spot }) {
    if (room.puddles) return;
    room.puddles = [-1, 1].map((side) => {
      const puddle = copyPiece('service:puddle');
      if (!puddle) return null;
      puddle.traverse((part) => { if (part.isMesh) Object.assign(part, { material: puddleWater(), castShadow: false }); });
      puddle.position.set(spot.x + side * 0.75 - room.origin.x, PUDDLE_Y, spot.z + side * 0.25 - room.origin.z);
      puddle.rotation.y = (room.roomNum * 2.3 + side) % (Math.PI * 2);
      puddle.scale.setScalar(0.75);
      room.group?.add(puddle);
      return puddle;
    });
  },
  drizzleEvent(d, event, shelter) {
    const { state, room, creature } = d;
    const level = this.drizzleNear(d);
    if (event === 'shivers') {
      this.showBanner(`⚡ ${DRIZZLE_WORDS.warning}`, 4000);
      this.sound.playCordShiver?.(drizzleAt(state).left || state.shiver, level);
      if (this.leadsHere(room.roomNum)) this.tellDrizzle(d);
    } else if (event === 'opens') {
      creature.play('open', { fade: 0.1, next: 'rain' });
      this.sound.playUmbrellasOpen?.(level);
    } else if (event === 'rains') {
      d.sound?.stop();
      d.sound = this.sound.playIndoorRain?.(Math.min(DRIZZLE.rains, drizzleAt(state).left || DRIZZLE.rains), shelter === 'umbrellas', level) ?? null;
    } else if (event === 'closes') {
      creature.play('close', { fade: 0.08, next: 'hang' });
      d.sound?.stop();
      d.sound = null;
      this.sound.playUmbrellasClose?.(level);
      this.leavePuddles(d);
    } else if (event === 'douses') {
      this.itemLightOn = false;
      this.lighterWet = DRIZZLE.dries;
      this.sound.playDoused?.();
      this.showBanner(`🌑 ${DRIZZLE_WORDS.doused}`, 3400);
      this.updateInventoryUI?.();
    } else if (event === 'soaks') this.soakPlayer();
    else if (event === 'flies') {
      creature.play('scatter', { fade: 0.08, next: '' });
      d.sound?.stop();
      d.sound = null;
      this.sound.playUmbrellasScatter?.(level);
      this.showBanner(`✨ ${DRIZZLE_WORDS[drizzleAt(state).why === 'light' ? 'scattered' : 'done']}`, 4000);
    } else if (event === 'gone') {
      this.clearDrizzle(false);
      this.updateHUD();
    }
  },
  /** Wet to the skin: a chill, a lighter that will not strike for a while, and wet steps. Nothing is taken. */
  soakPlayer() {
    this.damagePlayer(DRIZZLE.chill, 'The Drizzle', DRIZZLE_WORDS.tip);
    if (!this.isAlive) return;
    this.soaked = DRIZZLE.dries;
    const lighter = this.inventory.some((item) => item.id === 'lighter');
    if (lighter) this.lighterWet = DRIZZLE.dries;
    this.showBanner(`⚡ ${lighter ? DRIZZLE_WORDS.wet : DRIZZLE_WORDS.soaked}`, 3800);
    this.sound.playSoaked?.();
    screenDrops();
    this.updateInventoryUI?.();
  },

  // ---------------------------------------------------------------- how it looks
  drawDrizzle(d, dt, shelter) {
    const { state, creature, room, spot, ceiling } = d;
    const now = drizzleAt(state);
    creature.update(now.mode === 'shivers' ? dt * 2 : dt); // the cord trembles
    if (now.mode === 'flies') {
      const clip = creature.current?.getClip().name;
      this.fadeDrizzle(d, clip === 'scatter' ? creature.current.time : DRIZZLE.flies - now.left);
    }
    if (d.sound) { d.sound.setUnder(shelter === 'umbrellas'); d.sound.setLevel(this.drizzleNear(d)); }
    // While they hang, a drop now and then; while they tremble, faster and faster.
    if (now.mode === 'hangs' || now.mode === 'shivers') {
      const fast = now.mode === 'shivers';
      d.plink -= dt;
      if (!fast && d.plink <= 0) { d.plink = 0.7 + Math.random() * 0.8; this.sound.playDrop?.(this.drizzleNear(d)); }
      d.drip -= dt;
      if (d.drip <= 0) {
        d.drip = fast ? 0.05 + Math.random() * 0.08 : 0.25 + Math.random() * 0.45;
        this.dripFrom(d);
      }
    }
    if (!hasPage()) return;
    const rain = rainfall();
    if (!rain.group.parent) this.scene.add(rain.group);
    // Drawn from the mode, not from the events, so that a jump of the clock can never leave it raining.
    const strength = now.mode === 'rains' ? 1 : now.mode === 'opens' ? Math.max(0, 1 - now.left / DRIZZLE.opens)
      : now.mode === 'closes' ? Math.max(0, 1 - (DRIZZLE.closes - now.left) / 0.4) : 0;
    if (strength > 0) {
      rain.place({ x: room.origin.x, halfWidth: room.width / 2 - 0.05, from: room.origin.z - DRIZZLE.ends, to: room.origin.z - room.length + DRIZZLE.ends, ceiling, spot });
      if (!d.rims && now.mode !== 'opens') d.rims = this.measureRims(d);
      if (!d.rims) rain.rims([]);
    }
    rain.show(strength * (room.roomType === 'dark' ? 0.75 : 1), this.wetClock ?? 0, this.scene.fog?.density ?? 0.05);
  },
  /** Where the rims of the seven hang now that they are open, so that the streams come off them. */
  measureRims(d) {
    d.mesh.updateMatrixWorld(true);
    const rims = [];
    for (let i = 1; i <= 7; i++) {
      const canopy = d.creature.mesh.getObjectByName(`canopy_${i}`);
      if (!canopy) continue;
      RIM.setFromObject(canopy);
      if (RIM.isEmpty()) continue;
      rims.push({ x: (RIM.min.x + RIM.max.x) / 2, y: (RIM.min.y + RIM.max.y) / 2, z: (RIM.min.z + RIM.max.z) / 2, r: (RIM.max.x - RIM.min.x) / 2 });
    }
    rainfall().rims(rims);
    return true;
  },
  /** One drop off the tip of one of them. */
  dripFrom(d) {
    if (!hasPage()) return;
    const canopy = d.creature.mesh.getObjectByName(`canopy_${1 + Math.floor(Math.random() * 7)}`);
    if (!canopy) return;
    canopy.getWorldPosition(SPOT);
    const drops = wetness();
    if (!drops.group.parent) this.scene.add(drops.group);
    drops.drop(SPOT.x + (Math.random() - 0.5) * 0.08, SPOT.y - 0.02, SPOT.z + (Math.random() - 0.5) * 0.08, this.wetClock ?? 0);
  },

  // ---------------------------------------------------------------- whoever has been soaked
  /** Every frame: a wet lighter dries, wet shoes leave their prints, and a soaked teammate drips. */
  updateWet(dt) {
    this.wetClock = (this.wetClock ?? 0) + dt;
    if (this.lighterWet > 0) {
      this.lighterWet = Math.max(0, this.lighterWet - dt);
      if (!this.lighterWet) {
        if (this.isAlive && !this.rushEntity && this.inventory.some((item) => item.id === 'lighter')) this.showBanner(`✨ ${DRIZZLE_WORDS.dried}`, 3000);
        this.updateInventoryUI?.();
      }
    }
    if (this.soaked > 0) this.soaked = Math.max(0, this.soaked - dt);
    if (!hasPage()) return;
    const water = wetness();
    if (!water.group.parent) this.scene.add(water.group);
    water.tick(this.wetClock, this.scene.fog?.density ?? 0.05);
    if (this.soaked > 0 && this.isAlive && !this.isHiding) this.leavePrints((this.wetTrail ??= {}), this.playerPos.x, this.playerPos.z, this.yaw + Math.PI, water);
    else this.wetTrail = null;
    for (const av of this.multiplayer.remotePlayers?.values?.() ?? []) this.dripGuest(av, dt, water);
  },
  /** A print every three quarters of a metre, left and right in turn. `heading` as rotation.y of a figure that looks toward +z. */
  leavePrints(trail, x, z, heading, water) {
    if (trail.x === undefined || Math.hypot(x - trail.x, z - trail.z) > 3) Object.assign(trail, { x, z, side: 1 });
    if (Math.hypot(x - trail.x, z - trail.z) < 0.75) return;
    trail.x = x;
    trail.z = z;
    trail.side = -trail.side;
    water.print(x + Math.cos(heading) * 0.11 * trail.side, 0.035, z - Math.sin(heading) * 0.11 * trail.side, heading, this.wetClock);
  },
  /** A teammate the rain has caught: drops from the hem of the coat, prints on the floor, and the candles of their hat are out. */
  dripGuest(av, dt, water) {
    const wet = av.wet === true && av.group.visible && av.hp > 0 && !av.rolledAt; // inside the Runner's carpet nothing of them shows
    const hat = av.creature.hat;
    if (hat && av.outfit?.hat === 'candles' && (av.candlesOut !== wet || av.candleHat !== hat)) {
      av.candlesOut = wet;
      av.candleHat = hat;
      hat.traverse((part) => { if (part.isMesh && part.material.name.startsWith('glow')) part.visible = !wet; });
    }
    if (!wet) { av.trail = null; return; }
    av.dripIn = (av.dripIn ?? 0) - dt;
    const { x, y, z } = av.group.position;
    if (av.dripIn <= 0) {
      av.dripIn = 0.25;
      const angle = Math.random() * Math.PI * 2;
      water.drop(x + Math.cos(angle) * 0.3, y + 0.7 + Math.random() * 0.2, z + Math.sin(angle) * 0.3, this.wetClock);
    }
    this.leavePrints((av.trail ??= {}), x, z, av.group.rotation.y, water);
  },
  /** Dry again at once: a new run, a teleport, getting up by the Night Lamp. */
  dryOff() {
    const wet = this.lighterWet > 0;
    this.soaked = 0;
    this.lighterWet = 0;
    this.wetTrail = null;
    this.drizzleLeaving?.forEach((d) => this.disposeEntityMesh(d.mesh));
    this.drizzleLeaving = [];
    dryScreen();
    wipeWetness();
    if (wet) this.updateInventoryUI?.();
  },

  // ---------------------------------------------------------------- the party
  /** What the leader, or whoever held a light up at them, has told. */
  hearDrizzle(msg, fromLeader) {
    const d = this.drizzleEntity;
    if (d && d.room.roomNum === msg.room) mergeDrizzle(d.state, msg.state, fromLeader);
  },
  /** For somebody who comes into this hall later. */
  drizzleNews() {
    const d = this.drizzleEntity;
    return d && d.room === this.currentRoomData ? { room: d.room.roomNum, ...drizzleState(d.state) } : null;
  },
  /** `saved`: what the leader says, or what this player remembers. Nobody who comes in late is soaked in their first moment. */
  restoreDrizzle(saved, room) {
    if (!saved || typeof saved !== 'object' || saved.room !== room.roomNum) return;
    if (!this.drizzleEntity) this.spawnDrizzle(room, true);
    const d = this.drizzleEntity;
    if (d?.room === room && mergeDrizzle(d.state, saved, true)) d.since = 0;
  },
};
