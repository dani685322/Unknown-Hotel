// The Long Corridor, Door 050: the clock strikes twelve and the Concierge goes on his midnight round. He calls a room, four times, and rings again after
// a few seconds: whoever stands at its door then is a guest. What he may call and who has come is decided in callRules.js, the lamps over the doors are in
// callLamps.js. The round belongs to the room and is the same for the whole party; where he glides meanwhile is only for the eye. Added to the game's class.
import * as THREE from 'three';
import { createCreature } from './monsterModels.js';
import { createDoorNumbers } from '../props/doorNumbers.js';
import { RoomLight } from '../graphics/LightPool.js';
import { createHalo } from '../graphics/Glow.js';
import { hasPage } from './coverDrawing.js';
import { CALLS, CALL_WORDS, callStep, createRound, exitOpen, guestDoors, mergeRound, readRound, roundState } from './callRules.js';
import { callCard, callLamps } from './callLamps.js';
import { share } from '../core/smoothing.js';
import { staysAway } from './visitClock.js';
import { floorOfRun } from '../world/floors.js';

const LANTERN = new THREE.Vector3(0, -0.415, 0); // the flame, seen from the ring he holds the lantern by
const GREEN = 0x58a141; // 0x9fd08a on the screen, see callLamps.js
/** How high the empty brass plate sits on each of the four sizes of doors. */
const PLATES = { leaf_1: 1.61, leaf_2: 1.55, leaf_3: 1.48, leaf_4: 1.42 };
const STANDS = -17; // where he waits for you, in room coordinates
const LOOKS_ABOUT = 2; // seconds nobody is called when you have only just come in
const RINGS = 0.3; // seconds until his finger touches the button in the clip `ring`
const FASTEST = 8; // metres per second he glides
const PASSES = 1.35; // metres: so near he comes when he glides past you
const BOWS_FROM = 2.4;
const LEAVES = { bows: 2.3, all: 8, speed: 4.4 }; // seconds, and metres per second
const SILENT = 6000; // milliseconds without a word from the leader, whose page is hidden or gone: then nobody waits for them

/** Somebody in the corridor, as the rules want to know them. One object for each, so that no frame has to make new ones. */
const guest = (id) => ({ id, x: 0, z: 0, out: true, look: -1 });
/** Where you stand, in room coordinates. */
const you = { x: 0, z: 0 };

export const conciergeMethods = {
  // ---------------------------------------------------------------- the corridor
  /** Puts the numbers on the guest doors while the corridor is built. Door 043 stays shut until his round is over. */
  numberGuestDoors(room) {
    if (this.conciergeEntity) this.takeConciergeAway(); // he stood in a building that has been taken down
    const hall = guestDoors(room.plan, this.sessionSeed);
    room.calls = { hall, round: createRound(), me: guest('me'), people: new Map(), list: [], wait: LOOKS_ABOUT, rang: false, told: false, over: false, right: 0, wrong: 0 };
    room.calls.list = [room.calls.me];
    this.midnight = room;
    if (hasPage()) {
      room.group.add(createDoorNumbers(hall.doors.map(({ x, z, rotY, side, number }) => {
        const leaf = room.plan.placements.find((one) => Object.hasOwn(PLATES, one.piece) && Math.sign(one.x) === side && Math.abs(one.z - z) < 0.6);
        return { text: String(number), x: x + Math.sin(rotY) * 0.014, y: (leaf?.y ?? 0.17) + (PLATES[leaf?.piece] ?? 1.61), z: z + Math.cos(rotY) * 0.014, rotY };
      })));
    }
    const exit = room.interactables.find((item) => item.type === 'door');
    if (!exit) return;
    const { desc, onInteract } = exit;
    exit.onInteract = (item) => {
      if (exitOpen(room.calls.round)) { onInteract(item); return; }
      this.sound.playLockClick(0.9);
      this.showBanner(`🔒 ${CALL_WORDS.wait}`);
    };
    room.calls.shut = (shut) => Object.assign(exit, { locked: shut, desc: shut ? 'The Concierge has not finished his round' : desc });
    if (this.conciergeComes()) room.calls.shut(true);
    else this.endRound(room, true); // nothing keeps the door
  },
  /** Whether he goes on his round by himself. He does not any more (visitClock.js): an administrator can still send him. */
  conciergeComes() { return !staysAway('concierge', floorOfRun(this.sessionSeed)); },
  /** The corridor of this run, or null when it has not been built or has been taken down with its hotel. */
  midnightHall() {
    if (this.midnight && this.hotelRooms.get(this.midnight.roomNum) !== this.midnight) { this.midnight = null; this.takeConciergeAway(); }
    return this.midnight ?? null;
  },

  /** He stands in his corridor with the lantern. Called when the party comes in, and again when you have got up in there: then the last call does not count. */
  meetConcierge(room) {
    const { calls } = room;
    if (!calls) return;
    if (this.multiplayer.mode === 'solo' && calls.round.mode === 'calls') {
      Object.assign(calls.round, { mode: 'rests', left: CALLS.rests, who: [] });
      this.putLampsOut();
    }
    if (!exitOpen(calls.round) && this.currentRoomNum <= room.roomNum) this.conciergeEntity ??= this.buildConcierge(room);
  },
  /** For Admin commands: his round begins, also when it was over already. */
  sendConcierge(room) {
    if (!room?.calls) return;
    this.takeConciergeAway();
    Object.assign(room.calls, { round: createRound(), wait: LOOKS_ABOUT, told: false, over: false, right: 0, wrong: 0 });
    room.calls.shut?.(true);
    this.meetConcierge(room);
  },
  buildConcierge(room) {
    const creature = createCreature('concierge');
    const mesh = new THREE.Group();
    mesh.add(creature.mesh);
    const light = new RoomLight(GREEN, 0, 11);
    light.priority = 6;
    light.position.copy(LANTERN);
    const holder = creature.mesh.getObjectByName('lantern') ?? mesh;
    holder.add(light);
    let flame = null;
    if (hasPage()) {
      flame = createHalo(GREEN, 1.2, 0);
      flame.material.fog = false; // his light is seen through the mist
      flame.userData.isGlow = false;
      flame.position.copy(LANTERN);
      holder.add(flame);
    }
    mesh.position.set(0, 0, STANDS);
    room.group.add(mesh);
    creature.play('glide');
    return { id: this.nextEntityId('concierge'), mesh, creature, light, flame, room, goal: { x: 0, z: STANDS }, pace: 0, holds: 0, shown: 0, leaves: null, hum: 0, age: 0 };
  },
  /** Everybody goes: for a new run, a teleport or the next room. He comes back by himself as long as he has not finished; when he has, he leaves by himself. */
  clearConcierge() {
    if (!this.conciergeEntity || this.conciergeEntity.leaves !== null) return;
    this.takeConciergeAway();
  },
  takeConciergeAway() {
    this.putLampsOut();
    if (!this.conciergeEntity) return;
    this.disposeEntityMesh(this.conciergeEntity.mesh);
    this.conciergeEntity = null;
  },
  /** An administrator sends him away or opens the door: his round is over. */
  dismissConcierge() {
    const room = this.midnightHall();
    if (room) this.endRound(room, true);
  },
  putLampsOut() {
    callLamps().forEach((lamp) => lamp.put());
    callCard.hide();
  },

  // ---------------------------------------------------------------- every frame
  /** Also called while you lie on the floor in a party: his round does not wait for you. */
  updateConcierge(dt) {
    const room = this.midnightHall();
    if (!room) return;
    const { round } = room.calls;
    if (!exitOpen(round)) {
      if (this.currentRoomNum > room.roomNum) this.endRound(room, true); // the door stands open, whoever has opened it
      else if (room === this.currentRoomData) this.stepRound(room, dt);
    }
    if (this.conciergeEntity) this.moveConcierge(room, dt);
    for (const lamp of callLamps()) lamp.step(dt);
  },

  /** Whether this game chooses the rooms. The leader of a party does for everybody in the corridor. */
  leadsRound(room) {
    const { multiplayer } = this;
    if (multiplayer.decidesMonsters(room.roomNum)) return true;
    const leader = multiplayer.remotePlayers.get(multiplayer.party?.leader);
    return Boolean(leader) && performance.now() - leader.lastSeen > SILENT;
  },
  followCalled({ calls, origin }) {
    const { me, people } = calls;
    const { remotePlayers, botId, myId } = this.multiplayer;
    me.id = myId ?? 'me';
    me.x = this.playerPos.x - origin.x;
    me.z = this.playerPos.z - origin.z;
    me.out = !this.isAlive;
    me.look = Math.cos(this.yaw) >= 0 ? -1 : 1;
    let count = 0;
    for (const av of remotePlayers.values()) {
      if (av.id === botId) continue; // nobody calls the machine
      count += 1;
      let one = people.get(av.id);
      if (!one) { one = guest(av.id); people.set(av.id, one); calls.list = [me, ...people.values()]; }
      one.x = av.targetPos.x - origin.x;
      one.z = av.targetPos.z - origin.z;
      one.out = !(av.hp > 0);
      one.look = Math.cos(av.targetYaw) >= 0 ? 1 : -1; // avatars are modelled the other way round
    }
    if (count === people.size) return;
    for (const id of people.keys()) if (!remotePlayers.has(id)) people.delete(id);
    calls.list = [me, ...people.values()];
  },

  stepRound(room, dt) {
    const { calls } = room;
    const { hall, round } = calls;
    this.conciergeEntity ??= this.buildConcierge(room);
    this.followCalled(room);
    calls.wait = Math.max(0, calls.wait - dt);
    if (round.mode === 'waits' && (calls.wait > 0 || performance.now() < (this.strikesUntil ?? 0))) return; // the clock has the first word
    const leads = this.leadsRound(room);
    const events = callStep(hall, round, dt, { people: calls.list, leads });
    if (events.length) {
      this.hearCalls(room, events);
      if (leads) this.tellRound(room);
    }
    if (round.mode !== 'calls') return;
    callCard.tick(round.left / round.seconds);
    if (round.left > RINGS || calls.rang) return;
    calls.rang = true; // he lifts his hand a little before the second stroke
    this.conciergeEntity?.creature.play('ring', { fade: 0.06, next: 'glide' });
    this.sound.playConciergeBell(1, round.left);
  },

  // ---------------------------------------------------------------- what happens
  hearCalls(room, events) {
    const { calls } = room;
    let done = false; let again = false; let mine = null;
    for (const event of events) {
      if (event.type === 'calls') this.hearNumber(room, event);
      else if (event.type === 'again') again = true;
      else if (event.type === 'done') done = true;
      else if (event.id === calls.me.id) mine = event.type;
    }
    if (events.some(({ type }) => type === 'right' || type === 'wrong')) this.hearSecondStroke(room);
    if (mine === 'right') {
      calls.right += 1;
      if (!done) this.showBanner(`✨ ${CALL_WORDS.right}`, 2600);
    } else if (mine === 'wrong') {
      calls.wrong += 1;
      if (!done) this.showBanner(again ? `⚡ ${CALL_WORDS.wrong} ${CALL_WORDS.again}` : `⚡ ${CALL_WORDS.wrong}`, 2600);
      this.missCall();
    }
    if (done) this.endRound(room);
  },

  /** The first stroke: a lamp over the door, or two, and the number on the screen until he rings again. */
  hearNumber(room, { number, door, other, seconds }) {
    const { calls } = room;
    const { round } = calls;
    const { doors } = calls.hall;
    const c = this.conciergeEntity;
    const [one, two] = callLamps();
    calls.rang = false;
    two?.put();
    one?.light(room, doors[door]);
    if (other !== null) two?.light(room, doors[other]);
    if (round.who.includes(calls.me.id)) { // whoever comes in later sees the lamp, but nobody waits for them
      callCard.show(number);
      callCard.tick(round.left / seconds);
      const more = other !== null ? ` ${CALL_WORDS.two}` : calls.told ? '' : ` ${CALL_WORDS.first}`;
      calls.told = true;
      this.showBanner(`🔔 ${CALL_WORDS.call(number)}${more}`, Math.max(1500, round.left * 1000));
    }
    this.sound.playConciergeBell(1, RINGS);
    if (!c) return;
    c.creature.play('ring', { fade: 0.08, next: 'glide' });
    c.holds = 0.8;
    // He goes there as well. Where two lamps burn he stops between them, so that he does not give the right one away.
    c.goal.z = other === null ? doors[door].z : (doors[door].z + doors[other].z) / 2;
    c.goal.x = other === null ? -doors[door].side * 0.6 : 0;
    c.pace = Math.min(FASTEST, Math.hypot(c.goal.x - c.mesh.position.x, c.goal.z - c.mesh.position.z) / Math.max(0.5, round.left - c.holds - 0.5));
  },
  /** He rings again: the number is gone from the screen, and only the lamp over the right door burns a moment longer. */
  hearSecondStroke({ calls }) {
    const [one, two] = callLamps();
    one?.goOut(true);
    two?.goOut();
    callCard.hide();
    if (!calls.rang) this.sound.playConciergeBell(1);
    calls.rang = true;
    if (calls.round.door === null || !this.conciergeEntity) return;
    const { spot } = calls.hall.doors[calls.round.door];
    if (calls.list.some((one) => !one.out && Math.hypot(one.x - spot.x, one.z - spot.z) <= CALLS.reach)) this.conciergeEntity.creature.play('bow', { fade: 0.15, next: 'glide' });
  },
  /** You stood at another door, or at none. */
  missCall() {
    if (!this.isAlive || this.godmode || this.mercy > 0) return;
    if (this.tryCrucifixBanish('the Concierge')) return; // he does not disturb you, and goes on with his round
    this.sound.playScare('concierge');
    this.triggerJumpscareVisual('concierge');
    this.screenShake = Math.max(this.screenShake, 0.3);
    this.damagePlayer(CALLS.damage, CALL_WORDS.killer, CALL_WORDS.tip);
  },

  /** Door 043 may be opened. `quiet`: without a word, because all this was before you came. */
  endRound(room, quiet = false) {
    const { calls } = room;
    if (calls.over && exitOpen(calls.round)) return;
    Object.assign(calls.round, { mode: 'done', answered: CALLS.seconds.length });
    calls.over = true;
    calls.shut?.(false);
    callCard.hide();
    if (quiet) { this.takeConciergeAway(); return; }
    callLamps().forEach((lamp, i) => lamp.goOut(i === 0));
    this.sound.playLockClick(1);
    if (this.isAlive) this.showBanner(`✨ ${CALL_WORDS.done}`, 4200);
    if (!calls.wrong && calls.right >= CALLS.seconds.length) this.award('after_you');
    const c = this.conciergeEntity;
    if (!c) return;
    c.leaves = 0;
    c.creature.play('bow', { fade: 0.15, next: 'glide' });
  },

  // ---------------------------------------------------------------- where he is
  moveConcierge(room, dt) {
    const c = this.conciergeEntity;
    const { mesh, goal } = c;
    you.x = this.playerPos.x - room.origin.x;
    you.z = this.playerPos.z - room.origin.z;
    c.age += dt;
    c.holds = Math.max(0, c.holds - dt);
    if (c.leaves !== null) { // back to his desk, with the lantern getting smaller
      c.leaves += dt;
      if (c.leaves > LEAVES.all) { this.takeConciergeAway(); return; }
      if (c.leaves > LEAVES.bows) { goal.x = 0; goal.z = -1.5; c.pace = LEAVES.speed; }
    }
    const gone = c.leaves === null ? 1 : Math.max(0, Math.min(1, (LEAVES.all - c.leaves) / 2));
    c.shown += (gone - c.shown) * share(dt, 4);
    c.light.intensity = 2.8 * c.shown * (0.92 + 0.08 * Math.sin(c.age * 7));
    if (c.flame) c.flame.material.opacity = 0.9 * c.shown;
    // Round whoever stands in his way, and never through them.
    const near = Math.abs(you.z - mesh.position.z) < 2.6 && Math.abs(you.z - goal.z) > 1.4;
    const goalX = near ? (you.x > 0 ? -1.5 : 1.5) : goal.x;
    const step = c.holds > 0 ? 0 : c.pace * dt;
    const farZ = goal.z - mesh.position.z;
    const moves = step > 0 && Math.abs(farZ) > 0.05;
    const gap = Math.hypot(you.x - mesh.position.x, you.z - mesh.position.z);
    const comesTo = near ? PASSES : BOWS_FROM; // he keeps his distance, but does not back away from you
    const toX = mesh.position.x + Math.max(-dt * 3, Math.min(dt * 3, goalX - mesh.position.x));
    if (gap > comesTo || Math.abs(toX - you.x) > Math.abs(mesh.position.x - you.x)) mesh.position.x = toX;
    const toZ = mesh.position.z + (moves ? Math.sign(farZ) * Math.min(step, Math.abs(farZ)) : 0);
    if (gap > comesTo || Math.abs(toZ - you.z) > Math.abs(mesh.position.z - you.z)) mesh.position.z = toZ;
    const facing = moves ? (farZ < 0 ? Math.PI : 0) : Math.atan2(you.x - mesh.position.x, you.z - mesh.position.z);
    const turn = facing - mesh.rotation.y;
    mesh.rotation.y += Math.atan2(Math.sin(turn), Math.cos(turn)) * share(dt, 8);
    // While he waits, he now and then does something else than hover (the clip wait_2).
    const clip = c.creature.current?.getClip().name;
    c.still = moves || c.leaves !== null ? 0 : (c.still ?? 0) + dt;
    if (moves && clip === 'wait_2') c.creature.play('glide', { fade: 0.2 });
    else if (c.still > (c.waits ?? 4) && clip === 'glide') {
      c.still = 0;
      c.waits = 6 + Math.random() * 7;
      c.creature.play('wait_2', { fade: 0.3, next: 'glide' });
    }
    c.creature.update(dt);
    // A low note that swells when he glides past.
    c.hum -= dt;
    if (moves && c.hum <= 0) { c.hum = 0.42; this.sound.playGlide?.(Math.max(0, 1 - gap / 12)); }
  },

  // ---------------------------------------------------------------- the party, and saved runs
  tellRound(room) { if (this.multiplayer.mode === 'host') this.tellPuzzle('round', { room: room.roomNum, round: roundState(room.calls.round) }); },
  /** Only the leader is believed: whoever could say so could also open Door 043, or call a room that nobody can reach. */
  saysTheLeader(from) {
    const { party, mode } = this.multiplayer;
    return party ? from === party.leader : mode === 'client';
  },
  hearRound(msg, from) {
    const room = this.midnightHall();
    if (!room || msg.room !== room.roomNum || !this.saysTheLeader(from)) return;
    this.followCalled(room);
    this.hearCalls(room, mergeRound(room.calls.hall, room.calls.round, msg.round));
  },
  /** For a saved run, and for those who come later: how far his round has got, or null. */
  roundNews() {
    const room = this.midnightHall();
    return room && room === this.currentRoomData ? roundState(room.calls.round) : null;
  },
  /** `from`: the teammate who says so, or null for what this player remembers. Then the last call is forgotten, but not how many were answered. */
  restoreRound(state, from = null) {
    const room = this.midnightHall();
    if (!room || room !== this.currentRoomData || (from !== null && !this.saysTheLeader(from))) return;
    if (from === null && !this.conciergeComes()) return; // a round of a run saved before he stopped coming
    const { hall, round } = room.calls;
    const theirs = readRound(hall, state);
    if (!theirs) return;
    if (theirs.mode === 'done') { this.endRound(room, true); return; }
    if (from !== null) { this.hearRound({ room: room.roomNum, round: theirs }, from); return; }
    if (theirs.n > round.n) Object.assign(round, { mode: 'rests', n: theirs.n, answered: theirs.answered, left: CALLS.rests, who: [] });
    room.calls.told = theirs.n > 0;
  },
};
