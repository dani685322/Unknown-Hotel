// How the player's eyes and hands move: steps with weight, a breath while standing, hands that follow the view a little late.
// Pure numbers, so that it can be tested. The mouse itself is never delayed.
import { approach as toward, spring } from './smoothing.js';

const clamp = (value, most) => Math.max(-most, Math.min(most, value));
/** A hand has weight: it swings toward its place and a hair past it. */
const weigh = (at, speed, to, dt) => {
  const hand = { at, speed };
  spring(hand, to, dt, 13, 0.72);
  return hand;
};

export const createFeel = () => ({ step: 0, run: 0, roll: 0, handX: 0, handY: 0, handVX: 0, handVY: 0, dip: 0, yaw: null, pitch: 0, x: 0, y: 0 });

/**
 * One frame. `phase` grows with the steps (one step per whole turn, a foot lands at each), `speed` is in metres per second, `strafe` -1 to 1.
 * Writes: x and y, the shift of the eyes (to the right and up); roll, the lean of the head; handX and handY, the shift of what you hold.
 */
export function stepFeel(feel, dt, { phase, speed, strafe, crouching, yaw, pitch, time, bob = true, hurt = 0 }) {
  feel.step = toward(feel.step, Math.min(1, speed / 3), dt, speed > 0.5 ? 9 : 6); // starts and stops softly
  feel.run = toward(feel.run, speed > 7.5 ? 1 : 0, dt, 5);
  const size = bob ? feel.step * (crouching ? 0.55 : 1 + feel.run * 0.45) : 0;
  // Hurt or out of breath, the chest works harder, even while walking.
  feel.hurt = toward(feel.hurt ?? 0, hurt, dt, 1.5);
  feel.lung = (feel.lung ?? 0) + dt * (1.5 + feel.hurt * 2.6);
  const breath = bob ? (1 - feel.step * (1 - feel.hurt * 0.6)) * (0.009 + feel.hurt * 0.013) : 0;
  // Going down into a crouch, or up from it, lands softly in the knees.
  if (feel.low !== undefined && feel.low !== crouching) feel.sink = crouching ? 0.115 : 0.065;
  feel.low = crouching;
  feel.sink = toward(feel.sink ?? 0, 0, dt, 9);
  const knees = { at: feel.dip, speed: feel.dipSpeed ?? 0 };
  spring(knees, feel.sink, dt, 18); // they give from rest, not with a kick
  Object.assign(feel, { dip: knees.at, dipSpeed: knees.speed });
  feel.x = Math.sin(phase / 2) * 0.026 * size;
  // Lowest as a foot lands, round over the top: the corner at the bottom is rounded off, so that the eyes never jolt.
  const lift = Math.sqrt(Math.sin(phase / 2) ** 2 + 0.03);
  feel.y = (lift - 0.66) * 0.05 * size + Math.sin(feel.lung) * breath - (bob ? feel.dip : 0);
  feel.roll = toward(feel.roll, -strafe * 0.02, dt, 7);
  const lean = Math.sin(phase / 2) * 0.0042 * size;

  // Hands: they stay behind when you turn, and catch up.
  const turned = feel.yaw === null ? 0 : Math.atan2(Math.sin(yaw - feel.yaw), Math.cos(yaw - feel.yaw));
  const raised = feel.yaw === null ? 0 : pitch - feel.pitch;
  feel.yaw = yaw;
  feel.pitch = pitch;
  const quick = Math.max(dt, 0.004);
  const across = weigh(feel.handX, feel.handVX, clamp((turned / quick) * 0.011, 0.045), dt);
  const along = weigh(feel.handY, feel.handVY, clamp((-raised / quick) * 0.009, 0.03), dt);
  Object.assign(feel, { handX: across.at, handVX: across.speed, handY: along.at, handVY: along.speed });
  return { x: feel.x, y: feel.y, roll: feel.roll + lean, handX: feel.handX + Math.sin(phase / 2) * 0.012 * size, handY: feel.handY - (lift - 0.17) * 0.016 * size + Math.sin(time * 1.5 - 0.5) * 0.004 };
}
