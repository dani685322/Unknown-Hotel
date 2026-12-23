// Door 52: the Lost Property office. A counter with six things for sale, a bell, a warm stove, and Mister Lost.
// Added to the game's class. What is sold and when is in data/lostProperty.js.
import * as THREE from 'three';
import { copyPiece } from './props/hotelModels.js';
import { createCreature } from './entities/monsterModels.js';
import { createHalo } from './graphics/Glow.js';
import { share } from './core/smoothing.js';
import { LOST_PROPERTY_DOOR, WARES, canBuy } from './data/lostProperty.js';

const WELCOME = ['Lost something?', 'Take your time. They all did.', 'Everything here is looking for somebody.'];
const THANKS = ['Take good care of it. Its last owner did not.', 'It suits you better than him.', 'If you find your way out, keep it.', 'One thing less to dust. Thank you.'];
const POOR = ['I would, but the hotel counts every coin.', 'Come back when you have found a little more. Look in the drawers.'];
const pick = (list) => list[Math.floor(Math.random() * list.length)];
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

function priceTag(price) {
  const canvas = document.createElement('canvas');
  canvas.width = 128;
  canvas.height = 72;
  const pen = canvas.getContext('2d');
  pen.fillStyle = '#e6d6ae';
  pen.fillRect(0, 0, 128, 72);
  pen.strokeStyle = '#7a4a1c';
  pen.lineWidth = 4;
  pen.strokeRect(5, 5, 118, 62);
  pen.fillStyle = '#5a1510';
  pen.font = '800 46px Cinzel, Georgia, serif';
  pen.textAlign = 'center';
  pen.textBaseline = 'middle';
  pen.fillText(String(price), 64, 39);
  const map = new THREE.CanvasTexture(canvas);
  map.encoding = THREE.sRGBEncoding;
  return new THREE.Mesh(new THREE.PlaneGeometry(0.16, 0.09), new THREE.MeshBasicMaterial({ map, userData: { disposeMap: true } })); // drawn for this room alone
}

export const shopMethods = {
  setupLostProperty(group, originVec, plan, interactables) {
    const { wares = [], keeper, bell, placements } = plan;
    const shop = { keeper: null, wares: [], greeted: false, warm: null, sold: 0 };
    this.lostProperty = shop;
    wares.slice(0, WARES.length).forEach((spot, i) => {
      const ware = WARES[i];
      const holder = new THREE.Group();
      holder.position.set(spot.x, spot.y, spot.z);
      holder.rotation.y = spot.rotY ?? 0;
      const model = ware.piece === 'torch' ? torch() : copyPiece(ware.piece);
      if (model) { layOnTray(model, ware.piece === 'torch' ? 1.15 : 1.8); holder.add(model); }
      const tag = priceTag(ware.price);
      tag.position.set(0, 0, 0.23); // a little card on the counter, before the tray
      tag.rotation.x = -0.45;
      holder.add(tag);
      const shine = createHalo(0xffd58a, 0.42, 0.3);
      shine.position.y = 0.12;
      holder.add(shine);
      group.add(holder);
      const item = {
        type: 'ware', near: true, reach: 2.7, worldPos: new THREE.Vector3(spot.x, spot.y + 0.1, spot.z).add(originVec),
        title: ware.name, desc: `${ware.price} gold. ${ware.words}`, onInteract: () => this.buyWare(ware, item),
        once: `ware-${ware.id}`, markGone: () => { this.noteTaken(LOST_PROPERTY_DOOR, item.once); item.done = true; item.gone = true; holder.visible = false; }, // there is one of each, also after resuming
      };
      interactables.push(item);
      shop.wares.push(item);
    });
    if (bell) {
      const item = {
        type: 'bell', near: true, reach: 2.6, worldPos: new THREE.Vector3(bell.x, bell.y, bell.z).add(originVec), title: 'Desk bell', desc: 'Ring for service',
        onInteract: () => { this.sound.playDeskBell(); this.reachFor(item.worldPos, 'pull'); this.keeperSays('greet', pick(WELCOME)); },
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
    if (words) this.showBanner(`🧳 “${words}”`, 3600);
  },

  /** Gold that leaves the bag again. If it had been banked at an earlier death it still counts as found, so that what is found later is paid in full, and only once. */
  changeGold(next) {
    const banked = this.goldBanked || 0;
    this.gold = next;
    this.goldBanked = Math.min(banked, next);
    this.bankedSpent = (this.bankedSpent || 0) + banked - this.goldBanked;
  },

  buyWare(ware, item) {
    const verdict = canBuy(ware, { gold: this.gold, hp: this.hp, inventory: this.inventory });
    if (!verdict.ok) {
      if (verdict.poor) this.keeperSays('sorry', pick(POOR));
      else this.showBanner(verdict.why, 2600);
      this.sound.playLockClick(0.5);
      return;
    }
    this.changeGold(this.gold - ware.price);
    if (ware.heals) this.hp = Math.min(100, this.hp + ware.heals);
    else if (ware.fuel) this.inventory.forEach((lamp) => { if (['lighter', 'flashlight'].includes(lamp.id)) lamp.charges = lamp.maxCharges; });
    else this.addItem({ id: ware.id, name: { lockpick: 'Lockpick', flashlight: 'Flashlight', vitamins: 'Vitamins', crucifix: 'Crucifix' }[ware.id], icon: '', charges: ware.id === 'flashlight' ? 100 : 1, maxCharges: ware.id === 'flashlight' ? 100 : ware.max });
    item.markGone();
    this.reachFor(item.worldPos, 'take');
    this.sound.playCoins(6);
    this.keeperSays('sell', pick(THANKS));
    this.award('lost_and_found');
    this.updateHUD();
    this.updateInventoryUI();
  },

  /** Mister Lost looks after his customer, and the stove warms whoever stands beside it. */
  updateLostProperty(dt) {
    const shop = this.lostProperty;
    if (!shop || !this.activeRooms.some((room) => room.roomType === 'lostproperty')) return; // also when Door 053 is open already
    const { keeper } = shop;
    if (keeper) {
      keeper.update(dt);
      const at = keeper.mesh.getWorldPosition(new THREE.Vector3());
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
        this.keeperSays('shy', this.roomOfPlayer().roomType === 'lostproperty' ? 'Do not mind him. He never buys anything.' : '');
      } else if (!this.rushEntity) shop.ducked = false;
      if (!shop.greeted && away < 6.5) {
        shop.greeted = true;
        this.keeperSays('greet', 'Good evening! Lost Property. Nothing follows you in here. Do look around.');
        setTimeout(() => { if (this.lostProperty === shop && this.isAlive) shop.keeper?.play('offer', { next: 'idle' }); }, 2600);
      }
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
