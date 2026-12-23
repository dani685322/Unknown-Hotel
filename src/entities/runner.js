// The Runner in the game: its carpet down the middle of a hall the seed has chosen, the stir and the roll, whoever is rolled up inside it, the friend
// who unrolls it, and what is told to the party. What it may do is decided in runnerRules.js, what is painted for it is in runnerDrawing.js, its
// sounds are in audio/runnerSounds.js. It belongs to its hall: a room that has one keeps it as `room.runner`. Added to the game's class.
import * as THREE from 'three';
import { createCreature } from './monsterModels.js';
import { hasPage } from './coverDrawing.js';
import {
  RUNNER_WORDS, STAIR_RUNNER, createCaptive, createRunner, freeGuest, freedAt, holdGuest, mergeRunner, restsAt, rockCaptive, roomBehind, runnerAt,
  runnerCatches, runnerDanger, runnerFits, runnerHolds, runnerState, springRunner, stepCaptive, stepRunner, stepUnroll, unrollCaptive, unrollRunner,
} from './runnerRules.js';
import { CARPET_Y, createCarpet } from './runnerDrawing.js';

const byId = (id) => globalThis.document?.getElementById(id) ?? null;
const near = (distance, reach) => Math.max(0, 1 - distance / reach);
const UNROLL_REACH = Math.hypot(STAIR_RUNNER.reach, 1.25); // from the eyes to a roll on the floor
const FADES = 400; // milliseconds the dark inside the roll takes to lift

export const runnerMethods = {
  // ---------------------------------------------------------------- where it lies
  /** Lays its carpet into a hall the seed has chosen (createRoom), or an administrator. `lifted`: over a rug that lies there already. */
  layCarpet(room, { lifted = false } = {}) {
    const state = createRunner({ originZ: room.origin.z, endZ: room.origin.z - room.length, factor: this.difficulty?.warning });
    const carpet = hasPage() ? createCarpet(state, room.origin.z, lifted ? 0.03 : CARPET_Y) : null;
    const holder = new THREE.Group(); // its model, where the roll is
    holder.visible = false;
    holder.position.y = lifted ? 0.018 : 0;
    room.group?.add(holder);
    if (carpet) room.group.add(carpet.group);
    const runner = { id: this.nextEntityId('runner'), room, state, carpet, holder, creature: null, mesh: new THREE.Object3D(), lifted };
    runner.item = { type: 'unroll', reach: UNROLL_REACH, done: true, worldPos: new THREE.Vector3(), title: RUNNER_WORDS.prompt, desc: RUNNER_WORDS.promptDesc, onInteract: () => this.startUnroll(runner) };
    room.interactables.push(runner.item);
    room.runner = runner;
    carpet?.show(state.far);
    return runner;
  },
  /** An administrator's, or the copy of one: here, and stirring at once. Returns whether the hall suits it. */
  layRunner(room = this.currentRoomData, { stirs = true, fromNetwork = false } = {}) {
    if (!room?.hall || !runnerFits(room)) return false;
    if (!fromNetwork) this.multiplayer.broadcast({ type: 'spawnEntity', entityType: 'runner', room: this.currentRoomNum });
    let runner = room.runner;
    if (!runner) {
      runner = this.layCarpet(room, { lifted: true });
      this.interactables.push(runner.item);
    } else if (runner.state.mode === 'flat') { // spent already: laid anew
      Object.assign(runner.state, createRunner({ originZ: room.origin.z, endZ: room.origin.z - room.length, factor: this.difficulty?.warning }));
      if (runner.creature) { runner.holder.remove(runner.creature.mesh); runner.creature = null; }
    }
    if (stirs && springRunner(runner.state)) this.runnerEvent(runner, 'stirs', this.leadsHere(room.roomNum));
    this.runnerEntity = runner;
    return true;
  },

  // ---------------------------------------------------------------- every frame
  updateRunner(dt) {
    this.updateCaptive(dt);
    let active = null;
    for (const room of this.hotelRooms?.values() ?? []) {
      const { runner } = room;
      if (!runner || room.roomNum < this.firstOpenRoom || room.roomNum > this.currentRoomNum) continue;
      this.updateOneRunner(runner, dt);
      if (!active && (runnerDanger(runner.state) || runnerHolds(runner.state))) active = runner;
    }
    this.runnerEntity = active;
    this.updateUnroll(dt);
  },
  updateOneRunner(runner, dt) {
    const { state, room } = runner;
    const leads = this.leadsHere(room.roomNum);
    const events = stepRunner(state, dt, { guests: leads && state.mode === 'lies' ? this.runnerGuests() : [], danger: this.somethingElseAbout('runner') });
    for (const event of events) this.runnerEvent(runner, event, leads);
    // Each game decides for its own player whether the roll has taken them.
    if (this.isAlive && !this.godmode && !(this.mercy > 0) && !this.atPeace?.() && runnerCatches(state, { x: this.playerPos.x, z: this.playerPos.z, hiding: Boolean(this.isHiding) })) this.caughtByRunner(runner);
    this.drawRunner(runner, dt);
  },
  /** Everybody who may wake it, where they stand in the world. */
  runnerGuests() {
    const guests = [{ x: this.playerPos.x, z: this.playerPos.z, hiding: Boolean(this.isHiding) || !this.isAlive }];
    this.multiplayer.remotePlayers?.forEach((av, id) => {
      if (id !== this.multiplayer.botId && av.hp > 0 && !this.multiplayer.isApart?.(av)) guests.push({ x: av.targetPos.x, z: av.targetPos.z, hiding: av.hiding });
    });
    return guests;
  },
  /** In its hall, or a step from one of its doors. */
  nearRunner({ room }) {
    const { z } = this.playerPos;
    return z <= room.origin.z + 1.5 && z >= room.origin.z - room.length - 1.5;
  },
  runnerLoud(runner) {
    const away = Math.hypot(this.playerPos.x, this.playerPos.z - runnerAt(runner.state).z);
    return this.nearRunner(runner) ? Math.max(0.25, 1 - away / 22) : near(away, 22) * 0.6;
  },
  runnerName(id) { return String(this.multiplayer.remotePlayers?.get(id)?.name ?? id ?? 'A friend').slice(0, 24); },
  runnerEvent(runner, event, leads) {
    const { state } = runner;
    const here = this.nearRunner(runner);
    if (event === 'stirs') {
      this.sound.playRunnerStir?.(state.warning, this.runnerLoud(runner));
      if (here) {
        this.showBanner(`⚡ ${RUNNER_WORDS.warning}`, 4000);
        this.meet?.('runner');
        this.maybeShowHint?.('runner');
      }
    } else if (event === 'rolls') this.sound.playRunnerRoll?.(restsAt(state) - state.time, this.runnerLoud(runner));
    else if (event === 'rests' && here) {
      const friend = state.held.find((id) => id !== this.multiplayer.myId);
      if (this.rolled?.runner === runner) this.showBanner(`⚡ ${RUNNER_WORDS.rock(STAIR_RUNNER.rocks - this.rolled.captive.rocks)}`, 4000);
      else this.showBanner(friend ? `⚡ ${RUNNER_WORDS.held(this.runnerName(friend))}` : RUNNER_WORDS.rests, 3600);
    } else if (event === 'unrolls') {
      this.runnerClip(runner, 'unroll');
      this.sound.playRunnerUnroll?.(this.runnerLoud(runner));
    }
    if (leads && (event === 'stirs' || event === 'rests' || event === 'unrolls')) this.tellRunner(runner);
  },
  /** Its model, made the first time it is needed. */
  runnerModel(runner) {
    if (runner.creature) return runner.creature;
    runner.creature = createCreature('runner');
    runner.holder.add(runner.creature.mesh);
    const part = (name) => runner.creature.mesh.getObjectByName(name);
    runner.parts = { roll: part('roll'), tongue: part('tongue'), tail: part('tail') };
    runner.axis = runner.parts.roll?.position.y ?? 0.275;
    return runner.creature;
  },
  /** A clip once, from its start, that keeps its last picture. */
  runnerClip(runner, clip) {
    const creature = this.runnerModel(runner);
    if (creature.current?.getClip().name === clip) creature.current.reset().play();
    else creature.play(clip, { fade: 0.08, next: '' });
    if (creature.current) creature.current.paused = false;
  },

  // ---------------------------------------------------------------- how it looks
  drawRunner(runner, dt) {
    const { state, room, holder, carpet, item, mesh } = runner;
    const now = runnerAt(state);
    mesh.position.set(0, 0.3, now.z);
    const inside = state.held.includes(this.multiplayer.myId);
    item.done = !(state.mode === 'rests' && state.held.length && !inside && this.isAlive && !this.isHiding);
    item.worldPos.set(0, 0.45, now.z);
    runner.jerk = Math.max(0, (runner.jerk ?? 0) - dt * 4);
    holder.rotation.z = runner.jerk ? Math.sin(runner.jerk * 19) * 0.03 * runner.jerk : 0; // somebody rocks inside it
    if (state.mode === 'lies') {
      holder.visible = false;
      carpet?.show(state.far);
      this.twitchRunner(runner, dt);
      return;
    }
    if (state.mode === 'stirs') {
      runner.phase = (runner.phase ?? 0) + dt * Math.PI * 2 * (1.4 + 1.5 * now.stir); // at most three ripples a second
      carpet?.show(state.far);
      carpet?.stir(runner.phase, 0.01 + 0.05 * now.stir);
      const curl = 0.3 - (state.warning - state.time); // in its last 0.3 s the far end curls up
      if (curl > 0) this.drawCurl(runner, Math.min(1, curl / 0.3));
      else holder.visible = false;
      return;
    }
    carpet?.stir(0, 0);
    const creature = this.runnerModel(runner);
    holder.visible = true;
    holder.position.z = now.z - room.origin.z;
    const { roll, tongue, tail } = runner.parts;
    if (tongue) tongue.visible = true;
    if (tail) tail.visible = true;
    const clip = creature.current?.getClip().name;
    if (state.mode === 'rolls') {
      if (clip !== 'tuck') creature.play(now.clip, { fade: 0.1 });
      if (creature.current) creature.current.paused = false;
      creature.update(dt, now.speed);
      if (this.nearRunner(runner)) this.screenShake = Math.max(this.screenShake, (1 - Math.min(1, Math.hypot(this.playerPos.x, this.playerPos.z - now.z) / 12)) * 0.1);
    } else if (state.mode === 'rests') {
      if (state.held.length) { // the tongue lies over whoever is inside
        if (clip !== 'tuck') { this.runnerClip(runner, 'tuck'); if (creature.current) creature.current.time = creature.current.getClip().duration; }
      } else {
        creature.play('creep', { fade: 0.15 });
        if (creature.current) Object.assign(creature.current, { paused: true, time: 0 });
      }
      creature.update(dt);
    } else { // flat: it has run back and lies down as a short rug
      if (clip !== 'unroll' && clip !== 'tuck') { this.runnerClip(runner, 'unroll'); if (creature.current) creature.current.time = creature.current.getClip().duration; } // whoever comes late sees how it ended
      creature.update(dt);
    }
    if (roll && (state.mode === 'rolls' || state.mode === 'rests')) roll.scale.set(1, state.held.length ? 1.1 : 1, state.held.length ? 1.1 : 1);
    carpet?.show(now.z + STAIR_RUNNER.tongue);
  },
  /** The far end curls up before it goes: only the roll of the model, growing. */
  drawCurl(runner, share) {
    this.runnerModel(runner);
    const { holder, state, room, parts: { roll, tongue, tail }, axis } = runner;
    holder.visible = true;
    holder.position.z = state.far - room.origin.z;
    if (tongue) tongue.visible = false;
    if (tail) tail.visible = false;
    const grown = 0.35 + 0.65 * share;
    if (roll) { roll.scale.setScalar(grown); roll.position.y = axis * grown; }
  },
  /** Now and then its fringe twitches by itself: that is how you know it. */
  twitchRunner(runner, dt) {
    if (!runner.carpet) return;
    runner.twitchIn = (runner.twitchIn ?? 3 + Math.random() * 6) - dt;
    if (runner.twitchIn <= 0) { runner.twitchIn = 5 + Math.random() * 4; runner.twitch = 0.4; }
    runner.twitch = Math.max(0, (runner.twitch ?? 0) - dt);
    runner.carpet.stir(Math.PI / 2, runner.twitch ? 0.02 * Math.sin(Math.PI * (1 - runner.twitch / 0.4)) : 0);
  },

  // ---------------------------------------------------------------- rolled up
  caughtByRunner(runner) {
    const { state, room } = runner;
    if (this.tryCrucifixBanish('the Runner')) {
      if (unrollRunner(state, true)) this.runnerSentOff(runner);
      this.tellCover('runner', room, { unroll: true, sign: true, used: true });
      return;
    }
    this.damagePlayer(STAIR_RUNNER.bite, 'The Runner', RUNNER_WORDS.tip);
    this.sound.playRunnerTuck?.(1);
    if (!this.isAlive) return; // down or gone: there is nobody to take along
    this.leaveSeat?.();
    this.dropErrand?.();
    holdGuest(state, this.multiplayer.myId);
    this.runnerModel(runner).play('tuck', { fade: 0.08, next: 'chase' });
    this.rolled = { runner, captive: createCaptive(), side: 1 };
    this.isHiding = true; // inside the roll nobody else finds you
    this.screenShake = 0.3;
    this.showBanner(`⚡ ${RUNNER_WORDS.caught}`, 4200);
    this.showRoll(true);
    this.tellCover('runner', room, { held: true });
  },
  updateCaptive(dt) {
    const held = this.rolled;
    if (!held) return;
    const { runner: { state, room }, captive } = held;
    if (!this.isAlive || !this.isHiding || this.hotelRooms.get(room.roomNum) !== room) { this.leaveRoll(); return; }
    if (state.mode === 'flat') { this.releaseFromRoll(captive.why ?? 'let go'); return; } // it has unrolled, by a friend or by itself
    for (const event of stepCaptive(captive, dt, state.mode === 'rests')) {
      if (event !== 'squeezes') continue;
      this.sound.playRunnerSqueeze?.(1);
      this.damagePlayer(STAIR_RUNNER.squeeze, 'The Runner', RUNNER_WORDS.tip);
      if (!this.isAlive) { this.leaveRoll(); return; }
    }
    if (captive.mode === 'out') { this.releaseFromRoll(captive.why); return; }
    // carried along just before the roll, under its tongue
    this.playerPos.x = 0;
    this.playerPos.z = runnerAt(state).z + STAIR_RUNNER.tuck;
    this.lastZ = this.playerPos.z;
    this.lastX = 0;
  },
  /** A and D in turn, once it lies still. */
  rockRoll(side) {
    const held = this.rolled;
    if (!held || !this.isAlive) return;
    const { runner, captive } = held;
    const result = rockCaptive(captive, side, runner.state.mode === 'rests');
    if (!result) return;
    held.side = side;
    runner.jerk = 1;
    this.sound.playRunnerRock?.(1);
    this.tiltRoll(side);
    this.tellCover('runner', runner.room, { rocks: captive.rocks });
    if (result === 'out') this.releaseFromRoll('rocked');
    else this.showBanner(RUNNER_WORDS.rock(STAIR_RUNNER.rocks - captive.rocks), 2000);
  },
  /** Out of the roll, on to the floor beside it. `why`: 'rocked', 'unrolled' (by `by`) or 'let go'. */
  releaseFromRoll(why, by = null) {
    const held = this.rolled;
    if (!held) return;
    const { runner, side } = held;
    const { state, room } = runner;
    this.endRoll();
    const at = freedAt(state, { colliders: room.colliders, width: room.width }, side);
    this.playerPos.x = at.x;
    this.playerPos.z = at.z;
    this.lastZ = undefined;
    const words = why === 'rocked' ? RUNNER_WORDS.rocked : why === 'unrolled' ? RUNNER_WORDS.unrolled(by ?? 'A friend') : RUNNER_WORDS.letGo;
    this.showBanner(`✨ ${words}`, 3600);
    const unrolls = freeGuest(state, this.multiplayer.myId);
    this.tellCover('runner', room, { free: true });
    if (unrolls) this.runnerEvent(runner, 'unrolls', this.leadsHere(room.roomNum));
  },
  /** It lets go of you without moving you: you fell, a door has shut, or everything starts afresh. */
  leaveRoll() {
    const held = this.rolled;
    if (!held) return;
    const { runner } = held;
    this.endRoll();
    const unrolls = freeGuest(runner.state, this.multiplayer.myId);
    this.tellCover('runner', runner.room, { free: true });
    if (unrolls) this.runnerEvent(runner, 'unrolls', this.leadsHere(runner.room.roomNum));
  },
  endRoll() {
    this.rolled = null;
    this.isHiding = false;
    this.showRoll(false);
  },
  /** The dark inside the carpet, with a thin slit of warm light. */
  showRoll(on) {
    const layer = byId('roll-overlay');
    if (!layer?.classList) return;
    clearTimeout(this.rollHides);
    if (on) {
      layer.classList.remove('hidden');
      void layer.offsetWidth; // so that it fades in from nothing
      layer.classList.add('is-in');
      return;
    }
    layer.classList.remove('is-in');
    this.rollHides = setTimeout(() => layer.classList.add('hidden'), FADES);
  },
  tiltRoll(side) {
    const layer = byId('roll-overlay');
    if (!layer?.dataset) return;
    layer.dataset.tilt = String(side);
    clearTimeout(this.rollTilts);
    this.rollTilts = setTimeout(() => { delete layer.dataset.tilt; }, 250);
  },
  /** The sign: it lies down where it is. Its unrolling runs back only where there is room for it. */
  runnerSentOff(runner) {
    this.runnerClip(runner, roomBehind(runner.state) >= STAIR_RUNNER.behind ? 'unroll' : 'tuck');
    this.sound.playRunnerUnroll?.(this.runnerLoud(runner));
    if (this.leadsHere(runner.room.roomNum)) this.tellRunner(runner);
  },

  // ---------------------------------------------------------------- unrolling a friend
  startUnroll(runner) {
    if (!this.isAlive || this.isHiding || this.helping || this.unrolling) return;
    this.unrolling = { runner, help: {} };
    byId('help-bar')?.classList.remove('hidden');
    const name = byId('help-name');
    if (name) name.textContent = RUNNER_WORDS.prompt;
    this.multiplayer.broadcast({ type: 'gesture', clip: 'use' });
  },
  updateUnroll(dt) {
    const unrolling = this.unrolling;
    if (!unrolling) return;
    const { runner, help } = unrolling;
    const { state, room } = runner;
    const { forward, backward, left, right } = this.moveState ?? {};
    const step = !this.isAlive || this.isHiding ? 'stopped' : stepUnroll(help, dt, {
      distance: Math.hypot(this.playerPos.x, this.playerPos.z - runnerAt(state).z), moving: Boolean(forward || backward || left || right),
      resting: state.mode === 'rests', someoneInside: state.held.some((id) => id !== this.multiplayer.myId),
    });
    const fill = byId('help-fill');
    if (fill?.style) fill.style.width = `${Math.min(100, ((help.time ?? 0) / STAIR_RUNNER.unrolls) * 100)}%`;
    if (step === 'unrolling') return;
    this.unrolling = null;
    byId('help-bar')?.classList.add('hidden');
    if (step !== 'done' || !unrollRunner(state)) return;
    this.tellCover('runner', room, { unroll: true, used: true });
    this.showBanner(`✨ ${RUNNER_WORDS.done}`, 3000);
    this.runnerEvent(runner, 'unrolls', this.leadsHere(room.roomNum));
  },

  // ---------------------------------------------------------------- everything afresh
  stopRunners() {
    this.leaveRoll();
    if (this.unrolling) byId('help-bar')?.classList.add('hidden');
    this.unrolling = null;
    this.runnerEntity = null;
  },
  /** `kill`: a carpet that is up and about lies down flat. */
  sendRunnerFlat(runner) {
    if (!runner) return;
    if (this.rolled?.runner === runner) this.leaveRoll();
    if (unrollRunner(runner.state, true)) this.runnerSentOff(runner);
  },

  // ---------------------------------------------------------------- the party
  /**
   * A teammate has left, or their own game says they are not rolled up any more (a page loaded afresh never says so): no carpet
   * holds them then. Without this it kept them for good, and the whole house went on behaving as if something were about.
   */
  letGoOfMate(id) {
    for (const { runner, roomNum } of this.hotelRooms?.values() ?? []) {
      if (runner && freeGuest(runner.state, id)) this.runnerEvent(runner, 'unrolls', this.leadsHere(roomNum));
    }
  },
  tellRunner(runner) { this.tellCover('runner', runner.room, { state: runnerState(runner.state) }); },
  /** What the leader, a captive or a friend has told. The carpet may lie a hall behind. */
  hearRunner(msg, fromLeader, from) {
    const room = this.hotelRooms.get(msg.room);
    const runner = room?.runner;
    if (!runner) return;
    const { state } = runner;
    const name = this.runnerName(from);
    if (msg.state !== undefined) mergeRunner(state, msg.state, fromLeader);
    if (msg.held === true && holdGuest(state, from)) {
      if (state.mode === 'rolls') this.runnerModel(runner).play('tuck', { fade: 0.08, next: 'chase' });
      if (this.nearRunner(runner)) {
        this.sound.playRunnerTuck?.(this.runnerLoud(runner));
        if (!this.rolled) this.showBanner(`⚡ ${RUNNER_WORDS.held(name)}`, 4200);
      }
    }
    if (msg.free !== undefined && freeGuest(state, from)) this.runnerEvent(runner, 'unrolls', this.leadsHere(room.roomNum));
    if (msg.rocks !== undefined && this.nearRunner(runner)) { runner.jerk = 1; this.sound.playRunnerRock?.(this.runnerLoud(runner)); }
    if (msg.unroll !== true) return;
    const inside = this.rolled?.runner === runner;
    if (!unrollRunner(state, msg.sign === true)) return;
    if (msg.sign === true) this.runnerSentOff(runner);
    else this.runnerEvent(runner, 'unrolls', this.leadsHere(room.roomNum));
    if (inside) {
      const friend = this.multiplayer.remotePlayers?.get(from);
      if (friend) this.rolled.side = friend.targetPos.x > 0 ? -1 : 1; // out on the side where nobody stands
      unrollCaptive(this.rolled.captive);
      this.releaseFromRoll('unrolled', name);
    }
  },
  /** For somebody who comes into this hall later. */
  runnerNews() {
    const runner = this.currentRoomData?.runner;
    return runner && runner.state.mode !== 'lies' ? { room: runner.room.roomNum, ...runnerState(runner.state) } : null;
  },
  restoreRunner(saved, room) {
    if (!saved || typeof saved !== 'object' || saved.room !== room.roomNum) return;
    if (!room.runner && !this.layRunner(room, { stirs: false, fromNetwork: true })) return;
    mergeRunner(room.runner.state, saved, true);
  },
};
