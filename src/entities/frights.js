// Small frights: a wardrobe that is taken, and somebody at the window when lightning strikes. Their rules are in frightRules.js, each player has their own.
// And the pale flowers of the winter garden, which stand across the ways like gates and close in the light: their rules are in flowerRules.js. Added to the game's class.
import * as THREE from 'three';
import { createCreature } from './monsterModels.js';
import { createSeededRng } from '../world/legacyRoomGeneration.js';
import { isTaken, someoneAtWindow, windowInSight } from './frightRules.js';
import { closePetals, createPetals } from './flowerPetals.js';
import { FLOWER, FLOWER_WORDS, createFlowers, flowerBox, flowerPlaces, flowerStep, isBarred } from './flowerRules.js';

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

/** The flower stands a little in the ground, so that you can walk through the open ring: height of its middle, as a share of half its width. */
const SINKS = 0.72;
const isNear = ({ z }, length) => z < FLOWER.sees && z > -length - FLOWER.sees;
/** Shows the model exactly as far shut as the rules say, so that nothing bars the way that looks open. */
function poseFlower({ creature, petals }, shut, dt) {
  if (shut > 0 && shut < 1) {
    creature.play('snap', { fade: 0 });
    const { current } = creature;
    if (current) { current.timeScale = 0; current.time = shut * current.getClip().duration; }
  } else creature.play(shut ? 'hold' : 'open', { fade: 0.15 });
  creature.update(dt);
  closePetals(petals, shut);
}

export const frightMethods = {
  // ---------------------------------------------------------------- pale flowers
  /** Whether a light burns in your hand at the moment. */
  carriesLight() {
    const held = this.inventory?.[this.selectedSlot];
    return Boolean(held && this.itemLightOn && held.charges > 0 && !this.isHiding && ['lighter', 'flashlight'].includes(held.id) && !(held.id === 'lighter' && this.lighterWet > 0));
  },
  /** Stands the flowers across the ways of a winter garden while the room is built. */
  plantFlowers(room, plan) {
    const { origin, group, interactables } = room;
    const rng = createSeededRng((this.sessionSeed * 7 + room.roomNum * 131) >>> 0);
    const list = createFlowers(flowerPlaces(plan, rng));
    const shapes = list.map((flower) => {
      const { x, z, half, rotY } = flower;
      const creature = createCreature('creeper');
      const stand = new THREE.Group();
      stand.position.set(x, half * SINKS, z);
      stand.rotation.y = rotY;
      creature.mesh.rotation.x = Math.PI / 2; // it was made lying on the ground
      creature.mesh.scale.setScalar(half / FLOWER.model);
      const petals = createPetals();
      creature.mesh.add(petals);
      stand.add(creature.mesh);
      group.add(stand);
      const box = flowerBox(flower);
      const item = {
        type: 'flower', reach: 2.6, done: true, worldPos: new THREE.Vector3(x, 1.4, z).add(origin), title: 'A pale flower', desc: FLOWER_WORDS.shut,
        onInteract: () => { this.sound.playRustle?.(0.6); this.showBanner(FLOWER_WORDS.first); },
      };
      interactables.push(item);
      return { creature, petals, item, barred: false, box: { minX: origin.x + box.minX, maxX: origin.x + box.maxX, minZ: origin.z + box.minZ, maxZ: origin.z + box.maxZ } };
    });
    room.flowers = { list, shapes, me: { x: 0, z: 0, lit: false }, people: new Map(), guests: [], moving: false };
    room.flowers.guests = [room.flowers.me];
  },
  /** Everybody in the building, and whose light burns. What teammates carry is in what they tell about themselves anyway. */
  followLights({ flowers, origin, length }) {
    const { me, people } = flowers;
    const { remotePlayers, botId } = this.multiplayer;
    me.x = this.playerPos.x - origin.x;
    me.z = this.playerPos.z - origin.z;
    me.lit = this.isAlive && this.carriesLight();
    let lights = me.lit && isNear(me, length);
    let count = 0;
    for (const av of remotePlayers.values()) {
      if (av.id === botId) continue; // the machine has no lamp of its own to put out
      count += 1;
      let one = people.get(av.id);
      if (!one) { one = { x: 0, z: 0, lit: false }; people.set(av.id, one); flowers.guests = [me, ...people.values()]; }
      one.x = av.targetPos.x - origin.x;
      one.z = av.targetPos.z - origin.z;
      one.lit = av.lightOn === true && !av.hiding && av.hp > 0;
      lights ||= one.lit && isNear(one, length);
    }
    if (count !== people.size) {
      for (const id of people.keys()) if (!remotePlayers.has(id)) people.delete(id);
      flowers.guests = [me, ...people.values()];
    }
    return lights;
  },
  updateFlowers(dt) {
    for (const room of this.activeRooms) {
      const { flowers } = room;
      if (!flowers) continue;
      if (this.followLights(room) || flowers.moving) {
        for (const { type, flower } of flowerStep(flowers.list, dt, flowers.guests)) this.hearFlower(flowers, type, flower);
        flowers.moving = flowers.list.some(({ shut }) => shut > 0);
      }
      for (let i = 0; i < flowers.shapes.length; i++) {
        const shape = flowers.shapes[i];
        const flower = flowers.list[i];
        if (room.seen !== false || flowers.moving) poseFlower(shape, flower.shut, dt);
        const barred = isBarred(flower);
        if (barred === shape.barred) continue;
        shape.barred = barred;
        shape.item.done = !barred;
        if (barred) room.colliders.push(shape.box);
        else room.colliders.splice(room.colliders.indexOf(shape.box), 1);
      }
    }
  },
  hearFlower({ list, me }, type, index) {
    const flower = list[index];
    const away = Math.hypot(flower.x - me.x, flower.z - me.z);
    if (type === 'closes') {
      this.sound.playSnap?.(Math.max(0, 1 - away / 12) * 0.7);
      if (!me.lit || away > FLOWER.sees + 0.5 || this.flowersTold === this.runId || this.hasAnnouncedMonster()) return;
      this.flowersTold = this.runId; // once in every run
      this.showBanner(FLOWER_WORDS.first, 5000);
    } else if (type === 'opens') this.sound.playRustle?.(Math.max(0, 1 - away / 10));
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
    this.updateFlowers(dt);
    this.updateTaken(dt);
    this.updateWatcher(flash, lookDir);
    this.updateDrips?.(dt);
    this.updateSteam?.(dt, performance.now() / 1000);
  },
  clearFrights() {
    this.forgetDrip?.();
    this.forgetTaken();
    this.forgetWatcher();
  },
};
