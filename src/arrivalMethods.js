// How a run begins: you ride down in the lift, the bell rings, the doors slide open, and you step out into the lobby.
// Any key skips it. Added to the game's class.
import * as THREE from 'three';
import { copyPiece } from './props/hotelModels.js';
import { RoomLight } from './graphics/LightPool.js';

/** The opening in the lobby's wall: half its width and its height. */
export const LIFT_DOOR = { half: 0.85, top: 2.75 };
const LEAF = 0.86;
const clamp = (value) => Math.max(0, Math.min(1, value));
const ease = (value) => { const t = clamp(value); return t * t * (3 - 2 * t); };

export const ARRIVAL_SECONDS = 6.4;
/** The ride at `time` seconds: how you look round (0 at the mirror's side, 1 ahead), the shaking, the needle over the door, how far the doors are open, how far you have stepped out. */
export const liftArrival = (time) => ({
  turned: ease((time - 0.5) / 1.4), shake: time < 3 ? 0.007 : 0.05 * Math.max(0, 1 - (time - 3) / 0.35) * (time < 3.35 ? 1 : 0),
  needle: ease(time / 3), doors: ease((time - 3.6) / 1.1), out: ease((time - 4.5) / 1.8), done: time >= ARRIVAL_SECONDS,
});
/** Behind you the doors close again. */
export const doorsBehind = (time) => 1 - ease((time - ARRIVAL_SECONDS - 1.2) / 1.2);

export const arrivalMethods = {
  /** Puts the lift into the lobby. Returns false when its models are not there; then the plain facade stays. */
  buildLift(group) {
    const front = copyPiece('lift_front');
    const cabin = copyPiece('lift_cabin');
    if (!front || !cabin) return false;
    const lift = new THREE.Group();
    lift.rotation.y = Math.PI; // the lobby lies toward -z
    lift.add(front, cabin);
    const lamp = new RoomLight(0xffc27a, 1.1, 5);
    lamp.position.set(0, 2.45, -1.3);
    lift.add(lamp);
    group.add(lift);
    this.lift = { front, cabin, lamp, left: front.getObjectByName('doorLeft'), right: front.getObjectByName('doorRight'), needle: front.getObjectByName('needle') };
    return true;
  },
  setLift(open, needle = 1) {
    const { left, right, needle: hand } = this.lift ?? {};
    if (left) left.position.x = -LEAF * open;
    if (right) right.position.x = LEAF * open;
    if (hand) hand.rotation.z = -Math.PI * 0.94 * (1 - needle); // down to the keyhole at the left, which stands for the lobby
  },

  startArrival(welcome) {
    this.arrival = null;
    if (!this.lift) { welcome?.(); return; }
    this.arrival = { time: 0, welcome, rung: false };
    this.setLift(0, 0);
    this.sound.playLiftDown();
    this.updateArrival(0); // the very first picture is already inside the cabin
  },
  skipArrival() {
    if (!this.arrival || this.arrival.time >= ARRIVAL_SECONDS) return;
    this.arrival.time = ARRIVAL_SECONDS;
    this.sound.stopLiftDown();
  },

  /** Holds the camera until you stand in the lobby. Returns whether it is taken care of. */
  updateArrival(dt) {
    const { arrival } = this;
    if (!arrival) return false;
    if (this.currentRoomNum !== 0) { // somebody called you to another room
      if (!arrival.over) { this.yaw = 0; this.pitch = 0; this.sound.stopLiftDown(); }
      this.arrival = null;
      return false;
    }
    arrival.time += dt;
    if (arrival.time >= ARRIVAL_SECONDS && !arrival.over) {
      arrival.over = true;
      this.yaw = 0; // whoever skips the ride looks ahead as well
      this.pitch = 0;
      arrival.welcome?.();
    }
    if (arrival.over) { // you are walking already; only the doors still move
      this.setLift(doorsBehind(arrival.time));
      if (arrival.time > ARRIVAL_SECONDS + 2.6) { if (this.lift) this.lift.lamp.intensity = 0; this.arrival = null; }
      return false;
    }
    const step = liftArrival(arrival.time);
    if (!arrival.rung && arrival.time > 3) { arrival.rung = true; this.sound.playLiftBell(); }
    this.setLift(step.doors, step.needle);
    const { x, z } = this.playerPos;
    const inside = { x: 0.1, z: 1.45 };
    this.camera.position.set(
      inside.x + (x - inside.x) * step.out + (Math.random() - 0.5) * step.shake,
      1.68 + (this.camHeight - 1.68) * step.out + (Math.random() - 0.5) * step.shake,
      inside.z + (z - inside.z) * step.out,
    );
    this.yaw = -0.85 * (1 - step.turned);
    this.pitch = 0.05 * Math.sin(arrival.time * 0.9) * (1 - step.out);
    return true;
  },
};

export function installArrival(GameClass) {
  Object.assign(GameClass.prototype, arrivalMethods);
}
