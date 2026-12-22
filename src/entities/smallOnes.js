// The small horrors: Timothy in a drawer, Dupe behind the wrong door, and Hide, who shares your wardrobe.
// Each is a short scene that runs once and is gone. Added to the game's class next to the monsters.
import * as THREE from 'three';
import { createCreature } from './monsterModels.js';
import { RoomLight } from '../graphics/LightPool.js';

const smooth = (t) => { const p = Math.max(0, Math.min(1, t)); return p * p * (3 - 2 * p); };

/** When Timothy sits, leaps, hangs on to your face and lets go, in seconds. His leap itself carries him LEAP up and ahead. */
const TIMOTHY = { sits: 0.32, leaps: 0.45, hangs: 0.75, drops: 0.5, leap: { up: 0.55, ahead: 0.75 } };
/** Dupe: the door flies open, the jaws shut, the thing sucks itself back and the door slams. */
export const DUPE = { opens: 0.16, bites: 0.45, retreats: 0.85, slams: 1.65, ends: 1.95, reach: 2.7, damage: 42 };
/** Hide: from when on you are not alone in there, and when you are pushed out. */
export const HIDE = { creeps: 6.5, shoves: 9.55, throwsOut: 10 };
/** How long you have been in there, for Hide. It waits while Rush, Ambush or Gloam is about: hiding from them must be safe to the end. */
export const hideClock = (seconds, dt, danger) => (danger ? Math.min(seconds + dt, HIDE.creeps - 1.5) : seconds + dt);
const HIDE_SCALE = 0.5; // near and small: so that its hands do not reach through the doors

const eyes = new THREE.Vector3();
const front = new THREE.Vector3();
const start = new THREE.Vector3();

export const smallOneMethods = {
  // ---------------------------------------------------------------- Timothy
  /** He was asleep in the drawer. `point` is where he sits, in the world. */
  wakeTimothy(point) {
    this.endTimothy();
    const creature = createCreature('timothy');
    const holder = new THREE.Group();
    holder.add(creature.mesh);
    holder.position.copy(point);
    holder.rotation.y = Math.atan2(this.camera.position.x - point.x, this.camera.position.z - point.z);
    this.scene.add(holder);
    creature.play('sit');
    this.meet('timothy');
    this.timothy = { creature, holder, from: point.clone(), time: 0, stage: 'sit' };
  },
  updateTimothy(dt) {
    const spider = this.timothy;
    if (!spider) return;
    spider.time += dt;
    const { holder, creature, from } = spider;
    const t = spider.time;
    const landing = TIMOTHY.sits + TIMOTHY.leaps;
    if (t < TIMOTHY.sits) { creature.update(dt); return; }
    if (t < landing) {
      if (spider.stage === 'sit') { spider.stage = 'jump'; creature.play('jump', { fade: 0.04, next: 'hang' }); this.sound.playSkitter(); }
      // The leap of the clip covers a part of the way; the rest is added so that he ends just before your eyes.
      this.camera.getWorldPosition(eyes);
      this.camera.getWorldDirection(front);
      const p = smooth((t - TIMOTHY.sits) / TIMOTHY.leaps);
      const turn = holder.rotation.y;
      start.set(from.x + Math.sin(turn) * TIMOTHY.leap.ahead, from.y + TIMOTHY.leap.up, from.z + Math.cos(turn) * TIMOTHY.leap.ahead);
      holder.position.set(from.x + (eyes.x + front.x * 0.3 - start.x) * p, from.y + (eyes.y + front.y * 0.3 - 0.03 - start.y) * p, from.z + (eyes.z + front.z * 0.3 - start.z) * p);
    } else if (t < landing + TIMOTHY.hangs) {
      if (spider.stage === 'jump') {
        spider.stage = 'hang';
        creature.play('hang', { fade: 0 });
        creature.mesh.position.set(0, -TIMOTHY.leap.up, -TIMOTHY.leap.ahead); // his movements go on from where the leap ended
        this.scene.remove(holder);
        this.camera.add(holder);
        holder.rotation.set(Math.PI / 2 - 0.15, 0, 0); // belly to your nose
        this.sound.playScare('screech');
        this.damagePlayer(5, 'Timothy', 'Timothy is a small spider who sleeps in hotel drawers. He does not like to be woken.');
        this.showBanner('🕷️ Timothy! He only wanted to sleep.', 2600);
      }
      holder.position.set(Math.sin(t * 31) * 0.006, 0.03 + Math.sin(t * 23) * 0.006, -0.24);
    } else if (t < landing + TIMOTHY.hangs + TIMOTHY.drops) {
      if (spider.stage === 'hang') { spider.stage = 'drop'; creature.play('drop', { fade: 0.05, next: '' }); }
      const p = (t - landing - TIMOTHY.hangs) / TIMOTHY.drops;
      holder.position.set(0, 0.03 - p * p * 0.5, -0.24);
    } else { this.endTimothy(); return; }
    creature.update(dt);
  },
  endTimothy() {
    if (this.timothy) this.disposeEntityMesh(this.timothy.holder);
    this.timothy = null;
  },

  // ---------------------------------------------------------------- Dupe
  /** Something waits behind the wrong door. `door` is { pivot, plug, x }: its leaf, the dark behind it, and where it stands. */
  openDupeDoor({ pivot, plug, x }) {
    this.endDupe();
    const { origin, length } = this.currentRoomData;
    const creature = createCreature('dupe');
    const holder = new THREE.Group();
    holder.add(creature.mesh);
    const light = new RoomLight(0xff6a3a, 1.6, 5);
    light.priority = 6;
    light.position.set(0, 1.7, 1.5);
    holder.add(light);
    holder.position.set(x, 0, origin.z - length - 0.06);
    this.scene.add(holder);
    creature.play('wait');
    this.meet('dupe');
    if (plug) plug.visible = false;
    this.dupe = { creature, holder, pivot, plug, time: 0, stage: 'wait' };
    this.sound.playDoorOpen();
  },
  updateDupe(dt) {
    const { dupe } = this;
    if (!dupe) return;
    dupe.time += dt;
    const t = dupe.time;
    const open = t < DUPE.slams ? smooth(t / DUPE.opens) : 1 - smooth((t - DUPE.slams) / 0.12);
    if (dupe.pivot) this.setDoorOpen(dupe.pivot, open);
    if (dupe.stage === 'wait' && t > DUPE.opens * 0.7) {
      dupe.stage = 'bite';
      dupe.creature.play('bite', { fade: 0.03, next: '' });
      this.sound.playScare('dupe');
    } else if (dupe.stage === 'bite' && t > DUPE.bites) {
      dupe.stage = 'bitten';
      const { x, z } = dupe.holder.position;
      if (Math.hypot(this.playerPos.x - x, this.playerPos.z - z) < DUPE.reach && !this.isHiding) {
        this.screenShake = 0.4;
        this.playerPos.z += 0.7; // it lets go of you again
        this.damagePlayer(DUPE.damage, 'Dupe', 'Dupe copies doors, but he cannot count. The next door always has the next number.');
        this.showBanner(`🚪 Dupe was behind that one! (-${this.scaledDamage(DUPE.damage)} Vitality)`);
      }
    } else if (dupe.stage === 'bitten' && t > DUPE.retreats) {
      dupe.stage = 'retreat';
      dupe.creature.play('retreat', { fade: 0.08, next: '' });
    } else if (dupe.stage === 'retreat' && t > DUPE.slams) {
      dupe.stage = 'shut';
      this.sound.playDoorSlam();
      this.screenShake = Math.max(this.screenShake, 0.12);
    }
    dupe.creature.update(dt);
    if (t > DUPE.ends) this.endDupe();
  },
  endDupe() {
    const { dupe } = this;
    if (!dupe) return;
    if (dupe.pivot) this.setDoorOpen(dupe.pivot, 0);
    if (dupe.plug) dupe.plug.visible = true;
    this.disposeEntityMesh(dupe.holder);
    this.dupe = null;
  },

  // ---------------------------------------------------------------- Hide
  /** Called while you are in a wardrobe, with the seconds you have been there. */
  updateHide(seconds, dt) {
    if (seconds < HIDE.creeps) { this.endHide(); return; }
    if (!this.hideMonster) {
      const creature = createCreature('hide');
      const holder = new THREE.Group();
      holder.add(creature.mesh);
      const light = new RoomLight(0xff4a4a, 0.55, 2.2);
      light.priority = 5;
      light.position.set(0.1, 0.25, -0.25);
      holder.add(light);
      holder.scale.setScalar(HIDE_SCALE);
      holder.traverse((part) => { part.frustumCulled = false; });
      creature.play('creep', { fade: 0, next: '' });
      this.camera.add(holder);
      this.hideMonster = { creature, holder, shoves: false };
      this.meet('hide');
      this.sound.playCreep(0.9);
    }
    const hide = this.hideMonster;
    if (!hide.shoves && seconds > HIDE.shoves) {
      hide.shoves = true;
      hide.creature.play('shove', { fade: 0.03, next: '' });
      this.sound.playScare('linen');
    }
    hide.creature.update(dt);
  },
  endHide() {
    if (this.hideMonster) this.disposeEntityMesh(this.hideMonster.holder);
    this.hideMonster = null;
  },

  /** Everything small, once a frame. */
  updateSmallOnes(dt) {
    this.updateTimothy(dt);
    this.updateDupe(dt);
    if (this.isHiding) this.updateHide(this.hideTimer, dt);
    else this.endHide();
  },
  clearSmallOnes() {
    this.endTimothy();
    this.endDupe();
    this.endHide();
  },
};
