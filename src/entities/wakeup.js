// The Wake-Up Call in the game: set down in its hall, heard, seen, pressed to sleep, and told to the party. What it may do is decided in
// wakeupRules.js, its sounds are in audio/wakeupSounds.js. It belongs to its hall: opening the next door does not silence it. Added to the game's class.
import * as THREE from 'three';
import { createCreature } from './monsterModels.js';
import { hasPage } from './coverDrawing.js';
import {
  WAKEUP, WAKEUP_WORDS, canPress, clipOf, createWakeup, dialGlow, mergeWakeup, pressStop, stepWakeup, tellTime, tickGap, wakeupAt, wakeupDanger,
  wakeupFits, wakeupHall, wakeupState,
} from './wakeupRules.js';

const near = (distance, reach) => Math.max(0, 1 - distance / reach);
const EYES = 1.72;
/** Rooms no visitor is ever sent into (evaluateRoomEntitySpawns and the chooser): the ring calls nobody into them either. */
const NOBODY_COMES = new Set(['seek', 'library', 'dining', 'finale', 'lostproperty', 'longhall', 'backhall', 'timeoffice', 'railway', 'checkout']);
/** Its dial in the model's `body`: the cream face lies at z 0.067, the hands just before it. Radium paint glows there, the hands stay dark. */
const DIAL = { y: 0.169, z: 0.0692, radius: 0.083 };

/** A faint green sheet over the face: no light of its own, and it never blinks. */
function createDial() {
  const material = new THREE.MeshBasicMaterial({ color: 0x000000, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending });
  material.color.setRGB(0.3, 0.72, 0.36);
  const dial = new THREE.Mesh(new THREE.CircleGeometry(DIAL.radius, 28), material);
  dial.position.set(0, DIAL.y, DIAL.z);
  dial.renderOrder = 1;
  return dial;
}

export const wakeupMethods = {
  // ---------------------------------------------------------------- called and put away
  /** Sets it down at a door of its round. Returns whether it came: an ordinary hallway, and none other about that asks for somebody now. */
  spawnWakeup(room = this.currentRoomData, fromNetwork = false) {
    if (!room?.hall || !wakeupFits({ roomType: room.roomType, variation: room.variation, floor: this.floorNow })) return false;
    const old = this.wakeupEntity;
    if (old) {
      if (old.room === room || wakeupDanger(old.state)) return false;
      this.clearWakeup(); // one asleep, or still on its round behind you, makes way
    }
    if (!fromNetwork) this.multiplayer.broadcast({ type: 'spawnEntity', entityType: 'wakeup', room: this.currentRoomNum });
    const { entranceX, exitX } = this.hotel[room.roomNum];
    const { width, length, roomType, variation } = room;
    const hall = wakeupHall({ width, length, roomType, variation, entranceX, exitX }, room.hall);
    const state = createWakeup({ hall, seed: this.sessionSeed, roomNum: room.roomNum, factor: this.difficulty?.warning });
    const creature = createCreature('wakeup');
    const mesh = new THREE.Group();
    mesh.add(creature.mesh);
    mesh.rotation.y = state.face;
    const dial = hasPage() ? createDial() : null;
    if (dial) (creature.mesh.getObjectByName('body') ?? creature.mesh).add(dial);
    const item = {
      type: 'wakeup', near: true, done: true, reach: Math.hypot(WAKEUP.reach, EYES - 0.5) + 0.05, worldPos: new THREE.Vector3(),
      title: WAKEUP_WORDS.prompt, desc: 'It always says seven', onInteract: () => this.pressWakeup(),
    };
    room.interactables.push(item);
    this.interactables.push(item);
    this.wakeupEntity = { id: this.nextEntityId('wakeup'), mesh, creature, state, room, item, dial, tickIn: 0.3, tock: false, ringIn: 0, strike: 0 };
    this.scene.add(mesh);
    this.drawWakeup(this.wakeupEntity, 0);
    this.showBanner(`⏰ ${WAKEUP_WORDS.round}`, 4200);
    this.updateHUD();
    return true;
  },
  clearWakeup() {
    const w = this.wakeupEntity;
    if (!w) return;
    this.wakeupEntity = null;
    for (const list of [w.room.interactables, this.interactables]) {
      const at = list.indexOf(w.item);
      if (at >= 0) list.splice(at, 1);
    }
    this.disposeEntityMesh(w.mesh);
  },

  // ---------------------------------------------------------------- every frame
  /**
   * Whether this game says where it hops and when the house has heard it. It may stand a hall behind the party's leader, who then still says:
   * a follower takes over only when the leader is somewhere else altogether.
   */
  leadsWakeup(roomNum) { return this.leadsHere(roomNum) && this.leadsHere(roomNum + 1); },
  /** Where you are, in a hall's own metres. */
  wakeupMe({ origin }) {
    return { id: this.multiplayer.myId, x: this.playerPos.x - origin.x, z: this.playerPos.z - origin.z, hiding: Boolean(this.isHiding), down: !this.isAlive };
  },
  /** Everybody it might find, in its hall's own metres; you first. */
  wakeupGuests(room) {
    const { x: ox, z: oz } = room.origin;
    const guests = [this.wakeupMe(room)];
    this.multiplayer.remotePlayers?.forEach((av, id) => {
      if (id !== this.multiplayer.botId && !this.multiplayer.isApart?.(av)) guests.push({ id, x: av.targetPos.x - ox, z: av.targetPos.z - oz, hiding: av.hiding, down: av.hp <= 0 });
    });
    return guests;
  },
  wakeupAway(w) { return Math.hypot(this.playerPos.x - w.mesh.position.x, this.playerPos.z - w.mesh.position.z); },
  updateWakeup(dt) {
    const w = this.wakeupEntity;
    if (!w) return;
    const { room, state } = w;
    if (this.hotelRooms.get(room.roomNum) !== room || room.roomNum < this.firstOpenRoom) { this.clearWakeup(); return; } // its hall is shut off
    const leads = this.leadsWakeup(room.roomNum);
    const events = stepWakeup(state, dt, { guests: this.wakeupGuests(room), leads, danger: this.somethingElseAbout('wakeup') });
    for (const event of events) {
      this.wakeupEvent(w, event, leads);
      if (this.wakeupEntity !== w) return;
    }
    this.drawWakeup(w, dt);
    this.tickWakeup(w, dt);
  },
  wakeupEvent(w, event, leads) {
    const { room, state } = w;
    const level = (reach) => near(this.wakeupAway(w), reach);
    if (event === 'wakes') {
      this.sound.playWakeupSeven?.(level(30));
      this.showBanner(`⚡ ${WAKEUP_WORDS.wakes}`, 5000);
      this.maybeShowHint?.('wakeup');
    } else if (event === 'lands') this.sound.playWakeupClang?.(level(18), room.flooded);
    else if (event === 'whirrs') {
      this.sound.playWakeupWhirr?.(level(30));
      this.showBanner(`⚡ ${WAKEUP_WORDS.whirrs}`, 1600);
    } else if (event === 'rings') {
      w.ringIn = 0;
      w.strike = 0;
      this.showBanner(`⚡ ${WAKEUP_WORDS.rings}`, 3000);
    } else if (event === 'stopped') { // a friend has pressed it
      this.sound.playWakeupStop?.(level(30));
      this.showBanner(`✨ ${WAKEUP_WORDS.stopped(this.multiplayer.remotePlayers?.get(state.by)?.name ?? state.by ?? 'A friend')}`, 3600);
    } else if (event === 'told') {
      this.sound.playWakeupTold?.(level(30));
      this.showBanner(`✨ ${WAKEUP_WORDS[state.why === 'struck' ? 'struck' : 'told']}`, 4200);
    } else if (event === 'bursts') {
      this.sound.playWakeupBurst?.(level(40));
      this.showBanner(`⚡ ${WAKEUP_WORDS.bursts}`, 3200);
    } else if (event === 'gone') {
      const rang = state.why === 'rang';
      this.clearWakeup();
      if (rang && leads) this.answerTheRing();
      return;
    }
    // Where it hops is only worth telling while somebody may be in its hall with it.
    if (leads && (event === 'wakes' || event === 'rings' || event === 'told' || event === 'bursts' || (event === 'hops' && (wakeupDanger(state) || room.roomNum >= this.currentRoomNum - 1)))) this.tellWakeup(w);
  },
  /**
   * The house has heard it: whoever comes through these halls comes, the Rosace or Clatter, with their own full warning. Nobody comes on top of
   * somebody who is about already, the staff of the last rooms included, nor into a room that never gets a visitor.
   */
  answerTheRing() {
    const room = this.currentRoomData;
    if (!room || NOBODY_COMES.has(room.roomType) || this.figureEntity || this.somethingElseAbout('wakeup')) return;
    this.spawnRushOrAmbush(false);
  },
  drawWakeup(w, dt) {
    const { state, creature, mesh, room, item, dial } = w;
    const at = wakeupAt(state);
    mesh.position.set(room.origin.x + at.x, 0, room.origin.z + at.z);
    const turn = state.face - mesh.rotation.y;
    mesh.rotation.y += Math.atan2(Math.sin(turn), Math.cos(turn)) * Math.min(1, dt * 10);
    const clip = clipOf(state);
    const quivers = state.mode === 'comes' && state.whirred && !state.hop; // the hammer begins to tremble
    if (clip === 'ring' || quivers) {
      creature.play('ring', { fade: 0.08 });
      if (creature.current) creature.current.timeScale = quivers ? 0.25 : 1;
    } else if (clip === 'settle' || clip === 'burst') creature.play(clip, { fade: 0.08, next: '' });
    else { // the hop clip is driven by the rules' own time, so that it lands exactly where and when they say
      creature.play('hop', { fade: 0.08 });
      if (creature.current) { creature.current.paused = true; creature.current.time = state.hop?.time ?? 0; }
    }
    creature.update(dt);
    if (dial) dial.material.opacity = 0.62 * dialGlow(state);
    mesh.visible = !this.activeRooms?.length || this.activeRooms.includes(room);
    item.worldPos.set(mesh.position.x, 0.5, mesh.position.z);
    item.done = !this.isAlive || !canPress(state, this.wakeupMe(room));
  },
  /** Tick and tock, faster and faster while its spring runs down; while it rings, the two bells, a quarter of a second at a time. */
  tickWakeup(w, dt) {
    const { state } = w;
    const away = this.wakeupAway(w);
    if (state.mode === 'rings') {
      w.ringIn -= dt;
      if (w.ringIn <= 0) {
        w.ringIn = 0.25;
        this.sound.playWakeupRing?.(near(away, 40), w.strike);
        w.strike += 5;
      }
      if (away < 5) this.screenShake = Math.max(this.screenShake, 0.015 * (1 - away / 5));
      return;
    }
    const gap = tickGap(state);
    if (gap === null) return;
    w.tickIn -= dt;
    if (w.tickIn > 0) return;
    w.tickIn = gap;
    w.tock = !w.tock;
    this.sound.playWakeupTick?.(near(away, 22) * (state.mode === 'asleep' ? 0.5 : 1), w.tock);
  },

  // ---------------------------------------------------------------- what stops it
  /** E on its head. */
  pressWakeup() {
    const w = this.wakeupEntity;
    if (!w || !this.isAlive || this.isHiding) return;
    const quick = w.state.mode === 'round' || (w.state.mode === 'comes' && w.state.time <= WAKEUP.snooze);
    const result = pressStop(w.state, this.wakeupMe(w.room));
    if (result === 'stopped') {
      if (quick) this.award?.('snooze'); // before it had found anybody, or the moment it struck seven
      this.reachFor?.(w.item.worldPos, 'take');
      this.sound.playWakeupStop?.(1);
      this.showBanner(`✨ ${WAKEUP_WORDS.stopped(null)}`, 3600);
      this.tellCover('wakeup', w.room, { state: wakeupState(w.state), used: true });
    } else if (result) this.showBanner(WAKEUP_WORDS[result], 2600);
  },
  /** The tower clock strikes: it hears that it is not seven. Returns what to add to the words of the strike, or ''. */
  wakeupHearsClock() {
    const w = this.wakeupEntity;
    if (!w || tellTime(w.state) !== 'told') return '';
    this.sound.playWakeupTold?.(near(this.wakeupAway(w), 30));
    this.tellWakeup(w);
    return ` ${WAKEUP_WORDS.struck}`;
  },

  // ---------------------------------------------------------------- the party
  tellWakeup(w) { this.tellCover('wakeup', w.room, { state: wakeupState(w.state) }); },
  hearWakeup(msg, fromLeader) {
    const w = this.wakeupEntity;
    if (w && w.room.roomNum === msg.room) mergeWakeup(w.state, msg.state, fromLeader);
  },
  /** For somebody who comes into this hall later. */
  wakeupNews() {
    const w = this.wakeupEntity;
    return w && w.room === this.currentRoomData ? { room: w.room.roomNum, state: wakeupState(w.state) } : null;
  },
  restoreWakeup(saved, room) {
    if (!saved || typeof saved !== 'object' || saved.room !== room.roomNum) return;
    if (this.wakeupEntity?.room !== room) this.spawnWakeup(room, true); // one left behind in an earlier hall makes way
    if (this.wakeupEntity?.room === room) mergeWakeup(this.wakeupEntity.state, saved.state, true);
  },
};
