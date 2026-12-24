// The Key Run in the game: the keys on the walls of Doors 040 to 045, the Turnkey they build behind you in 045,
// the chase to the Key Office and the ending there. The rules are in keyRun.js. Added to the game's class.
import * as THREE from 'three';
import { createCreature } from './monsterModels.js';
import { KEY_RUN, createKeyRun, isRunning, keyRunRoom, keyRunRoute, stepKeyRun, throwBackKeyRun, wakeKeyRun } from './keyRun.js';
import { distanceAlong, placeAlong } from './chase.js';
import { showAt } from './seekEntrance.js';
import { createSeededRng } from '../world/legacyRoomGeneration.js';
import { floorOfRun } from '../world/floors.js';
import { baysOf } from '../world/hallway.js';
import { RoomLight } from '../graphics/LightPool.js';
import { copyPiece } from '../props/hotelModels.js';

/** How many keys show on the walls behind each door. */
const HUNG = { 40: 3, 41: 6, 42: 10, 43: 18, 44: 30, 45: 40 };
const NEAR = 1.8; // metres along the hall: a key swings round when you come this close
const SWING = 0.35; // seconds it takes
const ENDING = { roll: 1.2, shows: 0.8, leaps: 1.6, holds: 2.2, flies: 2.4, bunch: 0.45, flight: 0.9, stops: 4.8, over: 6.3 };
/** Where the Turnkey's keyhole is (the sign hangs there): its height, and how far it stands out in front of him. */
const KEYHOLE = { high: 1.57, out: 0.58 };

const shared = (thing) => { thing.userData.shared = true; return thing; };
const ease = (t) => { const p = Math.max(0, Math.min(1, t)); return p * p * (3 - 2 * p); };

let shapes = null;
/** A brass room key, its shank along +x: one shape and one brass for every key on every wall, never disposed. */
function keyShapes() {
  if (shapes) return shapes;
  const parts = [
    new THREE.TorusGeometry(0.062, 0.016, 8, 16).translate(-0.16, 0, 0),
    new THREE.CylinderGeometry(0.014, 0.014, 0.25, 8).rotateZ(Math.PI / 2).translate(0.015, 0, 0),
    new THREE.BoxGeometry(0.03, 0.062, 0.016).translate(0.115, -0.038, 0),
    new THREE.BoxGeometry(0.02, 0.046, 0.016).translate(0.072, -0.03, 0),
  ].map((geometry) => (geometry.index ? geometry.toNonIndexed() : geometry));
  const count = parts.reduce((sum, part) => sum + part.attributes.position.count, 0);
  const position = new Float32Array(count * 3);
  const normal = new Float32Array(count * 3);
  let at = 0;
  for (const part of parts) {
    position.set(part.attributes.position.array, at * 3);
    normal.set(part.attributes.normal.array, at * 3);
    at += part.attributes.position.count;
    part.dispose();
  }
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.BufferAttribute(position, 3));
  geometry.setAttribute('normal', new THREE.BufferAttribute(normal, 3));
  const brass = new THREE.MeshStandardMaterial({ color: new THREE.Color(0xe0aa4e).convertSRGBToLinear(), emissive: 0x2a1800, metalness: 0.65, roughness: 0.34 });
  const wood = new THREE.MeshStandardMaterial({ color: new THREE.Color(0x5a321c).convertSRGBToLinear(), roughness: 0.7 });
  shapes = { key: shared(geometry), brass: shared(brass), plank: shared(new THREE.BoxGeometry(0.85, 0.13, 0.045)), wood: shared(wood) };
  return shapes;
}
/** So many keys in one draw. They move by themselves and never cast a shadow. */
function keysMesh(count) {
  const { key, brass } = keyShapes();
  const mesh = new THREE.InstancedMesh(key, brass, count);
  mesh.frustumCulled = false;
  mesh.castShadow = false;
  return mesh;
}
const put = new THREE.Object3D(); // only to work out where a key stands

export const keyRunMethods = {
  // ---------------------------------------------------------------- building
  /** Stuck to the wallpaper behind Doors 040 to 045, hanging any old way until you come by. */
  hangWallKeys(room) {
    const wanted = floorOfRun(this.sessionSeed) === 1 ? HUNG[room.roomNum] : undefined;
    if (!wanted) return;
    const rng = createSeededRng((this.sessionSeed + room.roomNum * 7919 + 0x6b65) >>> 0);
    const { pilasters } = baysOf(room.length);
    const floorKeys = room.roomNum === KEY_RUN.wakes - 1 ? 6 : 0; // in the last corridor some lie on the carpet, pointing on
    const spots = [];
    for (let i = 0; i < wanted; i++) {
      if (i < floorKeys) spots.push({ x: (rng() - 0.5) * 3, y: 0.025, z: -room.length * (0.2 + 0.7 * (i / floorKeys)), floor: true, angle: (rng() - 0.5) * 3 });
      else {
        const side = i % 2 ? 1 : -1;
        const z = pilasters[Math.floor(rng() * pilasters.length)] + (rng() < 0.5 ? -0.55 : 0.55);
        spots.push({ x: side * (room.width / 2 - 0.05), y: 1.15 + rng() * 1.35, z, floor: false, angle: (rng() - 0.5) * 5 });
      }
    }
    const mesh = keysMesh(spots.length);
    room.group.add(mesh);
    room.wallKeys = { mesh, spots, turns: spots.map(() => 0), going: new Set(), at: null, clicked: 0 };
    spots.forEach((_, i) => this.placeWallKey(room, i));
    mesh.count = this.keyRunDone ? 0 : spots.length;
    room.tickers.push({ userData: { tick: (elapsed) => this.turnWallKeys(room, elapsed) } });
  },

  placeWallKey(room, i) {
    const { mesh, spots, turns } = room.wallKeys;
    const spot = spots[i];
    put.position.set(spot.x, spot.y, spot.z);
    put.rotation.set(0, Math.PI / 2, 0); // the shank along the hall, toward the far door
    const angle = spot.angle * (1 - ease(turns[i]));
    if (spot.floor) { put.rotation.set(-Math.PI / 2, 0, Math.PI / 2 + angle, 'XYZ'); }
    else put.rotateOnWorldAxis(new THREE.Vector3(1, 0, 0), angle);
    put.scale.setScalar(1.25);
    put.updateMatrix();
    mesh.setMatrixAt(i, put.matrix);
    mesh.instanceMatrix.needsUpdate = true;
  },

  /** A key swings round to point the way as you come by it, with a click. */
  turnWallKeys(room, elapsed) {
    const keys = room.wallKeys;
    const dt = Math.min(0.1, Math.max(0, elapsed - (keys.at ?? elapsed)));
    keys.at = elapsed;
    if (!keys.mesh.count) return;
    const x = this.playerPos.x - room.origin.x;
    const z = this.playerPos.z - room.origin.z;
    if (z <= 0 && z >= -room.length && Math.abs(x) <= room.width / 2) {
      keys.spots.forEach((spot, i) => {
        if (keys.turns[i] === 0 && !keys.going.has(i) && Math.abs(z - spot.z) < NEAR) {
          keys.going.add(i);
          if (elapsed - keys.clicked > 0.12) { keys.clicked = elapsed; this.sound.playKeyTurn?.(0.35); }
        }
      });
    }
    for (const i of keys.going) {
      keys.turns[i] = Math.min(1, keys.turns[i] + dt / SWING);
      this.placeWallKey(room, i);
      if (keys.turns[i] === 1) keys.going.delete(i);
    }
  },

  /** The Key Office: its door stays shut until every key is back, and then the board is full. */
  setupKeyOffice(room) {
    const exit = room.interactables.find((item) => item.type === 'door');
    const open = exit ? { locked: false, title: exit.title, desc: exit.desc, onInteract: exit.onInteract } : null;
    const hooks = room.plan?.hooks ?? [];
    const board = keysMesh(Math.max(1, hooks.length));
    hooks.forEach(({ x, y, z }, i) => {
      put.position.set(x, y - 0.14, z);
      put.rotation.set(0, room.plan.board?.rotY ?? 0, -Math.PI / 2, 'YXZ'); // hanging by the bow, flat to the board
      put.scale.setScalar(1.1);
      put.updateMatrix();
      board.setMatrixAt(i, put.matrix);
    });
    room.group.add(board);
    room.keyOffice = {
      board, hooks,
      set: (done) => {
        board.count = done ? hooks.length : 0;
        if (!exit) return;
        Object.assign(exit, done ? open : {
          locked: true, title: `Locked Door ${this.doorNo(room.roomNum + 1)} 🔒`, desc: 'The keys hold it shut',
          onInteract: () => { this.sound.playLockClick(0.9); this.showBanner('🔒 Not while the keys are loose.', 2400); },
        });
      },
    };
    room.keyOffice.set(this.keyRunDone);
  },

  // ---------------------------------------------------------------- the run
  /** Forgets the run: `done` when it is over for this game (a later door, or a save from after it). */
  resetKeyRun(done = false) {
    if (this.keyRunEntity) {
      if (this.seekEntity === this.keyRunEntity) this.seekEntity = null;
      this.disposeEntityMesh(this.keyRunEntity.mesh);
      this.keyRunEntity = null;
    }
    this.clearKeyScraps();
    Object.assign(this, { keyRun: createKeyRun(), keyRunDone: done, keyRunEnding: null, keyRunShows: null, keyRunWay: null });
    this.hotelRooms?.forEach((room) => {
      if (room.wallKeys) room.wallKeys.mesh.count = done ? 0 : room.wallKeys.spots.length;
      room.keyOffice?.set(done);
    });
  },
  /** A new run, a resumed one or a party rejoined: over if the save says so, or if it starts beyond Door 045. */
  openKeyRun(saved, startRoom) { this.resetKeyRun(saved?.keyRun === 'done' || Number(saved ? saved.currentRoomNum : startRoom) > KEY_RUN.wakes); },
  /** A teleport: past Door 045 the run is over, before it the keys are on the walls again. */
  keyRunArrive(roomNum) { this.resetKeyRun(roomNum > KEY_RUN.wakes); },
  /** What the autosave keeps. In the middle of the run, or once it has thrown you back before it was over (the Night Lamp), a resumed
   *  game stands at the entrance of 045, and it happens again. */
  keyRunSave() {
    const unfinished = !this.keyRunDone && this.currentRoomNum > KEY_RUN.wakes && floorOfRun(this.sessionSeed) === 1;
    if (isRunning(this.keyRun) || this.keyRunEnding || unfinished) {
      const hall = this.hotel?.[KEY_RUN.wakes];
      if (hall) return { currentRoomNum: KEY_RUN.wakes, originZ: hall.originZ, playerPos: { x: 0, y: 1.7, z: hall.originZ - 1.6 } };
    }
    return this.keyRunDone ? { keyRun: 'done' } : {};
  },
  /** Endless breath while it is after you. */
  keyRunBreath() { return isRunning(this.keyRun); },

  /** Every frame, also while you lie on the floor in a party: it does not wait for you. */
  updateKeyRun(dt) {
    this.updateKeyScraps(dt);
    if (floorOfRun(this.sessionSeed) !== 1 || !this.hotel) return;
    this.keyRun ??= createKeyRun();
    if (this.keyRunEnding) return;
    if (!isRunning(this.keyRun)) { this.listenForKeys(); return; }
    if (!this.seekEntity || this.seekEntity !== this.keyRunEntity) { this.finishKeyRun(); return; } // an administrator has sent it away
    if (this.sound.musicName !== 'chase') this.sound.setMusic('chase');
    this.burstKeyDoor();
    const office = this.hotel[KEY_RUN.office];
    this.keyRunAlong = distanceAlong(this.keyRunWay, this.playerPos, this.keyRunAlong ?? null);
    const at = this.keyRunEntity.mesh.position;
    const me = { along: this.keyRunAlong, away: Math.hypot(at.x - this.playerPos.x, at.z - this.playerPos.z), out: !this.isAlive || Boolean(this.down), through: this.playerPos.z < office.originZ - 0.6 };
    for (const event of stepKeyRun(this.keyRun, this.keyRunWay, dt, me)) {
      if (event === 'rolls' || event === 'opens') this.sound.playHoopDrop?.();
      else if (event === 'rattles') { this.sound.playLockClick?.(1.1); this.screenShake = Math.max(this.screenShake, 0.05); }
      else if (event === 'catches') this.keyRunCatches();
      else if (event === 'ends') { this.startKeyRunEnding(); return; }
    }
    this.drawKeyRun(dt);
  },

  /** Past the middle of the hall behind Door 045, the keys tear themselves out of the walls. */
  listenForKeys() {
    if (this.keyRunDone || !this.isAlive || this.down || this.currentRoomNum < KEY_RUN.wakes) return;
    const hall = this.hotel[KEY_RUN.wakes];
    const z = this.playerPos.z;
    if (!(z < hall.originZ - hall.length / 2 && z > this.hotel[KEY_RUN.last].endZ)) return;
    this.wakeTheKeys();
  },

  wakeTheKeys() {
    const halls = Array.from({ length: KEY_RUN.last - KEY_RUN.wakes + 1 }, (_, i) => this.hotel[KEY_RUN.wakes + i]).map(({ originZ, length, width }) => ({ originZ, length, width }));
    this.keyRunWay = keyRunRoute(halls);
    this.keyRunAlong = distanceAlong(this.keyRunWay, this.playerPos);
    if (!wakeKeyRun(this.keyRun, this.keyRunAlong - KEY_RUN.behind)) return;
    const hunter = this.figureEntity; // the library's Hush stays: who is far behind may wake this when the others are there already
    this.figureEntity = null;
    this.clearAllEntities(true); // whoever else was about makes way
    this.figureEntity = hunter;
    if (this.isCrouching) this.toggleCrouch();
    const creature = createCreature('turnkey');
    const { mesh } = creature;
    const glow = new RoomLight(0xffc478, 2.4, 13);
    glow.priority = 4;
    glow.position.set(0, 1.9, 0.9);
    mesh.add(glow);
    this.scene.add(mesh);
    this.seekEntity = { id: this.nextEntityId('seek'), kind: 'turnkey', mesh, creature, mode: 'gathers', stepClock: 0 };
    this.keyRunEntity = this.seekEntity;
    this.drawKeyRun(0);
    this.sound.playKeysGather?.(KEY_RUN.gathers);
    this.sound.setMusic('chase');
    this.screenShake = Math.max(this.screenShake, 0.12);
    this.showBanner('⚡ The Run Chase! Hold Shift and run: the keys are building something behind you!', 4200);
    this.updateHUD();
  },

  drawKeyRun(dt) {
    const run = this.keyRun;
    const seek = this.keyRunEntity;
    if (!seek) return;
    const at = placeAlong(this.keyRunWay, run.along);
    const next = placeAlong(this.keyRunWay, run.along + 1.5);
    const back = placeAlong(this.keyRunWay, run.along - 1.5);
    seek.mode = run.phase;
    const walked = Math.hypot(at.x - seek.mesh.position.x, at.z - seek.mesh.position.z);
    seek.mesh.position.set(at.x, 0, at.z);
    const way = run.back ? -1 : 1; // turned round, when you have slipped past him
    seek.mesh.rotation.y = Math.atan2((next.x - back.x) * way, (next.z - back.z) * way);
    const share = Math.min(1, run.time / KEY_RUN.gathers);
    const wall = this.hotelRooms.get(KEY_RUN.wakes)?.wallKeys;
    if (run.phase === 'gathers') {
      showAt(seek.creature, 'gather', share);
      if (wall) wall.mesh.count = Math.round(wall.spots.length * (1 - share)); // out of the walls they come
      seek.creature.update(dt);
    } else if (run.phase === 'rattles') { seek.creature.play('rattle'); seek.creature.update(dt); }
    else if (dt > 0 && walked < 0.01) { seek.creature.play('rattle', { fade: 0.25 }); seek.creature.update(dt); } // he waits, and strains
    else {
      seek.creature.play('run', { fade: 0.25 });
      seek.creature.update(dt, KEY_RUN.speed);
      this.hunterFootfall?.(seek, walked, dt); // heavy feet: close by, they shake your view
    }
  },

  keyRunCatches() {
    if (!this.isAlive || this.godmode || this.mercy > 0) { this.keyRun.caught = false; return; } // spared for now: he may try again
    if (this.tryCrucifixBanish('the Turnkey')) { throwBackKeyRun(this.keyRun); return; }
    this.sound.playScare('turnkey');
    this.triggerJumpscareVisual('turnkey');
    this.screenShake = Math.max(this.screenShake, 0.3);
    this.damagePlayer(KEY_RUN.damage, 'The Turnkey', 'He runs nearly as fast as you: hold Shift, keep opening the doors and do not stop.');
    if (!this.isAlive && this.multiplayer.party) this.finishKeyRun(); // in a party the run is over for whoever has fallen
  },

  /** Door 049 does not wait to be opened: you go straight through it. */
  burstKeyDoor() {
    const last = this.hotel[KEY_RUN.last];
    const room = this.currentRoomData;
    if (this.currentRoomNum !== KEY_RUN.last || !this.isAlive || this.down || this.playerPos.z > last.endZ + 1.7 || Math.abs(this.playerPos.x - last.exitX) > 1.5) return;
    const pivot = room.mainDoorPivot;
    if (!pivot || pivot.userData.opened) return;
    this.openNextDoor(pivot, room.origin, room.length);
    pivot.visible = false; // it is in pieces now
    this.throwPlanks(last.endZ, last.exitX);
    this.sound.playDoorSlam();
    this.screenShake = 0.4;
  },
  throwPlanks(z, x) {
    const { plank, wood } = keyShapes();
    const scraps = (this.keyScraps ??= []);
    for (let i = 0; i < 12; i++) {
      const mesh = new THREE.Mesh(plank, wood);
      mesh.position.set(x + (i % 4 - 1.5) * 0.45, 0.4 + Math.floor(i / 4) * 0.9, z - 0.1);
      this.scene.add(mesh);
      scraps.push({ mesh, velocity: new THREE.Vector3((Math.random() - 0.5) * 3, 1 + Math.random() * 2.5, -2.5 - Math.random() * 3.5), spin: new THREE.Vector3(Math.random() * 8, Math.random() * 8, Math.random() * 8), left: 1.6 });
    }
  },
  updateKeyScraps(dt) {
    if (!this.keyScraps?.length) return;
    this.keyScraps = this.keyScraps.filter((scrap) => {
      scrap.left -= dt;
      if (scrap.left <= 0) { scrap.mesh.parent?.remove(scrap.mesh); return false; }
      scrap.velocity.y -= 9.8 * dt;
      scrap.mesh.position.addScaledVector(scrap.velocity, dt);
      if (scrap.mesh.position.y < 0.05) { scrap.mesh.position.y = 0.05; scrap.velocity.set(0, 0, 0); scrap.spin.set(0, 0, 0); }
      scrap.mesh.rotation.x += scrap.spin.x * dt;
      scrap.mesh.rotation.y += scrap.spin.y * dt;
      scrap.mesh.rotation.z += scrap.spin.z * dt;
      return true;
    });
  },
  clearKeyScraps() {
    this.keyScraps?.forEach((scrap) => scrap.mesh.parent?.remove(scrap.mesh));
    this.keyScraps = [];
    for (const name of ['keyFlight', 'keySign']) { this[name]?.parent?.remove(this[name]); this[name] = null; }
  },

  // ---------------------------------------------------------------- the ending
  startKeyRunEnding() {
    const room = this.createRoom(KEY_RUN.office);
    const { arrive = { x: 0, z: -5 }, halt = { x: 0, z: -0.6 }, board = { x: 3, y: 2, z: -0.3 } } = room.plan ?? {};
    const { origin } = room;
    const at = (x, y, z) => new THREE.Vector3(origin.x + x, y, origin.z + z);
    this.halt?.();
    this.isCrouching = false;
    this.playerPos.set(origin.x + arrive.x, 1.7, origin.z + arrive.z);
    this.lastZ = undefined;
    this.yaw = Math.PI; // facing the doorway you came through
    this.pitch = 0;
    this.mercy = Math.max(this.mercy ?? 0, ENDING.over + 1);
    const seek = this.keyRunEntity;
    this.keyRunEnding = { time: 0, room, told: new Set(), from: seek.mesh.position.clone(), heading: seek.mesh.rotation.y, to: at(halt.x, 0, halt.z), eye: at(arrive.x, 1.66, arrive.z), door: at(halt.x, 1.35, halt.z), board: at(board.x, board.y, board.z) };
    this.sound.setMusic?.('keyoffice');
  },

  /** The camera of the ending. Same contract as the arrival: true while it has the camera. */
  updateKeyRunScene(dt) {
    const end = this.keyRunEnding;
    if (!end) return false;
    end.time += dt;
    const t = end.time;
    const seek = this.keyRunEntity;
    const once = (name, when, what) => { if (t >= when && !end.told.has(name)) { end.told.add(name); what(); } };

    // He charges up to the doorway and stands in it, facing you.
    if (seek) {
      seek.mode = t < ENDING.roll ? 'rolls' : 'halted'; // no more rolling noise once he stands (audio/monsterSounds.js)
      const near = ease(t / ENDING.roll);
      seek.mesh.position.lerpVectors(end.from, end.to, near);
      const turn = Math.atan2(Math.sin(Math.PI - end.heading), Math.cos(Math.PI - end.heading));
      seek.mesh.rotation.y = end.heading + turn * ease(t / ENDING.roll);
      if (t < ENDING.roll) { seek.creature.play('run'); seek.creature.update(dt, end.from.distanceTo(end.to) / ENDING.roll); }
      else {
        if (t < ENDING.stops) seek.creature.play('rattle');
        else once('banish', ENDING.stops, () => seek.creature.play('banish', { next: 'banish' }));
        seek.creature.update(dt);
      }
    }

    // The sign rises in your hand, leaps onto the keyhole in his chest, and he stops dead.
    this.keyRunShows = t >= ENDING.shows && t < ENDING.leaps ? 'crucifix' : null;
    once('leaps', ENDING.leaps, () => {
      const sign = copyPiece('crucifix') ?? new THREE.Group();
      sign.scale.setScalar(2);
      this.scene.add(sign);
      this.keySign = sign;
    });
    if (this.keySign && t < ENDING.holds + 0.05) {
      const share = ease((t - ENDING.leaps) / (ENDING.holds - ENDING.leaps));
      const from = end.eye.clone().add(new THREE.Vector3(0.25, -0.25, 0.6));
      const to = new THREE.Vector3(end.door.x, KEYHOLE.high, end.door.z - KEYHOLE.out);
      this.keySign.position.lerpVectors(from, to, share);
      this.keySign.position.y += Math.sin(share * Math.PI) * 0.35;
      this.keySign.rotation.set(-Math.PI / 2, Math.PI + share * Math.PI * 4, 0); // spinning about its face, ending upright toward you
    }
    once('holds', ENDING.holds, () => { this.showBanner('🚪 Do not disturb.', 2600); this.sound.playDoorSign?.(); this.screenShake = Math.max(this.screenShake, 0.15); });
    once('pins', ENDING.holds + 0.06, () => { const chest = seek?.mesh.getObjectByName('chest'); if (chest && this.keySign) chest.attach(this.keySign); }); // it goes down with the lock

    // Bunch by bunch the forty keys come off and fly home to their hooks.
    once('flies', ENDING.flies, () => {
      const flight = keysMesh(end.room.keyOffice?.hooks.length || 1);
      this.scene.add(flight);
      this.keyFlight = flight;
    });
    const hooks = end.room.keyOffice?.hooks ?? [];
    if (this.keyFlight && t < ENDING.stops + 0.4) {
      let landed = 0;
      hooks.forEach(({ x, y, z }, i) => {
        const bunch = Math.floor(i / 10);
        const share = ease((t - ENDING.flies - bunch * ENDING.bunch) / ENDING.flight);
        const from = end.door.clone().add(new THREE.Vector3((i % 5 - 2) * 0.25, Math.floor(i / 5) % 2 * 0.4 - 0.2, 0));
        const to = new THREE.Vector3(end.room.origin.x + x, y - 0.14, end.room.origin.z + z);
        put.position.lerpVectors(from, to, share);
        put.position.y += Math.sin(share * Math.PI) * 0.9;
        put.rotation.set(0, end.room.plan.board?.rotY ?? 0, -Math.PI / 2 + (1 - share) * 9, 'YXZ');
        put.scale.setScalar(share > 0 ? 1.1 : 0.001);
        put.updateMatrix();
        this.keyFlight.setMatrixAt(i, put.matrix);
        if (share >= 1) landed = bunch + 1;
      });
      this.keyFlight.instanceMatrix.needsUpdate = true;
      for (let bunch = 0; bunch < landed; bunch++) once(`bunch${bunch}`, 0, () => this.sound.playPickupChime?.());
    }

    // Your eyes: the doorway, then the board while the keys go home, then the doorway again.
    const look = t > ENDING.flies && t < ENDING.stops + 0.2 ? end.board : end.door;
    const dx = look.x - end.eye.x;
    const dz = look.z - end.eye.z;
    const wantYaw = Math.atan2(-dx, -dz);
    const turnBy = Math.atan2(Math.sin(wantYaw - this.yaw), Math.cos(wantYaw - this.yaw));
    const share = 1 - Math.exp(-dt * 5);
    this.yaw += turnBy * share;
    this.pitch += (Math.atan2(look.y - end.eye.y, Math.hypot(dx, dz)) - this.pitch) * share;
    this.camera.position.copy(end.eye);
    if (t >= ENDING.over) this.finishKeyRun();
    return true;
  },

  /** A teammate has gone on past the Key Office while you are still in the Run Chase: the news of those rooms waits for you. */
  holdsNewsFor(roomNum) { return roomNum > KEY_RUN.office && Boolean(this.keyRunBreath() || this.keyRunEnding); },
  /** After their door has been followed: your screen stays with your run. */
  stayInTheChase() {
    this.holdsNews = false;
    document.getElementById('library-hud')?.classList.add('hidden');
    const subtitle = document.getElementById('room-subtitle');
    if (subtitle) subtitle.textContent = keyRunRoom(KEY_RUN.wakes).subtitle;
  },
  /** A teammate has burst Door 049: it is in pieces on your screen as well. */
  burstForOthers(roomNum) {
    const room = this.currentRoomData;
    if (roomNum !== KEY_RUN.office || room?.roomNum !== KEY_RUN.last || floorOfRun(this.sessionSeed) !== 1 || !room.mainDoorPivot) return;
    room.mainDoorPivot.visible = false;
    const last = this.hotel[KEY_RUN.last];
    this.throwPlanks(last.endZ, last.exitX);
  },

  /** Every key is back: the door of the office opens, and what is left of the ring lies where it stopped. */
  finishKeyRun() {
    const fell = !this.keyRunEnding && !this.isAlive && Boolean(this.multiplayer.party); // in a party: he lies in the office for you too
    const room = fell ? this.createRoom(KEY_RUN.office) : this.keyRunEnding?.room ?? this.hotelRooms.get(KEY_RUN.office);
    const seek = this.keyRunEntity;
    if (seek) {
      if (this.seekEntity === seek) this.seekEntity = null;
      this.keyRunEntity = null;
      seek.mesh.traverse((part) => { if (part.isRoomLight) part.intensity = 0; });
      if (room && (this.keyRunEnding || fell)) {
        if (fell) {
          const { halt = { x: 0, z: -0.6 } } = room.plan ?? {};
          seek.mesh.position.set(room.origin.x + halt.x, 0, room.origin.z + halt.z);
          seek.mesh.rotation.y = Math.PI;
          seek.creature.play('banish', { next: 'banish' });
        }
        seek.creature.update(2); // lying still
        room.group.attach(seek.mesh);
        if (this.keySign) { seek.mesh.attach(this.keySign); this.keySign = null; }
      } else this.disposeEntityMesh(seek.mesh);
    }
    const ended = Boolean(this.keyRunEnding);
    Object.assign(this, { keyRun: { ...createKeyRun(), phase: 'done' }, keyRunDone: true, keyRunEnding: null, keyRunShows: null });
    this.clearKeyScraps();
    this.hotelRooms.forEach((each) => { if (each.wallKeys) each.wallKeys.mesh.count = 0; each.keyOffice?.set(true); });
    this.sound.setMusic?.(this.currentRoomData?.roomType ?? 'standard');
    if (ended) {
      this.sound.playDeskBell?.();
      this.showBanner('✨ Every key is back on its hook.', 4200);
    }
    this.updateHUD();
    this.saveRunSnapshot?.();
    const here = this.currentRoomData;
    if (here?.errands) { // your teammates went on while you ran: now you hear of their room
      document.getElementById('library-hud')?.classList.remove('hidden');
      const subtitle = document.getElementById('room-subtitle');
      if (subtitle) subtitle.textContent = here.subtitle;
      setTimeout(() => { if (this.currentRoomData === here) this.showBanner(here.errands.texts.enter, 6000); }, ended ? 4200 : 0);
    }
  },

  /** A word for the doors on the way. */
  noteKeys(roomNum) {
    if (this.keyRunDone || floorOfRun(this.sessionSeed) !== 1 || !keyRunRoom(roomNum)) return;
    if (roomNum === KEY_RUN.from) this.showBanner('🗝️ A room key is stuck to the wallpaper. It is turning.', 3600);
    else if (roomNum === KEY_RUN.from + 3) this.showBanner('🗝️ All the keys point the same way.', 3200);
  },
};
