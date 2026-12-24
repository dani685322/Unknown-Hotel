// Every floor of the game in one table: how many rooms it has, what is painted on its doors, which rooms stand at fixed places.
// A run's seed says which floor it is on, so everything that is worked out from the seed knows it without being told. Pure.

/** Every floor has its own stretch of seeds. The random numbers only look at the part below, so a hotel seed has a cellar of its own. */
const STRETCH = 2 ** 32;
export const CELLAR_SEED = STRETCH;

/**
 * rooms: the last room, counted from 0. mark, digits, exit: how the doors are numbered.
 * fixed: the rooms that stand at the same place in every run. scenes, cast: rooms and residents that look different here but keep their rules.
 * halls: ordinary hallways with a shape of their own. deal: between which doors the other big rooms are handed out.
 * clockHours: how many hours of the night the doors are shared out between, so the hour of a door is floor(door x clockHours / rooms).
 * lamp: on a floor without a clock, how many doors lie between two places where the Night Lamp can wake you. starts or stretches: where the wallpaper changes.
 */
export const FLOORS = {
  1: {
    name: 'The Hotel', short: 'Hotel', doors: '100 doors, one night', rooms: 100, first: 0, mark: '', digits: 3, exit: '000', clockHours: 12,
    scenes: { reception: 'lobby' }, cast: {}, // Door 100 is the Power House with the fuse box ('finale'); the switchboard's lobby ('checkout') waits unused
    fixed: {
      0: { roomType: 'reception', subtitle: 'The Lobby', width: 24, length: 26, height: 8 },
      17: { roomType: 'courtyard', subtitle: 'The Rainy Courtyard', width: 30, length: 38, height: 14 },
      25: { roomType: 'lostproperty', subtitle: 'Lost Property', width: 16, length: 18, height: 5.2 },
      37: { roomType: 'dining', subtitle: 'Dinner Is Served', width: 24, length: 32, height: 7.5 },
      50: { roomType: 'library', subtitle: 'The Library', width: 34, length: 46, height: 11 },
      71: { roomType: 'seek', subtitle: 'The Long Way Round', width: 26, length: 64, height: 5.6 },
      85: { roomType: 'longhall', subtitle: 'The Long Corridor', width: 8, length: 66, height: 4.4 },
      100: { roomType: 'finale', subtitle: 'The Power House, Six in the Morning', width: 22, length: 28, height: 8 },
    },
    halls: { 1: ['corridor', 6], 2: ['narrow', 6], 70: ['corridor', 7] },
    deal: { first: 3, last: 98, rounds: 2, clear: [70, 40, 41, 42, 43, 44, 45, 46, 47, 48, 49] }, starts: [0, 17, 34, 50, 67, 84], // a wing is two hours: each one starts at the strike of an even hour
    saves: true, ending: 'morning', bonus: 100, words: {
      start: 'Enter the hotel', loading: 'Preparing the hotel…', welcome: 'Good evening. Please sign the guest book.',
      out: 'Checked out', by: 'At six in the morning', tip: 'The book has one name fewer. There is a laundry chute behind the desk, by the way. It goes down.',
    },
  },
  2: {
    name: 'The Cellars', short: 'Cellars', doors: '100 doors under the hotel', rooms: 100, first: 0, mark: 'C', digits: 2, exit: 'UP',
    scenes: { reception: 'lowerlobby', library: 'boilerhouse', finale: 'winder' }, cast: { rush: 'clatter', figure: 'stoker' },
    fixed: {
      0: { roomType: 'reception', subtitle: 'The Lower Reception', width: 24, length: 26, height: 6.6 },
      17: { roomType: 'lostproperty', subtitle: 'The Barrow', width: 16, length: 18, height: 5.2 },
      37: { roomType: 'railway', subtitle: 'The Luggage Railway', width: 26, length: 64, height: 5.6 },
      57: { roomType: 'lake', subtitle: 'The Underground Lake', width: 30, length: 38, height: 13 },
      77: { roomType: 'library', subtitle: 'The Boiler House', width: 34, length: 46, height: 11 },
      100: { roomType: 'finale', subtitle: 'The Winding House', width: 22, length: 28, height: 8 },
    },
    halls: { 1: ['corridor', 6], 2: ['narrow', 6] },
    deal: { first: 3, last: 97, rounds: 2, clear: [] }, lamp: 6, // the Night Lamp wakes you at every sixth door
    stretches: [{ from: 0, style: 'vaults', name: 'The Vaults' }, { from: 17, style: 'works', name: 'The Waterworks' }, { from: 37, style: 'luggage', name: 'The Luggage Tunnels' }, { from: 57, style: 'drowned', name: 'The Drowned Cellars' }, { from: 77, style: 'engine', name: 'The Engine Floor' }],
    saves: true, ending: 'morning', bonus: 100, words: {
      start: 'Down to the Cellars', loading: 'Somebody opens the laundry chute…', welcome: 'The laundry chute lets go of you. It does not go up again.',
      out: 'Back in the daylight', by: 'Up with the coal cage', tip: 'One hundred doors under the hotel. Down there they will tell each other about you for a long time.',
    },
  },
  3: {
    name: 'The Back Stairs', short: 'Back Stairs', doors: '36 doors, and ten coats behind you', rooms: 36, first: 0, mark: 'S', digits: 2, exit: 'OUT', scenes: {}, cast: {},
    fixed: {
      0: { roomType: 'backhall', subtitle: 'The Back Hall', width: 12, length: 14, height: 4.6 },
      36: { roomType: 'timeoffice', subtitle: 'The Time Office', width: 10, length: 10, height: 4 },
    },
    shapes: ['service', 'scullery', 'linenway', 'landing'],
    odds: [0.16, 0.26, 0.26], calm: 2, // dark, locked, two doors: each up to this number, but never behind the first two doors
    deal: { first: 5, last: 33, rounds: 1, clear: [] },
    stretches: [{ from: 0, style: 'emerald', name: "The Butler's Stair" }, { from: 12, style: 'amber', name: 'The Linen Stair' }, { from: 24, style: 'midnight', name: 'The Coal Stair' }],
    monsters: { only: ['rush', 'eyes', 'porter'], chance: 0.5, quiet: 8, longQuiet: 0, screech: 0.25 },
    race: true, saves: false, ending: 'clockout', bonus: 40, words: {
      start: 'Down the Back Stairs', loading: 'Somebody unlocks the back door…', welcome: 'Stamp your card, then keep walking. Coats fall in behind you, and every clock you wind sends a pair of them away.',
      out: 'You clocked out!', by: 'Out of the back door', tip: 'Thirty-six doors, and the shift is over. Behind the last one they are still knocking.',
    },
  },
};
/** Goes up with every release that changes a building or a rule. A page with another number would play another game with its party. */
export const BUILD = 1205;

export const floorOfRun = (seed) => Math.max(1, Math.floor((Number(seed) || 0) / STRETCH) + 1);
export const readFloor = (value) => (Object.hasOwn(FLOORS, Number(value)) ? Number(value) : 1);
export const seedForFloor = (seed, floor) => (Math.trunc(seed) % STRETCH) + (readFloor(floor) - 1) * STRETCH;
/** An older page may be sent a seed of a floor it has never heard of. */
export const floorIsKnown = (seed) => Object.hasOwn(FLOORS, floorOfRun(seed));
export const floorRecord = (seed) => FLOORS[floorOfRun(seed)] ?? FLOORS[1];
/** Behind which door a room of the table stands on this floor, or -1. */
export const placeOf = (roomType, seed) => Number(Object.entries(floorRecord(seed).fixed).find(([, room]) => room.roomType === roomType)?.[0] ?? -1);
/** The number of the last room. Whoever is past it has left the building. */
export const lastRoomOf = (seed) => floorRecord(seed).rooms;
export const isOut = (room, seed) => Number(room) > lastRoomOf(seed);

/** Rooms are counted from 0 on every floor. This is the number on the door. */
export const doorNumber = (room, seed) => Number(room) + floorRecord(seed).first;
export const doorName = (room, seed) => {
  const { mark, digits, exit } = floorRecord(seed);
  return exit && isOut(room, seed) ? exit : `${mark}${String(doorNumber(room, seed)).padStart(digits, '0')}`;
};

/** The landmarks keep their place and their rules, but on another floor they are other rooms. */
export const sceneOf = (roomType, seed) => floorRecord(seed).scenes[roomType] ?? roomType;
/** Who plays which part. */
export const castOf = (kind, seed) => floorRecord(seed).cast[kind] ?? kind;
