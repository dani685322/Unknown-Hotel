// The lever board in the fuse box behind Door 100, as pure rules: which lever is up, what a look or a tap meets,
// the pace of the box's opening and how its heavy door swings. No page and no Three.js needed.

export const LEVERS = 4;
/** Where things sit, in the fuse box's own metres: across from its middle, up from its foot. */
export const LAYOUT = { spacing: 0.24, hinge: 0.725, lamp: 0.9, bar: 0.5 };
/** Seconds: the latch before a shut door moves, the door's lead before the first fuse, from one fuse to the next, a fuse's way
 *  into its clips, the pause before the shutter goes, its way up, one lever's swing, and how long a box short of fuses stays open. */
export const PACE = { latch: 0.35, door: 1.15, fuse: 0.4, slide: 0.18, pause: 0.35, shutter: 0.8, flick: 0.24, shut: 1.8 };

export const leverX = (index) => (index - (LEVERS - 1) / 2) * LAYOUT.spacing;
export const makeLevers = () => Array(LEVERS).fill(false);
export const isLever = (index) => Number.isInteger(index) && index >= 0 && index < LEVERS;

/** Flicks one lever up. Returns whether anything changed: a lever that is up stays up. */
export function flickLever(up, index) {
  if (!isLever(index) || up[index]) return false;
  up[index] = true;
  return true;
}
/** The main lever comes free only when all four are up. */
export const mainFree = (up) => up.length === LEVERS && up.every(Boolean);
/** What another player says is up. Anything that is not clearly up counts as down. */
export const readLevers = (list) => Array.from({ length: LEVERS }, (_, i) => Array.isArray(list) && list[i] === true);

/** The lever a number key stands for (1 to 4, also on the number pad), or null. */
export function leverOfKey(code) {
  const found = /^(?:Digit|Numpad)([1-4])$/.exec(code);
  return found ? Number(found[1]) - 1 : null;
}

/** What a look or a tap meets at this point of the box's front: a lever's number, 'main', or null. */
export function aimedAt(x, y) {
  if (y >= 0.6 && y <= 0.93) {
    const index = Array.from({ length: LEVERS }, (_, i) => i).find((i) => Math.abs(x - leverX(i)) <= 0.105);
    return index ?? null;
  }
  return y >= 0.34 && y < 0.6 && Math.abs(x) <= 0.21 ? 'main' : null;
}

/** When each of `count` fuses snaps into its clips, in seconds from now. An open door need not be waited for. */
export const fuseTimes = (count, doorOpen = false) => Array.from({ length: count }, (_, i) => (doorOpen ? 0.3 : PACE.latch + PACE.door) + i * PACE.fuse);

/**
 * One moment of the box's heavy door. `hinge` is { at, speed }, where 0 is shut and 1 is open; it starts slowly,
 * runs a little past the end and settles. Returns where it is now.
 */
export function swingDoor(hinge, open, dt) {
  // in small steps, so that one slow picture cannot throw the door off its hinge
  for (let left = Math.min(dt, 0.25); left > 1e-6; left -= 1 / 120) {
    const step = Math.min(left, 1 / 120);
    hinge.speed += (((open ? 1 : 0) - hinge.at) * 15 - hinge.speed * 5.2) * step;
    hinge.at += hinge.speed * step;
    if (hinge.at < 0) { hinge.at = 0; hinge.speed = 0; } // it bangs shut
  }
  return hinge.at;
}

/** How far a knife switch leans out from its jaws, in radians: it hangs down at 0 and stands in them at 1. */
export const knifeAngle = (pose) => { const t = Math.max(0, Math.min(1, pose)); return 2.6 * (1 - t * t * (3 - 2 * t)); };

/** How far back the eyes must be to see this much to each side and above and below, with a camera of `fov` degrees. */
export const fitDistance = (halfWidth, halfHeight, fov, aspect) => {
  const open = Math.tan((fov * Math.PI) / 360);
  return Math.max(halfHeight / open, halfWidth / (open * Math.max(0.1, aspect)));
};

const within = (value, limit) => Math.max(-limit, Math.min(limit, value));
/** Keeps the eyes on the board while the mouse or a finger looks about. */
export const holdLook = (yaw, pitch, ahead, side = 0.6, updown = 0.5) => ({
  yaw: ahead + within(Math.atan2(Math.sin(yaw - ahead), Math.cos(yaw - ahead)), side), pitch: within(pitch, updown),
});
