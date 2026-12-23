// The Livery: ten empty uniforms that follow you down the Back Stairs, pair by pair. How many there are and where they march
// follows from core/raceClock.js, so every player's game brings the same ones by itself. Added to the game's class.
import { createCreature } from './monsterModels.js';
import { RoomLight } from '../graphics/LightPool.js';
import { RACE, holdBack, isTaken, sendAway } from '../core/raceClock.js';

const FRONT = 0.4; // the first pair stands this far in front of the middle of the model
const PAIR = 1.2; // metres from one pair to the next in the model
const RETREATS = 16; // metres per second, when they are sent back
const SLEEVES = 1; // from the middle to where the long sleeves begin
const DOOR_HALF = 0.95;
const TIP = 'You cannot hide from the Livery. Keep walking, and wind the clocks: each one sends a pair away.';

export const liveryMethods = {
  clearLivery() {
    if (!this.liveryEntity) return;
    this.disposeEntityMesh(this.liveryEntity.mesh);
    this.liveryEntity = null;
  },
  /** Nobody is left behind you, or the last door has shut: the coats drop to the floor, empty. */
  dismissLivery() {
    if (this.liveryEntity) this.sendOff('liveryEntity', 'livery');
  },

  updateLivery(dt) {
    const { race } = this;
    if (!race || race.done || !race.running || !race.pairs) { this.dismissLivery(); return; }
    this.liveryEntity ??= this.formLivery(race.z);
    const livery = this.liveryEntity;
    if (livery.pairs !== race.pairs) {
      livery.pairs = race.pairs;
      livery.rows.forEach(({ part, row }) => { part.visible = row < race.pairs; });
    }
    const before = livery.mesh.position.z;
    const wanted = race.z + FRONT;
    const now = wanted > before ? Math.min(wanted, before + RETREATS * dt) : wanted;
    livery.mesh.position.z = now;
    const standing = race.pause > 0;
    const { endZ } = this.hotel[Math.min(this.currentRoomNum, this.lastRoom)];
    const shut = race.z <= endZ + 1.21;
    if (!standing) livery.creature.play(shut ? 'knock' : 'march', { fade: 0.2 });
    else if (!livery.rang) { livery.rang = true; livery.creature.play('ring', { fade: 0, next: 'march' }); }
    livery.creature.update(dt, standing || shut ? null : Math.abs(now - before) / Math.max(dt, 1e-4));
    this.spreadSleeves(livery, now - FRONT, dt);
    livery.age += dt;
    livery.light.intensity = 1.5 + 0.25 * Math.sin(livery.age * 5.2);
    const away = this.playerPos.z < now ? now - this.playerPos.z : 0;
    if (!standing && away < 14) { this.sound.playHeartbeat(); this.screenShake = Math.max(this.screenShake, (1 - away / 14) * 0.08); }
    this.liveryTakes();
  },

  formLivery(front) {
    const creature = createCreature('livery');
    const { mesh } = creature;
    mesh.rotation.y = Math.PI; // they follow you toward -z
    mesh.position.set(0, 0, front + FRONT);
    mesh.traverse((part) => { part.frustumCulled = false; }); // the sleeves reach further than their boxes say
    const light = new RoomLight(0xff8a3c, 1.5, 9);
    light.priority = 6;
    light.position.set(0, 1.9, 1.1);
    mesh.add(light);
    this.scene.add(mesh);
    const sleeves = ['sleeve_left', 'sleeve_right'].map((name) => mesh.getObjectByName(name)).filter(Boolean);
    const rows = (mesh.getObjectByName('body')?.children ?? []).map((part) => ({ part, row: Math.max(0, Math.round((-part.position.z - 0.02) / PAIR)) }));
    return { id: this.nextEntityId('livery'), mesh, creature, light, sleeves, rows, pairs: 0, reach: 0.1, age: 0 };
  },
  /** From wall to wall in every room, and drawn in where they have to pass a door. */
  spreadSleeves(livery, z, dt) {
    const hall = this.hotel.find(({ endZ }) => z > endZ) ?? this.hotel.at(-1);
    const door = Math.min(Math.abs(z - hall.originZ), Math.abs(z - hall.endZ));
    const half = door < 1.2 ? DOOR_HALF : hall.width / 2 - 0.3;
    livery.reach += (Math.max(0.05, half - SLEEVES) - livery.reach) * Math.min(1, dt * 9);
    livery.sleeves.forEach((sleeve) => { sleeve.scale.x = livery.reach; });
  },

  liveryTakes() {
    const { race } = this;
    if (!this.isAlive || this.godmode || this.mercy > 0 || !isTaken(this.playerPos.z, race)) return;
    if (this.tryCrucifixBanish('the Livery')) {
      race.used = (race.used ?? 0) + 1;
      sendAway(race, `x-${this.multiplayer.myId ?? 'me'}-${race.used}`, Math.min(RACE.sign, race.pairs));
      holdBack(race, this.playerPos.z + RACE.room);
      this.tellRace(true, this.playerPos.z + RACE.room);
      return;
    }
    if (this.isHiding) this.forgetCloset(); // they take you out of the wardrobe
    this.stopWinding();
    this.sound.playScare('livery');
    this.triggerJumpscareVisual('livery');
    this.screenShake = 0.35;
    this.damagePlayer(100, 'The Livery', TIP);
  },
};
