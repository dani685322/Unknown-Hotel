// Turns what an owner types after `tp` into a room number.
// Pure and DOM-free so the rules can be unit tested.
import { SPECIAL_ROOMS } from '../world/specialRooms.js';
import { HALL_SHAPES } from '../world/hallShapes.js';
import { FLOORS } from '../world/floors.js';

/** Other names for the rooms that always stand at the same place. */
const ALIAS = { lobby: 'reception', start: 'reception', shop: 'lostproperty', barrow: 'lostproperty', dinner: 'dining', butler: 'dining', concierge: 'longhall', chase: 'seek', latchkey: 'seek', boilerhouse: 'library', stoker: 'library', winder: 'finale', switchboard: 'finale', exit: 'finale', end: 'finale' };
const SEARCHABLE = ['standard', 'dark', 'locked', 'dupe', ...Object.keys(HALL_SHAPES), ...Object.keys(SPECIAL_ROOMS)];

/** What an administrator reads and types for rooms whose key is another word. */
export const ROOM_WORDS = { miscount: 'dupe', chase: 'seek' };
export const roomWord = (kind) => Object.keys(ROOM_WORDS).find((word) => ROOM_WORDS[word] === kind) ?? kind;
const ALSO = { pool: 'bath', theater: 'theatre', miscount: ROOM_WORDS.miscount };

// Offered as suggestions; the remaining landmark names are accepted synonyms.
export const ROOM_KEYWORDS = ['next', 'back', 'library', 'shop', 'dinner', 'concierge', 'chase', 'courtyard', 'finale', 'lobby', 'prev', ...SEARCHABLE.map(roomWord)];

/** Where they stand on a floor. The first and the last room are understood everywhere. */
function landmarksOf({ fixed, rooms }) {
  const places = { reception: 0, finale: rooms, ...Object.fromEntries(Object.entries(fixed).map(([room, { roomType }]) => [roomType, Number(room)])) };
  return { ...Object.fromEntries(Object.entries(ALIAS).filter(([, kind]) => Object.hasOwn(places, kind)).map(([name, kind]) => [name, places[kind]])), ...places };
}

/**
 * @param {string} text what the owner typed: 12, 012, "door 12", +5, -3, next, prev, back, library, dark...
 * @param {{current?: number, previous?: number|null, planAt?: (room: number) => {roomType: string, variation: string}}} context
 * @returns {number} a room of this floor, or -1 when the text does not name one
 */
export function resolveRoomTarget(text, { current = 0, previous = null, planAt, floor = 1 } = {}) {
  const record = FLOORS[floor] ?? FLOORS[1];
  const last = record.rooms;
  const inRange = (room) => Number.isInteger(room) && room >= 0 && room <= last;
  const typed = String(text ?? '').trim().toLowerCase().replace(/^(room|door)\s*/, '');
  const plain = record.mark && new RegExp(`^${record.mark.toLowerCase()}\\d+$`).test(typed) ? typed.slice(record.mark.length) : typed; // S07
  const query = Object.hasOwn(ALSO, plain) ? ALSO[plain] : plain;
  if (!query) return -1;
  if (/^\d+$/.test(query)) { // where the numbers go on from the floor above, both the number on the door and the plain count are understood
    const room = record.first && Number(query) >= record.first ? Number(query) - record.first : Number(query);
    return inRange(room) ? room : -1;
  }
  if (/^[+-]\d+$/.test(query)) return inRange(current + Number(query)) ? current + Number(query) : -1;
  if (query === 'next') return inRange(current + 1) ? current + 1 : -1;
  if (query === 'prev' || query === 'previous') return inRange(current - 1) ? current - 1 : -1;
  if (query === 'back') return inRange(previous) ? previous : -1;
  const landmarks = landmarksOf(record);
  if (Object.hasOwn(landmarks, query)) return landmarks[query];
  if (SEARCHABLE.includes(query) && planAt) {
    // Nearest matching room ahead of the player, wrapping round to the start of the hotel.
    for (let step = 1; step <= last; step++) {
      const room = ((current + step - 1) % last) + 1;
      const plan = planAt(room);
      if (plan.roomType === query || plan.variation === query) return room;
    }
  }
  return -1;
}
