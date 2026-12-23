// The night as a clock: it lasts from 6 pm to 6 am, and the doors share it out. The hotel has twelve hours over its hundred doors,
// so an hour is eight or nine doors long, and the clock strikes on the first door of each hour.
// The time never runs by itself. Only doors make it later, so nobody can sit down and wait for the morning. Pure.
//
// `floor` is the record of the floor from world/floors.js: `rooms` is its last door, `clockHours` how many hours of the night those doors are shared out between.
// A floor without `clockHours` has no clock. `lamp` says there how many doors lie between two places where the Night Lamp can wake you.

/** The hotel itself, for callers that do not care about floors. */
export const HOTEL_NIGHT = { rooms: 100, clockHours: 12 };
const STARTS = 18; // you come in at 6 pm

export const STRIKE = { gap: 0.9, longest: 6 }; // seconds between two strokes, and the most a whole strike may take: at midnight there are twelve
export const NIGHT_LAMP = { health: 60, chance: 0.1 }; // how you wake up, and how much likelier visitors are for the rest of the night

const doorIn = (room, { rooms }) => Math.max(0, Math.min(rooms, Math.floor(Number(room)) || 0));

/** How many hours have gone by at a door: 0 at 6 pm, 6 at midnight, 12 at 6 am. The hour of a door is floor(door x clockHours / rooms). */
export const hoursGone = (room, floor = HOTEL_NIGHT) => (floor.clockHours ? Math.floor((doorIn(room, floor) * floor.clockHours) / floor.rooms) : 0);
/** The first door of an hour, which is where the clock strikes it: the first door at which `gone` hours have passed. */
const strikeDoor = (gone, { rooms, clockHours }) => Math.ceil((gone * rooms) / clockHours);

/** '6 pm', 'midnight', '2 am', or nothing on a floor without a clock. "12 am" confuses people, so it is never said. */
export function hourWords(room, floor = HOTEL_NIGHT) {
  if (!floor.clockHours) return '';
  const hour = (STARTS + hoursGone(room, floor)) % 24;
  if (hour === 0) return 'midnight';
  return hour > 12 ? `${hour - 12} pm` : `${hour} am`;
}
/** The same for the HUD, where it stands alone under the number of the door. */
export const hudHour = (room, floor = HOTEL_NIGHT) => hourWords(room, floor).replace(/^m/, 'M');

/**
 * What the clock strikes when you go from one door to another: null, or { door, strokes, gap, words }.
 * Whoever is brought past several hours at once hears only the last of them, and going back is silent.
 */
export function strikeBetween(from, to, floor = HOTEL_NIGHT) {
  const gone = hoursGone(to, floor);
  if (gone <= hoursGone(from, floor)) return null;
  const strokes = (STARTS + gone) % 12 || 12;
  return { door: strikeDoor(gone, floor), strokes, gap: Math.min(STRIKE.gap, STRIKE.longest / strokes), words: `The clock strikes ${hourWords(to, floor)}.` };
}

// ---------------------------------------------------------------- the Night Lamp
/** The door where the Night Lamp wakes you: the door that struck the last full hour. In the Cellars, which have no clock, it is the last door of every `lamp`. */
export function lampDoor(room, floor = HOTEL_NIGHT) {
  const at = doorIn(room, floor);
  if (floor.clockHours) return strikeDoor(hoursGone(at, floor), floor);
  const every = floor.lamp;
  return every ? Math.floor(at / every) * every : at;
}

/**
 * Where and how you wake up. `room` is where you fell; in a party (`alone` false) nobody is moved.
 * openTo: doors up to here stay unlocked and bring nobody new. fresh: you wake in the very room you fell in, so its task may go on.
 */
export function wakeByLamp(room, { floor = HOTEL_NIGHT, alone = true } = {}) {
  const fell = doorIn(room, floor);
  const at = alone ? lampDoor(fell, floor) : fell;
  return { room: at, openTo: fell, fresh: at === fell, moved: at !== fell, ...NIGHT_LAMP };
}

/** What is said about it. `name` is what is painted on the door, for floors without a clock. */
export function lampWords({ room, moved }, { floor = HOTEL_NIGHT, name = String(room) } = {}) {
  const where = !moved ? 'You get up where you fell' : floor.clockHours ? `It is ${hourWords(room, floor)} again` : `You are back at Door ${name}`;
  return `The Night Lamp is lit. ${where}, and the house has noticed.`;
}
