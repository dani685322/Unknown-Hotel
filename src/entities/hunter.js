// The hunter: the Butler in the hotel's Power House, the Stoker in the Winding House below, and the Hush in the hotel's library.
// It walks its round, goes to the last place where it heard somebody walk, listens there, and the main lever calls it to the fuse box.
// Every footfall of the big ones is heavy: close by it shakes your view, here and in the rooms where they carry (errandMethods.js).
// The rules are in core/hearing.js. Added to the game's class with the other residents (LegacyEntitySystem.js).
import { createCreature, SEND_OFF } from './monsterModels.js';
import { defaultPatrol, lineClear } from './pathing.js';
import { RoomLight } from '../graphics/LightPool.js';
import { heartOf } from '../audio/monsterSounds.js';
import { castOf } from '../world/floors.js';
import { POWER_PATROL } from '../core/puzzles.js';
import { share } from '../core/smoothing.js';
import { HUNTER_SPEED, STEP_SHAKE, feetHeard, hearAt, inRoom, listenOn, loudest, mateSteps, stepJolt, stepOn } from '../core/hearing.js';

/** How long (ms) the leader's word about where the hunter is holds; after that each game steers its own again. */
const TOLD_FOR = 2500;
/** The leader tells where he is so often, in seconds. A follower further off than `SNAP` metres is put there at once. */
const TELLS = 0.2;
const SNAP = 8;

/** The point of a round farthest from `from` (on the floor). */
const farthestOf = (round, from) => {
  const away = (point) => Math.hypot(point.x - from.x, point.z - from.z);
  return round.reduce((far, point, index) => (away(point) > away(round[far]) ? index : far), 0);
};

/** Further than this in one frame is not a step: it was put there (by a word from the leader, a save, a teleport). */
const NO_STEP = 1.5;
/** How near it has to come to reach you, in metres along the floor. */
const REACH = 1.3;
/** He cannot see: somebody crouched in the library is only found when he walks right into them. */
const BUMP = 0.7;
const LIGHT = { figure: { color: 0xffcf98, high: 2.7 }, stoker: { color: 0xff7a2a, high: 1.55 }, hush: { color: 0xc9b184, high: 3 } }; // the Stoker carries his fire in his chest
/** Who hunts in this room: the Hush among the library's shelves, and in the last room of a floor whoever that floor casts. */
const hunterOf = (room, seed) => (room?.errands?.kind === 'library' ? 'hush' : castOf('figure', seed));
const NAMES = { hush: 'the Hush', stoker: 'the Stoker', figure: 'the Butler' };

export const hunterMethods = {
  /** Who hunts in the last room of this floor, as players read it. */
  hunterName(capital = false) {
    const name = NAMES[hunterOf(this.currentRoomData, this.sessionSeed)] ?? NAMES.figure;
    return capital ? name[0].toUpperCase() + name.slice(1) : name;
  },

  /** Where he hunts: the last room of a floor, and the Hotel's library, between the shelves, while you return the books. */
  huntsIn(room) { return room?.roomType === 'finale' || room?.errands?.kind === 'library'; },

  /** Puts the hunter into the last room, in its middle, or into the library at the point of his round farthest from you. */
  spawnHunter(room = this.currentRoomData) {
    if (!this.huntsIn(room) || this.figureEntity) return;
    const kind = hunterOf(room, this.sessionSeed);
    const creature = createCreature(kind);
    creature.play('prowl');
    const { color, high } = LIGHT[kind] ?? LIGHT.figure;
    const lamp = new RoomLight(color, 1.7, 11);
    lamp.priority = 3;
    lamp.position.set(0, high, 1.5);
    creature.mesh.add(lamp);
    const patrol = (room.plan?.patrol ?? POWER_PATROL).map(({ x, z }) => ({ x: (room.origin.x ?? 0) + x, z: room.origin.z + z }));
    const next = room.roomType === 'finale' ? 0 : farthestOf(patrol, this.playerPos);
    const start = room.roomType === 'finale' ? { x: 0, z: room.origin.z - room.length * 0.5 } : patrol[next];
    creature.mesh.position.set(start.x, 0, start.z);
    this.scene.add(creature.mesh);
    this.figureEntity = { id: this.nextEntityId('figure'), kind, mesh: creature.mesh, creature, listenIn: 5, pause: 0, stagger: 0, patrol, next };
    this.updateHUD();
  },

  /** Where somebody is walking in this room just now: this player, and teammates who are not crouching, hiding or down. Not in the rooms before it. */
  stepsInRoom() {
    const { forward, backward, left, right } = this.moveState;
    // Whoever lies on the floor, or whose run is over, makes no sound, even with a key still held: in a party the hunter walks on meanwhile (animate() in legacyGame.js).
    const mine = feetHeard({ moving: forward || backward || left || right, crouching: this.isCrouching, hiding: this.isHiding || Boolean(this.lockView), down: Boolean(this.down) || !this.isAlive });
    const mates = this.multiplayer?.remotePlayers;
    const steps = [...(mine ? [this.playerPos] : []), ...(mates ? mateSteps(mates.values(), this.currentRoomNum, this.multiplayer.botId) : [])];
    return steps.filter((place) => inRoom(this.currentRoomData, place));
  },
  /** A loud noise, such as the main lever: the hunter goes there. */
  hunterHears(place) {
    const f = this.figureEntity;
    if (f && !f.errands) Object.assign(f, { heard: hearAt(place, 'noise'), pause: 0 });
  },
  /** After a resumed save or a fall: it has forgotten where you were, and walks on from the far end of its round, away from `around`. */
  keepHunterClear(around = this.playerPos) {
    const f = this.figureEntity;
    if (!f || f.errands) return;
    f.heard = null;
    if (!f.patrol?.length) return;
    f.next = farthestOf(f.patrol, around);
    f.mesh.position.set(f.patrol[f.next].x, 0, f.patrol[f.next].z);
  },

  /** One frame of a big one's feet: `walked` metres since the last frame. Close by, every footfall shakes your view and thuds. */
  hunterFootfall(f, walked, dt) {
    if (!(walked < NO_STEP)) { f.stepClock = 0; return; }
    const footfall = stepOn(f.stepClock ?? 0, walked, walked / Math.max(dt, 0.001));
    f.stepClock = footfall.clock;
    if (!footfall.landed) return;
    const jolt = stepJolt(Math.hypot(f.mesh.position.x - this.playerPos.x, f.mesh.position.z - this.playerPos.z));
    if (jolt <= 0) return;
    this.screenShake = Math.max(this.screenShake ?? 0, jolt);
    this.sound.playHunterStep?.(jolt / STEP_SHAKE.strongest);
  },

  /** Walks him to where the leader has him; from far off (after an entrance, or a slow line) he is put there. */
  followTold(f, told, dt) {
    if (Math.hypot(told.x - f.mesh.position.x, told.z - f.mesh.position.z) > SNAP) f.mesh.position.set(told.x, 0, told.z);
    else this.walkFigure(f, told, (told.mode === 'charge' ? HUNTER_SPEED.steps : HUNTER_SPEED.round) * 1.4, dt);
    f.next = f.patrol.length ? ((told.next % f.patrol.length) + f.patrol.length) % f.patrol.length : 0;
    if (f.kind === 'hush' && told.mode === 'listen' && f.toldMode !== 'listen') this.sound.playShush?.(Math.max(0, 1 - Math.hypot(f.mesh.position.x - this.playerPos.x, f.mesh.position.z - this.playerPos.z) / 18));
    f.toldMode = told.mode;
  },
  /** In a party the leader says, five times a second, where the hunter is and what he is at (errandMethods.js hears it). */
  tellHunter(f, dt, mode = f.heard ? (f.heard.there ? 'listen' : 'charge') : f.pause > 0 ? 'listen' : 'prowl') {
    if (this.multiplayer?.mode !== 'host' || (f.tellIn = (f.tellIn ?? 0) - dt) > 0) return;
    f.tellIn = TELLS;
    const { origin } = this.currentRoomData;
    const round = (value) => Math.round(value * 100) / 100;
    this.tellPuzzle?.('hunter', { id: this.errandName?.(), x: round(f.mesh.position.x - (origin.x ?? 0)), z: round(f.mesh.position.z - origin.z), turn: round(f.mesh.rotation.y), mode, next: f.next });
  },

  /** Every frame in the last room. The Butler and the Stoker of the carrying rooms have rules of their own (errandMethods.js). */
  updateHunter(dt) {
    const f = this.figureEntity;
    if (!f || f.errands || this.libraryScene) return; // during his entrance the scene moves him (libraryScene.js)
    if (f.stagger > 0) { // the sign leaves him standing: he cannot move, hear or reach
      f.stagger -= dt;
      f.creature?.update(dt);
      return;
    }
    const room = this.currentRoomData;
    f.patrol ??= defaultPatrol(room).map(({ x, z }) => ({ x: (room.origin.x ?? 0) + x, z: room.origin.z + z }));
    // In a party the leader's game alone steers him: the others walk him where it says, and only decide whether he has got them.
    const told = this.multiplayer?.mode === 'client' && f.told && performance.now() - f.told.at < TOLD_FOR ? f.told : null;
    // It remembers the last place where it heard somebody, and every new sound takes the place of the old one.
    f.deaf = Math.max(0, (f.deaf ?? 0) - dt); // just after his entrance he does not listen yet (libraryScene.js)
    const steps = told || f.deaf > 0 ? [] : this.stepsInRoom();
    if (told) f.heard = null;
    if (steps.length) f.heard = hearAt(loudest(f.mesh.position, steps));

    const prevPos = f.mesh.position.clone();
    if (f.creature && !f.heard && !told) { // now and then it stops dead and listens
      f.listenIn -= dt;
      if (f.listenIn <= 0) {
        f.listenIn = 8 + Math.random() * 5;
        f.pause = 2.4;
        f.creature.play('listen', { next: 'prowl' });
        if (f.kind === 'hush') this.sound.playShush?.(Math.max(0, 1 - Math.hypot(f.mesh.position.x - this.playerPos.x, f.mesh.position.z - this.playerPos.z) / 18));
      }
    }
    f.pause = f.heard || told ? 0 : Math.max(0, (f.pause || 0) - dt);
    if (f.heard) {
      f.hunting = true;
      if (!f.heard.there) f.heard.there = this.walkFigure(f, f.heard, HUNTER_SPEED[f.heard.kind], dt);
      else f.heard = listenOn(f.heard, dt); // it stands where the sound was
    } else if (told) {
      this.followTold(f, told, dt);
    } else if (f.pause > 0) {
      // standing still
    } else {
      if (f.hunting) { // it lost the sound: it takes up its round again at the nearest point
        const away = (point) => Math.hypot(point.x - f.mesh.position.x, point.z - f.mesh.position.z);
        f.next = f.patrol.reduce((near, point, index) => (away(point) < away(f.patrol[near]) ? index : near), 0);
        f.hunting = false;
      }
      if (this.walkFigure(f, f.patrol[f.next], HUNTER_SPEED.round, dt)) f.next = (f.next + 1) % f.patrol.length;
    }
    const moveDelta = f.mesh.position.clone().sub(prevPos);
    const moved = Math.hypot(moveDelta.x, moveDelta.z);
    if (moved > 0.003 || (told && Number.isFinite(told.turn))) {
      const turn = (moved > 0.003 ? Math.atan2(moveDelta.x, moveDelta.z) : told.turn) - f.mesh.rotation.y;
      f.mesh.rotation.y += Math.atan2(Math.sin(turn), Math.cos(turn)) * share(dt, 10);
    }
    if (f.creature) {
      if (told) f.creature.play(told.mode === 'listen' || moved < 0.002 ? 'listen' : told.mode === 'charge' ? 'charge' : 'prowl', { fade: 0.3 });
      else if (f.heard?.there) f.creature.play('listen', { fade: 0.25 });
      else if (!f.pause) f.creature.play(f.heard ? 'charge' : 'prowl', { fade: 0.3 });
      f.creature.update(dt, moved / Math.max(dt, 0.001));
    }
    this.hunterFootfall(f, moved, dt);
    this.tellHunter(f, dt);

    const away = Math.hypot(f.mesh.position.x - this.playerPos.x, f.mesh.position.z - this.playerPos.z); // it stands on the floor, your eyes are higher up
    const heart = this.isAlive && heartOf(away);
    if (heart) this.sound.playHeartbeat(heart);
    const reach = room.errands && this.isCrouching ? BUMP : REACH;
    if (away >= reach || this.isHiding || this.godmode || this.mercy > 0 || !this.isAlive || !lineClear(room.colliders, f.mesh.position, this.playerPos)) return; // not through a shelf
    const name = this.hunterName(true);
    if (this.tryCrucifixBanish(this.hunterName())) {
      f.creature?.play((SEND_OFF[f.kind] ?? SEND_OFF.figure).clip, { fade: 0.08, next: 'prowl' });
      f.stagger = (SEND_OFF[f.kind] ?? SEND_OFF.figure).seconds;
      f.pause = 0;
      f.heard = null;
      return;
    }
    this.sound.playScare(f.kind ?? 'figure');
    this.triggerJumpscareVisual(f.kind ?? 'figure');
    const hide = room.errands ? 'get into a wardrobe or keep a bookcase between you when he comes' : 'hide in a wardrobe when he comes';
    this.damagePlayer(100, name, `${name} hunts by ear in here. Crouch [C], keep your distance, and ${hide}.`);
  },
};
