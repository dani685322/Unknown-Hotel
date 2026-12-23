// The Back Stairs, seen and touched: the coats behind you on every door, the clocks to wind, the time clocks at both ends.
// The rules are in core/raceClock.js, the Livery in entities/livery.js. Added to the game's class.
import * as THREE from 'three';
import { RACE, coatsText, createRace, mergeRace, raceState, sendAway, stepRace } from './core/raceClock.js';
import { copyPiece } from './props/hotelModels.js';
import { RoomLight } from './graphics/LightPool.js';
import { createHalo } from './graphics/Glow.js';
import { floorRecord, lastRoomOf } from './world/floors.js';

const byId = (id) => document.getElementById(id);
const CALM = '#ffc46b';
const HURRY = '#ff5f49';
/** Where the time hangs on a door leaf, seen from its hinge: right under the number. */
const PLATE = { x: 1.05, y: 2.2, z: 0.1 };
const TELL_EVERY = 5; // seconds between two messages of the leader
const HEARD_FROM = 12; // metres
const STAMPS = 0.9; // seconds until the last door opens
const block = (w, h, d, color) => new THREE.Mesh(new THREE.BoxGeometry(w, h, d), new THREE.MeshStandardMaterial({ color, roughness: 0.55, metalness: 0.3 }));

export const raceMethods = {
  /** A new run, with the Livery if it goes down the Back Stairs. `kept`: the same building goes on, and so do they. */
  openRace(kept = false) {
    this.winding = null;
    this.clearLivery();
    if (!floorRecord(this.sessionSeed).race) this.race = null;
    else if (!kept || !this.race) this.race = createRace(this.difficulty);
    this.raceTold = 0;
    this.raceTick = null;
    byId('run-clock').hidden = !this.race;
    byId('autosave-indicator').hidden = !floorRecord(this.sessionSeed).saves;
    this.paintRace();
  },

  /** They set out when the first door opens, and the last door keeps them out. */
  raceEnters(roomNum) {
    const { race } = this;
    if (!race) return;
    race.done = roomNum >= lastRoomOf(this.sessionSeed);
    race.running = !race.done && (race.running || roomNum > 0);
    if (race.done) this.dismissLivery();
  },

  updateRace(frameDelta) {
    const { race } = this;
    if (!race || !this.currentRoomData || this.isMenuPaused()) return;
    const together = Boolean(this.multiplayer.party);
    if (!this.isAlive && !together) return;
    const dt = (together ? frameDelta : this.lastFrameDt) * this.timeScale;
    this.updateTimeClock(dt);
    if (race.done) return;
    for (const event of stepRace(race, dt, this.hotel[Math.min(this.currentRoomNum, this.lastRoom)])) this.raceSays(event);
    this.paintRace();
    this.tickRace();
    this.updateWinding(dt);
    this.updateLivery(Math.min(dt, 0.25));
    this.raceTold += frameDelta;
    if (this.multiplayer.mode === 'host' && together && this.raceTold > TELL_EVERY) this.tellRace();
  },

  raceSays(event) {
    if (event !== 'bell') return;
    this.sound.playShiftBells();
    this.showBanner(this.race.pairs === RACE.most ? '🔔 All ten coats are behind you now. Do not stop!' : '🔔 A bell nobody answered. Two more coats fall in behind you.', 3200);
    if (this.multiplayer.mode === 'host') this.tellRace();
  },

  /** A clock that can be wound ticks, so that you hear it before you see it. */
  tickRace() {
    const second = Math.floor(this.race.spent);
    if (second === this.raceTick || !this.isAlive) return;
    this.raceTick = second;
    const clock = this.roomOfPlayer?.()?.winding;
    if (!clock || clock.done) return;
    const away = clock.item.worldPos.distanceTo(this.playerPos);
    if (away < HEARD_FROM) this.sound.playTick(0.75 * (1 - away / HEARD_FROM));
  },

  // ---------------------------------------------------------------- how many are behind you, painted once for all doors
  raceFace() {
    if (this.face) return this.face;
    const canvas = document.createElement('canvas');
    canvas.width = 256;
    canvas.height = 70;
    const texture = new THREE.CanvasTexture(canvas);
    const material = new THREE.MeshBasicMaterial({ map: texture });
    material.name = 'clockface';
    material.userData.shared = true; // every door shows the same picture
    this.face = { canvas, texture, material, shown: null };
    return this.face;
  },
  paintRace() {
    if (!this.race) return;
    const { pairs } = this.race;
    const text = coatsText(pairs);
    const face = this.raceFace();
    if (face.shown === text) return;
    face.shown = text;
    const color = pairs >= RACE.crowd ? HURRY : CALM;
    const pen = face.canvas.getContext('2d');
    pen.fillStyle = '#120a06';
    pen.fillRect(0, 0, 256, 70);
    pen.fillStyle = color;
    pen.font = "800 50px Georgia, 'Times New Roman', serif";
    pen.textAlign = 'center';
    pen.textBaseline = 'middle';
    pen.fillText(text, 128, 38);
    face.texture.needsUpdate = true;
    const label = byId('run-clock');
    label.textContent = text;
    label.dataset.hurry = String(pairs >= RACE.crowd);
  },
  hangDoorClock(pivot) {
    const { material } = this.raceFace();
    const plate = copyPiece('doorclock:plate') ?? new THREE.Group().add(block(1, 0.34, 0.05, 0x8c6515), new THREE.Mesh(new THREE.PlaneGeometry(0.8, 0.22).translate(0, 0, 0.052), material));
    plate.traverse((part) => { if (part.isMesh && part.material.name === 'clockface') part.material = material; });
    plate.position.set(PLATE.x, PLATE.y, PLATE.z);
    pivot.add(plate);
  },

  // ---------------------------------------------------------------- clocks to wind
  setupWindingClock(roomObj, group, originVec, { x, z, rotY }, interactables, tickers) {
    const mesh = copyPiece('winding:clock') ?? new THREE.Group().add(block(0.8, 1.6, 0.25, 0x4a2c18).translateY(1.75).translateZ(0.12));
    mesh.position.set(x, 0, z);
    mesh.rotation.y = rotY;
    group.add(mesh);
    let dial = null;
    mesh.traverse((part) => { // its own dial, because it goes dark once the clock is wound
      if (!part.isMesh || part.material.name !== 'glow-dial') return;
      dial = part.material.clone();
      dial.userData = {};
      part.material = dial;
    });
    const out = new THREE.Vector3(Math.sin(rotY), 0, Math.cos(rotY));
    const light = new RoomLight(0xffdf9e, 1.1, 7);
    light.position.set(x + out.x * 0.9, 2.1, z + out.z * 0.9);
    const shine = createHalo(0xffe2a8, 1.5, 0.5);
    shine.position.set(x + out.x * 0.4, 2.05, z + out.z * 0.4);
    group.add(light, shine);
    const [pendulum, key, minute, hour] = ['pendulum', 'key', 'hand_minute', 'hand_hour'].map((name) => mesh.getObjectByName(name));
    const starts = roomObj.roomNum * 1.7; // no two of them show the same time
    const item = {
      type: 'winding', reach: 2.9, worldPos: new THREE.Vector3(x + out.x * 0.25, 1.75, z + out.z * 0.25).add(originVec),
      title: 'A clock that has nearly stopped', desc: 'Wind it and stand still: one pair of coats goes back', onInteract: () => this.startWinding(roomObj),
    };
    interactables.push(item);
    const clock = { mesh, dial, light, shine, key, item, done: false };
    roomObj.winding = clock;
    const works = new THREE.Object3D();
    works.userData.tick = (time) => {
      if (pendulum) pendulum.rotation.z = clock.done ? Math.sin(time * Math.PI * 2) * 0.2 : Math.sin(time * Math.PI) * 0.09;
      const at = clock.done ? time / 9 : starts + time / 60;
      if (minute) minute.rotation.z = -at;
      if (hour) hour.rotation.z = -at / 12 - starts;
    };
    tickers.push(works);
    if (Object.hasOwn(this.race.sent, `c${roomObj.roomNum}`)) this.markWound(roomObj);
  },
  /** It can be wound once: its dial goes out, but now it runs properly. */
  markWound(room) {
    const clock = room?.winding;
    if (!clock || clock.done) return;
    clock.done = true;
    clock.item.done = true;
    clock.light.intensity = 0;
    clock.shine.visible = false;
    if (clock.dial) clock.dial.emissiveIntensity = 0.12;
    if (this.winding?.room === room) this.stopWinding();
  },
  syncWound() {
    for (const id of Object.keys(this.race?.sent ?? {})) if (/^c\d+$/.test(id)) this.markWound(this.hotelRooms.get(Number(id.slice(1))));
  },

  startWinding(room) {
    if (this.winding || !room.winding || room.winding.done) return;
    this.winding = { room, time: 0, clicked: 0 };
    this.reachFor?.(room.winding.item.worldPos, 'take');
    byId('help-name').textContent = 'Winding the clock';
    byId('help-fill').style.width = '0';
    byId('help-bar').classList.remove('hidden');
  },
  stopWinding() {
    this.winding = null;
    byId('help-bar').classList.add('hidden');
  },
  updateWinding(dt) {
    const { winding } = this;
    if (!winding) return;
    const { forward, backward, left, right } = this.moveState;
    const { room } = winding;
    if (!this.isAlive || this.isHiding || forward || backward || left || right || room.winding.item.worldPos.distanceTo(this.playerPos) > 3.6) { this.stopWinding(); return; }
    winding.time += dt;
    if (room.winding.key) room.winding.key.rotation.z -= dt * 4.2;
    if (winding.time - winding.clicked > 0.16) { winding.clicked = winding.time; this.sound.playWind(); }
    byId('help-fill').style.width = `${Math.min(100, (winding.time / RACE.windSeconds) * 100)}%`;
    if (winding.time < RACE.windSeconds) return;
    this.stopWinding();
    const had = this.race.pairs;
    sendAway(this.race, `c${room.roomNum}`);
    this.markWound(room);
    this.sound.playDeskBell();
    this.showBanner(had > 1 ? '🕰️ Wound! One pair goes back to its shift.' : '🕰️ Wound! Nobody is behind you, until the next bell.', 2600);
    this.tellRace(true);
  },

  // ---------------------------------------------------------------- the time clocks in the first and the last room
  setupTimeClock(roomObj, group, originVec, { x, z, rotY = 0 }, interactables) {
    const mesh = copyPiece(`${roomObj.setting}:timeclock`) ?? new THREE.Group().add(block(0.7, 1.3, 0.35, 0x5a3a20).translateY(1.6).translateZ(0.17));
    mesh.position.set(x, 0, z);
    mesh.rotation.y = rotY;
    const light = new RoomLight(0xffd9a0, 0.9, 5);
    light.position.set(x, 2.3, z + 1);
    group.add(mesh, light);
    const [stamp, card] = ['stamp', 'card'].map((name) => mesh.getObjectByName(name));
    const leaves = roomObj.roomNum > 0;
    const item = {
      type: 'timeclock', reach: 3.1, worldPos: new THREE.Vector3(x, 1.6, z + 0.3).add(originVec),
      title: 'The time clock', desc: leaves ? 'Clock out' : 'Stamp your card, and the way is free', onInteract: () => this.stampCard(),
    };
    interactables.push(item);
    roomObj.timeclock = { stamp, card, cardY: card?.position.y ?? 0, item, stamped: false, time: null };
  },
  stampCard(fromNetwork = false) {
    const room = this.currentRoomData;
    const clock = room?.timeclock;
    if (!clock || clock.stamped) return;
    clock.stamped = true;
    clock.item.done = true;
    clock.time = 0;
    if (!fromNetwork) { this.reachFor?.(clock.item.worldPos, 'take'); this.tellPuzzle('stamp'); }
    this.sound.playStamp();
    if (room.roomNum === 0) { this.showBanner('🕰️ Stamped. When the first door opens, the first two coats set out. Do not wait for them!', 4200); return; }
    this.showBanner('🕰️ Clocked out. Good night.', 3000);
    if (fromNetwork) return; // whoever stamps opens the door for everybody
    setTimeout(() => { if (this.isAlive && this.currentRoomData === room) this.openNextDoor(room.mainDoorPivot, room.origin, room.length); }, STAMPS * 1000);
  },
  updateTimeClock(dt) {
    const clock = this.currentRoomData.timeclock;
    if (!clock || clock.time === null) return;
    clock.time += dt;
    const pressed = Math.sin(Math.min(1, clock.time / 0.55) * Math.PI);
    if (clock.stamp) clock.stamp.rotation.x = 0.9 * pressed;
    if (clock.card) clock.card.position.y = clock.cardY - 0.12 * Math.min(1, clock.time / 0.25);
    if (clock.time > 0.7) clock.time = null;
  },

  // ---------------------------------------------------------------- the party
  /** `used`: the sender has just done something with their hands, and the others see it. */
  tellRace(used = false, back = null) {
    this.raceTold = 0;
    if (this.race && this.multiplayer.party) this.tellPuzzle('race', { race: raceState(this.race, back), used });
  },
  takeRace(state, from, fromLeader = this.accountMenu.party?.leader === from) {
    if (!this.race || this.race.done || !mergeRace(this.race, state, fromLeader)) return;
    this.syncWound();
    this.paintRace();
  },
};

export function installRace(GameClass) {
  Object.assign(GameClass.prototype, raceMethods);
}
