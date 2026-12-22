// The rules of the Concierge, who lives in the Long Corridor. Pure numbers, so that tests can walk through it many times.
// He stands between you and the exit, or between you and the entrance, and comes for you. Walk away from him.
// When his bell rings twice he is on the other side, and you have to turn round. After a few turns he bows and lets you pass.
export const CONCIERGE = {
  starts: 24, // metres into the corridor before he shows himself: room enough to walk back from him, however quick you are
  apart: 13, // how far from you he appears
  room: 9, // and how much room he needs for it at either end
  speed: 4.6,
  playerSpeed: 5.2, // the mist lets nobody run
  ahead: [2.5, 3.2], // seconds he stays between you and the exit
  behind: [4.6, 5.6], // seconds he follows you toward it
  turns: 6,
  reach: 1.35,
  damage: 45,
  mercy: 0.75, // seconds after a turn in which he cannot touch you
  rests: 2.6, // seconds until he is back after he has touched you, or lost you at the entrance
  bows: 2.2,
};

/**
 * One step. `state` is changed in place; `depth` is how far the player stands in the corridor, `length` how long it is, `roll` gives 0 to 1.
 * state.mode: 'waiting' (not there), 'ahead', 'behind', 'bowing', 'gone'. state.at: his own depth.
 * Returns what has just happened: null, 'appears', 'turns', 'touches', 'loses', 'bows' or 'leaves'.
 */
export function conciergeStep(state, dt, { depth, length, hiding = false, roll = Math.random }) {
  state.mode ??= 'waiting';
  state.turned ??= 0;
  state.rest = Math.max(0, (state.rest ?? 0) - dt);
  state.time = (state.time ?? 0) + dt;
  const between = ([low, high]) => low + roll() * (high - low);
  const come = (mode) => {
    state.mode = mode;
    state.time = 0;
    state.stays = between(CONCIERGE[mode]);
    state.at = mode === 'ahead' ? Math.min(length - 1, depth + CONCIERGE.apart) : Math.max(0.6, depth - CONCIERGE.apart);
  };
  const go = (rest) => { state.mode = 'waiting'; state.rest = rest; state.time = 0; };
  if (state.mode === 'gone') return null;
  if (state.mode === 'bowing') {
    if (state.time < CONCIERGE.bows) return null;
    state.mode = 'gone';
    return 'leaves';
  }
  if (state.mode === 'waiting') {
    // Not at the very end either: whoever is that far has made it.
    if (state.rest > 0 || depth < CONCIERGE.starts || depth > length - CONCIERGE.room || hiding) return null;
    come('ahead');
    return 'appears';
  }
  const way = Math.sign(depth - state.at) || 1;
  state.at += way * Math.min(CONCIERGE.speed * dt, Math.abs(depth - state.at));
  if (Math.abs(depth - state.at) < CONCIERGE.reach && state.time > CONCIERGE.mercy) {
    go(CONCIERGE.rests);
    return 'touches';
  }
  if (state.mode === 'ahead' && depth < 4) { go(CONCIERGE.rests); return 'loses'; } // nobody is pushed out of the door
  if (state.time < state.stays) return null;
  if (state.mode === 'ahead' && depth < CONCIERGE.room) { go(CONCIERGE.rests); return 'loses'; } // no room for him behind you
  state.turned += 1;
  if (state.mode === 'behind' && (state.turned >= CONCIERGE.turns || depth > length - CONCIERGE.room)) {
    state.mode = 'bowing';
    state.time = 0;
    return 'bows';
  }
  come(state.mode === 'ahead' ? 'behind' : 'ahead');
  return 'turns';
}
