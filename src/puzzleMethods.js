// The hotel's puzzles, seen and touched: the fuse box, its lever board and the lift (in the Cellars the coal cage) behind the last door, iron gates
// with a lever, niches behind pictures, and the ride up. What the party tells each other about them and about the errands (errandMethods.js) comes
// in here as well. The rules are in core/puzzles.js and core/leverBoard.js, the board itself in leverMethods.js. Added to the game's class.
import * as THREE from 'three';
import { copyPiece } from './props/hotelModels.js';
import { createHalo } from './graphics/Glow.js';
import { RoomLight } from './graphics/LightPool.js';
import { turnBetween } from './core/closeUp.js';
import { approach } from './core/smoothing.js';
import { readIndexes } from './core/runRules.js';
import { FUSES, FUSE_BOX, chooseFuseSpots, liftRide } from './core/puzzles.js';
import { LEVERS, PACE, fuseTimes, mainFree, readLevers } from './core/leverBoard.js';
import { leverMethods } from './leverMethods.js';
import { KEY_RUN } from './entities/keyRun.js';

const smooth = (t) => { const p = Math.max(0, Math.min(1, t)); return p * p * (3 - 2 * p); };
const GATE_RISE = 3.45;
/** Seconds from the main lever until the lift (or the cage) is there. */
const LIFT_COMES = 5;
/** How far below the cage of the Winding House hangs until the power brings it up, in metres. */
const CAGE_DEPTH = 9;

const box = (w, h, d, color, metalness = 0.3) => new THREE.Mesh(new THREE.BoxGeometry(w, h, d), new THREE.MeshStandardMaterial({ color, metalness, roughness: 0.5 }));

export const puzzleMethods = {
  /** Forgets the puzzles of the last run. */
  resetPuzzles() {
    this.resetErrands();
    this.leaveLine?.();
    this.lockView = null;
    this.ride = null;
    this.viewmodel.root.visible = true;
    this.fuses = null;
    this.lostProperty = null;
    this.movingGates = [];
    document.getElementById('lock-help')?.classList.add('hidden');
    document.getElementById('ride-white')?.style.setProperty('opacity', '0');
  },

  /** A small thing to pick up, with the light that makes you find it. */
  layDown(group, mesh, { x, y = 0, z, rotY = 0 }, color, size = 0.9) {
    mesh.position.set(x, y, z);
    mesh.rotation.y = rotY;
    const shine = createHalo(color, size, 0.6);
    shine.position.set(x, y + 0.12, z);
    shine.userData.isGlow = false; // it marks the thing, so it stays on when lamp glow is turned off
    const light = new RoomLight(color, 0.7, 4);
    light.position.set(x, y + 0.35, z);
    group.add(mesh, shine, light);
    return () => { mesh.visible = false; shine.visible = false; light.intensity = 0; };
  },

  /** What another player of the party has done to a puzzle. */
  receivePuzzle(msg, from) {
    if (msg.what === 'race') { this.takeRace(msg.race, from); return; } // the clock runs in every room
    if (msg.what === 'ring') { this.hearRing(msg, from); return; } // it may still be rolling when Door 061 is open already
    if (this.hearCover?.(msg, from)) return; // mirrors, beams and trains may stand one room behind
    if (msg.what === 'ask') { // somebody has been brought here and does not know what we have done already
      if (msg.room === this.currentRoomNum && this.isAlive) this.multiplayer.party?.send({ type: 'puzzle', what: 'state', room: msg.room, puzzles: this.puzzleState() }, from);
      return;
    }
    if (msg.what === 'state') { if (msg.room === this.currentRoomNum && performance.now() < (this.askedUntil ?? 0)) this.restorePuzzles(msg.puzzles, from); return; }
    if (msg.what === 'lamp') { this.hearLamp(); return; } // the house has noticed, wherever we are
    if (msg.room !== this.currentRoomNum) return; // every room of the hotel is built, so only the one we are in counts
    if (msg.what === 'stamp') this.stampCard(true);
    else if (msg.what === 'bells') this.ringServants(false);
    else if (msg.what === 'lever') this.raiseGate(this.hotelRooms.get(msg.room));
    else if (msg.what === 'errand' || msg.what === 'errands') this.hearErrand(msg, from);
    else if (msg.what === 'hunter') this.hearHunter?.(msg, from);
    else if (msg.what === 'scene') this.hearLibraryScene?.(msg, from);
    else if (msg.what === 'board') this.hearBoard(msg, from);
    else if (msg.what === 'sign') this.hearSignature(msg, from);
    else if (msg.what === 'round') this.hearRound(msg, from);
    // In the last room every fuse and every lever counts for everybody.
    else if (msg.what === 'fuse' && this.fuses) this.takeFuse(Math.trunc(Number(msg.index)), true);
    else if (msg.what === 'fuses' && this.fuses) this.fillFuseBox(true);
    else if (msg.what === 'breaker' && this.fuses) this.teammateFlicks(msg.index);
    else if (msg.what === 'switch' && this.fuses) { this.allLeversUp(); this.throwSwitch(true); }
  },
  tellPuzzle(what, more = {}) {
    if (what === 'ask') this.askedUntil = performance.now() + 5000; // only then may somebody tell us what has been done
    this.multiplayer.broadcast({ type: 'puzzle', what, room: this.currentRoomNum, ...more });
  },

  /** What has been done to the puzzles of this room, for those who come later. */
  puzzleState() {
    const room = this.currentRoomData;
    if (!room) return null;
    return {
      ring: this.ringNews?.() ?? null, cover: this.coverState?.() ?? null, stamped: room.timeclock?.stamped === true, gate: room.gate?.open === true, errands: this.errandState?.() ?? null, round: this.roundNews?.() ?? null, ...this.endState?.(), lamps: this.lampsLit ?? 0,
      fuses: this.fuseState(),
    };
  },
  /** How the fuse box of the last room stands, for those who come later and for the save; null anywhere else. */
  fuseState() {
    const { fuses } = this;
    return this.currentRoomData?.roomType === 'finale' && fuses ? { taken: [...fuses.taken], placed: fuses.placed > 0, levers: [...fuses.up ?? []], on: fuses.on, liftIn: fuses.liftIn } : null;
  },
  /** `from`: the teammate who says so, or null for what this player remembers. */
  restorePuzzles(state, from = null) {
    if (!state || typeof state !== 'object') return;
    this.restoreRing?.(state.ring, from);
    this.restoreCover?.(state.cover, from);
    this.restoreErrands?.(state.errands, { from });
    this.restoreRound?.(state.round, from);
    this.restoreEnds?.(state, from);
    this.takeLamps?.(state.lamps);
    if (state.stamped === true) this.stampCard(true);
    if (state.gate === true) this.raiseGate(this.currentRoomData);
    this.restoreFuses(state.fuses);
  },
  /** Whoever comes late, or back to a saved run, finds the fuses and the levers as the others left them. */
  restoreFuses(saved) {
    if (this.currentRoomData?.roomType !== 'finale' || !this.fuses || !saved || typeof saved !== 'object') return;
    readIndexes(saved.taken, FUSES).forEach((index) => this.takeFuse(index, true, true));
    if (saved.placed) this.fillFuseBox();
    if (this.fuses.placed === FUSES) readLevers(saved.levers).forEach((up, index) => { if (up) this.standLever(index); });
    this.updatePowerHUD();
    if (saved.on !== true) return;
    this.allLeversUp();
    this.throwSwitch(true);
    if (this.fuses.on) this.fuses.liftIn = Math.max(0.05, Math.min(LIFT_COMES, Number(saved.liftIn) || 0));
  },

  /** For Admin commands: the way out of this room is free, whatever it takes. */
  solveRoom() {
    this.assisted = true;
    const { errands, gate, roomType } = this.currentRoomData ?? {};
    if (errands) this.solveErrands(errands);
    this.solveEnds?.();
    if (roomType === 'finale' && this.fuses) { this.allLeversUp(); this.throwSwitch(); this.fuses.liftIn = 0; }
    if (this.currentRoomData?.calls) this.dismissConcierge();
    this.clearAuditor?.(); // its account keeps no door shut any more
    if (this.currentRoomData?.timeclock) { this.currentRoomData.timeclock.stamped = true; this.currentRoomData.timeclock.item.done = true; }
    if (gate) this.raiseGate(this.currentRoomData);
  },

  // ---------------------------------------------------------------- standing at the lever board
  closeLockView() {
    if (!this.lockView || this.lockView.leaving) return;
    Object.assign(this.lockView, { leaving: true, time: 0 });
    document.getElementById('lock-help')?.classList.add('hidden');
  },
  /** Keys while you stand at the lever board. Returns whether the key was meant for it. */
  lockKey(code) {
    const view = this.lockView;
    if (!view || view.leaving) return false;
    return view.kind === 'levers' ? this.leverKey(code) : false;
  },
  /** Holds the eyes in front of the lever board. Returns whether the camera is taken care of. */
  updateLockView(dt) {
    return this.lockView?.kind === 'levers' ? this.updateLeverView(dt) : false;
  },

  // ---------------------------------------------------------------- the power house: fuses, levers, lift
  /** What takes you out of here: the lift in the hotel, the coal cage below it. */
  liftWord() { return this.floorNow === 2 ? 'cage' : 'lift'; },

  /** `cage`: the lift of the Winding House, which hangs far below until the power brings it up. */
  setupPowerHouse(group, originVec, interactables, addCollider, rng, plan, cage = null) {
    const at = plan?.fuseBox ?? FUSE_BOX;
    const way = this.liftWord();
    const fuses = this.fuses = { at, taken: new Set(), placed: 0, on: false, liftIn: null, items: [], doorOpen: false, lever: 0, cage: cage?.frame ? cage : null };
    fuses.items = chooseFuseSpots(rng, plan?.fuseSpots).map((spot, index) => {
      const hide = this.layDown(group, copyPiece('fuse') ?? box(0.16, 0.05, 0.05, 0xffb45a), { ...spot, y: 0.05, rotY: index * 1.3 }, 0xffb050, 1.1);
      const item = {
        type: 'fuse', reach: 2.9, worldPos: new THREE.Vector3(spot.x, 0.15, spot.z).add(originVec),
        title: 'Fuse', desc: `Take it to the fuse box beside the ${way}`, onInteract: () => this.takeFuse(index),
      };
      interactables.push(item);
      return { item, hide };
    });
    const model = copyPiece('fusebox');
    const cabinet = model ?? new THREE.Group().add(box(1.3, 1.7, 0.3, 0x2a2622).translateY(0.85).translateZ(0.15));
    const holder = new THREE.Group();
    holder.position.set(at.x, at.y, at.z);
    holder.rotation.y = at.rotY;
    holder.add(cabinet);
    group.add(holder);
    this.setupLeverBoard(holder, cabinet, Boolean(model));
    addCollider(at.x, at.z + (at.deep ?? 0.36) / 2, at.half ?? 0.68, (at.deep ?? 0.36) / 2);
    const lamp = new RoomLight(0xff5a3a, 0.9, 4.5);
    lamp.position.set(at.x, at.y + 1.9, at.z + 0.8);
    group.add(lamp);
    fuses.box = {
      type: 'fusebox', reach: 3.0, worldPos: new THREE.Vector3(at.x, at.y + 0.75, at.z + 0.3).add(originVec),
      title: 'Fuse box', desc: `Needs ${FUSES} fuses`, onInteract: () => this.useFuseBox(),
    };
    Object.assign(fuses, { cabinet, lamp });
    interactables.push(fuses.box);
    if (fuses.cage) fuses.cage.frame.position.y = -CAGE_DEPTH;
  },

  updatePowerHUD() {
    if (!this.fuses) return;
    const { taken, placed, on, liftIn, up = [] } = this.fuses;
    const way = this.liftWord();
    document.getElementById('puzzle-title').textContent = on ? `The ${way} has power` : `The ${way} has no power`;
    document.getElementById('library-code-display').innerHTML = Array.from({ length: FUSES }, (_, i) => `<i class="hud-fuse ${i < placed ? 'is-in' : i < taken.size ? 'is-held' : ''}"></i>`).join(''); // no words in it, only five marks
    const board = mainFree(up) ? 'Pull the main lever in the box!' : `${up.filter(Boolean).length} of ${LEVERS} levers up in the fuse box.`;
    document.getElementById('library-books-found').textContent = on ? (liftIn > 0 ? `The ${way} is coming!` : `The ${way} is here. Go!`) : placed === FUSES ? board : `${taken.size} of ${FUSES} fuses. ${this.hunterName(true)} hears your steps!`;
  },

  /** `quiet`: it was taken before you came, so nothing is heard or said about it. */
  takeFuse(index, fromNetwork = false, quiet = false) {
    const { fuses } = this;
    const fuse = fuses?.items[index];
    if (!fuse || fuses.taken.has(index)) return;
    fuses.taken.add(index);
    fuse.hide();
    fuse.item.done = true;
    if (!fromNetwork) { this.reachFor(fuse.item.worldPos, 'take'); this.tellPuzzle('fuse', { index }); }
    const left = FUSES - fuses.taken.size;
    if (!left) fuses.box.desc = 'Open it and put the fuses in';
    this.updatePowerHUD();
    if (quiet) return;
    this.sound.playPickupChime();
    this.showBanner(left ? `✨ ${fromNetwork ? 'A teammate has a fuse' : 'A fuse'}. ${left} more to find.` : `✨ That is the last fuse. Bring them to the fuse box beside the ${this.liftWord()}!`);
  },

  useFuseBox() {
    const { fuses } = this;
    if (fuses.on) return;
    const full = fuses.taken.size === FUSES;
    if (!full && fuses.taken.size === fuses.placed) {
      fuses.doorOpen = true;
      fuses.shut = PACE.shut;
      this.sound.playLockClick(1);
      this.showBanner(`🔒 Empty sockets. ${FUSES - fuses.placed} fuses must be lying about in here.`);
      return;
    }
    if (fuses.placed < fuses.taken.size) { this.fillFuseBox(true); this.tellPuzzle('fuses'); }
    if (full) this.openLeverView();
  },

  /**
   * Puts every fuse that has been found into its socket, one after another when `animate`. A box that is still short
   * of fuses falls shut again; a full one stays open and shows its lever board.
   */
  fillFuseBox(animate = false) {
    const { fuses } = this;
    const waiting = fuses.seating.at(-1)?.left ?? -PACE.fuse;
    const times = fuseTimes(Math.max(0, fuses.taken.size - fuses.placed), fuses.doorOpen && fuses.hinge.at > 0.6);
    for (let n = 0; fuses.placed < fuses.taken.size; fuses.placed++, n++) {
      const socket = fuses.cabinet.getObjectByName(`socket${fuses.placed + 1}`);
      const fuse = copyPiece('fuse');
      if (socket && fuse) { socket.add(fuse); fuse.visible = false; }
      const light = fuses.cabinet.getObjectByName(`lamp${fuses.placed + 1}`);
      const bulb = light?.isMesh ? light : light?.children.find((part) => part.isMesh);
      fuses.seating.push({ fuse: socket ? fuse : null, bulb, left: Math.max(times[n], waiting + PACE.fuse * (n + 1)) });
    }
    const full = fuses.placed === FUSES;
    if (animate) {
      if (!fuses.doorOpen && fuses.hinge.at < 0.05) fuses.latch = PACE.latch;
      fuses.doorOpen = true;
      fuses.shut = full ? null : (fuses.seating.at(-1)?.left ?? 0) + PACE.shut;
    } else this.seatNow();
    if (full && !animate) this.showBoard();
    fuses.box.title = full ? 'Lever board' : 'Fuse box';
    fuses.box.desc = full ? 'Four small levers, then the main one' : `Needs ${FUSES - fuses.placed} more fuses`;
    this.updatePowerHUD();
  },

  throwSwitch(fromNetwork = false) {
    const { fuses } = this;
    if (fuses.on || fuses.placed < FUSES || !mainFree(fuses.up)) return;
    fuses.on = true;
    fuses.liftIn = LIFT_COMES;
    fuses.box.done = true;
    if (!fromNetwork) this.tellPuzzle('switch');
    this.sound.playPowerUp();
    this.screenShake = 0.2;
    this.showBanner(`⚡ Power! The ${this.liftWord()} is coming, and ${this.hunterName()} has heard it. Stay away from him until the gate can open!`, 5000);
    this.hunterHears({ x: fuses.at.x - Math.sign(fuses.at.x) * 0.4, z: this.currentRoomData.origin.z + fuses.at.z + 1.6 });
    this.updatePowerHUD();
  },

  /** Whether the lift gate (or the cage's) can be opened yet. Says why not. */
  liftReady() {
    if (!this.fuses || (this.fuses.on && this.fuses.liftIn <= 0)) return true;
    const cage = this.liftWord() === 'cage';
    this.sound.playLockClick(0.8);
    if (this.fuses.on) this.showBanner(`🔒 The ${cage ? 'cage is still on its way up' : 'lift is still on its way down'}. Stay alive!`);
    else this.showBanner(`🔒 ${cage ? 'The cage hangs far below, and its winch has no power' : 'The lift is dead'}. The fuse box beside it needs five fuses and all its levers.`);
    return false;
  },

  // ---------------------------------------------------------------- iron gates and their levers
  setupGate(room, group, originVec, length, exitX, lever, interactables) {
    const gate = copyPiece('iron_gate') ?? box(2.9, 3.5, 0.1, 0x1b1a1c, 0.7).translateY(1.75);
    const holder = new THREE.Group();
    holder.position.set(exitX, 0, -length + 0.72);
    holder.add(gate);
    const arm = new THREE.Group();
    arm.position.set(lever.x, 0.95, lever.z);
    arm.rotation.y = lever.rotY;
    arm.add(copyPiece('wall_lever') ?? box(0.2, 0.8, 0.12, 0x6b4a22).translateY(0.4));
    const light = new RoomLight(0xffb45a, 0.55, 3.6);
    light.position.set(lever.x + Math.sin(lever.rotY) * 0.8, 1.9, lever.z + Math.cos(lever.rotY) * 0.8);
    group.add(holder, arm, light);
    room.gate = { holder, handle: arm.getObjectByName('handle') ?? null, open: false, time: 0 };
    interactables.push({
      type: 'lever', reach: 2.8, worldPos: new THREE.Vector3(lever.x + Math.sin(lever.rotY) * 0.2, 1.45, lever.z + Math.cos(lever.rotY) * 0.2).add(originVec),
      title: 'Lever', desc: 'Pull it: something heavy hangs on that chain',
      onInteract: (item) => {
        if (room.gate.open) return;
        this.reachFor(item.worldPos, 'pull');
        this.raiseGate(room);
        this.tellPuzzle('lever');
        item.done = true;
      },
    });
  },
  raiseGate(room) {
    if (!room?.gate || room.gate.open) return;
    room.gate.open = true;
    room.interactables?.forEach((item) => { if (item.type === 'lever') item.done = true; }); // for everybody, whoever pulled it
    this.movingGates.push(room.gate);
    this.sound.playGate();
  },

  // ---------------------------------------------------------------- a niche behind a picture
  setupSecret(group, originVec, { x, z, rotY, find }, interactables, roomNum) {
    const spot = new THREE.Group();
    spot.position.set(x, 0, z);
    spot.rotation.y = rotY;
    const picture = copyPiece('secret_picture');
    const niche = copyPiece('secret_niche');
    if (!picture) return;
    if (niche) spot.add(niche);
    spot.add(picture);
    const treasure = copyPiece(find.kind);
    if (treasure) { treasure.position.set(0, 0.62, -0.28); treasure.scale.setScalar(1.5); treasure.visible = false; spot.add(treasure); }
    const light = new RoomLight(0xffc873, 0, 3.2);
    light.position.set(0, 1.3, -0.15);
    spot.add(light);
    group.add(spot);
    const leaf = picture.getObjectByName('leaf');
    const at = (y, out) => new THREE.Vector3(x + Math.sin(rotY) * out, y, z + Math.cos(rotY) * out).add(originVec);
    const loot = {
      type: 'loot', reach: 2.6, near: true, done: true, worldPos: at(0.7, -0.1), title: find.gold ? `${find.gold} gold` : { crucifix: 'Do Not Disturb sign', vitamins: 'Night coffee', lockpicks: 'Hairpin' }[find.kind], desc: 'Take',
      onInteract: () => {
        if (!this.keepFind(find)) { this.showBanner('You cannot carry any more of these.', 2600); return; }
        loot.markGone();
        if (treasure) treasure.visible = true; // until the hand has it
        this.award('behind_the_picture');
        this.reachFor(loot.worldPos, 'take', treasure);
        if (find.gold) this.sound.playCoins(8); else this.sound.playPickupChime();
        light.intensity = 0;
        this.updateHUD();
        this.updateInventoryUI();
      },
    };
    const cover = {
      type: 'picture', reach: 2.6, near: true, worldPos: at(1.45, 0.1), title: 'A picture', desc: 'There is a draught behind it',
      onInteract: (item) => {
        item.done = true;
        this.reachFor(item.worldPos, 'pull');
        this.sound.playPicture?.();
        this.movingGates.push({ leaf, time: 0 });
        if (treasure) treasure.visible = true;
        light.intensity = 0.9;
        loot.done = false;
      },
    };
    loot.once = 'niche'; // remembered in the save, or every resumed run would find it full again
    loot.markGone = () => {
      this.noteTaken(roomNum, 'niche');
      loot.done = true;
      loot.gone = true;
      cover.done = true;
      if (treasure) treasure.visible = false;
      if (leaf) leaf.rotation.y = -1.75;
    };
    interactables.push(cover, loot);
  },

  /** Gates, pictures, the errands, the last room's fuse box and the lift's arrival; called every frame. */
  updatePuzzles(dt) {
    this.movingGates = (this.movingGates ?? []).filter((moving) => {
      moving.time += dt;
      if (moving.leaf) { moving.leaf.rotation.y = -1.75 * smooth(moving.time / 0.9); return moving.time < 0.9; }
      if (moving.handle) moving.handle.rotation.x = 1.4 * smooth(moving.time / 0.35);
      // Tooth by tooth up the ratchet.
      const up = Math.max(0, Math.min(1, (moving.time - 0.3) / 2.1));
      moving.holder.position.y = GATE_RISE * (Math.floor(up * 9) + smooth((up * 9) % 1)) / 9;
      return moving.time < 2.5;
    });
    this.updateErrands?.(dt);
    this.updateCarried?.(dt);
    this.updateLobby?.(dt);
    this.updateBoard?.(dt);
    this.updatePowerHouse(dt);
  },
  /** The box's door, the fuses, the four levers and the main one; the light that comes with the power, and the lift or the cage. */
  updatePowerHouse(dt) {
    const { fuses } = this;
    if (!fuses || this.currentRoomData?.roomType !== 'finale') return;
    this.updateLeverBoard(dt);
    fuses.lever = approach(fuses.lever, fuses.on ? 1 : 0, dt, 12);
    const lever = fuses.cabinet.getObjectByName('switch');
    if (lever) lever.rotation.x = 1.75 * fuses.lever;
    this.currentRoomData.dimTo = fuses.on ? 1 : 0.34; // hardly any light before the main lever
    if (fuses.on && fuses.liftIn > 0) {
      fuses.liftIn -= dt;
      if (fuses.liftIn <= 0) {
        this.sound.playLiftBell();
        this.showBanner(`✨ The ${this.liftWord()} is here. Pull the gate aside and run!`, 4000);
        this.updatePowerHUD();
        const exit = this.currentRoomData.interactables?.find((item) => item.type === 'door');
        if (exit) exit.desc = 'Pull the gate aside and step in';
      }
    }
    if (fuses.cage && !this.ride) fuses.cage.frame.position.y = !fuses.on ? -CAGE_DEPTH : fuses.liftIn > 0 ? -CAGE_DEPTH * smooth(fuses.liftIn / LIFT_COMES) : 0; // it comes up out of the dark
  },

  // ---------------------------------------------------------------- doors you walk through
  /** An unlocked door opens when you walk into it. Two doors with different numbers still wait for your choice. */
  pushDoor() {
    const room = this.currentRoomData;
    const { forward, backward, left, right } = this.moveState;
    if (!room || !(forward || backward || left || right) || this.hideView || this.seat || this.lockView || ['dupe', 'finale'].includes(room.roomType) || (room.gate && !room.gate.open)) return;
    if (room.roomNum === KEY_RUN.last && this.keyRunBreath?.()) return; // in the Run Chase Door 049 is burst through (keyRunMethods.js)
    const { endZ, exitX } = this.hotel[room.roomNum];
    if (this.playerPos.z > endZ + 1.7 || Math.abs(this.playerPos.x - exitX) > 0.95) return;
    const door = room.interactables.find((item) => item.type === 'door');
    if (door && !door.locked) { this.reachFor(door.worldPos, 'pull'); door.onInteract(door); }
  },

  // ---------------------------------------------------------------- the ride out of the hotel
  startRide(lift) {
    const { origin, length } = this.currentRoomData;
    this.ride = { time: 0, lift, from: { ...this.playerPos, y: this.camHeight, yaw: this.yaw, pitch: this.pitch }, at: { x: 0, z: origin.z - length - 1.15 }, floor: lift?.frame?.position.y ?? 0 };
    if (Math.hypot(this.ride.from.x, this.ride.from.z - this.ride.at.z) > 9) Object.assign(this.ride.from, this.ride.at); // a teammate at the far end of the room
    this.lockView = null;
    document.getElementById('lock-help')?.classList.add('hidden');
    this.leaveSeat();
    this.leaveErrands();
    this.viewmodel.root.visible = false;
    document.getElementById('hud-layer').classList.add('hidden');
    this.sound.playLiftMotor();
  },
  /** Too late for him: the hunter of the last room reaches the gate just as it shuts. */
  slamFigure() {
    const hunter = this.figureEntity;
    if (!hunter || hunter.errands || this.ride.slammed) return;
    this.ride.slammed = true;
    const { origin, length } = this.currentRoomData;
    hunter.mesh.position.set(0.15, 0, origin.z - length + 1.35);
    hunter.mesh.rotation.y = Math.PI;
    hunter.creature?.play('grab', { fade: 0.05, next: 'listen' });
    this.sound.playFigureSlam();
    this.ride.jolt = 0.16;
  },
  /** The end of a run is seen from inside the lift. Returns whether it is still going up. */
  updateRide(dt) {
    const { ride } = this;
    if (!ride) return false;
    if (ride.door) return this.updateLeaving(ride, dt); // on foot, through the revolving door (checkoutMethods.js)
    ride.time += dt;
    const step = liftRide(ride.time);
    const { from, at, lift } = ride;
    this.setDoorOpen(lift.pivot, step.gate);
    if (lift.frame) lift.frame.position.y = ride.floor + step.height;
    if (ride.time > 1.75) this.slamFigure();
    this.figureEntity?.creature?.update(dt);
    ride.jolt = Math.max(0, (ride.jolt ?? 0) - dt * 0.35);
    const shake = (step.height > 0 ? 0.012 : 0) + ride.jolt;
    this.camera.position.set(
      from.x + (at.x - from.x) * step.inside + (Math.random() - 0.5) * shake,
      from.y + (1.7 - from.y) * step.inside + step.height + (Math.random() - 0.5) * shake,
      from.z + (at.z - from.z) * step.inside,
    );
    this.camera.rotation.set(0, 0, 0);
    const yaw = turnBetween(from.yaw, Math.PI, step.turned);
    const pitch = from.pitch * (1 - step.turned) - 0.06 * step.turned;
    this.camera.lookAt(this.camera.position.x - Math.sin(yaw), this.camera.position.y + Math.tan(pitch), this.camera.position.z - Math.cos(yaw));
    document.getElementById('ride-white')?.style.setProperty('opacity', String(step.white));
    if (step.done) { this.ride = null; this.viewmodel.root.visible = true; }
    return !step.done;
  },
};

export function installPuzzles(GameClass) {
  Object.assign(GameClass.prototype, puzzleMethods, leverMethods);
}
