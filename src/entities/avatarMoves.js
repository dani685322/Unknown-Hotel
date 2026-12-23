// Which clip another player's avatar plays. Pure, so it can be tested without a browser.
const GREETING = /^\s*\/?(?:hi+|hey+|hello+|hiya|howdy|yo+|wave)(?![\p{L}\p{N}])/iu;

export const isGreeting = (text) => GREETING.test(String(text ?? ''));

/** Clips that play once, and how long they take in seconds. */
export const AVATAR_ACTIONS = { use: 0.6, wave: 1.35, beckon: 1.4, point: 1.3, shush: 1.5, cheer: 1.5, dance: 3.2, help: 2.6, getup: 1.2 };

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
