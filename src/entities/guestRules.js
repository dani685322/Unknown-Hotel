// How the Porter, Linen and the Sitter think. Pure rules, one step at a time, so that they can be tested without a hotel.
//
// Each of them breaks a habit that the others teach:
//   the Porter  collects whatever keeps still, and looks into wardrobes: keep walking and get round him
//   Linen       crawls over the ceiling toward any light in a hand: put yours out until she has passed
//   the Sitter  only moves while nobody looks at her: keep your eyes on her and walk backwards to the door

export const PORTER = {
  walk: 2.3, rush: 6.5, reach: 1.35, sees: 14, damage: 45,
  patience: 1.3, // seconds of standing still before he notices
  noticeSeconds: 1.1, forgives: 0.8, // move within this time and he thinks no more of it
  chaseSeconds: 3.4, shakenOff: 1.5, // seconds of running that make him give up
};

/** One step of the Porter. `state` is changed in place. Returns his speed. */
export function porterStep(state, dt, { playerSpeed, hiding, distance, here }) {
  state.mode ??= 'walk';
  state.time = (state.time ?? 0) + dt;
  const moving = !hiding && playerSpeed > 0.6;
  const change = (mode) => { state.mode = mode; state.time = 0; };
  if (state.mode === 'walk') {
    const luggage = here && !moving && distance < PORTER.sees && !state.done;
    state.still = luggage ? (state.still ?? 0) + dt : Math.max(0, (state.still ?? 0) - dt * 2);
    if (state.still > PORTER.patience) { change('notice'); state.running = 0; }
    return state.mode === 'walk' ? PORTER.walk : 0;
  }
  if (state.mode === 'notice') {
    if (moving && playerSpeed > 2 && state.time < PORTER.forgives) state.calm = true;
    if (state.time >= PORTER.noticeSeconds) { change(state.calm ? 'walk' : 'rush'); state.calm = false; state.still = 0; }
    return state.mode === 'rush' ? PORTER.rush : 0;
  }
  if (moving && playerSpeed > 2) state.running = (state.running ?? 0) + dt;
  if (state.running > PORTER.shakenOff || state.time > PORTER.chaseSeconds) { change('walk'); state.still = 0; return PORTER.walk; }
  return PORTER.rush;
}

export const LINEN = { crawl: 2.2, sees: 9, patience: 1.0, listenSeconds: 0.9, dropSeconds: 0.55, width: 2.3, damage: 40 };

/** One step of Linen. Returns her speed; `state.mode` becomes 'drop' when she lets go of the ceiling. */
export function linenStep(state, dt, { lit, hiding, distance }) {
  state.mode ??= 'crawl';
  state.time = (state.time ?? 0) + dt;
  const change = (mode) => { state.mode = mode; state.time = 0; };
  const drawn = lit && !hiding && distance < LINEN.sees && !state.done;
  if (state.mode === 'crawl') {
    state.drawn = drawn ? (state.drawn ?? 0) + dt : Math.max(0, (state.drawn ?? 0) - dt * 2);
    if (state.drawn > LINEN.patience) change('listen');
    // She comes over the light faster than she crawls past the dark.
    return state.mode === 'crawl' ? LINEN.crawl * (state.drawn > 0.2 ? 1.5 : 1) : 0;
  }
  if (state.mode === 'listen') {
    if (!drawn) { change('crawl'); state.drawn = 0; return LINEN.crawl; }
    if (state.time >= LINEN.listenSeconds) change('drop');
    return 0;
  }
  if (state.time >= LINEN.dropSeconds) { change('crawl'); state.done = true; }
  return 0;
}

export const SITTER = { speed: 4.4, reach: 1.35, wakes: 1.6, blink: 0.12, damage: 70 };

/** Whether somebody looking along `look` (length 1, seen from above) has her before their eyes. */
export function inSight(eyes, look, at, reachOfEye = 0.64) {
  const dx = at.x - eyes.x;
  const dz = at.z - eyes.z;
  const away = Math.hypot(dx, dz) || 1;
  const flat = Math.hypot(look.x, look.z) || 1;
  return (dx * look.x + dz * look.z) / (away * flat) > reachOfEye;
}

/** One step of the Sitter. Returns her speed: nothing while she is looked at, and only after a blink when she is not. */
export function sitterStep(state, dt, { seen }) {
  state.time = (state.time ?? 0) + dt;
  if (state.time < SITTER.wakes) return 0;
  state.unseen = seen ? 0 : (state.unseen ?? 0) + dt;
  return state.unseen > SITTER.blink ? SITTER.speed : 0;
}

/** Which of her still poses fits a distance. The last one is for when you turn round and she is there. */
export const sitterPose = (distance) => (distance > 11 ? 'pose_1' : distance > 6.5 ? 'pose_2' : distance > 2.8 ? 'pose_3' : 'pose_4');
