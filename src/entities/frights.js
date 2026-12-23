// Small frights: vines that hold your feet in the winter garden, a wardrobe that is taken, and somebody at the window when lightning strikes.
// Their rules are in frightRules.js, their models come from blender/frights.py. Each player has their own. Added to the game's class.
import * as THREE from 'three';
import { createCreature } from './monsterModels.js';
import { createSeededRng } from '../world/legacyRoomGeneration.js';
import { CREEPER, creeperSpots, isTaken, someoneAtWindow, windowInSight } from './frightRules.js';
import { approach } from '../core/smoothing.js';

/** The glass of a hallway window: half its width, bottom, top, and how far it stands off the wall (see graphics/weather.js). */
const PANE = { half: 0.71, bottom: 1.33, top: 3.98, out: 0.045 };
const shadows = [];
/** Half the width of a wardrobe's front from the middle to the hinge, and from the hinge to where a door is held. */
const HINGE = 0.78;
const DOOR = 0.7707;

/** Draws the three figures once as flat shapes, cut to the size of a window pane. */
function shadowTextures(renderer) {
  if (shadows.length) return shadows;
  const { mesh } = createCreature('watcher');
  const poses = ['watcher_1', 'watcher_2', 'watcher_3'].map((name) => mesh.getObjectByName(name)).filter(Boolean);
  if (!poses.length) return shadows;
  const camera = new THREE.OrthographicCamera(-PANE.half, PANE.half, PANE.top - PANE.bottom, 0, 0.1, 10);
  const scene = new THREE.Scene();
  scene.overrideMaterial = new THREE.MeshBasicMaterial({ color: 0xffffff });
  const before = { target: renderer.getRenderTarget(), color: renderer.getClearColor(new THREE.Color()).clone(), alpha: renderer.getClearAlpha() };
  renderer.setClearColor(0x000000, 0);
  poses.forEach((pose) => {
    const target = new THREE.WebGLRenderTarget(192, 358);
    scene.add(pose);
    pose.position.set(0, 0.55 - 0.02, 0); // seen from the chest up, standing on something outside
    camera.position.set(0, 0.55 + 0.35, 5);
    camera.updateMatrixWorld();
    renderer.setRenderTarget(target);
    renderer.clear();
    renderer.render(scene, camera);
    scene.remove(pose);
    shadows.push(target.texture);
  });
  renderer.setRenderTarget(before.target);
  renderer.setClearColor(before.color, before.alpha);
  scene.overrideMaterial.dispose();
  return shadows;
}

export const frightMethods = {
  // ---------------------------------------------------------------- vines
  /** Lays the vines out in a winter garden while the room is built. */
  plantCreepers(room, plan) {
    const rng = createSeededRng((this.sessionSeed * 7 + room.roomNum * 131) >>> 0);
    room.creepers = creeperSpots(plan, rng).map(({ x, z, rotY }) => {
      const creature = createCreature('creeper');
      creature.mesh.position.set(x, 0.01, z);
      creature.mesh.rotation.y = rotY;
      creature.play('open');
      room.group.add(creature.mesh);
      return { creature, x: room.origin.x + x, z: room.origin.z + z, closed: 0 };
    });
  },
  updateCreepers(dt) {
    this.rooted = Math.max(0, (this.rooted ?? 0) - dt);
    for (const room of this.activeRooms) {
      for (const vine of room.creepers ?? []) {
        vine.creature.update(dt);
        if (vine.closed > 0) {
          vine.closed -= dt;
          if (vine.holding && this.rooted) { // drawn into the middle of the ring
            this.playerPos.x = approach(this.playerPos.x, vine.x, dt, 7);
            this.playerPos.z = approach(this.playerPos.z, vine.z, dt, 7);
          }
          if (vine.holding && !this.rooted) { vine.holding = false; vine.creature.play('release', { fade: 0.1, next: 'open' }); }
          continue;
        }
        const inside = Math.hypot(vine.x - this.playerPos.x, vine.z - this.playerPos.z) <= CREEPER.radius;
        vine.armed ||= !inside; // it only closes on somebody who steps in, never on whoever has not left it yet
        if (!inside || !vine.armed || this.noclip || this.isHiding || this.hideView) continue;
        vine.armed = false;
        vine.closed = CREEPER.opensAgain;
        vine.holding = true;
        vine.creature.play('snap', { fade: 0.03, next: 'hold' });
        // Not a death sentence when something is on its way already.
        this.rooted = CREEPER.holds * (this.rushEntity ? 0.45 : 1);
        this.sound.playSnap?.();
        this.screenShake = Math.max(this.screenShake, 0.12);
        if (!this.hasAnnouncedMonster()) this.showBanner('Thorns close round your ankles. Press E again and again to tear loose!', 2600);
        this.damagePlayer(CREEPER.damage, 'A creeper', 'The pale rings of leaves in the winter garden are not flower beds. Step round them.');
      }
    }
  },
  /** Every press of E tears a little. Returns whether the key was used up by it. */
  tearLoose() {
    if (this.tearDrip?.()) return true;
    if (!(this.rooted > 0)) return false;
    this.rooted = Math.max(0, this.rooted - CREEPER.tear);
    this.sound.playRustle?.(1);
    this.screenShake = Math.max(this.screenShake, 0.05);
    return true;
  },

  // ---------------------------------------------------------------- a wardrobe that is taken
  /** Called when a wardrobe is opened. Returns whether somebody pulls it shut again. Never while something is hunting you. */
  wardrobeTaken(closet) {
    if (this.hasAnnouncedMonster()) this.forgetTaken(); // now it is every guest for themselves
    if (this.takenView) return true;
    if (closet.asked || this.hasAnnouncedMonster() || this.figureEntity || this.screechEntity) return false;
    closet.asked = true;
    const room = this.roomOfPlayer();
    const index = room.interactables.filter((item) => item.closet).findIndex((item) => item.closet === closet);
    if (!isTaken(room.roomNum, Math.max(0, index), this.sessionSeed)) return false;
    const creature = createCreature('occupied');
    creature.mesh.position.set(closet.x + Math.sin(closet.rotY) * 0.65, 0, closet.z + Math.cos(closet.rotY) * 0.65);
    creature.mesh.rotation.y = closet.rotY;
    creature.play('peek', { fade: 0 });
    creature.mesh.visible = false; // until the doors have opened a little
    this.scene.add(creature.mesh);
    this.takenView = { closet, creature, time: 0, pulled: false };
    this.sound.playCloset(true);
    return true;
  },
  updateTaken(dt) {
    if (this.takenView && this.hasAnnouncedMonster()) this.forgetTaken();
    const view = this.takenView;
    if (!view) return;
    view.time += dt;
    view.creature.update(dt);
    view.creature.mesh.visible = view.time > 0.16; // not through closed doors
    // The hands lead and the doors follow: DOOR is how wide one is, from its hinge at HINGE to the edge that is held.
    const come = Math.min(1, view.time / 0.25);
    for (const [side, door, sign] of [['Left', view.closet.left, -1], ['Right', view.closet.right, 1]]) {
      const hand = view.creature.mesh.getObjectByName(`hand${side}`);
      const grip = view.creature.mesh.getObjectByName(`grip${side}`);
      if (!hand || !door) continue;
      const angle = Math.acos(Math.max(-1, Math.min(1, (HINGE - Math.abs(hand.position.x)) / DOOR)));
      door.rotation.y = sign * (angle + 0.0415) * come;
      if (grip) grip.position.z = DOOR * Math.sin(angle) - 0.072 - hand.position.z;
    }
    if (view.time >= 1.2 && !view.pulled) {
      view.pulled = true;
      view.creature.play('pull', { fade: 0.05, next: '' });
      this.sound.playCloset(false);
      this.showBanner('“Occupied.”', 2200);
    }
    if (view.time > 1.72) this.forgetTaken();
  },
  forgetTaken() {
    if (!this.takenView) return;
    this.setClosetDoors(this.takenView.closet, 0);
    this.disposeEntityMesh(this.takenView.creature.mesh);
    this.takenView = null;
  },

  // ---------------------------------------------------------------- somebody at the window
  updateWatcher(flash, lookDir) {
    if (flash > 0 && !this.flashing) {
      this.flashing = true;
      const room = this.roomOfPlayer();
      const windows = (room.windows ?? []).map((one) => ({ ...one, x: one.x + room.origin.x, z: one.z + room.origin.z }));
      const seen = windows.length && !this.hasAnnouncedMonster() ? windowInSight(windows, this.playerPos, lookDir) : null;
      if (seen) {
        this.windowFlashes = (this.windowFlashes ?? 0) + 1;
        if (someoneAtWindow(this.windowFlashes)) this.showWatcher(seen);
      }
    } else if (flash <= 0) this.flashing = false;
    if (!this.watcher) return;
    this.watcher.visible = flash > 0.25;
    this.watcher.material.opacity = Math.min(0.96, flash * 1.4);
    if (flash <= 0) this.forgetWatcher();
  },
  showWatcher({ x, y = 0, z, rotY = 0 }) {
    const pictures = shadowTextures(this.renderer);
    if (!pictures.length) return;
    this.forgetWatcher();
    this.watcherCount = (this.watcherCount ?? 0) + 1;
    const material = new THREE.MeshBasicMaterial({ color: 0x05070c, alphaMap: pictures[this.watcherCount % pictures.length], transparent: true, depthWrite: false, fog: false, polygonOffset: true, polygonOffsetFactor: -6, polygonOffsetUnits: -40 });
    const pane = new THREE.Mesh(new THREE.PlaneGeometry(PANE.half * 2, PANE.top - PANE.bottom), material);
    pane.position.set(x + Math.sin(rotY) * PANE.out, y + (PANE.top + PANE.bottom) / 2, z + Math.cos(rotY) * PANE.out);
    pane.rotation.y = rotY;
    pane.renderOrder = 2; // over the sky in the glass, under nothing
    this.scene.add(pane);
    this.watcher = pane;
    this.sound.playWatcher?.();
  },
  forgetWatcher() {
    if (!this.watcher) return;
    this.scene.remove(this.watcher);
    this.watcher.geometry.dispose();
    this.watcher.material.dispose();
    this.watcher = null;
  },

  updateFrights(dt, flash, lookDir) {
    this.updateCreepers(dt);
    this.updateTaken(dt);
    this.updateWatcher(flash, lookDir);
    this.updateDrips?.(dt);
    this.updateSteam?.(dt, performance.now() / 1000);
  },
  clearFrights() {
    this.forgetDrip?.();
    this.rooted = 0;
    this.forgetTaken();
    this.forgetWatcher();
  },
};
