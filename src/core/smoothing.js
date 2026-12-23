// The weight of things that move: walking, eyes, doors, drawers, a fall. Pure numbers, so that they can be tested.
// Everything is worked out from the time that has passed, so 30, 60 and 144 frames a second give the same movement.

const clamp01 = (value) => Math.max(0, Math.min(1, value));
const TAU = Math.PI * 2;

/** The share of the way to cover in one frame, for something that closes in on a goal. Use instead of `dt * pace`. */
export const share = (dt, pace) => 1 - Math.exp(-dt * pace);
export const approach = (from, to, dt, pace) => from + (to - from) * share(dt, pace);

/**
 * A weight on a spring: it starts from rest and slows down before it arrives. `weight` is { at, speed }.
 * `damping` 1 never overshoots, less than 1 swings past a little.
 */
export function spring(weight, to, dt, stiffness, damping = 1) {
  const x = weight.at - to;
  const v = weight.speed;
  const w = stiffness;
  if (damping >= 1) {
    const fade = Math.exp(-w * dt);
    const b = v + w * x;
    weight.at = to + (x + b * dt) * fade;
    weight.speed = (v - w * b * dt) * fade;
  } else {
    const turn = w * Math.sqrt(1 - damping * damping);
    const fade = Math.exp(-damping * w * dt);
    const cos = Math.cos(turn * dt);
    const sin = Math.sin(turn * dt);
    weight.at = to + fade * (x * cos + ((v + damping * w * x) / turn) * sin);
    weight.speed = fade * (v * cos - ((damping * w * v + w * w * x) / turn) * sin);
  }
  return weight.at;
}

/** A spring for a value that other code may set outright, such as the height of the eyes: then it starts again from rest. */
export function settle(memory, current, to, dt, stiffness) {
  if (memory.at !== current) Object.assign(memory, { at: current, speed: 0 });
  spring(memory, to, dt, stiffness);
  if (Math.abs(memory.at - to) < 1e-4 && Math.abs(memory.speed) < 2e-3) Object.assign(memory, { at: to, speed: 0 });
  return memory.at;
}

// ---------------------------------------------------------------- walking
/** How fast the speed you ask for is reached and given up: about a tenth of a second either way. */
export const WALK_UP = 15;
export const WALK_DOWN = 20;

/** One frame of walking with weight. `velocity` { x, z } is in metres per second and is written. Returns the way walked. */
export function glide(velocity, wantX, wantZ, dt) {
  const pace = Math.hypot(wantX, wantZ) < Math.hypot(velocity.x, velocity.z) - 0.01 ? WALK_DOWN : WALK_UP;
  const left = Math.exp(-pace * dt);
  const covered = (1 - left) / pace;
  const step = { x: wantX * dt + (velocity.x - wantX) * covered, z: wantZ * dt + (velocity.z - wantZ) * covered };
  velocity.x = wantX + (velocity.x - wantX) * left;
  velocity.z = wantZ + (velocity.z - wantZ) * left;
  if (!wantX && !wantZ && Math.hypot(velocity.x, velocity.z) < 0.08) velocity.x = velocity.z = 0;
  return step;
}

/** The eyes are lowest, and a foot is heard, each time the step phase passes a whole turn. */
export const footfalls = (before, after) => Math.floor(after / TAU) > Math.floor(before / TAU);
/** Just short of the next footfall: whoever sets off from standing hears the first step at once. */
export const firstStep = (phase) => Math.ceil(phase / TAU) * TAU - 1.6;

// ---------------------------------------------------------------- things that are pushed and pulled
export const DOOR_SECONDS = 0.75;
export const GATE_SECONDS = 0.8;

/** How far a heavy door has swung: it gets going, runs, and knocks against its stop once. 0 shut, 1 open. */
export function doorSwing(seconds) {
  if (seconds >= DOOR_SECONDS) return 1;
  const door = { at: 0, speed: 0 };
  spring(door, 1, Math.max(0, seconds), 12, 0.78);
  return door.at > 1 ? 2 - door.at : door.at;
}

/** A drawer on its runners: `drawer.slide` moves toward `to`, with a soft knock at the stop. Returns true at rest. */
export function slideDrawer(drawer, to, dt) {
  const weight = { at: drawer.slide, speed: drawer.speed ?? 0 };
  spring(weight, to, dt, 22, 0.82);
  if (to === 0 && weight.at < 0) Object.assign(weight, { at: -weight.at * 0.3, speed: -weight.speed * 0.3 });
  const rest = Math.abs(weight.at - to) < 0.002 && Math.abs(weight.speed) < 0.03;
  drawer.slide = rest ? to : weight.at;
  drawer.speed = rest ? 0 : weight.speed;
  return rest;
}

// ---------------------------------------------------------------- the body
/** Falling to the floor, 0 on your feet and 1 lying: it gathers speed, hits, and bounces once or twice. */
export function fallen(seconds) {
  const FALL = 0.45;
  if (seconds < FALL) return (seconds / FALL) ** 2;
  const after = seconds - FALL;
  return 1 - Math.abs(Math.sin(after * 14)) * 0.09 * Math.exp(-after * 7);
}

/** Climbing over the sill of a wardrobe: up a little, then down on your feet. In metres, over 0 to 1 of the climb. */
export function stepOver(part) {
  const t = clamp01(part);
  const bump = (from, length) => (t > from && t < from + length ? Math.sin(((t - from) / length) * Math.PI) ** 2 : 0);
  return bump(0.15, 0.5) * 0.045 - bump(0.55, 0.45) * 0.06;
}

/** A tremor that rolls instead of jumping about, the same at every frame rate. Stays within half of `amount`. */
export const tremor = (time, amount) => ({
  x: (Math.sin(time * 47) + Math.sin(time * 71 + 2.1)) * 0.25 * amount,
  y: (Math.sin(time * 59 + 1.3) + Math.sin(time * 83)) * 0.25 * amount,
});
