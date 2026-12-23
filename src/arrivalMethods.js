// How a run begins. In the hotel you push through the revolving door out of the rain, stand facing the desk, and write your name into the open guest
// book: only then does somebody draw the bolt of Door 001. Into the Cellars you fall down the laundry chute. The Back Stairs begin without a scene.
// Any key skips it. Added to the game's class. `room.lobby` of the first room: { door, spin, angle, book, names, bolt, exit }.
import * as THREE from 'three';
import { copyPiece } from './props/hotelModels.js';
import { BOOK_AT, CHUTE, DRUM, LINEN, bookPage, laundryChute, leavesFor, linenBasket, revolvingDoor, writeNames } from './props/lobbyPieces.js';

const clamp = (value) => Math.max(0, Math.min(1, value));
const ease = (value) => { const t = clamp(value); return t * t * (3 - 2 * t); };
const EYES = 1.72;

/** How long the scene takes on each floor. */
export const ARRIVAL_SECONDS = { 1: 4.6, 2: 1.4 };
/** You come to a stand so far from the wall with the door, on the free floor before it. */
export const STANDS_AT = 4.4;
const LOOKS_AT = 5.2;
const ARC = Math.PI * DRUM.walk;
const AHEAD = STANDS_AT - DRUM.z - DRUM.walk;

/**
 * Coming in, `time` seconds after the start, seen from the revolving door: x to the side, z into the lobby. First half round the drum between two
 * leaves, then straight on. `way`: where in the drum you are (PI at the street, 0 at the lobby), or null once you are out of it.
 * `turned`: how you look aside, always to the same place far in the lobby.
 */
export function comeIn(time) {
  const gone = (ARC + AHEAD) * ease((time - 0.15) / (ARRIVAL_SECONDS[1] - 0.25));
  const way = gone < ARC ? Math.PI * (1 - gone / ARC) : null;
  if (way === null) return { x: 0, z: DRUM.z + DRUM.walk + gone - ARC, way, turned: 0, done: time >= ARRIVAL_SECONDS[1] };
  const [x, z] = [Math.sin(way) * DRUM.walk, DRUM.z + Math.cos(way) * DRUM.walk];
  return { x, z, way, turned: Math.atan2(-x, LOOKS_AT - z), done: false };
}

const LANDS = 0.62;
/** Falling out of the chute: height of your eyes, how far you have come from the wall, how far you look down, and whether you have landed. */
export function fallIn(time) {
  if (time < LANDS) { const t = clamp(time / LANDS); return { y: CHUTE.y + 0.55 - (CHUTE.y - 0.05) * t * t, z: 1.25 + 0.6 * t, pitch: -0.95 * (1 - 0.45 * t), landed: false, done: false }; }
  const up = ease((time - LANDS) / (ARRIVAL_SECONDS[2] - LANDS));
  return { y: 0.6 + (EYES - 0.6) * up, z: 1.85 + 0.65 * up, pitch: -0.52 * (1 - up), landed: true, done: time >= ARRIVAL_SECONDS[2] };
}

const BELL_AFTER = 0.55; // seconds after the signature until the desk bell rings, and until the bolt is drawn
const BOLT_AFTER = 1.35;
const SPIN_LEFT = 0.75; // share of its speed the revolving door keeps for another second
const MOST_NAMES = 8;
export const BOOK_WORDS = {
  title: 'The guest book', sign: 'Write your name', signed: 'Signed. Somebody draws the bolt of Door 001 from the other side.',
  bolted: 'Door 001 is bolted from the other side. Sign the guest book on the desk first.', door: 'The revolving door', turns: 'Back out into the rain', stays: 'It only turns one way tonight: in.',
};
/** Names of other players, or out of a save: a few short pieces of text, and nothing else. */
export const readNames = (value) => (Array.isArray(value) ? value.filter((name) => typeof name === 'string' && name.trim()).slice(0, MOST_NAMES).map((name) => name.trim().slice(0, 24)) : []);

export const arrivalMethods = {
  // ---------------------------------------------------------------- building
  /** The lift of the house stands shut: it is only scenery. Returns false when its model is not there. */
  hangLift(group, z = 0, rotY = Math.PI) {
    const front = copyPiece('lift_front');
    if (!front) return false;
    front.position.z = z;
    front.rotation.y = rotY;
    const needle = front.getObjectByName('needle');
    if (needle) needle.rotation.z = -1.1; // it has stopped between two floors
    group.add(front);
    return true;
  },

  /** Fits the revolving door and the guest book into the first room of the hotel, and the chute into that of the Cellars. */
  setupLobby(room) {
    const { group, plan, origin, interactables, setting } = room;
    if (setting === 'lowerlobby') {
      const chute = laundryChute();
      chute.position.z = -0.42;
      chute.rotation.y = Math.PI; // the lobby lies toward -z
      group.add(chute);
      const { x, z, half } = LINEN;
      const basket = linenBasket();
      basket.position.set(x, 0, z);
      basket.rotation.y = 0.35;
      group.add(basket);
      room.colliders.push({ minX: origin.x + x - half, maxX: origin.x + x + half, minZ: origin.z + z - half, maxZ: origin.z + z + half });
      return;
    }
    const door = revolvingDoor();
    const { x, z, rotY } = plan.door;
    door.group.position.set(x, 0, z);
    door.group.rotation.y = rotY;
    group.add(door.group);
    const desk = plan.placements.find(({ piece }) => piece === 'desk');
    const page = new THREE.Group();
    page.position.set(desk.x, 0, desk.z);
    page.rotation.y = desk.rotY;
    writeNames([]); // the last run has signed it as well
    page.add(bookPage());
    group.add(page);
    page.updateMatrix();
    const lobby = room.lobby = { door, spin: 0, angle: 0, names: [], bolt: null, rung: true, exit: interactables.find((item) => item.type === 'door') };
    lobby.book = {
      type: 'guestbook', near: true, reach: 2.6, worldPos: BOOK_AT.clone().applyMatrix4(page.matrix).add(origin), title: BOOK_WORDS.title, desc: BOOK_WORDS.sign,
      onInteract: () => this.signBook(room),
    };
    const way = {
      type: 'revolvingdoor', near: true, reach: 2.8, worldPos: new THREE.Vector3(x + Math.sin(rotY) * (DRUM.z + DRUM.radius), 1.4, z + Math.cos(rotY) * (DRUM.z + DRUM.radius)).add(origin),
      title: BOOK_WORDS.door, desc: BOOK_WORDS.turns, onInteract: () => { this.sound.playLockClick(0.7); this.showBanner(BOOK_WORDS.stays, 2600); },
    };
    interactables.push(lobby.book, way);
    if (lobby.exit) lobby.exit.desc = 'It is bolted. The guest book lies on the desk';
  },

  // ---------------------------------------------------------------- the guest book
  /** You write your name. One of a party is enough for the door, but everybody may. */
  signBook(room) {
    const { lobby } = room;
    if (!lobby || lobby.book.done) return;
    lobby.book.done = true;
    this.reachFor(lobby.book.worldPos, 'pull');
    this.sound.playPen();
    this.writeName(room, this.multiplayer.myName);
    this.tellPuzzle('sign', { room: room.roomNum, id: this.errandName(), used: true });
  },
  writeName(room, name) {
    const { lobby } = room;
    const first = !lobby.names.length;
    lobby.names = readNames([...lobby.names, String(name || 'A guest')]);
    writeNames(lobby.names);
    if (first) Object.assign(lobby, { bolt: 0, rung: false }); // the bell and the bolt follow in updateLobby
  },
  /** A teammate has signed. The name is the one we know them by, not one that came with the message. */
  hearSignature(msg, from) {
    const room = this.currentRoomData;
    if (!room?.lobby) return;
    const who = this.multiplayer.party ? from : String(msg.id ?? from);
    this.sound.playPen();
    this.writeName(room, this.multiplayer.party ? who : this.multiplayer.remotePlayers.get(who)?.name);
  },
  /** Somebody who comes later, or a saved run: the names stand in the book and the door is free, without a word about it. */
  restoreNames(names) {
    const { lobby } = this.currentRoomData ?? {};
    const known = readNames(names);
    if (!lobby || known.length <= lobby.names.length) return;
    lobby.names = known;
    writeNames(known);
    lobby.bolt = null;
    this.drawBolt(lobby);
  },
  drawBolt(lobby) {
    if (!lobby.exit?.locked) return;
    lobby.exit.locked = false;
    lobby.exit.title = `Door ${this.doorNo(1)}`;
    lobby.exit.desc = 'Open to enter the next room';
  },
  /** Whether Door 001 can be opened. Says why not. */
  lobbyExit(lobby) {
    if (!lobby.exit?.locked) return true;
    this.sound.playLockClick(0.9);
    this.showBanner(`🔒 ${lobby.names.length ? 'A moment. Somebody is drawing the bolt.' : BOOK_WORDS.bolted}`, 3200);
    return false;
  },

  // ---------------------------------------------------------------- the scene
  startArrival(welcome) {
    this.arrival = null;
    const seconds = ARRIVAL_SECONDS[this.floorNow];
    const { origin, lobby, plan } = this.currentRoomData ?? {};
    if (!seconds || (this.floorNow === 1 && !lobby)) { welcome?.(); return; }
    this.arrival = { time: 0, seconds, welcome, landed: false, over: false };
    if (lobby) { // you will stand before the door, facing the desk
      const { x, z, rotY } = plan.door;
      this.playerPos.set(origin.x + x + Math.sin(rotY) * STANDS_AT, this.playerPos.y, origin.z + z + Math.cos(rotY) * STANDS_AT);
      this.lastZ = undefined;
      this.updateHotelView(true);
      this.sound.playComingIn(seconds);
    } else this.sound.playChuteFall(LANDS);
    if (this.multiplayer.party) this.tellPuzzle('ask'); // somebody may have signed before you came
    this.updateArrival(0); // the very first picture is already part of it
    this.lights?.snap();
  },
  skipArrival() {
    const { arrival } = this;
    if (!arrival || arrival.time >= arrival.seconds) return;
    arrival.time = arrival.seconds;
    this.sound.stopArrival();
  },
  /** Which way you look once you are in. */
  arrivalYaw() { const { lobby, plan } = this.currentRoomData; return lobby ? plan.door.rotY + Math.PI : 0; },

  /** Holds the camera until you are in. Returns whether it is taken care of. */
  updateArrival(dt) {
    const { arrival } = this;
    if (!arrival) return false;
    if (this.currentRoomNum !== 0) { // somebody called you to another room
      this.arrival = null;
      this.sound.stopArrival();
      return false;
    }
    arrival.time += dt;
    const { lobby, plan, origin } = this.currentRoomData;
    if (arrival.time >= arrival.seconds) {
      arrival.over = true;
      this.arrival = null;
      const yaw = this.arrivalYaw();
      this.yaw = Math.atan2(Math.sin(yaw), Math.cos(yaw));
      this.pitch = 0;
      if (lobby && !lobby.spin) lobby.spin = -1.2; // whoever skips it still hears and sees the door go round behind them
      arrival.welcome?.();
      return false;
    }
    if (!lobby) {
      const step = fallIn(arrival.time);
      if (step.landed && !arrival.landed) { arrival.landed = true; this.sound.playSoftLanding(); this.screenShake = Math.max(this.screenShake, 0.22); }
      this.camera.position.set(0, step.y, origin.z - step.z);
      this.yaw = 0;
      this.pitch = step.pitch;
      return true;
    }
    const step = comeIn(arrival.time);
    const { x, z, rotY } = plan.door;
    const [sin, cos] = [Math.sin(rotY), Math.cos(rotY)];
    this.camera.position.set(origin.x + x + cos * step.x + sin * step.z, EYES + Math.sin(arrival.time * 9) * 0.012, origin.z + z - sin * step.x + cos * step.z);
    this.yaw = rotY + step.turned + Math.PI;
    this.pitch = 0;
    if (step.way !== null) {
      const angle = leavesFor(step.way);
      if (dt > 0) lobby.spin = (angle - lobby.angle) / dt;
      lobby.angle = angle;
      lobby.door.turn(angle);
    }
    return true;
  },

  /** The door runs down behind you, and after a signature the bell rings and the bolt is drawn. Called in every frame. */
  updateLobby(dt) {
    const room = this.hotelRooms.get(0);
    const lobby = room?.lobby;
    if (!lobby || !room.group.parent) return;
    if (lobby.spin && !this.arrival) {
      lobby.angle += lobby.spin * dt;
      lobby.spin *= SPIN_LEFT ** (dt * 2.2);
      if (Math.abs(lobby.spin) < 0.04) lobby.spin = 0;
      lobby.door.turn(lobby.angle);
    }
    if (lobby.bolt === null) return;
    lobby.bolt += dt;
    if (!lobby.rung && lobby.bolt > BELL_AFTER) { lobby.rung = true; this.sound.playDeskBell(); }
    if (lobby.bolt < BOLT_AFTER) return;
    lobby.bolt = null;
    this.sound.playBoltDrawn();
    this.drawBolt(lobby);
    this.showBanner(`🔓 ${BOOK_WORDS.signed}`, 5000);
  },
};

export function installArrival(GameClass) {
  Object.assign(GameClass.prototype, arrivalMethods);
}
