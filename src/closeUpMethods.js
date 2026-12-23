// Climbing into wardrobes and searching drawers, seen through the player's own eyes. Added to the game's class.
import * as THREE from 'three';
import { copyPiece } from './props/hotelModels.js';
import { TAG_FRONT, TAG_SPOTS, luggageTag } from './props/luggageTag.js';
import { createSeededRng } from './world/legacyRoomGeneration.js';
import { isSpentKey, roomKey } from './core/runRules.js';
import { thinOut } from './data/houseRules.js';
import {
  CLOSET_IN_SECONDS, CLOSET_OUT_SECONDS, DOOR_ANGLE, DRAWERS, DRAWER_SLIDE, climbIn, climbOut, closetSpots, fillDrawers, findLabel, turnBetween,
} from './core/closeUp.js';
import { slideDrawer, stepOver } from './core/smoothing.js';

const smooth = (t) => t * t * (3 - 2 * t);
const SWING_SECONDS = 0.8;
const FIND_AT = -0.1; // how far out in a drawer the thing lies, from the middle of the dresser
const REACH_SECONDS = 0.5;
const shoulder = new THREE.Vector3(-0.34, -0.44, 0.06);
const goal = new THREE.Vector3();
const way = new THREE.Vector3();
const ahead = new THREE.Vector3(0, 0, -1);

export const closeUpMethods = {
  // ---------------------------------------------------------------- wardrobes
  /** The doors of a wardrobe model, which only the modelled one has. */
  createCloset(mesh, x, z, rotY) {
    return { x, z, rotY, left: mesh.getObjectByName('doorLeft') ?? null, right: mesh.getObjectByName('doorRight') ?? null };
  },

  setClosetDoors(closet, open) {
    if (closet?.left) closet.left.rotation.y = -DOOR_ANGLE * open;
    if (closet?.right) closet.right.rotation.y = DOOR_ANGLE * open;
  },

  toggleClosetHide(closet = null) {
    if (this.isHiding) {
      if (this.hideView && this.hideView.leaving === false && this.hideView.time < CLOSET_IN_SECONDS * 0.6) return; // still climbing in
      this.isHiding = false;
      this.leaveLodger?.();
      if (this.hideView) Object.assign(this.hideView, { leaving: true, time: 0, was: this.hideView.now }); // from where you are, also halfway in
      document.getElementById('closet-overlay').classList.add('hidden');
      this.sound.playCloset(false);
      return;
    }
    if (!closet || this.hideView || this.wardrobeTaken(closet)) return;
    if (this.dropErrand()) { this.showBanner('Not with your hands full. You put it down first.', 2600); return; }
    this.isHiding = true; // safe from the moment you let go of the floor
    this.visitLodger?.(closet);
    this.hideView = { closet, spots: closetSpots(closet), leaving: false, time: 0, from: { x: this.playerPos.x, y: this.camHeight, z: this.playerPos.z, yaw: this.yaw, pitch: this.pitch } };
    this.sound.playCloset(true);
    this.showBanner('Hidden. Press E to climb out, but not before the danger has passed.');
  },

  /** Ends hiding at once, without any movement: for teleports, new runs and doors that slam. */
  forgetCloset() {
    this.leaveSeat();
    if (this.hideView) this.setClosetDoors(this.hideView.closet, 0);
    this.hideView = null;
    this.isHiding = false;
    this.leaveLodger?.();
    document.getElementById('closet-overlay').classList.add('hidden');
  },

  /** Moves the eyes while climbing in or out, and holds them inside. Returns whether the camera is taken care of. */
  updateHideView(dt) {
    const view = this.hideView;
    if (!view) return false;
    view.time += dt;
    const step = view.leaving ? climbOut(view.time) : climbIn(view.time);
    if (view.leaving && view.was) { // left before you were settled: the doors and your eyes carry on from there
      const share = smooth(Math.min(1, view.time / 0.2));
      step.doors = view.was.doors + (step.doors - view.was.doors) * share;
      step.inside = view.was.inside + (step.inside - view.was.inside) * share;
    }
    view.now = { doors: step.doors, inside: step.inside };
    const { front, eyes, yaw } = view.spots;
    this.setClosetDoors(view.closet, step.doors);
    if (!view.leaving) {
      if (step.turned < 1) {
        this.yaw = turnBetween(view.from.yaw, yaw, step.turned);
        this.pitch = view.from.pitch * (1 - step.turned);
      } else {
        const off = Math.atan2(Math.sin(this.yaw - yaw), Math.cos(this.yaw - yaw));
        this.yaw = yaw + Math.max(-0.55, Math.min(0.55, off));
        this.pitch = Math.max(-0.3, Math.min(0.3, this.pitch));
      }
      if (step.done) document.getElementById('closet-overlay').classList.remove('hidden');
      if (step.inside > 0.5) this.playerPos.set(front.x, this.playerPos.y, front.z); // where you will stand when you come out
    }
    const outside = view.leaving ? { x: front.x, y: this.camHeight, z: front.z } : view.from;
    this.camera.position.set(
      outside.x + (eyes.x - outside.x) * step.inside,
      outside.y + (eyes.y - outside.y) * step.inside + (this.settings?.headBob === false ? 0 : stepOver(view.time / (view.leaving ? CLOSET_OUT_SECONDS : CLOSET_IN_SECONDS))), // over the sill and down on your feet
      outside.z + (eyes.z - outside.z) * step.inside,
    );
    if (view.leaving && step.done) this.forgetCloset();
    return true;
  },

  /** Somebody else climbs in or out: the doors of the nearest wardrobe open and close. */
  swingNearestCloset(point) {
    const closets = this.activeRooms.flatMap((room) => room.interactables.filter((item) => item.closet));
    const nearest = closets.reduce((best, item) => (item.worldPos.distanceTo(point) < (best?.worldPos.distanceTo(point) ?? 5) ? item : best), null);
    if (nearest && nearest.closet !== this.hideView?.closet) nearest.closet.swing = SWING_SECONDS;
  },

  // ---------------------------------------------------------------- drawers
  /**
   * Makes the four drawers of a dresser usable. `spot` is its place in the room, `index` 0 or 1.
   * Everything is worked out from the run's seed, so all players find the same things, each for themselves.
   */
  fitDrawers(dresser, spot, index, roomNum, originVec, keyDoor, interactables) {
    const rng = createSeededRng((this.sessionSeed ^ 0x51ed270b) + roomNum * 7919 + index * 104729);
    const dx = Math.sin(spot.rotY);
    const dz = Math.cos(spot.rotY);
    const at = (x, y, out) => new THREE.Vector3(spot.x + dz * x + dx * out, y, spot.z - dx * x + dz * out).add(originVec);
    const filled = fillDrawers(rng, keyDoor);
    const drawers = (this.difficulty.rules?.includes('empty_drawers') ? thinOut(filled, roomNum, index) : filled).map((content, i) => {
      const { part, x, y } = DRAWERS[i];
      const slider = dresser.getObjectByName(part) ?? null;
      const drawerIndex = index * DRAWERS.length + i;
      const lost = this.lostIn?.(roomNum, drawerIndex) ?? null; // something that somebody misses lies here instead
      const find = lost ?? content.find;
      const junk = lost ? content.junk.filter(({ kind }) => kind !== lost.kind) : content.junk;
      const [shut, pulled] = [at(x, y, 0.56), at(x, y, 0.56 + DRAWER_SLIDE)]; // its front, which is what you look at to close it again
      const drawer = {
        shut, pulled,
        type: 'drawer', near: true, reach: 2.6, drawerIndex, looted: false,
        worldPos: shut, title: 'Drawer', desc: 'Open', find, junk, slider, slide: 0, open: false, filled: false,
        markLooted: () => {
          // The key to the next door is never remembered: whoever dies with it has to find it again.
          if (drawer.find?.kind !== 'roomkey') this.noteTaken(roomNum, `drawer-${drawer.drawerIndex}`);
          drawer.looted = true; drawer.find = null; if (drawer.loot) drawer.loot.done = true; if (drawer.tag) drawer.tag.visible = false; },
        onInteract: () => this.pullDrawer(drawer, drawers),
      };
      if (lost && slider) { // its luggage tag hangs out over the front, so that nobody has to open every drawer
        drawer.tag = luggageTag();
        drawer.tag.position.set(...TAG_SPOTS[part], TAG_FRONT);
        drawer.tag.rotation.set(-0.06, 0, 0.12);
        slider.add(drawer.tag);
        drawer.desc = 'A paper tag hangs out of it';
      }
      // The drawer with the key does not close properly: a small hint for those who look.
      if (find?.kind === 'roomkey') { drawer.ajar = 0.05; drawer.slide = drawer.ajar; if (slider) slider.position.z = drawer.ajar; }
      drawer.loot = {
        type: 'loot', near: true, reach: 2.6, done: true, worldPos: at(x, y + 0.02, DRAWER_SLIDE + FIND_AT), title: '', desc: 'Take', drawer, // where the thing lies when the drawer is open
        onInteract: () => this.takeFind(drawer),
      };
      interactables.push(drawer, drawer.loot);
      return drawer;
    });
    return drawers;
  },

  /** Lays the things into a drawer the first time it is opened. */
  fillDrawer(drawer) {
    if (drawer.filled) return;
    drawer.filled = true;
    this.noteDrawer();
    const place = drawer.slider?.getObjectByName(`${drawer.slider.name}_place`) ?? null;
    if (!place) return;
    const lay = (kind, x, z, turn) => {
      const thing = copyPiece(kind);
      if (!thing) return null;
      thing.position.set(x, 0, z);
      thing.rotation.y = turn;
      place.add(thing);
      return thing;
    };
    drawer.junk.forEach(({ kind, x, z, turn }) => lay(kind, x, z - 0.08, turn)); // a little back, where the front does not hide them
    if (drawer.find && drawer.find.kind !== 'spider') drawer.thing = lay(drawer.find.kind === 'battery' && !this.hasItem('flashlight') ? 'lighterfuel' : drawer.find.kind, 0, FIND_AT, 0.35);
    if (drawer.find?.lost && drawer.thing) {
      const tag = luggageTag(true);
      tag.position.set(0.11, 0.012, 0.03);
      drawer.thing.add(tag);
    }
  },

  pullDrawer(drawer, drawers) {
    const opening = !drawer.open;
    // An open drawer hides the ones below it, so only one stands open at a time.
    drawers.forEach((other) => { if (other !== drawer && other.open) this.setDrawer(other, false); });
    if (opening) this.fillDrawer(drawer);
    this.setDrawer(drawer, opening);
    this.reachFor(drawer.worldPos, 'pull');
    this.sound.playDrawerSlide(opening);
    if (opening && drawer.find?.kind === 'spider') {
      drawer.markLooted();
      this.wakeThimble(drawer);
    } else if (opening && !drawer.find) drawer.looted = true;
  },

  setDrawer(drawer, open) {
    drawer.open = open;
    drawer.desc = open ? 'Close' : drawer.find?.lost ? 'A paper tag hangs out of it' : 'Open';
    if (drawer.shut) drawer.worldPos = open ? drawer.pulled : drawer.shut;
    (this.movingDrawers ??= new Set()).add(drawer);
    drawer.loot.title = findLabel(drawer.find, this.sessionSeed);
    drawer.loot.done = !open || !drawer.find || drawer.find.kind === 'spider';
  },

  /** Puts a find into the bag. Returns false, and leaves it where it is, when there is no room or use for it. */
  keepFind(find) {
    const stack = (id, name) => this.addItem({ id, name, icon: '', charges: 1, maxCharges: id === 'crucifix' ? 1 : 3 });
    if (find.lost) { this.keepLost(find); return true; }
    switch (find.kind) {
      case 'roomkey':
        if (!this.addItem(roomKey(find.door, this.sessionSeed))) return false;
        this.showBanner(`🔑 The key to Door ${this.doorNo(find.door)}!`);
        return true;
      case 'coins_small': case 'coins_large':
        this.gold += find.gold;
        this.noteGold();
        this.flyCoins(Math.min(9, 2 + Math.floor(find.gold / 2)));
        return true;
      case 'crucifix': return stack('crucifix', 'Do Not Disturb sign') && (this.showBanner('🔕 A DO NOT DISTURB sign! Hold it up [Q] when somebody reaches you.'), true);
      case 'vitamins': return stack('vitamins', 'Night coffee') && (this.showBanner('☕ A sip of night coffee. Press Q to drink it.', 2600), true);
      case 'lockpicks': return stack('lockpick', 'Pass key') && (this.showBanner('🗝️ A pass key. It opens one locked door, but the bells hear it.', 2600), true);
      case 'bandage':
        if (this.hp >= 100) return false;
        this.hp = Math.min(100, this.hp + 20);
        this.showBanner('🩹 Bandaged: 20 health back.', 2600);
        return true;
      case 'battery': {
        const lamps = this.inventory.filter((item) => ['flashlight', 'lighter'].includes(item.id) && item.charges < item.maxCharges - 2);
        if (!lamps.length) return false;
        lamps.forEach((item) => { item.charges = Math.min(item.maxCharges, item.charges + 45); });
        this.showBanner('✨ Your light burns longer again.', 2600);
        return true;
      }
      default: return false;
    }
  },

  takeFind(drawer) {
    const { find, thing } = drawer;
    if (!find || drawer.loot.done) return;
    if (find.kind === 'roomkey' && isSpentKey(roomKey(find.door), this.currentRoomNum)) { // you carry one key at a time: an old one must not replace it
      this.showBanner('That door is already open. Leave the key.', 2600);
      return;
    }
    if (!this.keepFind(find)) {
      this.showBanner({ bandage: 'You are not hurt. Leave the bandage for later.', battery: 'Your light is full. Leave this for later.' }[find.kind] ?? 'You cannot carry any more of these.', 2600);
      return;
    }
    drawer.markLooted();
    this.reachFor(drawer.loot.worldPos, 'take', thing);
    if (find.gold) this.sound.playCoins(find.gold / 2);
    else if (find.kind === 'bandage') this.sound.playRustle();
    else this.sound.playPickupChime();
    this.updateHUD();
    this.updateInventoryUI();
  },

  /** Coins jump from the drawer to the gold counter in the corner. */
  flyCoins(count) {
    const counter = document.getElementById('gold-count')?.getBoundingClientRect();
    if (!counter) return;
    for (let i = 0; i < count; i++) {
      const coin = document.createElement('span');
      coin.className = 'flying-coin';
      const from = { x: window.innerWidth / 2 + (Math.random() - 0.5) * 90, y: window.innerHeight * 0.62 + (Math.random() - 0.5) * 50 };
      document.getElementById('hud-layer').append(coin);
      const flight = coin.animate([
        { transform: `translate(${from.x}px, ${from.y}px) scale(0.6)`, opacity: 0 },
        { transform: `translate(${from.x + (Math.random() - 0.5) * 80}px, ${from.y - 70 - Math.random() * 40}px) scale(1.1)`, opacity: 1, offset: 0.35 },
        { transform: `translate(${counter.left + 4}px, ${counter.top + 3}px) scale(0.7)`, opacity: 1 },
      ], { duration: 620 + i * 55, easing: 'cubic-bezier(0.4, 0, 0.5, 1)' });
      flight.onfinish = flight.oncancel = () => coin.remove();
    }
  },

  // ---------------------------------------------------------------- the hand
  /** Stretches the left hand toward something: to pull it, or to pick it up and bring it back. */
  reachFor(point, action, thing = null) {
    this.dropCarried();
    this.reach = { point: point.clone(), action, thing, time: 0 };
    this.viewmodel?.dip(); // the other hand gives way a little
  },

  dropCarried() {
    if (this.reach?.thing) this.reach.thing.parent?.remove(this.reach.thing); // shared geometry: nothing to dispose
    this.reach = null;
    if (this.reachArm) this.reachArm.visible = false;
  },

  updateReach(dt) {
    const { reach } = this;
    if (!reach) return;
    if (!this.reachArm) {
      this.reachArm = copyPiece('arm') ?? new THREE.Group();
      this.reachArm.traverse((part) => { part.castShadow = false; part.frustumCulled = false; });
      this.camera.add(this.reachArm);
    }
    const arm = this.reachArm;
    reach.time += dt;
    const p = Math.min(1, reach.time / REACH_SECONDS);
    const out = p < 0.36 ? smooth(p / 0.36) : 1 - smooth((p - 0.36) / 0.64);
    this.camera.updateMatrixWorld();
    this.camera.worldToLocal(goal.copy(reach.point));
    way.copy(goal).sub(shoulder);
    const far = Math.min(way.length() - 0.05, 0.95); // the arm does not become longer than an arm
    way.normalize();
    const hand = 0.25 + (far - 0.25) * out;
    arm.visible = true;
    arm.position.copy(shoulder).addScaledVector(way, hand - 0.55);
    arm.position.y -= (1 - out) * 0.22;
    arm.quaternion.setFromUnitVectors(ahead, way);
    const grips = p > 0.3;
    const open = arm.getObjectByName('handOpen');
    const grip = arm.getObjectByName('handGrip');
    if (open) open.visible = !grips;
    if (grip) grip.visible = grips;
    if (reach.thing && p > 0.34) {
      if (reach.thing.parent !== arm) { arm.add(reach.thing); reach.thing.rotation.set(0.5, 0.4, 0); }
      reach.thing.position.set(0, -0.03, -0.6);
    }
    if (p >= 1) this.dropCarried();
  },

  /** Drawers slide and other people's wardrobes swing; called every frame. */
  updateCloseUps(dt) {
    this.movingDrawers?.forEach((drawer) => {
      if (slideDrawer(drawer, drawer.open ? DRAWER_SLIDE : 0, dt)) this.movingDrawers.delete(drawer);
      if (drawer.slider) drawer.slider.position.z = drawer.slide;
    });
    this.activeRooms.forEach((room) => room.interactables.forEach(({ closet }) => {
      if (!closet?.swing) return;
      closet.swing = Math.max(0, closet.swing - dt);
      const t = 1 - closet.swing / SWING_SECONDS;
      this.setClosetDoors(closet, t < 0.4 ? smooth(t / 0.4) : 1 - smooth((t - 0.4) / 0.6));
    }));
    this.updateReach(dt);
  },
};

export function installCloseUps(GameClass) {
  Object.assign(GameClass.prototype, closeUpMethods);
}
