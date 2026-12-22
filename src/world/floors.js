// The two floors of the game: the hotel (Doors 0 to 100) and the Cellars under it (Doors 101 to 200).
// A run's seed says which floor it is on, so everything that is worked out from the seed knows it without being told. Pure.

/** Seeds from here on belong to the Cellars. The random numbers only look at the part below, so every hotel seed has a cellar of its own. */
export const CELLAR_SEED = 2 ** 32;
export const FLOORS = {
  1: { name: 'The Hotel', doors: 'Doors 1 to 100', last: 100 },
  2: { name: 'The Cellars', doors: 'Doors 101 to 200', last: 200 },
};

export const floorOfRun = (seed) => (Number(seed) >= CELLAR_SEED ? 2 : 1);
export const seedForFloor = (seed, floor) => (Math.trunc(seed) % CELLAR_SEED) + (Number(floor) === 2 ? CELLAR_SEED : 0);
export const readFloor = (value) => (Number(value) === 2 ? 2 : 1);

/** Rooms are counted from 0 to 100 on either floor. This is the number on the door. */
export const doorNumber = (room, seed) => Number(room) + (floorOfRun(seed) - 1) * 100;
export const doorName = (room, seed) => String(doorNumber(room, seed)).padStart(3, '0');

/** The landmarks keep their place and their rules on both floors, but down there they are other rooms. */
const SCENES = { 1: { reception: 'lobby' }, 2: { reception: 'lowerlobby', seek: 'railway', library: 'boilerhouse', finale: 'winder' } };
export const sceneOf = (roomType, seed) => SCENES[floorOfRun(seed)][roomType] ?? roomType;
/** Who plays which part. */
const CELLAR_CAST = { rush: 'clatter', figure: 'stoker' };
export const castOf = (kind, seed) => (floorOfRun(seed) === 2 ? CELLAR_CAST[kind] : null) ?? kind;
