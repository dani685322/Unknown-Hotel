// What the hunter of the last room (the Butler in the hotel, the Stoker below) makes of what it hears, and how its feet land.
// Pure rules: no page and no Three.js. Places are { x, z } in world metres.

/** Everything the big ones do is at three quarters of the pace they once had, here and in the rooms where they carry (core/errandRooms.js). */
export const PACE = 0.75;
/** Metres a second: on its round, after somebody's feet, and after a loud noise such as the main lever. */
export const HUNTER_SPEED = { round: 3.4 * PACE, steps: 6.4 * PACE, noise: 5.6 * PACE };
/** How long it stands where it last heard something. */
export const LISTEN_SECONDS = 3;
const WALKS = 1; // metres a second: slower than this a teammate's figure is only settling

/** Whether somebody's feet can be heard. */
export const feetHeard = ({ moving, crouching = false, hiding = false, down = false }) => Boolean(moving && !crouching && !hiding && !down);

/** Where the other players of this room are walking. `mates` are their avatars; `bot` is the AI helper, who makes no sound. */
export const mateSteps = (mates, room, bot) => [...mates]
  .filter((mate) => mate.id !== bot && mate.roomNum === room && !(mate.silentUntil > performance.now()) && feetHeard({ moving: mate.speed > WALKS, crouching: mate.crouching, hiding: mate.hiding, down: mate.hp <= 0 }))
  .map((mate) => ({ x: mate.group.position.x, z: mate.group.position.z }));

/**
 * Whether a place lies on the floor of `room` ({ origin, width, length }): only steps in its own room reach the hunter. Somebody in an earlier room,
 * such as a player the Night Lamp has woken a few doors back, is not heard, so it never walks out through the walls after them.
 */
export const inRoom = (room, { x, z }) => Boolean(room) && Math.abs(x - (room.origin.x ?? 0)) <= room.width / 2 && z <= room.origin.z && z >= room.origin.z - room.length;

/** Of several people walking at once the nearest is the loudest. */
export const loudest = (from, places) => places.reduce((best, place) => (Math.hypot(place.x - from.x, place.z - from.z) < Math.hypot(best.x - from.x, best.z - from.z) ? place : best));

/** A new sound takes the place of whatever it was after. `kind` is 'steps' or 'noise'. */
export const hearAt = (place, kind = 'steps') => ({ x: place.x, z: place.z, kind, there: false, listened: 0 });

/** Metres between two of its footfalls: a longer stride the faster it goes (about 1.6 steps a second on its round, 2.3 when it hunts). */
export const strideAt = (speed) => 0.9 + 0.25 * speed;
/** How near its footfalls shake your view, and how hard they do it right beside you. */
export const STEP_SHAKE = { reach: 12, strongest: 0.09 };
/** The jolt one footfall gives your view at `distance` metres (on the floor): none beyond reach, more the closer it is. */
export const stepJolt = (distance) => (distance >= STEP_SHAKE.reach ? 0 : STEP_SHAKE.strongest * (1 - Math.max(0, distance) / STEP_SHAKE.reach) ** 1.5);
/** Moves its step clock on by `moved` metres at `speed`. A foot lands each time a whole stride has been walked. */
export function stepOn(clock, moved, speed) {
  const walked = clock + moved;
  const stride = strideAt(speed);
  return walked >= stride ? { clock: walked % stride, landed: true } : { clock: walked, landed: false };
}

/** One moment of standing where the sound was. Returns what it still remembers, or null when it has listened long enough. */
export function listenOn(heard, dt) {
  const listened = heard.listened + dt;
  return listened >= LISTEN_SECONDS - 1e-6 ? null : { ...heard, listened };
}
