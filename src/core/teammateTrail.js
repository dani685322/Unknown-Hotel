// Another player is heard from about fifteen times a second, never quite on the beat. Their avatar is shown a tenth of
// a second late and moves between the last words we had, instead of chasing the newest one. Pure, so it can be tested.

const SNAP_METRES = 8; // further than this is a teleport, not a walk
const AHEAD_MS = 110; // with the next word overdue, they carry on for this long and then wait
const LEAST_MS = 90;
const MOST_MS = 280;
const EASE = 0.05; // how fast the delay may change: a twentieth faster or slower than life is not seen
const clamp = (value, low, high) => Math.max(low, Math.min(high, value));

export const createTrail = () => ({ words: [], told: null, offset: 0, gap: 67, jitter: 0, shift: null, now: null, heard: null });

/**
 * Writes down where they were. `here` is our clock when the word arrived (ms) and `sent` their clock when it left, if
 * they told: their beat is even, the network's is not.
 */
export function noteTrail(trail, { x, z, yaw }, here, sent) {
  const told = Number.isFinite(sent);
  if (told !== trail.told) Object.assign(trail, { told, offset: 0, jitter: 0, shift: null, words: [] });
  const last = trail.words.at(-1);
  let time = sent;
  if (told) {
    const lag = here - sent; // the two clocks and the way between them
    if (!last || lag < trail.offset || lag - trail.offset > 2000) trail.offset = lag; // the quickest word sets it
    else trail.offset += Math.min(0.5, lag - trail.offset); // and it creeps up, for clocks that drift
    trail.jitter = Math.max(lag - trail.offset, trail.jitter * 0.97);
  } else {
    // Nothing told: keep a steady beat of our own and lean it gently toward when the words really come.
    const due = last ? last.time + trail.gap : here;
    time = !last || Math.abs(here - due) > 300 ? here : due + (here - due) * 0.12;
    if (last) trail.jitter = Math.max(here - time, trail.jitter * 0.97);
  }
  if (last && Math.hypot(x - last.x, z - last.z) > SNAP_METRES) trail.words.length = 0;
  else if (last) {
    time = Math.max(time, last.time + 1);
    const between = told ? time - last.time : here - trail.here; // the beat as it really is
    trail.gap += (Math.min(250, between) - trail.gap) * 0.1;
  }
  trail.here = here;
  trail.words.push({ time, x, z, yaw });
  if (trail.words.length > 40) trail.words.shift();
}

/** Where to show them now: { x, z, yaw }, or null when nothing has been heard. */
export function sampleTrail(trail, now) {
  const { words } = trail;
  if (!words.length) return null;
  const want = trail.offset + clamp(trail.gap + trail.jitter + 20, LEAST_MS, MOST_MS);
  const passed = trail.now === null ? 0 : Math.max(0, now - trail.now);
  trail.now = now;
  // The delay changes slowly: a sudden change would show as a hurry or a halt.
  trail.shift = trail.shift === null || Math.abs(want - trail.shift) > 500 ? want : trail.shift + clamp(want - trail.shift, -passed * EASE, passed * EASE);
  const time = now - trail.shift;
  while (words.length > 2 && words[1].time <= time) words.shift();
  const [a, b] = words;
  if (!b || time <= a.time) return { x: a.x, z: a.z, yaw: a.yaw };
  const start = Math.max(a.time, b.time - 400); // after a silence, do not creep the whole of it
  const part = Math.max(0, (Math.min(time, b.time + AHEAD_MS) - start) / (b.time - start));
  const turn = Math.atan2(Math.sin(b.yaw - a.yaw), Math.cos(b.yaw - a.yaw));
  return { x: a.x + (b.x - a.x) * part, z: a.z + (b.z - a.z) * part, yaw: a.yaw + turn * Math.min(1, part) };
}

/**
 * One frame for one avatar. `targetPos` and `targetYaw` are the newest word, `heard` says when it came
 * ({ here, sent }). `jump` shows the newest at once: they were out of sight, or are far away.
 */
export function followTeammate(avatar, now, jump = false) {
  const trail = (avatar.trail ??= createTrail());
  const newest = { x: avatar.targetPos.x, z: avatar.targetPos.z, yaw: avatar.targetYaw };
  const { heard } = avatar;
  const last = trail.words.at(-1);
  if (heard) {
    if (heard !== trail.heard) {
      trail.heard = heard;
      noteTrail(trail, newest, heard.here, heard.sent);
    }
  } else if (!last || last.x !== newest.x || last.z !== newest.z || last.yaw !== newest.yaw) {
    noteTrail(trail, newest, now); // moved without a word over the network: the practice buddy
  }
  if (!jump) return sampleTrail(trail, now) ?? newest;
  trail.words.splice(0, trail.words.length - 1);
  return newest;
}
