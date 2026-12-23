// The small residents as you see and hear them: Thimble, the Miscount, the Lodger and the Latchling. What they may do is decided in smallRules.js.
// Each has to do with one player alone, so nothing here is told to a party, except that a Latchling waits in this dark room. Added to the game's class.
import * as THREE from 'three';
import { createCreature } from './monsterModels.js';
import {
  LATCHLING, LODGER, SMALL_WORDS, THIMBLE, canCatch, catchThimble, createLatchling, createLodger, createThimble, enterWardrobe, latchlingFee, leaveWardrobe,
  miscountAt, miscountFee, payRent, rentOf, stepLatchling, stepLodger, stepThimble, thimbleWay,
} from './smallRules.js';
import { RoomLight } from '../graphics/LightPool.js';
import { createHalo } from '../graphics/Glow.js';

const byId = (id) => document.getElementById(id);
const smooth = (t) => { const p = Math.max(0, Math.min(1, t)); return p * p * (3 - 2 * p); };
const near = (distance, reach) => Math.max(0, 1 - distance / reach);
const EYES = 1.72;
const HANDS_STILL = { handX: 0, handY: 0 };
const LEAP = 25; // metres per second: nobody runs that fast, so they have been put down somewhere else

/** Thimble is drawn larger than a thimble, or nobody would find him on a carpet. `lands`: how far before the open drawer he comes down. */
const TINY = { scale: 2.6, lands: 0.5, vanishes: 0.45, caught: 0.6 };
/** Where the Latchling hangs, seen from your eyes. Everything about it is made smaller and nearer, which looks the same but does not reach into the furniture. */
const HANGS = { x: 0.53, y: 0.02, z: -0.66, near: 0.62, below: 0.4, seconds: 0.4, edge: 0.62 }; // `edge`: on a narrow screen no further out than this share of its half
/** The Lodger is modelled for eyes at his middle. He pushes the door open 0.4 s after he has begun to. */
const COATS = { scale: 0.5, shown: 0.5, pushes: 0.4 };

/** The arms sink back to where they hang when nobody asks for anything. */
const letGo = (creature) => { creature.current?.fadeOut(0.35); creature.current = null; };

export const smallOneMethods = {
  /** Something you have to get away from is about. The small ones keep still meanwhile: nobody can do both. */
  bigOneAbout() { return Boolean(this.rushEntity || this.gloamEntity || this.rolled) || ['wakeup', 'runner', 'drizzle', 'auditor'].some((kind) => this.newcomerAbout?.(kind)); },

  // ---------------------------------------------------------------- Thimble
  /** He was asleep in this drawer. He takes his gold and hops out. */
  wakeThimble(drawer) {
    this.endThimble();
    const room = this.activeRooms.find((one) => one.interactables.includes(drawer)) ?? this.currentRoomData;
    const { shut, pulled, loot } = drawer; // where its front is when shut and when open: that is the way out, the things themselves lie further back
    const from = new THREE.Vector3().lerpVectors(shut, pulled, 0.6).setY(loot.worldPos.y);
    const out = { x: pulled.x - shut.x, z: pulled.z - shut.z };
    const far = Math.hypot(out.x, out.z) || 1;
    const lands = { x: from.x + (out.x / far) * TINY.lands, z: from.z + (out.z / far) * TINY.lands };
    const state = createThimble(thimbleWay(lands, this.hotel[room.roomNum], room.colliders), this.gold);
    const banked = this.bankedSpent || 0;
    if (state.took) this.changeGold(this.gold - state.took);
    const creature = createCreature('timothy');
    creature.mesh.scale.setScalar(TINY.scale);
    const mesh = new THREE.Group();
    const light = new RoomLight(0xffefd2, 0.9, 2.8);
    light.priority = 3;
    light.position.set(0, 0.7, 0);
    const glint = createHalo(0xfff0d0, 0.8, 0.45); // silver catches the light, and that is how you find him
    glint.position.y = 0.26;
    mesh.add(creature.mesh, light, glint);
    mesh.position.copy(from);
    mesh.rotation.y = Math.atan2(out.x, out.z);
    this.scene.add(mesh);
    creature.play('hop', { fade: 0, next: '' });
    const item = {
      type: 'thimble', near: true, done: true, reach: Math.hypot(THIMBLE.reach, EYES) + 0.05, worldPos: new THREE.Vector3(from.x, 0.15, from.z),
      title: SMALL_WORDS.thimble.prompt, desc: state.took ? 'He has your gold' : 'He is worth five gold', onInteract: () => this.grabThimble(),
    };
    room.interactables.push(item);
    this.interactables.push(item);
    this.thimble = { state, creature, mesh, light, item, room, from, lands, sound: 0, owed: (this.bankedSpent || 0) - banked };
    this.sound.playSkitter();
    this.showBanner(`🧵 ${SMALL_WORDS.thimble.warning(state.took)}`, 4200);
    this.meet('timothy');
    this.updateHUD();
  },
  updateThimble(dt) {
    const { thimble } = this;
    if (!thimble) return;
    const { state, creature, mesh, item, room, from, lands } = thimble;
    const you = this.playerPos;
    if (you.z > room.origin.z + 0.4 || you.z < room.origin.z - room.length - 0.4) { this.loseThimble(); return; }
    const event = stepThimble(state, dt);
    if (event === 'gone') { this.loseThimble(); return; }
    if (event === 'runs') creature.play('run', { fade: 0.06 });
    if (event === 'ticks') { creature.play('tick', { fade: 0.12 }); thimble.sound = 0.3; }
    const { x, z } = mesh.position;
    if (state.mode === 'hops') { // out of the drawer and down before it
      const share = Math.min(1, state.time / THIMBLE.hops);
      mesh.position.set(from.x + (lands.x - from.x) * share, from.y * (1 - share * share) + Math.sin(share * Math.PI) * 0.22, from.z + (lands.z - from.z) * share);
    } else mesh.position.set(state.at.x, 0, state.at.z);
    const ticks = state.mode === 'ticks'; // then he looks at you
    const dx = ticks ? you.x - x : mesh.position.x - x;
    const dz = ticks ? you.z - z : mesh.position.z - z;
    if (Math.abs(dx) + Math.abs(dz) > 0.001) { const turn = Math.atan2(dx, dz) - mesh.rotation.y; mesh.rotation.y += Math.atan2(Math.sin(turn), Math.cos(turn)) * Math.min(1, dt * 14); }
    creature.update(dt);
    item.worldPos.set(mesh.position.x, 0.15, mesh.position.z);
    item.done = !canCatch(state, you);
    thimble.sound -= dt;
    if (thimble.sound > 0 || state.mode === 'hops') return;
    const level = near(Math.hypot(you.x - mesh.position.x, you.z - mesh.position.z), 26);
    if (state.mode === 'ticks') { this.sound.playNeedleTick(level); thimble.sound = 1; } else { this.sound.playNeedles(level); thimble.sound = 0.2; }
  },
  /** E, while he ticks in his corner or runs past your feet. */
  grabThimble() {
    const { thimble } = this;
    const gold = thimble ? catchThimble(thimble.state, this.playerPos) : 0;
    if (!gold) return;
    // What he had borrowed is the same gold as before: whatever of it had been banked is not found a second time.
    this.bankedSpent = (this.bankedSpent || 0) - thimble.owed;
    this.goldBanked = (this.goldBanked || 0) + thimble.owed;
    this.gold += gold;
    this.noteGold();
    this.flyCoins(4);
    this.reachFor(thimble.item.worldPos, 'take');
    this.sound.playCoins(5);
    this.showBanner(`✨ ${SMALL_WORDS.thimble.caught(gold)}`, 4200);
    this.dismissThimble('caught', TINY.caught);
    this.updateHUD();
  },
  /** Twelve seconds are over, or you have left the hall. */
  loseThimble() {
    if (!this.hasAnnouncedMonster()) this.showBanner(SMALL_WORDS.thimble.gone, 3600);
    this.dismissThimble('hop', TINY.vanishes);
  },
  /** He can no longer be caught, but his last movement is still seen. */
  dismissThimble(clip, seconds) {
    const { creature, mesh, light } = this.thimble;
    creature.play(clip, { fade: 0.05, next: '' });
    (this.leavingEntities ??= []).push({ mesh, creature, lights: [{ light, intensity: light.intensity }], left: seconds, seconds });
    this.thimble.mesh = null;
    this.endThimble();
  },
  endThimble() {
    const { thimble } = this;
    if (!thimble) return;
    this.thimble = null;
    for (const list of [thimble.room.interactables, this.interactables]) { const at = list.indexOf(thimble.item); if (at >= 0) list.splice(at, 1); }
    this.disposeEntityMesh(thimble.mesh);
  },

  // ---------------------------------------------------------------- the Miscount
  /** Makes a door the wrong way round: its number and its handle change sides, its hinges stay. */
  turnDoorRound(pivot) {
    pivot.children.forEach((part) => { part.position.x = 2.1 - part.position.x; part.scale.x *= -1; });
  },
  /** Somebody has opened the door that the Miscount has made. */
  openFalseDoor({ pivot, plug, x, room }) {
    if (this.miscount) return;
    const creature = createCreature('dupe');
    const mesh = new THREE.Group();
    const light = new RoomLight(0xffc88a, 1.7, 5);
    light.priority = 6;
    light.position.set(0, 2, 1.1);
    mesh.add(creature.mesh, light);
    mesh.position.set(x, 0, room.origin.z - room.length - 0.06);
    this.scene.add(mesh);
    creature.play('wait', { fade: 0 });
    if (plug) plug.visible = false;
    this.miscount = { creature, mesh, pivot, plug, x, room, time: 0, now: {}, moved: false, from: { x: this.playerPos.x, z: this.playerPos.z } };
    this.mercy = Math.max(this.mercy ?? 0, 2.6); // nobody can hurt you while you cannot move
    this.reachFor(pivot.getWorldPosition(new THREE.Vector3()).add(new THREE.Vector3(0.2, 1.6, 0)), 'pull');
    this.sound.playDoorOpen();
    this.sound.playOldDoors();
    this.meet('dupe');
  },
  updateMiscount(dt) {
    const { miscount } = this;
    if (!miscount) return;
    miscount.time += dt;
    const { door, through, dark, before, inside, over } = miscountAt(miscount.time, miscount.now);
    const { from, x, room } = miscount;
    if (before) {
      const walked = smooth(through);
      this.playerPos.x = from.x + (x - from.x) * Math.min(1, walked * 1.7);
      this.playerPos.z = from.z + (room.origin.z - room.length + 0.45 - from.z) * walked;
      this.setDoorOpen(miscount.pivot, smooth(door));
      miscount.creature.update(dt);
    } else {
      if (!miscount.moved && !this.comeInAgain()) return;
      this.playerPos.z = room.origin.z - 0.7 - 1.5 * smooth(inside);
    }
    this.darken(dark);
    if (over) this.endMiscount();
  },
  /** While it is dark: you stand in the entrance of the same hall. Returns false if the hall has been shut off meanwhile. */
  comeInAgain() {
    const { miscount } = this;
    const { room } = miscount;
    if (this.firstOpenRoom > room.roomNum) { this.endMiscount(); return false; }
    miscount.moved = true;
    this.shutFalseDoor();
    this.playerPos.set(this.hotel[room.roomNum].entranceX, this.playerPos.y, room.origin.z - 0.7);
    this.lastZ = undefined;
    this.yaw = 0;
    this.pitch = 0;
    const fee = miscountFee(this.gold);
    if (fee) this.changeGold(this.gold - fee);
    this.sound.playDoorSlam();
    this.showBanner(`🚪 ${SMALL_WORDS.miscount.again(fee)}`, 5000);
    this.updateHUD();
    return true;
  },
  shutFalseDoor() {
    const { pivot, plug, mesh } = this.miscount;
    this.setDoorOpen(pivot, 0);
    if (plug) plug.visible = true;
    this.disposeEntityMesh(mesh);
    this.miscount.mesh = null;
  },
  endMiscount() {
    if (!this.miscount) return;
    if (this.miscount.mesh) this.shutFalseDoor();
    this.miscount = null;
    this.darken(0);
  },
  /** Everything goes black, but not the texts. */
  darken(level) {
    const share = Math.round(level * 50) / 50;
    if (share === (this.darkness ?? 0)) return;
    this.darkness = share;
    const veil = byId('dark-moment');
    if (veil) veil.style.opacity = String(share);
  },

  // ---------------------------------------------------------------- the Lodger
  /** You climb into one of his wardrobes. */
  visitLodger(closet) {
    this.lodger ??= createLodger();
    enterWardrobe(this.lodger, `${Math.round(closet.x * 4)}:${Math.round(closet.z * 4)}`); // its place is its name, the same after loading
    this.lodgerWaits = 0;
  },
  /** You climb out, or he has shown you out. */
  leaveLodger() {
    if (this.lodger) leaveWardrobe(this.lodger);
    this.lodgerWaits = 0;
    if (this.rentShown) this.showRentPrompt(byId('interact-prompt')); // E is E again
    const { lodgerBody: body } = this;
    if (!body?.mesh.parent) return;
    body.creature.mixer.stopAllAction();
    body.creature.current = null;
    body.mesh.parent.remove(body.mesh); // kept for the next wardrobe
  },
  /** His coats on both sides of you, and two white gloves among them. */
  hangCoats({ eyes, yaw }) {
    if (!this.lodgerBody) {
      const creature = createCreature('hide');
      const mesh = new THREE.Group();
      const light = new RoomLight(0xffd9a4, 0.5, 1.8);
      light.priority = 5;
      light.position.set(0, 0.35, 0.1);
      mesh.add(creature.mesh, light);
      mesh.scale.setScalar(COATS.scale);
      mesh.traverse((part) => { part.frustumCulled = false; part.castShadow = false; });
      this.lodgerBody = { creature, mesh, light };
    }
    const { mesh } = this.lodgerBody;
    mesh.position.set(eyes.x, eyes.y, eyes.z);
    mesh.rotation.y = yaw;
    this.scene.add(mesh);
  },
  updateLodger(dt) {
    const view = this.hideView;
    if (!this.isHiding || !view || !this.lodger) return;
    const { lodger } = this;
    if (!this.lodgerBody?.mesh.parent && view.time > COATS.shown) this.hangCoats(view.spots);
    const body = this.lodgerBody;
    body?.creature.update(dt);
    const danger = this.bigOneAbout();
    if (this.lodgerWaits > 0) { // his glove lies against the door already
      this.lodgerWaits -= dt;
      if (danger) { this.visitLodger(view.closet); if (body) letGo(body.creature); return; }
      if (this.lodgerWaits <= 0) this.toggleClosetHide();
      return;
    }
    const full = rentOf(lodger) === null;
    const event = stepLodger(lodger, dt, { danger });
    if (body) body.light.intensity = 0.5 + (lodger.asks ? 0.6 : 0);
    if (event === 'knocks') {
      body?.creature.play('knock', { fade: 0.1, next: 'ask' });
      this.sound.playThreeKnocks();
      this.showBanner(`⚡ ${SMALL_WORDS.lodger.knocks(rentOf(lodger))}`, (LODGER.opens - LODGER.knocks) * 1000);
      this.meet('hide');
    } else if (event === 'waits') { if (body) letGo(body.creature); } else if (event === 'opens') {
      body?.creature.play('hold', { fade: 0.08, next: '' });
      this.lodgerWaits = COATS.pushes;
      this.showBanner(`🚪 ${full ? SMALL_WORDS.lodger.full : SMALL_WORDS.lodger.opens}`, 4200);
    }
  },
  /** Q in a wardrobe. Returns whether it was about the rent; otherwise Q does what it always does. */
  payLodger() {
    if (!this.isHiding || !this.lodger?.asks) return false;
    const { paid, why } = payRent(this.lodger, this.gold);
    if (paid) {
      this.changeGold(this.gold - paid);
      this.sound.playCoins(paid);
      if (this.lodgerBody) letGo(this.lodgerBody.creature);
      this.showBanner(`✨ ${SMALL_WORDS.lodger.paid}`, 3000);
      this.updateHUD();
    } else {
      this.sound.playLockClick(0.5);
      this.showBanner(why === 'poor' ? SMALL_WORDS.lodger.poor : SMALL_WORDS.lodger.knocks(null), 2600);
    }
    return true;
  },
  /** While he asks, the prompt is about his rent, and a tap on it pays. In a wardrobe there is no other prompt. */
  showRentPrompt(prompt) {
    const price = this.isHiding && this.lodger?.asks ? rentOf(this.lodger) : null;
    prompt.classList.toggle('hidden', price === null);
    if (price === this.rentShown) return;
    this.rentShown = price;
    const key = prompt.querySelector?.('kbd');
    if (key) key.textContent = price === null ? 'E' : 'Q';
    if (price === null) return;
    byId('interact-title').textContent = 'Rent for the Lodger';
    byId('interact-desc').textContent = `${price} gold`;
  },

  // ---------------------------------------------------------------- the Latchling
  /** Something climbs on to your keys. In a party everybody in the dark room gets one of their own. */
  spawnScreech(fromNetwork = false) {
    if (this.screechEntity || !this.isAlive) return;
    if (!fromNetwork) this.multiplayer.broadcast({ type: 'spawnEntity', entityType: 'screech', room: this.currentRoomNum });
    const creature = createCreature('screech');
    const mesh = new THREE.Group();
    const light = new RoomLight(0xffe2b0, 0.9, 1.6); // dark rooms are dark
    light.priority = 6;
    light.position.set(-0.1, 0.05, 0.4);
    mesh.add(creature.mesh, light);
    mesh.scale.setScalar(HANGS.near);
    mesh.traverse((part) => { part.frustumCulled = false; part.castShadow = false; });
    mesh.rotation.y = -0.32; // it looks at you, not past you
    this.camera.add(mesh);
    creature.play('tighten', { fade: 0, next: 'swing' });
    this.screechEntity = { id: this.nextEntityId('screech'), mesh, creature, state: createLatchling(), comes: 0 };
    this.placeLatchling(0);
    this.sound.playKeys();
    const sign = byId('screech-indicator');
    sign.textContent = SMALL_WORDS.latchling.warning;
    sign.classList.remove('hidden');
    this.updateHUD();
  },
  placeLatchling(dt) {
    const { mesh } = this.screechEntity;
    this.screechEntity.comes = Math.min(1, this.screechEntity.comes + dt / HANGS.seconds);
    const { handX = 0, handY = 0 } = this.feel ?? HANDS_STILL;
    const half = -HANGS.z * Math.tan((this.camera.fov * Math.PI) / 360) * this.camera.aspect;
    mesh.position.set(Math.min(HANGS.x, half * HANGS.edge) + handX * 0.7, HANGS.y + handY * 0.7 - HANGS.below * (1 - smooth(this.screechEntity.comes)), HANGS.z).multiplyScalar(HANGS.near);
  },
  /** How fast you really move, in metres per second. */
  smallPace(dt) {
    const last = this.smallStep ??= { x: this.playerPos.x, z: this.playerPos.z };
    const pace = Math.hypot(this.playerPos.x - last.x, this.playerPos.z - last.z) / Math.max(dt, 0.001);
    last.x = this.playerPos.x;
    last.z = this.playerPos.z;
    return pace > LEAP ? 0 : pace;
  },
  updateLatchling(dt) {
    const speed = this.smallPace(dt);
    const latchling = this.screechEntity;
    if (!latchling) return;
    // Those that keep you walking count here too: with the Gazelier, the Porter or the Sitter about, it holds its breath.
    const danger = this.bigOneAbout() || Boolean(this.eyesEntity || this.porterEntity || this.sitterEntity);
    const event = stepLatchling(latchling.state, dt, { speed, danger });
    this.placeLatchling(dt);
    latchling.creature.update(dt);
    if (danger !== latchling.quiet) { latchling.quiet = danger; byId('screech-indicator').classList.toggle('hidden', danger); } // "stand still" is no good advice now
    if (!event) return;
    if (event === 'pinches') {
      if (!this.godmode && this.tryCrucifixBanish('the Latchling')) { this.letGoOfKeys(); return; }
      latchling.creature.play('bite', { fade: 0.05, next: 'swing' });
      this.sound.playPinch();
      this.screenShake = Math.max(this.screenShake, 0.05);
      this.damagePlayer(LATCHLING.damage, 'The Latchling', SMALL_WORDS.latchling.tip);
      if (!this.isAlive) this.letGoOfKeys();
      return;
    }
    if (event === 'leaves') {
      const fee = latchlingFee(this.gold);
      if (fee) { this.changeGold(this.gold - fee); this.sound.playCoins(fee); }
      this.showBanner(`✨ ${SMALL_WORDS.latchling.leaves(fee)}`, 3600);
    } else this.showBanner(SMALL_WORDS.latchling.drops, 3200);
    this.sound.playKeys(0.6);
    this.letGoOfKeys();
  },
  /** It slides off, harmless from now on. */
  letGoOfKeys() {
    if (this.screechEntity) this.sendOff('screechEntity', 'screech');
    byId('screech-indicator').classList.add('hidden');
    this.updateHUD();
  },

  // ---------------------------------------------------------------- all of them
  updateSmallOnes(dt) {
    this.updateThimble(dt);
    this.updateMiscount(dt);
    this.updateLodger(dt);
    this.updateLatchling(dt);
  },
  /** For teleports, new runs, and whoever gets up again. The Latchling goes with the bigger ones. */
  clearSmallOnes() {
    this.endThimble();
    this.endMiscount();
    this.leaveLodger();
  },
};
