// Door 100: the lobby once more, from its other side. Four guests are calling at the night switchboard on the desk, and the revolving door stays chained
// until they are answered. You lift the receiver, hear a room (and read what you hear), and put the cord into its name. The rules are in
// core/switchboard.js, what is drawn in props/lobbyPieces.js. Behind the door the morning begins (dawnMethods.js). Added to the game's class.
// `room.board`: { rules, board (the model), door, spot, exit, ... }. What you see is always worked out from the rules (layBoard), so your own hand,
// a message and a save all end in the same picture.
import * as THREE from 'three';
import { BOARD, ROOMS, SAYS, SOCKETS, boardState, captionsOf, createBoard, isRinging, lift, mergeBoard, plug, putDown, readBook, restBoard, stepBoard } from './core/switchboard.js';
import { turnBetween } from './core/closeUp.js';
import { RoomLight } from './graphics/LightPool.js';
import { DRUM, leavesFor, nightBoard, revolvingDoor } from './props/lobbyPieces.js';

const byId = (id) => document.getElementById(id);
const clamp = (value) => Math.max(0, Math.min(1, value));
const ease = (value) => { const t = clamp(value); return t * t * (3 - 2 * t); };

/** Where the board stands on the front desk, seen from the desk: beside the guest book, over the bell. blender/lobby_room.py: on(.25, -.45). */
const ON_DESK = { x: 0.225, y: 1.075, z: -0.456, turn: 0.0556 };
/** Where the Gazelier hangs, in the room: its beams reach 5.5 m, and neither the board nor the desk lies within that. */
export const GAZELIER_AT = { x: 0.4, z: -11.2 };
const COMES_IN = 1.9; // seconds from the complaint until somebody is there, long enough to read why
const TELLS = 5; // seconds between two words of the leader about how the board stands
const SILENCE = 12000; // milliseconds without the leader after which every game goes on by itself
const CORD_STAYS = 1.6; // seconds the plug stays where a wrong answer has put it
const TURNS = 0.55; // how fast the free door goes round, in radians a second
const LINE_FAR = 99;

/** Out through the revolving door: seconds until everything is white, and how close to the door you have to be to walk the whole way. */
export const LEAVE_SECONDS = 2.7;
const WALKS_FROM = 5;
const mix = (from, to, share) => from + (to - from) * share;

const howMany = (left) => (left === 1 ? 'One guest is' : `${['', '', 'Two', 'Three', 'Four'][left] ?? left} guests are`);
const point = new THREE.Vector3();

export const checkoutMethods = {
  // ---------------------------------------------------------------- building
  setupCheckout(room) {
    const { group, plan, origin, interactables } = room;
    const rules = createBoard(this.sessionSeed, this.difficulty);
    const model = nightBoard();
    const desk = plan.placements.find(({ piece }) => piece === 'desk');
    const holder = new THREE.Group();
    holder.position.set(desk.x, 0, desk.z);
    holder.rotation.y = desk.rotY;
    model.group.position.set(ON_DESK.x, ON_DESK.y, ON_DESK.z);
    model.group.rotation.y = ON_DESK.turn;
    holder.add(model.group);
    group.add(holder);
    holder.updateMatrixWorld(true); // the room stands at its place already, but is not in the scene yet
    const place = (spot) => spot.applyMatrix4(model.group.matrix).applyMatrix4(holder.matrix).add(origin);

    const door = revolvingDoor(true);
    door.group.position.set(plan.door.x, 0, plan.door.z);
    door.group.rotation.y = plan.door.rotY;
    door.light(0);
    group.add(door.group);
    const morning = new RoomLight(0xffc79a, 0, 13);
    const front = DRUM.z + DRUM.radius;
    const [sin, cos] = [Math.sin(plan.door.rotY), Math.cos(plan.door.rotY)];
    morning.position.set(plan.door.x + sin * (front + 0.5), 1.7, plan.door.z + cos * (front + 0.5));
    group.add(morning);
    this.hangLift(group, -room.length, 0); // the lift of the house, shut, where every other room has its next door

    const b = room.board = {
      rules, model, door, morning, room, spot: place(new THREE.Vector3(0, 0.75, 0.105)), sockets: [], exit: null, heardAt: 0, tellIn: TELLS, bellIn: 0,
      cordAt: -1, cordFor: 0, visitor: null, comesIn: 0, open: false, answered: 0, dawn: 0, angle: leavesFor(0), inHand: false,
    };
    door.turn(b.angle);
    const add = (item) => { interactables.push(item); return item; };
    b.receiver = add({ type: 'receiver', near: true, reach: 2.2, worldPos: place(model.receiverSpot()), title: 'Receiver', desc: '', onInteract: () => this.takeReceiver(b) });
    b.sockets = SOCKETS.map((id, i) => add({ type: 'socket', near: true, reach: 2.2, worldPos: place(model.socketSpot(i)), title: ROOMS[id].name, desc: '', onInteract: () => this.plugCord(b, i) }));
    b.exit = add({
      type: 'door', locked: true, reach: 3, worldPos: new THREE.Vector3(plan.door.x + sin * front, 1.4, plan.door.z + cos * front).add(origin),
      title: `The revolving door · Door ${this.doorNo(room.roomNum + 1)}`, desc: '', onInteract: () => this.takeRevolvingDoor(b),
    });
    room.gazelierAt = GAZELIER_AT;
    this.layBoard(b);
  },

  /** Shows everything as the rules have it: called whenever something has changed, never in every frame. */
  layBoard(b) {
    const { rules } = b;
    const { answered } = readBook(rules.calls, rules.book);
    b.answered = answered;
    const ringing = isRinging(rules);
    const inHand = rules.hearing !== null;
    if (inHand !== b.inHand) {
      b.inHand = inHand;
      if (inHand) { this.camera.add(b.model.ear); this.onLine = b; this.sound.openLine(); } else this.leaveLine();
      this.sound.playReceiver(inHand);
    }
    b.model.show({ ringing, answered: rules.calls.slice(0, answered), socket: b.cordAt, inHand });
    b.receiver.desc = inHand ? 'Hang up' : ringing ? 'Lift it and listen' : 'Nobody is calling just now';
    b.sockets.forEach((item, i) => { item.desc = rules.open || rules.calls.slice(0, answered).includes(SOCKETS[i]) ? 'Answered' : ringing ? 'Put the cord in' : 'Nobody is calling just now'; });
    b.exit.locked = !rules.open;
    b.exit.desc = rules.open ? 'Out into the morning' : 'It is chained while guests are calling';
    if (rules.open && !b.open) { b.open = true; b.receiver.done = true; b.sockets.forEach((item) => { item.done = true; }); }
    if (this.currentRoomData === b.room) this.updateBoardHUD(b, answered);
  },
  updateBoardHUD(b, answered) {
    const row = byId('library-code-display');
    if (!row) return;
    byId('puzzle-title').textContent = 'The night switchboard';
    row.replaceChildren(...b.rules.calls.map((_, i) => { const mark = document.createElement('i'); mark.className = `hud-step${i < answered ? ' is-in' : ''}`; return mark; }));
    byId('library-books-found').textContent = b.rules.open ? 'The revolving door turns.' : `${answered} of ${b.rules.calls.length} guests are answered.`;
    this.showCaptions(b.inHand ? captionsOf(b.rules) : null);
  },
  /** What you hear is written on the screen for as long as you hold the receiver. null: nothing. */
  showCaptions(lines) {
    let panel = byId('line-captions');
    if (!panel) {
      if (!lines) return;
      panel = document.createElement('div');
      panel.id = 'line-captions';
      panel.setAttribute('role', 'log');
      byId('library-hud').after(panel); // under the count, where it covers none of the names on the board
    }
    panel.hidden = !lines;
    if (!lines) return;
    const say = (tag, text) => { const line = document.createElement(tag); line.textContent = text; return line; };
    panel.replaceChildren(say('b', 'On the line you hear'), ...(lines.length ? lines : ['…']).map((text) => say('p', text)), say('span', lines.length > 1 ? 'Which room is that? Put the cord into its name.' : SAYS.tip));
  },

  // ---------------------------------------------------------------- coming in
  /** The run has reached the last room. */
  enterBoard(room) {
    const b = room.board;
    b.heardAt = performance.now();
    const { rules } = b;
    if (!isRinging(rules)) rules.quiet = Math.max(rules.quiet, Math.min(BOARD.again, ((this.strikesUntil ?? 0) - performance.now()) / 1000 + 0.6)); // six o'clock is still striking
    this.layBoard(b);
    this.showBanner(rules.open ? `✨ ${SAYS.open}` : SAYS.begins, 6000);
  },
  /** Whether this game may say that nobody has answered, and who comes to complain: alone, as the leader, or if the leader has been silent. */
  leadsBoard(b) { return this.multiplayer.mode !== 'client' || performance.now() - b.heardAt > SILENCE; },

  // ---------------------------------------------------------------- what you do
  takeReceiver(b) {
    const { rules } = b;
    this.reachFor(b.receiver.worldPos, 'pull');
    if (rules.hearing !== null) { putDown(rules); this.layBoard(b); return; }
    const events = lift(rules);
    if (events[0].kind === 'hum') { this.sound.playReceiver(true); this.sound.playHum(); this.showBanner(events[0].says, 2600); return; }
    this.layBoard(b);
    this.tellBoard(b, true);
  },
  plugCord(b, socket) {
    const { rules } = b;
    this.reachFor(b.sockets[socket].worldPos, 'pull');
    this.sound.playPlug();
    const events = plug(rules, SOCKETS[socket]);
    if (!events.length) return;
    this.showSwitchboard(b, events, true);
    if (events[0].kind !== 'nobody') this.tellBoard(b, true);
  },
  /** Out, or a word about why not yet. */
  takeRevolvingDoor(b) {
    const { rules, room } = b;
    if (!rules.open) {
      this.sound.playLockClick(0.9);
      this.showBanner(`🔒 The door is chained. ${howMany(rules.calls.length - b.answered)} still waiting for an answer at the switchboard.`, 3600);
      return;
    }
    if (this.currentRoomNum > this.lastRoom) return;
    this.openNextDoor(null, room.origin, room.length);
  },
  tellBoard(b, used = false) {
    if (this.multiplayer.mode === 'solo') return;
    this.tellPuzzle('board', { room: b.room.roomNum, id: this.errandName(), used, board: boardState(b.rules) });
  },
  /** The receiver goes back to its hook, and whatever was on the line stops. */
  leaveLine() {
    const b = this.onLine;
    this.onLine = null;
    this.sound.closeLine();
    if (!b) return;
    b.inHand = false;
    b.rules.hearing = null;
    this.camera.remove(b.model.ear);
    this.showCaptions(null);
  },

  // ---------------------------------------------------------------- what has happened
  /**
   * Shows and sounds what the rules have told, whoever has done it. Not called showBoard: that name belongs to the fuse box's
   * lever board (leverMethods.js), and this file is put onto the game after it, so the same name here would take its place.
   */
  showSwitchboard(b, events, own = false) {
    for (const event of events) {
      switch (event.kind) {
        case 'rings': b.bellIn = 0; this.showBanner(event.again ? `${event.says} Lift the receiver!` : event.says, 4200); break;
        case 'sound': this.sound.playCall(event.play); break;
        case 'hurry': this.showBanner(`⚡ ${event.says}`, 3000); break;
        case 'nobody': b.cordAt = -1; this.showBanner(event.says, 2600); break;
        case 'dropped': this.showBanner(event.says, 3200); break;
        case 'wrong': case 'late':
          b.cordAt = event.room ? SOCKETS.indexOf(event.room) : -1;
          b.cordFor = CORD_STAYS;
          this.sound.playComplaint();
          this.showBanner(`⚡ ${event.says}`, 4600);
          if (this.leadsBoard(b)) Object.assign(b, { visitor: event.visitor, comesIn: COMES_IN });
          break;
        case 'right':
          b.cordAt = SOCKETS.indexOf(event.room);
          b.cordFor = CORD_STAYS * 1.4;
          this.sound.playAnswered();
          if (event.left) this.showBanner(`✨ ${event.says}`, 4200);
          if (event.guessed && own) this.award('lucky_guess');
          break;
        case 'open': this.freeDoor(b); this.showBanner(`✨ ${event.says}`, 6000); break;
        default: break;
      }
    }
    this.layBoard(b);
  },
  /** The chain comes down, the door begins to turn, and whoever had come to complain goes back to bed. */
  freeDoor(b) {
    b.door.falls = true;
    b.visitor = null;
    this.sound.playChainFalls();
    this.sound.playRevolvingDoor();
    const { eyesEntity } = this;
    if (eyesEntity?.room !== b.room) return;
    if (eyesEntity.beams) eyesEntity.beams.visible = false;
    this.sendOff('eyesEntity', 'eyes');
    this.updateHUD();
  },
  /** Somebody comes down to complain. The leader sends them, and the others hear of it as of every visitor. */
  sendComplaint(b, visitor) {
    if (this.multiplayer.party && !this.isAlive) { this.multiplayer.broadcast({ type: 'spawnEntity', entityType: visitor, room: b.room.roomNum }); return; } // a fallen leader's game stands still
    if (visitor === 'eyes') this.spawnEyes(b.room);
    else if (visitor === 'porter') this.spawnGuest('porter');
    else this.spawnRushOrAmbush(false);
  },

  // ---------------------------------------------------------------- every frame
  updateBoard(dt) {
    const b = this.currentRoomData?.board;
    if (this.onLine && this.onLine !== b) this.leaveLine(); // called away with the receiver in the hand
    if (!b) return;
    const { rules, model, door } = b;
    const { x, z } = this.playerPos;
    const away = this.isAlive && !this.isHiding ? Math.hypot(x - b.spot.x, z - b.spot.z) : LINE_FAR;
    if (rules.hearing !== null && !this.isAlive) { putDown(rules); this.layBoard(b); }
    if (!rules.open) {
      const leads = this.leadsBoard(b);
      const events = stepBoard(rules, dt, { leads, away });
      if (events.length) {
        this.showSwitchboard(b, events);
        if (events.some(({ kind }) => kind === 'late')) this.tellBoard(b);
      }
      if (isRinging(rules)) {
        const hurry = rules.left <= BOARD.hurry;
        model.step(dt, hurry, away);
        if (rules.hearing === null && (b.bellIn -= dt) <= 0) { b.bellIn = hurry ? 1.5 : 2.5; this.sound.playBoardBell(1 / (1 + Math.max(0, away - 2) * 0.07)); }
      }
      if (this.multiplayer.mode === 'host' && (b.tellIn -= dt) <= 0) { b.tellIn = TELLS; this.tellBoard(b); }
      if (b.visitor && (b.comesIn -= dt) <= 0) { const { visitor } = b; b.visitor = null; this.sendComplaint(b, visitor); }
    }
    if (b.cordFor > 0 && (b.cordFor -= dt) <= 0) { b.cordAt = -1; this.layBoard(b); }
    // The day breaks a little with every answer, and is there when the door is free.
    const wish = rules.open ? 1 : 0.17 * b.answered;
    if (Math.abs(wish - b.dawn) > 0.002) {
      b.dawn += (wish - b.dawn) * Math.min(1, dt * 1.1);
      door.light(b.dawn);
      b.morning.intensity = rules.open ? 1.9 * b.dawn : 0;
    }
    if (!rules.open) return;
    door.step(dt);
    b.angle -= TURNS * dt * Math.min(1, door.fallen * 2); // the same way round as when you came in
    door.turn(b.angle);
  },

  // ---------------------------------------------------------------- the party, late joiners, saves, and falls
  hearBoard(msg, from) {
    const b = this.currentRoomData?.board;
    if (!b) return;
    const who = this.multiplayer.party ? from : String(msg.id ?? from); // without a server the host passes on what the others say
    const fromLeader = this.multiplayer.mode === 'client' && who === this.errandLeader();
    if (fromLeader) b.heardAt = performance.now();
    const events = mergeBoard(b.rules, msg.board, { fromLeader });
    if (events.length) this.showSwitchboard(b, events);
    else this.layBoard(b);
  },
  /** For late joiners, for the save, and for whoever comes back: the names in the guest book, and how the board stands. */
  endState() {
    const { lobby, board } = this.currentRoomData ?? {};
    return { book: lobby ? [...lobby.names] : null, board: board ? boardState(board.rules) : null };
  },
  /** `from`: the teammate who has told it, or null for what this player remembers. */
  restoreEnds(state, from = null) {
    if (state?.book) this.restoreNames(state.book);
    const b = this.currentRoomData?.board;
    if (!b || !state?.board) return;
    mergeBoard(b.rules, state.board, { fromLeader: from === null || (this.multiplayer.mode === 'client' && from === this.errandLeader()), trusted: true });
    if (from === null && this.multiplayer.mode === 'solo') restBoard(b.rules); // a moment to find your feet
    if (b.rules.open) { b.door.falls = true; b.door.step(9); b.dawn = 0.99; }
    this.layBoard(b);
  },
  /** You get up in this room after a fall: what is answered stays answered, and nobody rings for a moment. */
  calmBoard() {
    const b = this.currentRoomData?.board;
    if (!b || this.multiplayer.party) return; // the others have gone on meanwhile
    b.visitor = null;
    restBoard(b.rules);
    this.layBoard(b);
  },
  /** For Admin commands: everybody is answered, and the door is free. In the first room somebody signs. */
  solveEnds() {
    const { board: b, lobby } = this.currentRoomData ?? {};
    if (lobby) this.signBook(this.currentRoomData);
    if (!b || b.rules.open) return;
    this.showSwitchboard(b, mergeBoard(b.rules, { ...boardState(b.rules), book: [...b.rules.calls] }, { trusted: true }));
    this.tellBoard(b, true);
  },

  // ---------------------------------------------------------------- out into the morning
  /** The end of a run in the hotel: you walk through the revolving door. Returns how many seconds that takes, or 0 where there is none. */
  leaveByDoor() {
    const b = this.currentRoomData?.board;
    if (!b) return 0;
    this.leaveLine();
    this.leaveSeat();
    const { door, room: { origin, plan } } = b;
    door.falls = true;
    door.step(9);
    const { x, z, rotY } = plan.door;
    const at = { x: origin.x + x, z: origin.z + z, sin: Math.sin(rotY), cos: Math.cos(rotY), rotY };
    const from = { x: this.playerPos.x, y: this.camHeight, z: this.playerPos.z, yaw: this.yaw, pitch: this.pitch };
    if (Math.hypot(from.x - at.x, from.z - at.z) > WALKS_FROM + DRUM.z) { // a teammate at the far end of the room
      from.x = at.x + at.sin * (DRUM.z + DRUM.radius + 1.2);
      from.z = at.z + at.cos * (DRUM.z + DRUM.radius + 1.2);
    }
    const quarter = Math.PI / 2;
    const past = (((b.angle - leavesFor(0)) % quarter) + quarter) % quarter;
    this.ride = { door: b, time: 0, at, from, swept: false, leaves: b.angle, gap: b.angle - past };
    this.viewmodel.root.visible = false;
    byId('hud-layer').classList.add('hidden');
    this.sound.playRevolvingDoor();
    return LEAVE_SECONDS;
  },
  /** One frame of it: to the door, round with one of its gaps, and into the light. Returns whether it goes on. */
  updateLeaving(ride, dt) {
    ride.time += dt;
    const { door: b, at, from, time } = ride;
    const near = 0.9; // seconds until you stand in the door
    const way = time < near ? 0 : -Math.PI * 0.97 * ease((time - near) / (LEAVE_SECONDS - near));
    const [side, out] = [Math.sin(way) * DRUM.walk, DRUM.z + Math.cos(way) * DRUM.walk];
    const x = at.x + at.cos * side + at.sin * out;
    const z = at.z - at.sin * side + at.cos * out;
    const share = ease(time / near);
    this.camera.position.set(mix(from.x, x, share), mix(from.y, 1.72, share), mix(from.z, z, share));
    this.camera.rotation.set(0, 0, 0);
    const yaw = turnBetween(from.yaw, at.rotY, share); // looking out: against the way the door faces
    const pitch = from.pitch * (1 - share);
    this.camera.lookAt(point.set(this.camera.position.x - Math.sin(yaw), this.camera.position.y + Math.tan(pitch), this.camera.position.z - Math.cos(yaw)));
    b.angle = time < near ? mix(ride.leaves, ride.gap, share) : ride.gap + way; // the next gap comes round to you, and then you go round with it
    b.door.turn(b.angle);
    if (time > 1.5 && !ride.swept) { ride.swept = true; this.sound.playRevolvingDoor(0.8); }
    b.door.light(1);
    byId('ride-white')?.style.setProperty('opacity', String(clamp((time - LEAVE_SECONDS + 1.2) / 1.05)));
    if (time < LEAVE_SECONDS) return true;
    this.ride = null;
    this.viewmodel.root.visible = true;
    return false;
  },
};

export function installCheckout(GameClass) {
  Object.assign(GameClass.prototype, checkoutMethods);
}
