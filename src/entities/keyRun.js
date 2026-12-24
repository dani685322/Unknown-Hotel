// The Key Run, which players know as the Run Chase: Doors 040 to 048. Brass keys stick in the wallpaper and turn as you pass; at Door 045 they
// tear out and build the Turnkey behind you, and he runs after you to the Key Office. Each player's game runs their own. Pure rules; the scene,
// the sounds and the ending are in keyRunMethods.js.
import { measureRoute } from './chase.js';

export const KEY_RUN = {
  from: 40, wakes: 45, last: 48, office: 49, // door numbers
  gathers: 3.2, rolls: 3.6, // seconds: the keys build him up, then he sets off
  behind: 11, // metres behind you where he gathers
  speed: 0.9 * 8.8, // metres per second: nine tenths of your sprint, as the owner asked
  reach: 1.5, across: 5.5, damage: 100, sent: 12, // `across`: to the side of his way he still has you; your sign throws him back `sent` metres
};

/** The rooms of the run, on the Hotel's floor: corridors where the keys turn, long bare halls, and the Key Office. Null for every other room. */
export function keyRunRoom(roomNum) {
  if (roomNum >= KEY_RUN.from && roomNum < KEY_RUN.wakes) return { roomType: 'standard', subtitle: 'Hotel Corridor', width: 10.5, length: 22.75, height: 4.8, variation: 'corridor', floor: 'carpet' };
  if (roomNum >= KEY_RUN.wakes && roomNum <= KEY_RUN.last) return { roomType: 'keyrun', subtitle: 'The Run Chase', width: 10.5, length: 32.5, height: 4.8, variation: 'corridor', floor: 'carpet' };
  if (roomNum === KEY_RUN.office) return { roomType: 'keyoffice', subtitle: 'The Key Office', width: 24, length: 26, height: 8, variation: 'straight', floor: 'wood' };
  return null;
}

/** Luggage piled across the long halls, to be got round: { z, side, minX, maxX } in room metres, from the wall on `side` to a metre past the middle. */
export const barricades = (length, width = 10.5) => [0.33, 0.7].map((share, i) => {
  const side = i ? 1 : -1;
  return { z: -length * share, side, minX: Math.min((side * width) / 2, -side), maxX: Math.max((side * width) / 2, -side) };
});

/**
 * The way through the run in the building's metres, weaving round the luggage: halls = [{ originZ, length, width }] of Doors 045 to 048.
 * A route as measureRoute gives it, with `doors`: how far along each doorway on the way is, the last one into the Key Office.
 */
export function keyRunRoute(halls) {
  const points = [{ x: 0, z: halls[0].originZ }];
  const doorways = [];
  for (const { originZ, length, width } of halls) {
    for (const { z, side } of barricades(length, width)) {
      const lane = (-side * (width / 2 + 1)) / 2; // the middle of the gap beside the pile
      points.push({ x: lane, z: originZ + z + 1.8 }, { x: lane, z: originZ + z - 1.8 });
    }
    points.push({ x: 0, z: originZ - length });
    doorways.push(points.length - 1);
  }
  points.push({ x: 0, z: halls.at(-1).originZ - halls.at(-1).length - 1.5 });
  const route = measureRoute(points);
  return { ...route, doors: doorways.map((i) => route.marks[i].along) };
}

export const createKeyRun = () => ({ phase: 'sleeps', time: 0, along: 0, hold: 0, caught: false, back: false });
export const isRunning = (run) => run?.phase === 'gathers' || run?.phase === 'rolls' || run?.phase === 'rattles';

/** The keys begin to gather, `startAlong` metres along the way. True only when it was asleep. */
export function wakeKeyRun(run, startAlong) {
  if (run.phase !== 'sleeps') return false;
  Object.assign(run, createKeyRun(), { phase: 'gathers', along: Math.max(0, startAlong) });
  return true;
}

/**
 * Counts on for `me` = { along, away, out, through }, and tells what has happened: 'rolls', 'rattles', 'opens', 'catches', 'ends'.
 * `away` is how far you stand from him in a straight line: whoever has slipped past him is not caught from across the hotel.
 * He never goes through the last doorway before you do: he waits at it until you are through, or he has you.
 */
export function stepKeyRun(run, route, dt, me) {
  if (!isRunning(run) || !(dt > 0)) return [];
  const events = [];
  run.time += dt;
  if (run.phase === 'gathers') {
    if (run.time < KEY_RUN.rolls) return events;
    run.phase = 'rolls';
    events.push('rolls');
  }
  if (me.through) { run.phase = 'ends'; events.push('ends'); return events; }
  if (run.phase === 'rattles') { // your sign has him straining for a moment
    run.hold -= dt;
    if (run.hold <= 0) { run.phase = 'rolls'; events.push('opens'); }
  } else { // he comes after you, back the way he came if you have slipped past him, and stands where you are
    run.back = me.along < run.along - KEY_RUN.reach || (run.back && me.along < run.along);
    const step = KEY_RUN.speed * dt;
    if (run.back) run.along = Math.max(me.along, run.along - step);
    else if (me.along > run.along + KEY_RUN.reach) run.along = Math.min(run.along + step, route.doors.at(-1) - 0.5, route.total);
  }
  const level = Math.abs(me.along - run.along) <= KEY_RUN.reach && (me.away ?? 0) <= KEY_RUN.across;
  if (!me.out && !run.caught && level) { run.caught = true; events.push('catches'); }
  return events;
}

/** Your own sign has thrown it back. */
export function throwBackKeyRun(run) {
  Object.assign(run, { phase: 'rattles', hold: 1.2, along: Math.max(0, run.along - KEY_RUN.sent), caught: false });
}
