// The Lost Property office: a counter with six things, a bell, a warm stove, and Mister Lost, who swaps and does not sell.
// Lost things lie in the drawers on the way here (closeUpMethods.js). What he takes and gives is decided in core/lostThings.js. Added to the game's class.
import * as THREE from 'three';
import { copyPiece } from './props/hotelModels.js';
import { createCreature } from './entities/monsterModels.js';
import { createHalo } from './graphics/Glow.js';
import { share } from './core/smoothing.js';
import { WARES, canUse } from './data/lostProperty.js';
import { LOST, MISTER_LOST, creditsOf, findThing, handOver, takeWare, thingIn } from './core/lostThings.js';
import { placeOf } from './world/floors.js';
import { itemName } from './data/itemNames.js';

const THANKS = ['“Take good care of it. Its last owner did not.”', '“It suits you better than him.”', '“If you find your way out, keep it.”', '“One thing less to dust. Thank you.”'];
const pick = (list) => list[Math.floor(Math.random() * list.length)];
const SPEAKS = 3.4; // seconds for each of his sentences
const place = new THREE.Vector3();
const isOffice = ({ roomType }) => roomType === 'lostproperty';
const STOVE_REACH = 2.6;
const WARMTH = 2.5; // health per second beside the stove

/** The torch without the hand that holds it. */
function torch() {
  const held = copyPiece('held_flashlight');
  if (!held) return null;
  const hand = [];
  held.traverse((part) => { if (part.isMesh && /^(bone|cloth)$/.test(part.material.name)) hand.push(part); });
  hand.forEach((part) => part.parent.remove(part));
  held.rotation.y = Math.PI + 0.55; // lying there, the glass toward the customer
  const stand = new THREE.Group();
  stand.add(held);
  return stand;
}

/** Puts a thing down in the middle of its tray, whatever its origin. */
function layOnTray(model, size) {
  model.scale.setScalar(size);
  const box = new THREE.Box3();
  model.updateMatrixWorld(true);
  model.traverse((part) => { if (part.isMesh) box.union(new THREE.Box3().setFromBufferAttribute(part.geometry.attributes.position).applyMatrix4(part.matrixWorld)); });
  if (box.isEmpty()) return;
  model.position.x -= (box.min.x + box.max.x) / 2;
  model.position.z -= (box.min.z + box.max.z) / 2;
  model.position.y -= box.min.y;
}

export const shopMethods = {
  // ---------------------------------------------------------------- lost things in the drawers
  /** The lost thing in a drawer as a find, or null. Whatever you have found once is not there again. */
  lostIn(roomNum, drawerIndex) {
    const thing = thingIn(this.sessionSeed, roomNum, drawerIndex);
    if (!thing || this.lostBag?.found.includes(thing.id) || this.lostBag?.brought.includes(thing.id)) return null;
    return { kind: thing.id, lost: true, name: LOST[thing.id].name };
  },
  keepLost({ kind }) {
    const words = findThing(this.lostBag, this.sessionSeed, kind);
    if (!words) return;
    this.showBanner(`🧳 ${words}`, 5000);
    this.maybeShowHint('lost');
  },

  // ---------------------------------------------------------------- the office
  setupLostProperty(group, originVec, plan, interactables) {
    const { wares = [], keeper, bell, placements } = plan;
    const shop = { keeper: null, wares: [], greeted: false, warm: null, lines: [], silent: 0 };
    this.lostProperty = shop;
    wares.slice(0, WARES.length).forEach((spot, i) => {
      const ware = WARES[i];
      const holder = new THREE.Group();
      holder.position.set(spot.x, spot.y, spot.z);
      holder.rotation.y = spot.rotY ?? 0;
      const model = ware.piece === 'torch' ? torch() : copyPiece(ware.piece);
      if (model) { layOnTray(model, ware.piece === 'torch' ? 1.15 : 1.8); holder.add(model); }
      const shine = createHalo(0xffd58a, 0.42, 0.3);
      shine.position.y = 0.12;
      holder.add(shine);
      group.add(holder);
      const item = {
        type: 'ware', near: true, reach: 2.7, worldPos: new THREE.Vector3(spot.x, spot.y + 0.1, spot.z).add(originVec),
        title: ware.name, desc: '', words: ware.words, onInteract: () => this.swapFor(ware, item),
        once: `ware-${ware.id}`, markGone: () => { this.noteTaken(placeOf('lostproperty', this.sessionSeed), item.once); item.done = true; item.gone = true; holder.visible = false; }, // there is one of each, also after resuming
      };
      interactables.push(item);
      shop.wares.push(item);
      if (this.lostBag?.taken.includes(ware.id)) item.markGone();
    });
    this.labelWares();
    if (bell) {
      const item = {
        type: 'bell', near: true, reach: 2.6, worldPos: new THREE.Vector3(bell.x, bell.y, bell.z).add(originVec), title: 'Desk bell', desc: 'Ring for service',
        onInteract: () => { this.sound.playDeskBell(); this.reachFor(item.worldPos, 'pull'); this.askKeeper(); },
      };
      interactables.push(item);
    }
    if (keeper) {
      const creature = createCreature('keeper');
      creature.mesh.position.set(keeper.x, 0, keeper.z);
      creature.mesh.rotation.y = keeper.rotY ?? 0;
      creature.play('idle');
      group.add(creature.mesh);
      shop.keeper = creature;
      shop.home = keeper.rotY ?? 0;
    }
    const stove = placements.find(({ piece }) => /stove|hearth/.test(piece));
    if (stove) shop.warm = new THREE.Vector3(stove.x + Math.sin(stove.rotY ?? 0) * 1.6, 0, stove.z + Math.cos(stove.rotY ?? 0) * 1.6).add(originVec);
  },

  keeperSays(clip, words) {
    const { keeper } = this.lostProperty ?? {};
    keeper?.play(clip, { fade: 0.2, next: 'idle' });
    if (words) this.showBanner(`🧳 ${words}`, SPEAKS * 1000 + 400);
  },
  /** Whatever you have brought lies on the counter now, and he has a word for each of it: one after the other. */
  askKeeper(first = null) {
    const shop = this.lostProperty;
    if (!shop) return;
    const given = handOver(this.lostBag);
    if (!given.length && shop.lines.length) return; // he is still speaking
    const left = creditsOf(this.lostBag);
    shop.lines = given.map(({ name, says }) => ({ clip: 'greet', words: `${name}. ${says}` }));
    if (first) shop.lines.unshift({ clip: 'greet', words: first });
    if (given.length) shop.lines.push({ clip: 'offer', words: MISTER_LOST.choose(left) });
    else shop.lines.push(left ? { clip: 'offer', words: MISTER_LOST.welcome } : { clip: 'sorry', words: MISTER_LOST.bare });
    shop.silent = 0;
    if (given.length) { this.sound.playRustle(); this.award('lost_and_found'); }
    this.labelWares();
  },
  /** The prompts say whether you may take something. */
  labelWares() {
    const may = !this.lostBag || creditsOf(this.lostBag) + this.lostBag.found.length > 0;
    this.lostProperty?.wares.forEach((item) => { item.desc = may ? `Take it. ${item.words}` : `${item.words}. He would like something for it`; });
  },

  /** Gold that leaves the bag again. If it had been banked at an earlier death it still counts as found, so that what is found later is paid in full, and only once. */
  changeGold(next) {
    const banked = this.goldBanked || 0;
    this.gold = next;
    this.goldBanked = Math.min(banked, next);
    this.bankedSpent = (this.bankedSpent || 0) + banked - this.goldBanked;
  },

  swapFor(ware, item) {
    const useful = canUse(ware, { hp: this.hp, inventory: this.inventory });
    if (useful.ok && this.lostBag.found.length) this.askKeeper(); // somebody who goes straight to the counter has brought it all the same
    const taken = useful.ok ? takeWare(this.lostBag, ware.id) : useful;
    if (!taken.ok) {
      this.lostProperty.lines = [];
      if (taken.bare) this.keeperSays('sorry', taken.why);
      else this.showBanner(taken.why, 2600);
      this.sound.playLockClick(0.5);
      return;
    }
    if (ware.heals) this.hp = Math.min(100, this.hp + ware.heals);
    else if (ware.fuel) this.inventory.forEach((lamp) => { if (['lighter', 'flashlight'].includes(lamp.id)) lamp.charges = lamp.maxCharges; });
    else this.addItem({ id: ware.id, name: itemName(ware.id), icon: '', charges: ware.id === 'flashlight' ? 100 : 1, maxCharges: ware.id === 'flashlight' ? 100 : ware.max });
    item.markGone();
    this.reachFor(item.worldPos, 'take');
    this.sound.playPickupChime();
    this.lostProperty.lines = this.lostProperty.lines.filter(({ clip }) => clip === 'greet'); // what he still wanted to say about your things
    this.keeperSays('sell', `${pick(THANKS)}${taken.left ? ` ${MISTER_LOST.choose(taken.left)}` : ''}`);
    this.lostProperty.silent = SPEAKS;
    this.labelWares();
    this.updateHUD();
    this.updateInventoryUI();
  },

  /** Mister Lost looks after his customer, and the stove warms whoever stands beside it. */
  updateLostProperty(dt) {
    const shop = this.lostProperty;
    if (!shop || !this.activeRooms.some(isOffice)) return; // also when the next door is open already
    const { keeper } = shop;
    shop.silent = Math.max(0, shop.silent - dt);
    if (shop.lines.length && !shop.silent && !this.hasAnnouncedMonster()) {
      const { clip, words } = shop.lines.shift();
      this.keeperSays(clip, words);
      shop.silent = SPEAKS;
    }
    if (keeper) {
      keeper.update(dt);
      // Now and then, with nothing to say, he finds something else to do (the clip idle_2).
      shop.fidget = (shop.fidget ?? 5 + Math.random() * 6) - dt;
      if (shop.fidget <= 0) {
        shop.fidget = 12 + Math.random() * 14;
        if (!shop.lines.length && !shop.silent && keeper.current?.getClip().name === 'idle') keeper.play('idle_2', { fade: 0.35, next: 'idle' });
      }
      const at = keeper.mesh.getWorldPosition(place);
      const dx = this.playerPos.x - at.x;
      const dz = this.playerPos.z - at.z;
      const away = Math.hypot(dx, dz);
      const wish = away < 9 ? Math.atan2(dx, dz) - shop.home : 0;
      const turn = Math.max(-0.7, Math.min(0.7, Math.atan2(Math.sin(wish), Math.cos(wish))));
      keeper.mesh.rotation.y += (shop.home + turn - keeper.mesh.rotation.y) * share(dt, 2.5);
      const passing = this.rushEntity?.mesh && Math.abs(this.rushEntity.mesh.position.z - at.z) < 16;
      if (passing && !shop.ducked) {
        shop.ducked = true;
        // Said to customers only: outside the shop you had better hide.
        this.keeperSays('shy', this.roomOfPlayer().roomType === 'lostproperty' ? '“Do not mind him. He never brings anything.”' : '');
      } else if (!this.rushEntity) shop.ducked = false;
      if (!shop.greeted && away < 6.5) {
        shop.greeted = true;
        this.askKeeper('“Good evening! Lost Property. Nothing follows you in here.”');
      }
      if (away > 11) shop.lines.length = 0; // he does not shout after you
    }
    if (shop.warm && this.hp < 100 && Math.hypot(this.playerPos.x - shop.warm.x, this.playerPos.z - shop.warm.z) < STOVE_REACH) {
      const before = Math.floor(this.hp);
      this.hp = Math.min(100, this.hp + WARMTH * dt);
      if (Math.floor(this.hp) !== before) this.updateHUD();
      if (!shop.warmed) { shop.warmed = true; this.showBanner('🩹 The stove is warm. Stay a while: it does you good.', 3200); }
    }
  },
};

export function installShop(GameClass) {
  Object.assign(GameClass.prototype, shopMethods);
}
