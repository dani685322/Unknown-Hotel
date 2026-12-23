// The end of the first floor, seen and touched: the fuse box opens, the fuses click home, a shutter rolls up over
// four knife switches, and only when all four are up does the main lever come free. The rules are in
// core/leverBoard.js, the board itself in props/leverBoard.js. Added to the game's class with the other puzzles.
import * as THREE from 'three';
import { buildLeverBoard, lightLamp, plainMainLever, rollShutter } from './props/leverBoard.js';
import { turnBetween } from './core/closeUp.js';
import { FUSES } from './core/puzzles.js';
import { LEVERS, PACE, aimedAt, fitDistance, flickLever, holdLook, isLever, knifeAngle, leverOfKey, mainFree, makeLevers, swingDoor } from './core/leverBoard.js';

const smooth = (t) => { const p = Math.max(0, Math.min(1, t)); return p * p * (3 - 2 * p); };
const mix = (a, b, t) => a + (b - a) * t;
const toward = (value, goal, step) => (value < goal ? Math.min(goal, value + step) : Math.max(goal, value - step));
/** The front of the board in the box's own metres: what the eyes rest on and what a tap is measured against. */
const FRONT = 0.17;
/** How much is seen, and round which height: the whole box while it opens, then the board and the main lever. */
const WIDE = { half: 0.72, tall: 0.75, y: 0.85, least: 1.85 }; // far enough back that the swinging door does not go through the eyes
const CLOSE = { half: 0.54, tall: 0.46, y: 0.7, least: 0.77 }; // the main lever stays in sight, above the words
/** The box's door: shut (0) to open (1) is this many radians. */
const DOOR_SWING = -1.9;
const PADLOCK_HELP = ['Set the five wheels', 'Type the digits, or use the arrow keys. Enter tries the lock, E steps back.'];
const ray = new THREE.Raycaster();

export const leverMethods = {
  /** Hangs the board into the fuse box. A box that has not arrived as a model is deeper, and gets a main lever of its own. */
  setupLeverBoard(holder, cabinet, modelled) {
    const board = buildLeverBoard();
    board.group.position.z = modelled ? 0 : 0.215;
    holder.add(board.group);
    if (!cabinet.getObjectByName('switch')) cabinet.add(plainMainLever());
    Object.assign(this.fuses, {
      holder, board, up: makeLevers(), pose: Array(LEVERS).fill(0), seating: [], hinge: { at: 0, speed: 0 }, wasOpen: false,
      shut: null, latch: 0, pause: PACE.pause, reveal: 0, free: 0,
    });
    this.bindLeverInput();
  },

  /** Seats the fuses that are waiting, without their animation. */
  seatNow() {
    this.fuses.seating.forEach((seat) => this.seatFuse(seat, false));
    this.fuses.seating = [];
  },
  /** A fuse is home: its lamp lights. */
  seatFuse({ fuse, bulb }, heard = true) {
    if (fuse) { fuse.visible = true; fuse.position.z = 0; }
    if (bulb) { bulb.material = bulb.material.clone(); bulb.material.userData = {}; bulb.material.color.setHex(0x9fffb0); bulb.material.emissive.setHex(0x58ff7a); bulb.material.emissiveIntensity = 2.2; }
    if (heard) this.sound.playLockClick(1.4);
  },
  /** The box stands open with everything in it, as for somebody who comes when it has all been done. */
  showBoard() {
    const { fuses } = this;
    this.seatNow();
    Object.assign(fuses, { doorOpen: true, wasOpen: true, shut: null, latch: 0, pause: 0, reveal: 1 });
    Object.assign(fuses.hinge, { at: 1, speed: 0 });
    rollShutter(fuses.board, 1);
  },

  /** Puts one lever up without a sound or a swing: it was done before this player came. */
  standLever(index) {
    const { fuses } = this;
    if (!flickLever(fuses.up, index)) return;
    fuses.pose[index] = 1;
    fuses.board.knives[index].knife.rotation.x = knifeAngle(1);
    lightLamp(fuses.board, index);
  },
  /** Every fuse in and every lever up: a teammate has thrown the main lever, or an Admin wants the way free. */
  allLeversUp() {
    const { fuses } = this;
    fuses.taken = new Set(fuses.items.keys());
    this.fillFuseBox();
    for (let i = 0; i < LEVERS; i++) this.standLever(i);
  },

  /** One lever goes up, here or at a teammate's hand. Returns whether it was down until now. */
  flickBreaker(index) {
    const { fuses } = this;
    if (!flickLever(fuses.up, index)) return false;
    this.sound.playKnifeSwitch();
    if (mainFree(fuses.up)) {
      this.sound.playCatch();
      this.showBanner('🔓 The catch drops: the main lever is free. Pulling it will be loud!', 4200);
      if (this.lockView?.kind === 'levers') this.showLeverHelp();
    }
    this.updatePowerHUD();
    return true;
  },
  teammateFlicks(index) {
    if (!isLever(index)) return;
    if (this.fuses.placed < FUSES) { this.fuses.taken = new Set(this.fuses.items.keys()); this.fillFuseBox(); }
    this.flickBreaker(index);
  },
  /** This player reaches for a lever (0 to 3) or for the main one ('main'). */
  useLever(which) {
    const { fuses } = this;
    if (!fuses || fuses.on || fuses.reveal < 1 || which === null) return; // not before the board is bare
    if (which !== 'main') {
      if (this.flickBreaker(which)) this.tellPuzzle('breaker', { index: which });
      return;
    }
    if (mainFree(fuses.up)) { this.throwSwitch(); return; }
    this.sound.playLockClick(0.9);
    this.showBanner('🔒 A brass catch holds the main lever. All four small levers first.', 3200);
  },

  /** What the look (or a tap, in the screen's own -1 to 1) meets on the board. */
  leverUnder(at = { x: 0, y: 0 }) {
    const { fuses, camera } = this;
    if (!fuses?.holder) return null;
    camera.updateMatrixWorld();
    fuses.holder.updateWorldMatrix(true, false);
    ray.setFromCamera(at, camera);
    const from = fuses.holder.worldToLocal(ray.ray.origin.clone());
    const way = fuses.holder.worldToLocal(ray.ray.origin.clone().add(ray.ray.direction)).sub(from);
    const front = FRONT + fuses.board.group.position.z;
    const far = (front - from.z) / way.z;
    return far > 0 ? aimedAt(from.x + way.x * far, from.y + way.y * far) : null;
  },

  showViewHelp(title, text, stepBack = false) {
    const help = document.getElementById('lock-help');
    if (!help) return;
    help.querySelector('b').textContent = title;
    help.querySelector('span').textContent = text;
    help.classList.toggle('is-levers', stepBack);
    document.getElementById('lever-back')?.classList.toggle('hidden', !stepBack);
    help.classList.remove('hidden');
  },
  showPadlockHelp() { this.showViewHelp(...PADLOCK_HELP); },
  showLeverHelp() {
    const free = mainFree(this.fuses.up);
    this.showViewHelp(free ? 'Pull the main lever' : 'Flick the four levers', free
      ? 'Look at it and press E, or tap it. E or Escape steps back.'
      : 'Press 1 to 4, or look at a lever and press E, or tap it. E or Escape steps back.', true);
  },

  openLeverView() {
    if (this.lockView || !this.fuses?.board) return;
    this.lockView = { kind: 'levers', time: 0, leaving: false, aim: null, reached: 0, thrown: 0, from: { x: this.playerPos.x, y: this.camHeight, z: this.playerPos.z, yaw: this.yaw, pitch: this.pitch } };
    Object.assign(this.moveState, { forward: false, backward: false, left: false, right: false });
    this.showLeverHelp();
  },

  /** Keys while you stand at the board. Returns whether the key was meant for it. */
  leverKey(code) {
    const lever = leverOfKey(code);
    if (lever !== null) this.useLever(lever);
    else if (code === 'KeyE') { const aim = this.leverUnder(); if (aim === null) this.closeLockView(); else this.useLever(aim); }
    else if (['KeyQ', 'KeyC', 'Backspace', 'Escape'].includes(code)) this.closeLockView();
    else return /^(Arrow|Key[WASD]$|Digit|Numpad)/.test(code); // feet stay where they are, hands hold what they hold
    return true;
  },

  /** A click or a tap on the picture, and Escape while the mouse is caught, which the page only hears as losing it. */
  bindLeverInput() {
    if (this.leverInput || !this.canvas?.addEventListener) return;
    this.leverInput = true;
    const viewing = () => this.lockView?.kind === 'levers' && !this.lockView.leaving && this.isAlive;
    const onScreen = ({ clientX, clientY }) => {
      const frame = this.canvas.getBoundingClientRect();
      return { x: ((clientX - frame.left) / frame.width) * 2 - 1, y: 1 - ((clientY - frame.top) / frame.height) * 2 };
    };
    const moved = (from, to) => Math.hypot(to.clientX - from.clientX, to.clientY - from.clientY) > 10; // that was looking about
    let pressed = null;
    let finger = null;
    let touched = -Infinity;
    // A tap is read from the touch itself: once the mouse is caught, the click that follows a finger says nothing about where it was.
    this.canvas.addEventListener('touchstart', (event) => { finger = event.changedTouches[0]; }, { passive: true });
    this.canvas.addEventListener('touchend', (event) => {
      touched = performance.now();
      const lifted = [...event.changedTouches].find((touch) => touch.identifier === finger?.identifier);
      if (lifted && viewing() && !moved(finger, lifted)) this.useLever(this.leverUnder(onScreen(lifted)));
    });
    this.canvas.addEventListener('mousedown', (event) => { pressed = event; });
    this.canvas.addEventListener('click', (event) => {
      if (!viewing() || event.pointerType === 'touch' || performance.now() - touched < 700) return;
      const caught = document.pointerLockElement === this.canvas; // then the crosshair points
      if (!caught && pressed && moved(pressed, event)) return;
      this.useLever(this.leverUnder(caught ? undefined : onScreen(event)));
    });
    document.addEventListener('pointerlockchange', () => { if (!document.pointerLockElement && viewing()) this.closeLockView(); });
    document.getElementById('lever-back')?.addEventListener('click', (event) => { event.stopPropagation(); this.closeLockView(); });
  },

  /** Holds the eyes before the box. Returns whether the camera is taken care of. */
  updateLeverView(dt) {
    const { lockView: view, fuses } = this;
    if (!fuses?.board || this.currentRoomData?.roomType !== 'finale') { this.lockView = null; return false; }
    view.time += dt;
    if (fuses.on && !view.leaving) { view.thrown += dt; if (view.thrown > 0.9) this.closeLockView(); } // it is coming: away from here
    const near = view.leaving ? view.reached * (1 - smooth(view.time / 0.35)) : smooth(view.time / 0.55);
    if (!view.leaving) view.reached = near;

    const close = smooth(fuses.reveal);
    const fit = ({ half, tall, least }) => Math.max(least, fitDistance(half, tall, this.camera.fov, this.camera.aspect));
    fuses.holder.updateWorldMatrix(true, false);
    const eye = fuses.holder.localToWorld(new THREE.Vector3(0, mix(WIDE.y, CLOSE.y, close), FRONT + fuses.board.group.position.z + mix(fit(WIDE), fit(CLOSE), close)));
    const { from } = view;
    this.camera.position.set(mix(from.x, eye.x, near), mix(from.y, eye.y, near), mix(from.z, eye.z, near));

    if (!view.leaving) {
      const ahead = fuses.at.rotY;
      if (view.time < 0.55) { this.yaw = turnBetween(from.yaw, ahead, near); this.pitch = from.pitch * (1 - near); }
      else ({ yaw: this.yaw, pitch: this.pitch } = holdLook(this.yaw, this.pitch, ahead));
    }
    view.aim = view.leaving || fuses.reveal < 1 ? null : this.leverUnder();
    fuses.board.knives.forEach(({ handle }, i) => handle.scale.setScalar(view.aim === i && !fuses.up[i] ? 1.22 : 1)); // what you look at stands out
    if (view.leaving && near <= 0.001) this.lockView = null;
    return true;
  },

  /** The door, the fuses, the shutter, the levers and the catch; called every frame in the power house. */
  updateLeverBoard(dt) {
    const { fuses } = this;
    if (!fuses?.board) return;
    if (fuses.shut !== null && (fuses.shut -= dt) <= 0) { fuses.shut = null; fuses.doorOpen = false; }
    if (fuses.latch > 0) fuses.latch -= dt; // the eyes get there before the door moves
    else {
      if (fuses.doorOpen !== fuses.wasOpen) { fuses.wasOpen = fuses.doorOpen; this.sound.playBoxDoor(fuses.doorOpen); }
      swingDoor(fuses.hinge, fuses.doorOpen, dt);
    }
    const door = fuses.cabinet.getObjectByName('door');
    if (door) door.rotation.y = DOOR_SWING * fuses.hinge.at;

    fuses.seating = fuses.seating.filter((seat) => {
      seat.left -= dt;
      if (seat.left <= 0) { this.seatFuse(seat); return false; }
      if (seat.fuse) { seat.fuse.visible = seat.left < PACE.slide; seat.fuse.position.z = 0.09 * smooth(seat.left / PACE.slide); }
      return true;
    });

    // Once the last fuse sits, the shutter rolls up over the levers.
    if (fuses.placed === FUSES && !fuses.seating.length && fuses.doorOpen && fuses.reveal < 1) {
      if (fuses.pause > 0) fuses.pause -= dt;
      else {
        if (fuses.reveal === 0) this.sound.playShutter();
        fuses.reveal = Math.min(1, fuses.reveal + dt / PACE.shutter);
        rollShutter(fuses.board, smooth(fuses.reveal));
      }
    }

    fuses.board.knives.forEach(({ knife }, i) => {
      const before = fuses.pose[i];
      fuses.pose[i] = toward(before, fuses.up[i] ? 1 : 0, dt / PACE.flick);
      knife.rotation.x = knifeAngle(fuses.pose[i]);
      if (before < 1 && fuses.pose[i] === 1) lightLamp(fuses.board, i);
    });
    fuses.free = toward(fuses.free, mainFree(fuses.up) && fuses.pose.every((pose) => pose === 1) ? 1 : 0, dt / 0.35);
    fuses.board.catchBar.rotation.z = -1.75 * smooth(fuses.free);

    // The lamp that belongs to the box comes down to light the board while somebody stands at it. No light is added.
    const watched = this.lockView?.kind === 'levers' && !this.lockView.leaving;
    fuses.lamp.priority = watched ? 6 : 1;
    fuses.lamp.intensity = watched ? 1.25 : 0.9;
    fuses.lamp.color.setHex(watched ? 0xffd9a8 : fuses.placed === FUSES && !fuses.seating.length ? 0x7dffa0 : 0xff5a3a);
    fuses.lamp.position.set(fuses.at.x - (watched ? 0.45 : 0), fuses.at.y + (watched ? 1.35 : 1.9), fuses.at.z + (watched ? 0.95 : 0.8));
  },
};
