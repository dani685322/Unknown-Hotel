// Walking with weight, footsteps in time with the eyes, and doors that swing. Added to the game's class.
import { DOOR_SECONDS, GATE_SECONDS, doorSwing, firstStep, footfalls, glide } from './core/smoothing.js';

/** How fast the step cycle turns, in radians a second: crouched, walking, running. */
const CADENCE = { crouch: 10.5, walk: 15.4, sprint: 18.2 };

export const motionMethods = {
  /** One frame of walking toward a wanted velocity (metres per second). Returns the speed you now have. */
  walk(wantX, wantZ, dt) {
    const velocity = (this.velocity2d ??= { x: 0, z: 0 });
    // Moved by something else since the last frame (a teleport, a new run), or caught by thorns: no speed comes along.
    if (this.lastZ === undefined || this.rooted > 0 || Math.hypot(this.playerPos.x - this.lastX, this.playerPos.z - this.lastZ) > 0.6) this.halt();
    const step = glide(velocity, wantX, wantZ, dt);
    this.playerPos.x += step.x;
    this.playerPos.z += step.z;
    return Math.hypot(velocity.x, velocity.z);
  },

  halt() {
    if (this.velocity2d) this.velocity2d.x = this.velocity2d.z = 0;
  },

  /** Turns the step cycle with the ground covered, and lets a foot be heard when the eyes come down on it. */
  stepCycle(dt, moving, speed, fullSpeed, sprinting) {
    if (moving && !this.wasWalking && (this.feel?.step ?? 0) < 0.05) this.walkBobTimer = firstStep(this.walkBobTimer);
    this.wasWalking = moving;
    if (!moving && speed < 2) return;
    const before = this.walkBobTimer;
    this.walkBobTimer += dt * (this.isCrouching ? CADENCE.crouch : sprinting ? CADENCE.sprint : CADENCE.walk) * Math.min(1, speed / fullSpeed);
    if (footfalls(before, this.walkBobTimer)) this.sound.playFootstep(this.isCrouching, this.soaked > 0 ? 'water' : undefined, sprinting); // wet shoes squelch
  },

  /** Opens a door with some weight to it, or draws the lift gate aside. */
  swingDoor(pivot) {
    const from = performance.now();
    const seconds = pivot.userData.slide ? GATE_SECONDS : DOOR_SECONDS;
    const frame = () => {
      const passed = (performance.now() - from) / 1000;
      this.setDoorOpen(pivot, pivot.userData.slide ? passed / seconds : doorSwing(passed));
      if (passed < seconds) requestAnimationFrame(frame);
    };
    requestAnimationFrame(frame);
  },
};

export function installMotion(GameClass) {
  Object.assign(GameClass.prototype, motionMethods);
}
