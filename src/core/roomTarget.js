// Turns what an owner types after `tp` into a room number.
// Pure and DOM-free so the rules can be unit tested.
import { SPECIAL_ROOMS } from '../world/specialRooms.js';
import { HALL_SHAPES } from '../world/hallShapes.js';

export const LAST_ROOM = 100;

const LANDMARKS = {
  lobby: 0, reception: 0, start: 0,
  seek: 35, library: 50, figure: 50, shop: 52, courtyard: 90, finale: 100, exit: 100, end: 100,
};
/** The same doors under the names they have in the Cellars. */
const BELOW = { railway: 35, boilerhouse: 50, stoker: 50, lake: 90, winder: 100, hoist: 100 };
const SEARCHABLE = ['standard', 'dark', 'locked', 'dupe', ...Object.keys(HALL_SHAPES), ...Object.keys(SPECIAL_ROOMS)];

const ALSO = { pool: 'bath', theater: 'theatre' };

// Offered as suggestions; the remaining landmark names are accepted synonyms.
export const ROOM_KEYWORDS = ['next', 'back', 'library', 'shop', 'seek', 'courtyard', 'finale', 'lobby', 'prev', ...SEARCHABLE];

const inRange = (room) => Number.isInteger(room) && room >= 0 && room <= LAST_ROOM;

/**
 * @param {string} text what the owner typed: 12, 012, "door 12", +5, -3, next, prev, back, library, dark...
 * @param {{current?: number, previous?: number|null, planAt?: (room: number) => {roomType: string, variation: string}}} context
 * @returns {number} a room from 0 to 100, or -1 when the text does not name one
 */
export function resolveRoomTarget(text, { current = 0, previous = null, planAt, floor = 1 } = {}) {
  const typed = String(text ?? '').trim().toLowerCase().replace(/^(room|door)\s*/, '');
  const query = Object.hasOwn(ALSO, typed) ? ALSO[typed] : typed;
  if (!query) return -1;
  if (/^\d+$/.test(query)) { // on the second floor both the number on the door and the plain count are understood
    const room = floor === 2 && Number(query) >= LAST_ROOM ? Number(query) - LAST_ROOM : Number(query);
    return inRange(room) ? room : -1;
  }
  if (/^[+-]\d+$/.test(query)) return inRange(current + Number(query)) ? current + Number(query) : -1;
  if (query === 'next') return inRange(current + 1) ? current + 1 : -1;
  if (query === 'prev' || query === 'previous') return inRange(current - 1) ? current - 1 : -1;
  if (query === 'back') return inRange(previous) ? previous : -1;
  if (floor === 2 && Object.hasOwn(BELOW, query)) return BELOW[query];
  if (Object.hasOwn(LANDMARKS, query)) return LANDMARKS[query];
  if (SEARCHABLE.includes(query) && planAt) {
    // Nearest matching room ahead of the player, wrapping round to the start of the hotel.
    for (let step = 1; step <= LAST_ROOM; step++) {
      const room = ((current + step - 1) % LAST_ROOM) + 1;
      const plan = planAt(room);
      if (plan.roomType === query || plan.variation === query) return room;
    }
  }
  return -1;
}
