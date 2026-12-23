// Which clip another player's avatar plays. Pure, so it can be tested without a browser.
const GREETING = /^\s*\/?(?:hi+|hey+|hello+|hiya|howdy|yo+|wave)(?![\p{L}\p{N}])/iu;

export const isGreeting = (text) => GREETING.test(String(text ?? ''));

/** Clips that play once, and how long they take in seconds. */
export const AVATAR_ACTIONS = { use: 0.6, wave: 1.35, beckon: 1.4, point: 1.3, shush: 1.5, cheer: 1.5, dance: 3.2, help: 2.6, getup: 1.2, search: 1.4, pickup: 0.6 };

// ---------------------------------------------------------------- a teammate and a wardrobe
/**
 * The clips closet_in and closet_out stay where they are and the game carries the figure (blender/explorer_gestures.py):
 * backwards into the wardrobe, and forwards out of it. Metres from the middle of the wardrobe: `from` where the figure
 * stands before its closed doors, `far` how far it is carried; `floor` is how high the floor inside lies.
 */
export const WARDROBE = { from: 0.89, far: 0.8, floor: 0.37, in: 0.9, out: 0.8, ajar: 0.19 };
const part = (time, start, end) => { const t = Math.max(0, Math.min(1, (time - start) / (end - start))); return t * t * (3 - 2 * t); };

/**
 * Where a teammate is while they climb in ('in'), hide ('inside') or climb out ('out'), `time` seconds into it: `ahead` of
 * the middle of the wardrobe, `up` above the floor, how far the doors stand open (0 to 1, as for the player who hides,
 * who keeps them ajar), and whether the clip is over.
 */
export function wardrobeStep(phase, time) {
  const { from, far, floor, ajar } = WARDROBE;
  if (phase === 'in') {
    const doors = part(time, 0.14, 0.34) * (1 - part(time, 0.66, 0.88) * (1 - ajar));
    return { ahead: from - far * part(time, 0.28, 0.66), up: floor * part(time, 0.36, 0.62), doors, done: time >= WARDROBE.in };
  }
  if (phase === 'out') {
    const doors = (ajar + part(time, 0.06, 0.28) * (1 - ajar)) * (1 - part(time, 0.58, 0.8));
    return { ahead: from - far + far * part(time, 0.24, 0.62), up: floor * (1 - part(time, 0.3, 0.56)), doors, done: time >= WARDROBE.out };
  }
  return { ahead: from - far, up: floor, doors: ajar, done: false };
}

/** Someone who is still slowing down gets a moment to come to rest before the clip is given up. */
export const startAction = (clip) => Object.hasOwn(AVATAR_ACTIONS, clip) && ({ clip, left: AVATAR_ACTIONS[clip], wait: 0.4, started: false });

/** Moves a one-shot clip on. Returns it while it lasts, or null: walking off cancels it. */
export function stepAction(action, speed, dt) {
  if (!action) return null;
  if (speed >= 0.5) return !action.started && action.wait > dt ? { ...action, wait: action.wait - dt } : null;
  return action.left > dt ? { ...action, started: true, left: action.left - dt } : null;
}

/** The clip that repeats for as long as nothing else happens. */
export function avatarLoop({ speed, crouching, scared, was }) {
  // `was` is the clip playing now: it is held a little past its limit, so a speed on the edge does not flicker.
  if (speed < (['walk', 'run', 'sneak'].includes(was) ? 0.3 : 0.5)) return crouching ? 'crouch' : scared ? 'scared' : 'idle';
  return crouching ? 'sneak' : speed < (was === 'run' ? 3.4 : 3.8) ? 'walk' : 'run';
}
