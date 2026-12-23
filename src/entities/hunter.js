// The hunter of the last room of a floor: the Butler in the hotel's Power House, the Stoker in the Winding House below.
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

/** Further than this in one frame is not a step: it was put there (by a word from the leader, a save, a teleport). */
const NO_STEP = 1.5;
/** How near it has to come to reach you, in metres along the floor. */
const REACH = 1.3;
const LIGHT = { figure: { color: 0xffcf98, high: 2.7 }, stoker: { color: 0xff7a2a, high: 1.55 } }; // the Stoker carries his fire in his chest

export const hunterMethods = {
  /** Who hunts in the last room of this floor, as players read it. */
  hunterName(capital = false) {
    const name = castOf('figure', this.sessionSeed) === 'stoker' ? 'the Stoker' : 'the Butler';
    return capital ? name[0].toUpperCase() + name.slice(1) : name;
  },

  /** Puts the hunter into the last room, in its middle. `room` must have the fuse box (puzzleMethods.js). */
  spawnHunter(room = this.currentRoomData) {
    if (!room || room.roomType !== 'finale' || this.figureEntity) return;
    const kind = castOf('figure', this.sessionSeed);
    const creature = createCreature(kind);
    creature.play('prowl');
    const { color, high } = LIGHT[kind] ?? LIGHT.figure;
    const lamp = new RoomLight(color, 1.7, 11);
    lamp.priority = 3;
    lamp.position.set(0, high, 1.5);
    creature.mesh.add(lamp);
    creature.mesh.position.set(0, 0, room.origin.z - room.length * 0.5);
    this.scene.add(creature.mesh);
    const patrol = (room.plan?.patrol ?? POWER_PATROL).map(({ x, z }) => ({ x: (room.origin.x ?? 0) + x, z: room.origin.z + z }));
    this.figureEntity = { id: this.nextEntityId('figure'), kind, mesh: creature.mesh, creature, listenIn: 5, pause: 0, stagger: 0, patrol, next: 0 };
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
  /** After a resumed save or a fall: it has forgotten where you were, and walks on from the far end of its round. */
  keepHunterClear() {
    const f = this.figureEntity;
    if (!f || f.errands) return;
    f.heard = null;
    if (!f.patrol?.length) return;
    const { x, z } = this.playerPos;
    const away = (point) => Math.hypot(point.x - x, point.z - z);
    f.next = f.patrol.reduce((far, point, index) => (away(point) > away(f.patrol[far]) ? index : far), 0);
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

  /** Every frame in the last room. The Butler and the Stoker of the carrying rooms have rules of their own (errandMethods.js). */
  updateHunter(dt) {
    const f = this.figureEntity;
    if (!f || f.errands) return;
    if (f.stagger > 0) { // the sign leaves him standing: he cannot move, hear or reach
      f.stagger -= dt;
      f.creature?.update(dt);
      return;
    }
    const room = this.currentRoomData;
    f.patrol ??= defaultPatrol(room).map(({ x, z }) => ({ x: (room.origin.x ?? 0) + x, z: room.origin.z + z }));
    // It remembers the last place where it heard somebody, and every new sound takes the place of the old one.
    const steps = this.stepsInRoom();
    if (steps.length) f.heard = hearAt(loudest(f.mesh.position, steps));

    const prevPos = f.mesh.position.clone();
    if (f.creature && !f.heard) { // now and then it stops dead and listens
      f.listenIn -= dt;
      if (f.listenIn <= 0) {
        f.listenIn = 8 + Math.random() * 5;
        f.pause = 2.4;
        f.creature.play('listen', { next: 'prowl' });
      }
    }
    f.pause = f.heard ? 0 : Math.max(0, (f.pause || 0) - dt);
    if (f.heard) {
      f.hunting = true;
      if (!f.heard.there) f.heard.there = this.walkFigure(f, f.heard, HUNTER_SPEED[f.heard.kind], dt);
      else f.heard = listenOn(f.heard, dt); // it stands where the sound was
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
    if (moveDelta.lengthSq() > 0.00001) {
      const turn = Math.atan2(moveDelta.x, moveDelta.z) - f.mesh.rotation.y;
      f.mesh.rotation.y += Math.atan2(Math.sin(turn), Math.cos(turn)) * share(dt, 10);
    }
    if (f.creature) {
      if (f.heard?.there) f.creature.play('listen', { fade: 0.25 });
      else if (!f.pause) f.creature.play(f.heard ? 'charge' : 'prowl', { fade: 0.3 });
      f.creature.update(dt, moveDelta.length() / Math.max(dt, 0.001));
    }
    this.hunterFootfall(f, Math.hypot(moveDelta.x, moveDelta.z), dt);

    const away = Math.hypot(f.mesh.position.x - this.playerPos.x, f.mesh.position.z - this.playerPos.z); // it stands on the floor, your eyes are higher up
    const heart = this.isAlive && heartOf(away);
    if (heart) this.sound.playHeartbeat(heart);
    if (away >= REACH || this.isHiding || this.godmode || this.mercy > 0 || !this.isAlive || !lineClear(room.colliders, f.mesh.position, this.playerPos)) return; // not through a shelf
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
    this.damagePlayer(100, name, `${name} hunts by ear in here. Crouch [C], keep your distance, and hide in a wardrobe when he comes.`);
  },
};
