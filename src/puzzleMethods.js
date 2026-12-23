// The hotel's puzzles, seen and touched: the library's padlock and its paper, the fuse box and lift behind Door 100,
// iron gates with a lever, and niches behind pictures. The rules are in core/puzzles.js. Added to the game's class.
import * as THREE from 'three';
import { copyPiece } from './props/hotelModels.js';
import { createHalo } from './graphics/Glow.js';
import { RoomLight } from './graphics/LightPool.js';
import { turnBetween } from './core/closeUp.js';
import { approach } from './core/smoothing.js';
import { readIndexes } from './core/runRules.js';
import { FUSES, FUSE_BOX, SYMBOLS, WHEELS, chooseFuseSpots, choosePaperSpot, liftRide, makePadlock, lockAnswer, padlockNotes, padlockOpens, turnWheel } from './core/puzzles.js';
import { LEVERS, PACE, fuseTimes, mainFree, readLevers } from './core/leverBoard.js';
import { leverMethods } from './leverMethods.js';

const smooth = (t) => { const p = Math.max(0, Math.min(1, t)); return p * p * (3 - 2 * p); };
const STEP = Math.PI / 5; // from one digit of a wheel to the next
/** Where the padlock hangs on the library's door, seen from the room, and how far your eyes stay from it. */
const PADLOCK = { x: 0.52, y: 1.42, out: 0.42 };
const LOOK_FROM = 0.72;
const GATE_RISE = 3.45;

const box = (w, h, d, color, metalness = 0.3) => new THREE.Mesh(new THREE.BoxGeometry(w, h, d), new THREE.MeshStandardMaterial({ color, metalness, roughness: 0.5 }));

/** A sign as a small see-through picture, for the paper and the lock. */
function signTexture(names, { ink, across = names.length, cell = 64 }) {
  const canvas = document.createElement('canvas');
  canvas.width = cell * across;
  canvas.height = cell;
  const pen = canvas.getContext('2d');
  pen.fillStyle = ink;
  names.forEach((name, i) => {
    pen.save();
    pen.translate(cell * i + cell * 0.125, cell * 0.125);
    pen.scale((cell * 0.75) / 24, (cell * 0.75) / 24);
    if (SYMBOLS[name]) pen.fill(new Path2D(SYMBOLS[name]), 'evenodd');
    pen.restore();
  });
  return new THREE.CanvasTexture(canvas);
}
const signPlane = (names, width, height, options) => new THREE.Mesh(new THREE.PlaneGeometry(width, height), new THREE.MeshBasicMaterial({ map: signTexture(names, options), transparent: true, depthWrite: false, userData: { disposeMap: true } })); // drawn for this room alone

export const puzzleMethods = {
  /** Forgets the puzzles of the last run. */
  resetPuzzles() {
    this.lockView = null;
    this.ride = null;
    this.viewmodel.root.visible = true;
    this.padlock = null;
    this.paperFound = false;
    this.padlockSolved = false;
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
    if (msg.what === 'ask') { // somebody has been brought here and does not know what we have done already
      if (msg.room === this.currentRoomNum && this.isAlive) this.multiplayer.party?.send({ type: 'puzzle', what: 'state', room: msg.room, puzzles: this.puzzleState() }, from);
      return;
    }
    if (msg.what === 'state') { if (msg.room === this.currentRoomNum && performance.now() < (this.askedUntil ?? 0)) this.restorePuzzles(msg.puzzles); return; }
    if (msg.room !== this.currentRoomNum) return; // every room of the hotel is built, so only the one we are in counts
    const room = this.hotelRooms.get(msg.room);
    if (msg.what === 'lever') this.raiseGate(room);
    else if (msg.what === 'paper' && room?.roomType === 'library') this.takePaper(true);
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
    const { fuses } = this;
    return {
      gate: room.gate?.open === true, books: room.roomType === 'library' ? [...this.booksTaken] : [], paper: room.roomType === 'library' && this.paperFound,
      fuses: room.roomType === 'finale' && fuses ? { taken: [...fuses.taken], placed: fuses.placed > 0, levers: [...fuses.up ?? []], on: fuses.on, liftIn: fuses.liftIn } : null,
    };
  },
  restorePuzzles(state) {
    if (!state || typeof state !== 'object') return;
    this.restoreBooks(state.books, state.paper === true);
    if (state.gate === true) this.raiseGate(this.currentRoomData);
    if (this.currentRoomData?.roomType !== 'finale' || !this.fuses || !state.fuses) return;
    readIndexes(state.fuses.taken, FUSES).forEach((index) => this.takeFuse(index, true));
    if (state.fuses.placed) this.fillFuseBox();
    if (this.fuses.placed === FUSES) readLevers(state.fuses.levers).forEach((up, index) => { if (up) this.standLever(index); });
    this.updatePowerHUD();
    if (state.fuses.on !== true) return;
    this.allLeversUp();
    this.throwSwitch(true);
    if (this.fuses.on) this.fuses.liftIn = Math.max(0.05, Math.min(5, Number(state.fuses.liftIn) || 0));
  },

  /** For Admin commands: the way out of this room is free, whatever it takes. */
  solveRoom() {
    this.assisted = true;
    const { roomType, gate } = this.currentRoomData ?? {};
    if (roomType === 'library') { this.booksFound = WHEELS; this.padlockSolved = true; }
    if (roomType === 'finale' && this.fuses) { this.allLeversUp(); this.throwSwitch(); this.fuses.liftIn = 0; }
    if (gate) this.raiseGate(this.currentRoomData);
  },

  // ---------------------------------------------------------------- the library: paper and padlock
  setupPadlock(group, originVec, length, interactables, rng, plan) {
    this.padlock = { ...makePadlock(rng), digits: Array(WHEELS).fill(0), turned: Array(WHEELS).fill(0), drop: 0 };
    this.paperFound = false;
    this.padlockSolved = false;
    const { padlock } = this;

    // The paper with the order of the signs, on one of the reading tables.
    const spot = choosePaperSpot(rng, plan?.paperSpots);
    const sheet = new THREE.Group();
    sheet.add(copyPiece('codepaper') ?? box(0.21, 0.004, 0.3, 0xe6d8b4, 0).translateY(0.004));
    const signs = signPlane(padlock.order.map((book) => padlock.books[book].symbol), 0.185, 0.037, { ink: '#3a2214' });
    signs.rotation.x = -Math.PI / 2;
    signs.position.set(0, 0.012, 0.045);
    sheet.add(signs);
    const hide = this.layDown(group, sheet, spot, 0xffd890, 0.8);
    const paper = {
      type: 'paper', near: true, reach: 2.7, worldPos: new THREE.Vector3(spot.x, spot.y + 0.05, spot.z).add(originVec),
      title: 'A note with five signs', desc: 'Take it: it tells the order for the padlock', onInteract: () => this.takePaper(),
    };
    padlock.hidePaper = () => { hide(); paper.done = true; };
    interactables.push(paper);

    // The lock itself hangs on the door.
    const mesh = copyPiece('padlock') ?? box(0.34, 0.42, 0.09, 0xc79a4b, 0.8).translateY(-0.2);
    mesh.position.set(PADLOCK.x, PADLOCK.y, -length + PADLOCK.out);
    group.add(mesh);
    const light = new RoomLight(0xffcf8a, 0, 3);
    light.priority = 6;
    light.position.set(PADLOCK.x - 0.35, PADLOCK.y + 0.4, -length + PADLOCK.out + 0.8);
    group.add(light);
    Object.assign(padlock, { mesh, light, wheels: Array.from({ length: WHEELS }, (_, i) => mesh.getObjectByName(`wheel${i + 1}`) ?? null), z: originVec.z - length + PADLOCK.out });
  },

  takePaper(fromNetwork = false) {
    if (this.paperFound || !this.padlock) return;
    this.paperFound = true;
    const { mesh, order, books } = this.padlock;
    if (!fromNetwork) this.reachFor(this.interactables.find((item) => item.type === 'paper')?.worldPos ?? this.playerPos, 'take');
    this.padlock.hidePaper?.();
    // The signs are chalked over the wheels, so that you need not look back and forth.
    order.forEach((book, i) => {
      const disc = mesh?.getObjectByName(`disc${i + 1}`);
      if (!disc) return;
      const sign = signPlane([books[book].symbol], 0.034, 0.034, { ink: '#2a1408', cell: 96 });
      const size = new THREE.Box3().setFromObject(disc);
      sign.position.copy(mesh.worldToLocal(size.getCenter(new THREE.Vector3())));
      sign.position.z += (size.max.z - size.min.z) / 2 + 0.002;
      mesh.add(sign);
    });
    if (!fromNetwork || this.multiplayer.mode !== 'solo') { // alone, it only comes back with an autosave
      this.sound.playRustle();
      this.showBanner(fromNetwork ? '📚 A teammate found the note with the order of the signs.' : '📚 The order of the signs! Every book has one of them, and its digit.');
    }
    if (!fromNetwork) this.tellPuzzle('paper');
    this.updateLibraryHUD();
  },

  /** The panel in the corner: signs in the order of the wheels, and the digits known so far. */
  updateLibraryHUD() {
    const row = document.getElementById('library-code-display');
    if (!row || !this.padlock) return;
    const cells = padlockNotes(this.padlock, this.booksTaken, this.paperFound);
    row.innerHTML = cells.map(({ symbol, digit }) => `<span><svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" fill-rule="evenodd" d="${SYMBOLS[symbol]}"/></svg><b>${digit ?? '?'}</b></span>`).join('');
    document.getElementById('puzzle-title').textContent = `Padlock on Door ${this.doorNo(51)}`;
    const left = WHEELS - this.booksFound;
    const books = left > 0 ? `${this.booksFound} of ${WHEELS} books` : 'All books found';
    document.getElementById('library-books-found').textContent = this.paperFound ? `${books}. Stay crouched!` : `${books}. ${this.booksFound ? 'This is not the order yet: a note on a table tells it.' : 'A note on a table tells the order.'}`;
  },

  openLockView() {
    if (this.lockView || !this.padlock) return;
    this.lockView = { time: 0, leaving: false, wheel: 0, from: { x: this.playerPos.x, y: this.camHeight, z: this.playerPos.z, yaw: this.yaw, pitch: this.pitch } };
    Object.assign(this.moveState, { forward: false, backward: false, left: false, right: false });
    this.showPadlockHelp();
    this.sound.playLockClick(0.6);
  },
  closeLockView() {
    if (!this.lockView || this.lockView.leaving) return;
    Object.assign(this.lockView, { leaving: true, time: 0 });
    document.getElementById('lock-help')?.classList.add('hidden');
  },

  /** Keys while you stand at the lock, or at the lever board. Returns whether the key was meant for it. */
  lockKey(code) {
    const view = this.lockView;
    if (!view || view.leaving) return false;
    if (view.kind === 'levers') return this.leverKey(code);
    if (/^(Digit|Numpad)\d$/.test(code)) {
      const last = view.wheel === WHEELS - 1;
      this.setWheel(view.wheel, Number(code.at(-1)));
      if (last) this.checkPadlock(); else view.wheel += 1;
      return true;
    }
    if (code === 'Enter' || code === 'NumpadEnter') { this.checkPadlock(); return true; }
    if (code === 'ArrowLeft' || code === 'KeyA') view.wheel = (view.wheel + WHEELS - 1) % WHEELS;
    else if (code === 'ArrowRight' || code === 'KeyD') view.wheel = (view.wheel + 1) % WHEELS;
    else if (code === 'ArrowUp' || code === 'KeyW') this.setWheel(view.wheel, null, 1);
    else if (code === 'ArrowDown' || code === 'KeyS') this.setWheel(view.wheel, null, -1);
    else if (['KeyE', 'KeyQ', 'KeyC', 'Backspace'].includes(code)) this.closeLockView();
    else return false;
    return true;
  },

  setWheel(wheel, digit, by = 0) {
    const { padlock } = this;
    if (!padlock || this.padlockSolved) return;
    const before = padlock.digits[wheel];
    padlock.digits = turnWheel(padlock.digits, wheel, by || digit - before);
    const turn = by || (((digit - before) % 10) + 15) % 10 - 5; // the short way round
    padlock.turned[wheel] += turn;
    if (turn) this.sound.playLockClick();
    if (padlockOpens(padlock, padlock.digits)) this.openPadlock();
  },

  /** All five wheels are set, but it stays shut: say so, and say what is missing. */
  checkPadlock() {
    if (this.padlockSolved || !this.lockView) return;
    this.lockView.wheel = 0;
    this.sound.playLockClick(0.9);
    this.showBanner(`🔒 ${lockAnswer(this.booksFound, this.paperFound)}`, 4200);
  },

  openPadlock() {
    this.padlockSolved = true;
    if (this.booksFound < WHEELS) this.award('lucky_guess');
    this.sound.playUnlock();
    const seed = this.sessionSeed;
    setTimeout(() => {
      if (!this.isAlive || this.sessionSeed !== seed || this.currentRoomData?.roomType !== 'library') return;
      this.lockView = null;
      document.getElementById('lock-help')?.classList.add('hidden');
      const door = this.interactables.find((item) => item.type === 'door');
      door?.onInteract(door);
    }, 900);
  },

  /** Holds the eyes in front of the lock (or of the lever board). Returns whether the camera is taken care of. */
  updateLockView(dt) {
    const { padlock } = this;
    const atBoard = this.lockView?.kind === 'levers';
    const view = atBoard ? null : this.lockView;
    if (padlock?.light) padlock.light.intensity = view && !view.leaving ? 1.5 : 0;
    padlock?.wheels?.forEach((wheel, i) => { if (wheel) wheel.rotation.x = approach(wheel.rotation.x, padlock.turned[i] * STEP, dt, 16); });
    if (this.padlockSolved && padlock?.mesh.visible) {
      padlock.drop += dt;
      const shackle = padlock.mesh.getObjectByName('shackle');
      if (shackle) { shackle.position.y = 0.05 * smooth(padlock.drop / 0.2); shackle.rotation.y = 0.9 * smooth((padlock.drop - 0.15) / 0.25); }
      if (padlock.drop > 0.55) padlock.mesh.position.y -= dt * 9.8 * (padlock.drop - 0.55);
      if (padlock.drop > 1.1) padlock.mesh.visible = false;
    }
    if (atBoard) return this.updateLeverView(dt);
    if (!view) return false;
    view.time += dt;
    const near = view.leaving ? 1 - smooth(view.time / 0.35) : smooth(view.time / 0.45);
    const at = { x: PADLOCK.x, y: PADLOCK.y - 0.07, z: padlock.z + LOOK_FROM };
    this.camera.position.set(view.from.x + (at.x - view.from.x) * near, view.from.y + (at.y - view.from.y) * near, view.from.z + (at.z - view.from.z) * near);
    if (!view.leaving) { this.yaw = turnBetween(view.from.yaw, 0, near); this.pitch = view.from.pitch * (1 - near); }
    // The chosen wheel stands out a little.
    padlock.wheels.forEach((wheel, i) => { if (wheel) wheel.scale.setScalar(1 + (i === view.wheel && !view.leaving && !this.padlockSolved ? 0.09 : 0)); });
    if (view.leaving && near <= 0) this.lockView = null;
    return true;
  },

  // ---------------------------------------------------------------- the power house: fuses, switch, lift
  setupPowerHouse(group, originVec, interactables, addCollider, rng, plan) {
    const at = plan?.fuseBox ?? FUSE_BOX;
    const fuses = this.fuses = { at, taken: new Set(), placed: 0, on: false, liftIn: null, items: [], doorOpen: false, lever: 0 };
    fuses.items = chooseFuseSpots(rng, plan?.fuseSpots).map((spot, index) => {
      const hide = this.layDown(group, copyPiece('fuse') ?? box(0.16, 0.05, 0.05, 0xffb45a), { ...spot, y: 0.05, rotY: index * 1.3 }, 0xffb050, 1.1);
      const item = {
        type: 'fuse', reach: 2.9, worldPos: new THREE.Vector3(spot.x, 0.15, spot.z).add(originVec),
        title: 'Fuse', desc: 'Take it to the fuse box beside the lift', onInteract: () => this.takeFuse(index),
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
  },

  updatePowerHUD() {
    if (!this.fuses) return;
    const { taken, placed, on, liftIn, up = [] } = this.fuses;
    document.getElementById('puzzle-title').textContent = on ? 'The lift has power' : 'The lift has no power';
    document.getElementById('library-code-display').innerHTML = Array.from({ length: FUSES }, (_, i) => `<i class="hud-fuse ${i < placed ? 'is-in' : i < taken.size ? 'is-held' : ''}"></i>`).join('');
    const board = mainFree(up) ? 'Pull the main lever in the box!' : `${up.filter(Boolean).length} of ${LEVERS} levers up in the fuse box.`;
    document.getElementById('library-books-found').textContent = on ? (liftIn > 0 ? 'The lift is coming!' : 'The lift is here. Go!') : placed === FUSES ? board : `${taken.size} of ${FUSES} fuses. ${this.hunterName(true)} hears your steps!`;
  },

  takeFuse(index, fromNetwork = false) {
    const { fuses } = this;
    const fuse = fuses?.items[index];
    if (!fuse || fuses.taken.has(index)) return;
    fuses.taken.add(index);
    fuse.hide();
    fuse.item.done = true;
    if (!fromNetwork) { this.reachFor(fuse.item.worldPos, 'take'); this.tellPuzzle('fuse', { index }); }
    this.sound.playPickupChime();
    const left = FUSES - fuses.taken.size;
    if (!left) fuses.box.desc = 'Open it and put the fuses in';
    this.showBanner(left ? `✨ ${fromNetwork ? 'A teammate has a fuse' : 'A fuse'}. ${left} more to find.` : '✨ That is the last fuse. Bring them to the fuse box beside the lift!');
    this.updatePowerHUD();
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
    fuses.liftIn = 5;
    fuses.box.done = true;
    if (!fromNetwork) this.tellPuzzle('switch');
    this.sound.playPowerUp();
    this.screenShake = 0.2;
    this.showBanner(`⚡ Power! The lift is coming, and ${this.hunterName()} has heard it. Stay away from him until the gate can open!`, 5000);
    this.hunterHears({ x: fuses.at.x - Math.sign(fuses.at.x) * 0.4, z: this.currentRoomData.origin.z + fuses.at.z + 1.6 });
    this.updatePowerHUD();
  },

  /** Whether the lift gate can be opened yet. Says why not. */
  liftReady() {
    if (!this.fuses || (this.fuses.on && this.fuses.liftIn <= 0)) return true;
    this.sound.playLockClick(0.8);
    this.showBanner(this.fuses.on ? '🔒 The lift is still on its way down. Stay alive!' : '🔒 The lift is dead. The fuse box beside it needs five fuses and all its levers.');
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
      type: 'loot', reach: 2.6, near: true, done: true, worldPos: at(0.7, -0.1), title: find.gold ? `${find.gold} gold` : { crucifix: 'Crucifix', vitamins: 'Vitamins', lockpicks: 'Lockpick' }[find.kind], desc: 'Take',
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
        this.sound.playCloset(true);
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

  /** Gates, pictures, the fuse box and the lift's arrival; called every frame. */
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
    const { fuses } = this;
    if (!fuses || this.currentRoomData?.roomType !== 'finale') return;
    this.updateLeverBoard(dt); // the box's door, the fuses and the four levers
    fuses.lever = approach(fuses.lever, fuses.on ? 1 : 0, dt, 12);
    const lever = fuses.cabinet.getObjectByName('switch');
    if (lever) lever.rotation.x = 1.75 * fuses.lever;
    this.currentRoomData.dimTo = fuses.on ? 1 : 0.34;
    if (fuses.on && fuses.liftIn > 0) {
      fuses.liftIn -= dt;
      if (fuses.liftIn <= 0) { this.sound.playLiftBell(); this.showBanner('✨ The lift is here. Pull the gate aside and run!', 4000); this.updatePowerHUD(); }
    }
  },

  // ---------------------------------------------------------------- doors you walk through
  /** An unlocked door opens when you walk into it. Two doors with different numbers still wait for your choice. */
  pushDoor() {
    const room = this.currentRoomData;
    const { forward, backward, left, right } = this.moveState;
    if (!room || !(forward || backward || left || right) || this.hideView || this.lockView || ['dupe', 'library', 'finale'].includes(room.roomType) || (room.gate && !room.gate.open)) return;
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
    this.viewmodel.root.visible = false;
    document.getElementById('hud-layer').classList.add('hidden');
    this.sound.playLiftMotor();
  },
  /** Too late for him: the Figure reaches the gate just as it shuts. */
  slamFigure() {
    const figure = this.figureEntity;
    if (!figure || this.ride.slammed) return;
    this.ride.slammed = true;
    const { origin, length } = this.currentRoomData;
    figure.mesh.position.set(0.15, 0, origin.z - length + 1.35);
    figure.mesh.rotation.y = Math.PI;
    figure.creature?.play('grab', { fade: 0.05, next: 'listen' });
    this.sound.playFigureSlam();
    this.ride.jolt = 0.16;
  },
  /** The end of a run is seen from inside the lift. Returns whether it is still going up. */
  updateRide(dt) {
    const { ride } = this;
    if (!ride) return false;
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
