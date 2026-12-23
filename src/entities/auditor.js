// The Night Auditor in the game: set down dark at the far end of its hall, its lamp lit once somebody stands in it, walked, heard, paid, cranked and
// told to the party. What it may do is decided in auditorRules.js, its sounds are in audio/auditorSounds.js. Its eyeshade is the glow-auditor
// glass of the model (blender/auditor.py). Added to the game's class.
import * as THREE from 'three';
import { createCreature } from './monsterModels.js';
import { hasPage } from './coverDrawing.js';
import { createHalo } from '../graphics/Glow.js';
import { RoomLight } from '../graphics/LightPool.js';
import {
  AUDITOR, AUDIT_WORDS, auditDanger, auditKeepsDoor, auditStart, auditState, auditorFits, canCrank, crankAt, createAudit, dismissAudit, lampLevel,
  mergeAudit, owed, ownPlace, pullCrank, readAudit, settleAudit, stepAudit,
} from './auditorRules.js';

const near = (distance, reach) => Math.max(0, 1 - distance / reach);
const byId = (id) => globalThis.document?.getElementById(id) ?? null;
const INSIDE = 1.2; // metres past its door somebody has to stand before the lamp comes on
const TELLS = 0.5; // seconds between two words of the leader while it walks
const GLOW = 0.6; // how strongly the eyeshade glows at full lamp, in its brightest colour: more turns it cream white
const DRAWER = { x: 0, y: 0.34, z: 0.45 }; // its drawer in its own measure: where a friend puts the coins down
const COIN_PLACES = [[0, 0, 0], [0.09, 0, 0.03], [-0.07, 0, 0.07], [0.03, 0, -0.09], [-0.1, 0, -0.03], [0.02, 0.009, 0.02], [0.07, 0, -0.05], [-0.02, 0.018, 0.01]];
let coinShapes = null;
const shared = (thing) => { thing.userData.shared = true; return thing; };

/** A small heap of the coins somebody has put down. */
function coinHeap() {
  coinShapes ??= { disc: shared(new THREE.CylinderGeometry(0.032, 0.032, 0.008, 12)), gold: shared(new THREE.MeshStandardMaterial({ color: new THREE.Color(0xe3b04a).convertSRGBToLinear(), emissive: 0x3a2200, metalness: 0.6, roughness: 0.35 })) };
  const heap = new THREE.Group();
  COIN_PLACES.forEach(([x, y, z], i) => {
    const coin = new THREE.Mesh(coinShapes.disc, coinShapes.gold);
    coin.position.set(x, 0.008 + y, z);
    coin.rotation.set((i % 3) * 0.08, i, (i % 2) * 0.1);
    heap.add(coin);
  });
  return heap;
}

export const auditorMethods = {
  // ---------------------------------------------------------------- called and put away
  /** Sets it down, dark, at the far end of an ordinary hallway. Returns whether it came (the hour is the chooser's business). */
  spawnAuditor(room = this.currentRoomData, fromNetwork = false) {
    if (this.auditorEntity || !room?.hall || !auditorFits(room, this.floorNow)) return false;
    if (!fromNetwork) this.multiplayer.broadcast({ type: 'spawnEntity', entityType: 'auditor', room: this.currentRoomNum });
    room.audited = false;
    const start = auditStart(this.hotel[room.roomNum], room.colliders);
    const creature = createCreature('auditor');
    const mesh = new THREE.Group();
    mesh.add(creature.mesh);
    mesh.position.set(start.x, 0, start.z);
    mesh.rotation.y = start.heading;
    creature.play('walk', { fade: 0 });
    if (creature.current) creature.current.paused = true;
    const a = { id: this.nextEntityId('auditor'), mesh, creature, lamp: this.fitAuditorLamp(creature), state: null, room, coins: null, last: { x: start.x, z: start.z }, lastOwed: 0, sinceTold: 0, counted: false, owed: 0 };
    const item = (type, title, desc, reach, onInteract) => ({ type, near: true, done: true, reach, worldPos: new THREE.Vector3(), title, desc, onInteract });
    a.items = [
      item('auditorCrank', AUDIT_WORDS.prompt, AUDIT_WORDS.promptDesc, 1.9, () => this.pullAuditCrank()),
      item('auditorDrawer', AUDIT_WORDS.drawer, '', 2.6, () => this.settleForAnother()),
    ];
    room.interactables.push(...a.items);
    this.interactables.push(...a.items);
    this.auditorEntity = a;
    this.scene.add(mesh);
    this.drawAuditorLamp(a, 0);
    this.updateHUD();
    return true;
  },
  /** It has gone, or its hall is left behind (`leaving`: it still plays its goodbye), or everything starts afresh. */
  clearAuditor(leaving = false) {
    const a = this.auditorEntity;
    if (!a) return;
    for (const list of [a.room.interactables, this.interactables]) for (const item of a.items) {
      const at = list?.indexOf(item) ?? -1;
      if (at >= 0) list.splice(at, 1);
    }
    this.dropAuditCoins(a);
    this.showAuditBill(null);
    if (leaving && a.state && a.state.mode !== 'gone') { this.sendOff('auditorEntity', 'auditor'); return; }
    this.auditorEntity = null;
    this.disposeEntityMesh(a.mesh);
  },

  // ---------------------------------------------------------------- every frame
  updateAuditor(dt) {
    const a = this.auditorEntity;
    if (!a) return;
    const { room } = a;
    if (this.hotelRooms.get(room.roomNum) !== room || room.roomNum < this.firstOpenRoom) { this.clearAuditor(); return; } // its hall is shut off
    const leads = this.leadsHere(room.roomNum);
    const guests = this.auditGuests(room);
    if (!a.state) { // dark at the far end: only the leader's game says whom it audits, and not before somebody stands in the hall
      if (!leads || !guests.some(({ deep, down }) => deep && !down)) { a.creature.update(dt); return; }
      this.lightAuditor(a, createAudit({ hall: this.hotel[room.roomNum], colliders: room.colliders, guests, factor: this.difficulty?.warning }));
      this.tellAudit(a);
    }
    const { state } = a;
    const events = stepAudit(state, dt, { guests, me: this.multiplayer.myId, leads, danger: this.somethingElseAbout('auditor') });
    for (const event of events) {
      this.auditorEvent(a, event, leads);
      if (this.auditorEntity !== a) return; // gone
    }
    if (leads && state.mode === 'walks' && (a.sinceTold += dt) >= TELLS) this.tellAudit(a);
    this.drawAuditor(a, dt);
  },
  /** Everybody it may audit, as the rules want to see them: `inside` its hall, and `deep` enough in it to light the lamp. */
  auditGuests(room) {
    const { origin, length } = room;
    const inHall = (z) => z <= origin.z + 0.2 && z >= origin.z - length - 0.2;
    const guest = (id, x, z, gold, hiding, down) => ({ id, x, z, gold, hiding, down, inside: inHall(z), deep: inHall(z) && z <= origin.z - INSIDE });
    // Whoever is still climbing out of a wardrobe cannot step aside yet: it waits until their feet are on the floor.
    const guests = [guest(this.multiplayer.myId, this.playerPos.x, this.playerPos.z, this.gold, Boolean(this.isHiding || this.hideView?.leaving), !this.isAlive)];
    this.multiplayer.remotePlayers?.forEach((av, id) => {
      if (id !== this.multiplayer.botId && !this.multiplayer.isApart?.(av)) guests.push(guest(id, av.targetPos.x, av.targetPos.z, av.gold ?? 0, av.hiding || av.wardrobe?.phase === 'out', av.hp <= 0));
    });
    return guests;
  },
  inAuditHall({ room }) {
    const { z } = this.playerPos;
    return z <= room.origin.z + 0.6 && z >= room.origin.z - room.length - 0.6;
  },
  /** How loud it is where you are: never silent in its own hall, faint through the door. */
  auditLoud(a) {
    const level = near(Math.hypot(this.playerPos.x - a.mesh.position.x, this.playerPos.z - a.mesh.position.z), 26);
    return this.inAuditHall(a) ? Math.max(0.25, level) : level * 0.6;
  },
  auditName(id) { return String(this.multiplayer.remotePlayers?.get(id)?.name ?? id ?? 'A friend').slice(0, 24); },
  /** Its lamp comes on: whoever stands in the hall sees it, hears it and reads whose account it is. */
  lightAuditor(a, state) {
    a.state = state;
    a.lastOwed = owed(state);
    a.mesh.position.set(state.x, 0, state.z);
    a.mesh.rotation.y = state.heading;
    a.last = { x: state.x, z: state.z };
    if (state.mode === 'looks') this.auditClip(a, 'count');
    if (!this.inAuditHall(a)) return;
    this.sound.playAuditorLamp?.(this.auditLoud(a));
    this.meet?.('auditor');
    this.maybeShowHint?.('auditor');
    if (!auditKeepsDoor(state)) return; // an empty purse, or closed already
    const words = state.account === this.multiplayer.myId ? AUDIT_WORDS.lights(owed(state)) : AUDIT_WORDS.lightsFor(this.auditName(state.account), owed(state));
    this.showBanner(`⚡ ${words}`, 5000);
  },
  /** A clip from its start, at its pace. */
  auditClip(a, clip, scale = 1, once = false) {
    const { creature } = a;
    if (creature.current?.getClip().name === clip) creature.current.reset().play();
    else creature.play(clip, { fade: 0.1, next: once ? '' : null });
    if (creature.current) { creature.current.paused = false; creature.current.timeScale = scale; }
  },
  auditorEvent(a, event, leads) {
    const { state } = a;
    const here = this.inAuditHall(a);
    const level = this.auditLoud(a);
    if (event === 'walks' || event === 'waits' || event === 'recovers') this.auditClip(a, 'walk');
    else if (event === 'counts') {
      this.auditClip(a, 'count', AUDITOR.counts / state.counts); // its two clanks fall where the rules print them
      if (here && !a.counted && state.account === this.multiplayer.myId) { a.counted = true; this.showBanner(`⚡ ${AUDIT_WORDS.counts}`, 3000); }
    } else if (event === 'charges') { this.auditClip(a, 'charge', 1, true); this.sound.playCashDrawer?.(level); }
    else if (event === 'takes') { this.auditClip(a, 'charge', 1, true); this.sound.playCashDrawer?.(level * 0.6); }
    else if (event === 'tallies') this.auditClip(a, 'count');
    else if (event === 'reads') { this.auditClip(a, 'count'); this.sound.playReceiptPunch?.(level); }
    else if (event === 'rings') { this.auditClip(a, 'count'); this.sound.playNoSale?.(level); }
    else if (event === 'fetches') { this.auditClip(a, 'walk'); if (state.settled?.how === 'coins') this.dropAuditCoins(a, state.settled); }
    else if (event === 'bows') {
      this.auditClip(a, 'bow', 1, true);
      this.sound.playPaperTear?.(level);
      if (here && state.why === 'nil') this.showBanner(AUDIT_WORDS.nil, 4200);
    } else if (event === 'leaves') {
      this.auditClip(a, 'banish', 1, true);
      if (here && state.why === 'closed') this.showBanner(AUDIT_WORDS.closed, 3600);
    } else if (event === 'prints') {
      if (state.mode === 'walks') this.sound.playTypeBars?.(level);
      const bill = owed(state);
      if (bill > a.lastOwed) this.sound.playAuditorBell?.(level, bill - state.base);
      a.lastOwed = bill;
    } else if (event === 'clank') this.sound.playAuditorClank?.(level);
    else if (event === 'hits') { this.auditorHits(a); return; }
    else if (event === 'pockets') { this.dropAuditCoins(a); if (level > 0.02) this.sound.playCoins?.(3); }
    else if (event === 'settled') this.auditSettledByAnother(a, here);
    else if (event === 'caught') { if (here) this.showBanner(`⚡ ${AUDIT_WORDS.caughtOther(this.auditName(state.caught?.who))}`, 3600); }
    else if (event === 'refund') this.auditRefund(a);
    else if (event === 'gone') {
      if (leads) this.tellAudit(a);
      a.room.audited = true;
      this.clearAuditor();
      this.updateHUD();
      return;
    }
    if (leads && event !== 'prints' && event !== 'clank') this.tellAudit(a);
  },
  auditSettledByAnother(a, here) {
    const { settled } = a.state;
    if (!settled || settled.by === this.multiplayer.myId) return;
    if (settled.how === 'coins') this.dropAuditCoins(a, settled);
    if (!here) return;
    const who = this.auditName(settled.by);
    this.showBanner(`✨ ${settled.how === 'coins' ? AUDIT_WORDS.paidFor(who, settled.paid) : settled.how === 'crank' ? AUDIT_WORDS.crankBy(who) : AUDIT_WORDS.receiptFor(who)}`, 3600);
  },
  /** Its drawer has found you. The sign still turns it away; god mode and the moment after getting up are left alone. */
  auditorHits(a) {
    const { state } = a;
    if (this.godmode || this.mercy > 0 || this.atPeace?.() || this.tryCrucifixBanish('the Night Auditor')) { dismissAudit(state); this.tellAudit(a, true); return; }
    const gold = Math.min(this.gold, state.caught.gold);
    this.auditPay(a, gold);
    this.sound.playScare?.('auditor');
    this.triggerJumpscareVisual('auditor');
    this.screenShake = 0.3;
    this.damagePlayer(AUDITOR.damage, 'The Night Auditor', AUDIT_WORDS.tip);
    this.showBanner(`⚡ ${AUDIT_WORDS.caught(gold)}`, 4200);
    this.tellAudit(a, true);
  },
  /** Gold that leaves the bag for its drawer. What of it had been banked is remembered, in case it has to come back. */
  auditPay(a, gold) {
    if (!(gold > 0)) return;
    const banked = this.bankedSpent || 0;
    this.changeGold(this.gold - gold);
    a.owed = (this.bankedSpent || 0) - banked;
    this.updateHUD();
  },
  /** Somebody else closed the account a moment before you: what you gave comes back. */
  auditRefund(a) {
    const { how, paid } = a.state.refund ?? {};
    if (!how) return;
    if (how === 'receipt') this.addItem({ id: 'receipt', name: 'Paid receipt', icon: '🧾', charges: 1, maxCharges: 2 });
    else if (paid > 0) { // the same gold as before: whatever of it had been banked is not found a second time
      this.bankedSpent = (this.bankedSpent || 0) - (a.owed || 0);
      this.goldBanked = (this.goldBanked || 0) + (a.owed || 0);
      a.owed = 0;
      this.gold += paid;
      this.sound.playCoins?.(paid);
    }
    this.dropAuditCoins(a);
    this.showBanner(`✨ ${AUDIT_WORDS.refund}`, 3600);
    this.updateHUD();
  },

  // ---------------------------------------------------------------- how it is got past
  /** Q in its hall, for the guest it audits: a receipt is shown first, otherwise the coins are put down. Returns whether Q was about the account. */
  settleAuditor() {
    const a = this.auditorEntity;
    if (!a?.state || !this.isAlive || a.state.account !== this.multiplayer.myId || !auditKeepsDoor(a.state) || !this.inAuditHall(a)) return false;
    if (this.inventory[this.selectedSlot]?.id === 'crucifix') return false; // the sign is in your hand: Q holds it up
    return this.settleAccount(a);
  },
  /** E at its drawer: a friend settles the account on purpose, so that nobody pays by pressing Q for coffee. */
  settleForAnother() {
    const a = this.auditorEntity;
    if (a?.state && this.isAlive && !this.isHiding) this.settleAccount(a);
  },
  settleAccount(a) {
    const receipts = this.inventory.find((item) => item.id === 'receipt')?.charges ?? 0;
    const { paid, how, why } = settleAudit(a.state, { id: this.multiplayer.myId, x: this.playerPos.x, z: this.playerPos.z, gold: this.gold, receipts });
    if (how === 'receipt') { this.consumeItem('receipt', 1); this.showBanner(`✨ ${AUDIT_WORDS.receipt}`, 3600); }
    else if (how === 'coins') { this.auditPay(a, paid); this.sound.playCoins?.(paid); this.dropAuditCoins(a, a.state.settled); this.showBanner(`✨ ${AUDIT_WORDS.paid(paid)}`, 3600); }
    else if (why === 'closed') return false;
    else {
      this.sound.playLockClick?.(0.5);
      this.showBanner(why === 'late' ? `⚡ ${AUDIT_WORDS.late}` : AUDIT_WORDS.poor, 2600);
      return true;
    }
    this.tellAudit(a, true);
    return true;
  },
  /** E at its crank, which only reaches it from beside the crank and only while the crank stands still. */
  pullAuditCrank() {
    const a = this.auditorEntity;
    if (!a?.state || !this.isAlive || this.isHiding) return;
    if (pullCrank(a.state, this.multiplayer.myId, this.playerPos)) {
      this.reachFor?.(a.items[0].worldPos, 'pull');
      this.sound.playAuditorClank?.(1);
      this.showBanner(`✨ ${AUDIT_WORDS.crank}`, 3600);
      this.tellAudit(a, true);
    } else if (auditDanger(a.state)) this.showBanner(AUDIT_WORDS.turning, 2600);
  },
  /** The way on stays shut while an account is open in this room. Returns whether it did. */
  auditorHoldsDoor(room) {
    const a = this.auditorEntity;
    if (!a?.state || a.room !== room || !auditKeepsDoor(a.state)) return false;
    this.sound.playLockClick?.(0.9);
    this.showBanner(`🔒 ${AUDIT_WORDS.door}`, 3600);
    return true;
  },

  // ---------------------------------------------------------------- how it looks
  /** The eyeshade gets a material of its own, so that only this one burns, and a little pool of light on the floor before it. */
  fitAuditorLamp(creature) {
    const glass = [];
    creature.mesh.traverse((part) => { if (part.isMesh && part.material?.name === 'glow-auditor') glass.push(part); });
    const material = glass[0]?.material.clone() ?? null;
    if (material) { material.userData = {}; glass.forEach((part) => { part.material = material; }); }
    const body = creature.mesh.getObjectByName('body') ?? creature.mesh;
    const light = new RoomLight(0x8dffa0, 0, 3.2);
    light.priority = 4;
    light.position.set(0, 0.42, 0.3);
    body.add(light);
    let halo = null;
    if (hasPage()) {
      halo = createHalo(0x8affa8, 0.55, 0.32);
      halo.position.set(0, 0.5, 0.06);
      body.add(halo);
    }
    const colour = material?.emissive;
    return { material, strength: GLOW / Math.max(colour?.r ?? 0, colour?.g ?? 0, colour?.b ?? 0, 0.05), light, halo };
  },
  drawAuditorLamp(a, level) {
    const { material, strength, light, halo } = a.lamp;
    if (material) material.emissiveIntensity = strength * level;
    light.intensity = 0.8 * level;
    if (halo) { halo.material.opacity = 0.32 * level; halo.visible = level > 0 && this.settings?.haloes !== false; }
  },
  drawAuditor(a, dt) {
    const { state, creature, mesh, room } = a;
    mesh.position.set(state.x, 0, state.z);
    const turn = state.heading - mesh.rotation.y;
    mesh.rotation.y += Math.atan2(Math.sin(turn), Math.cos(turn)) * Math.min(1, dt * 12);
    const speed = Math.hypot(state.x - a.last.x, state.z - a.last.z) / Math.max(dt, 1e-3);
    a.last = { x: state.x, z: state.z };
    const walking = creature.current?.getClip().name === 'walk';
    if (walking) creature.current.paused = speed < 0.05; // it stands, and its crank may be taken
    creature.update(dt, walking ? Math.min(speed, AUDITOR.fastest) : null);
    mesh.visible = !this.activeRooms?.length || this.activeRooms.includes(room);
    this.drawAuditorLamp(a, lampLevel(state));
    this.drawAuditPrompts(a);
    this.showAuditBill(a);
  },
  /** E on its crank or at its drawer, only where it can do something. */
  drawAuditPrompts(a) {
    const { state, items: [crank, drawer] } = a;
    const free = this.isAlive && !this.isHiding && auditKeepsDoor(state);
    const at = crankAt(state);
    crank.worldPos.set(at.x, 0.48, at.z);
    const own = ownPlace(state, this.playerPos);
    const beside = own.x >= AUDITOR.crank.side && Math.hypot(own.x - AUDITOR.crank.x, own.z - AUDITOR.crank.z) <= AUDITOR.crank.reach;
    const ready = free && canCrank(state, this.playerPos);
    crank.done = !(free && beside && (ready || auditDanger(state)));
    crank.desc = ready ? AUDIT_WORDS.promptDesc : AUDIT_WORDS.turning;
    const [sin, cos] = [Math.sin(state.heading), Math.cos(state.heading)];
    drawer.worldPos.set(state.x + DRAWER.x * cos + DRAWER.z * sin, DRAWER.y, state.z - DRAWER.x * sin + DRAWER.z * cos);
    drawer.done = !(free && state.mode !== 'charges' && state.account !== this.multiplayer.myId);
    if (!drawer.done) drawer.desc = AUDIT_WORDS.billFor(this.auditName(state.account), owed(state));
  },
  /** What the strip says now, under the door number: for its guest with [Q], for everybody else in the hall by name. */
  showAuditBill(a) {
    const state = a?.state;
    const shown = Boolean(state && auditKeepsDoor(state) && this.inAuditHall(a));
    const mine = shown && state.account === this.multiplayer.myId;
    const words = !shown ? '' : mine ? AUDIT_WORDS.bill(owed(state)) : AUDIT_WORDS.billFor(this.auditName(state.account), owed(state));
    if (words === (this.auditBillShown ?? '')) return;
    this.auditBillShown = words;
    const line = byId('audit-bill');
    if (!line) return;
    line.textContent = words;
    line.classList.toggle('hidden', !words);
    line.classList.toggle('is-mine', mine);
  },
  dropAuditCoins(a, at = null) {
    if (a.coins) { this.scene.remove(a.coins); a.coins = null; }
    if (!at) return;
    a.coins = coinHeap();
    a.coins.position.set(at.x, 0, at.z);
    this.scene.add(a.coins);
  },

  // ---------------------------------------------------------------- the party
  tellAudit(a, used = false) {
    a.sinceTold = 0;
    this.tellCover('audit', a.room, { state: auditState(a.state), ...(used ? { used: true } : {}) });
  },
  /** What the leader, or whoever settled, cranked or was caught, has told. A copy that was not there yet is made from the leader's word. */
  hearAudit(msg, fromLeader, from) {
    const room = this.hotelRooms.get(msg.room);
    if (!room) return;
    let a = this.auditorEntity;
    if (!a || a.room !== room) {
      if (!fromLeader || room !== this.currentRoomData || room.audited || msg.state?.mode === 'gone' || !this.spawnAuditor(room, true)) return;
      a = this.auditorEntity;
    }
    if (a.state) { mergeAudit(a.state, msg.state, fromLeader, { from, me: this.multiplayer.myId }); return; }
    const word = fromLeader && readAudit(msg.state);
    if (!word) return;
    if (word.mode === 'gone') { room.audited = true; this.clearAuditor(); return; } // over before this one had lit its lamp
    const state = createAudit({ hall: this.hotel[room.roomNum], colliders: room.colliders, factor: this.difficulty?.warning, account: word.account, base: word.base, at: { x: word.x, z: word.z, heading: word.heading } });
    mergeAudit(state, msg.state, true, { from, me: this.multiplayer.myId });
    this.lightAuditor(a, state);
  },
  /** For somebody who comes into this hall later: how far the visit has got, or that it still stands dark. */
  auditorNews() {
    const a = this.auditorEntity;
    return a && a.room === this.currentRoomData ? { room: a.room.roomNum, ...(a.state ? { state: auditState(a.state) } : { dark: true }) } : null;
  },
  restoreAuditor(saved, from) { if (saved && typeof saved === 'object' && saved.dark !== true) this.hearAudit(saved, true, from); },
};
