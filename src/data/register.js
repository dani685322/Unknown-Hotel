// The guest register: which monsters you have met, and the badges you have earned. Kept in this browser, next to the other save data.
const SAVE_KEY = 'unknown-hotel.save-data';

/** Everyone who lives in the hotel, in the order of the book. `from` is the first door behind which you may meet them; `below` marks those of the Cellars. */
export const RESIDENTS = [
  { id: 'rush', name: 'Rush', from: 4, room: 'the hallways', about: 'Once the plaster rose above the grand stair. When the lamps flicker it has already left the ceiling.', survive: 'Climb into a wardrobe as soon as the lights flicker, and stay there until the rumbling has gone past.' },
  { id: 'screech', name: 'Screech', from: 1, room: 'the dark rooms', about: 'A knot of darkness with a doll\'s face. It hates nothing more than being looked at.', survive: 'When you hear "Psst!", turn round at once and look it in the face.' },
  { id: 'timothy', name: 'Timothy', from: 1, room: 'a drawer', about: 'Sleeps in drawers and takes his cap off to nobody. Not wicked, only easily startled.', survive: 'There is nothing to be done. It is his drawer.' },
  { id: 'dupe', name: 'Dupe', from: 4, room: 'behind the wrong door', about: 'Copies doors down to the last hinge, but has never learned to count.', survive: 'Remember the number of the room you are in. The next door has the next number.' },
  { id: 'eyes', name: 'Eyes', from: 5, room: 'under the ceiling', about: 'A chandelier that would rather look than shine. It whispers about everyone who looks back.', survive: 'Look at the carpet and walk past.' },
  { id: 'hide', name: 'Hide', from: 1, room: 'every wardrobe', about: 'It was in there before you. It does not mind visitors, as long as they do not stay.', survive: 'Climb out as soon as it is quiet outside. It keeps still while something is hunting you.' },
  { id: 'gloam', name: 'Gloam', from: 8, room: 'the end of the hall', about: 'What is left in a room when the last lamp has gone out. It rolls toward the door, and has done so for years.', survive: 'It cannot bear a flame. Keep your light burning, or hide until it has rolled away.' },
  { id: 'ambush', name: 'Ambush', from: 12, room: 'the hallways', about: 'The mirror from the ballroom. It has forgotten something and always comes back once more.', survive: 'Hide as you would from Rush, and stay in there: it turns round up to three times.' },
  { id: 'porter', name: 'The Porter', from: 14, room: 'the service lift', about: 'Collects luggage that nobody has claimed. Whatever stands still is luggage.', survive: 'Keep walking while his wheels squeak, and get round him. Never hide: he looks into the wardrobes.' },
  { id: 'concierge', name: 'The Concierge', from: 20, room: 'the Long Corridor', about: 'Knows every guest by the sound of their steps. He has two faces, so that nobody has to see him turn his back.', survive: 'Walk away from his blue light. When the bell rings twice he is on your other side: turn round at once.' },
  { id: 'linen', name: 'Linen', from: 22, room: 'the ceiling', about: 'A chambermaid, or what the laundry has given back of her. She looks for somebody who has left the light on.', survive: 'Put your light out when something rustles overhead, and wait until she has crawled past.' },
  { id: 'sitter', name: 'The Sitter', from: 30, room: 'an empty frame', about: 'Sat for her portrait for eleven years. Now she would like to see how she looks from outside.', survive: 'She only moves when nobody looks at her. Keep your eyes on her and walk backwards to the door.' },
  { id: 'seek', name: 'Seek', from: 35, room: 'Door 35', about: 'Has worn every key of the hotel and fits into none of the locks. It wants out, and you know the way.', survive: 'Run. Follow the pale blue lamps round every bend, and keep away from the walls.' },
  { id: 'figure', name: 'The Figure', from: 50, room: 'the library and the power house', about: 'The butler. He gave his eyes to the hotel and got a gramophone horn in return. He hears you breathe.', survive: 'Crouch, keep your distance, and climb into a wardrobe when he comes. He never sees you, he only hears you.' },
  { id: 'clatter', name: 'Clatter', from: 104, below: true, room: 'the halls under the hotel', about: 'An ore cart that was sent down with a full load and never came up. It has eaten every room key that fell down the shaft.', survive: 'When iron rattles far away, climb into a wardrobe and stay there until it has gone past.' },
  { id: 'drip', name: 'The Drip', from: 104, below: true, room: 'the ceilings of the Cellars', about: 'Has been hanging there for so long that the water has taken it for stone. It loves warm faces.', survive: 'Water that falls, falls from something. Walk round it, and when it twitches, stop: it falls where you were going.' },
  { id: 'stoker', name: 'The Stoker', from: 150, below: true, room: 'the boiler house and the winding house', about: 'Keeps the whole hotel warm. He has not seen daylight since the fire went into him, and does not miss it.', survive: 'He is blind, like the butler upstairs. Crouch, keep your distance, and never run when his door stands open.' },
];

/** What can be earned. The texts say what it takes. */
export const BADGES = [
  { id: 'first_night', name: 'First Night', text: 'Reach Door 10.' },
  { id: 'half_board', name: 'Half Board', text: 'Reach Door 50.' },
  { id: 'checked_out', name: 'Checked Out', text: 'Leave the hotel by the lift.' },
  { id: 'no_complaints', name: 'No Complaints', text: 'Leave the hotel without falling once.' },
  { id: 'hard_mattress', name: 'Hard Mattress', text: 'Leave the hotel on Hard or above.' },
  { id: 'suite_666', name: 'Suite 666', text: 'Leave the hotel on Hell.' },
  { id: 'by_the_book', name: 'By the Book', text: 'Leave the hotel with three of the harder house rules.' },
  { id: 'sociable', name: 'Sociable', text: 'Meet everybody who lives here.' },
  { id: 'sleepwalker', name: 'Sleepwalker', text: 'Pass 20 doors in a row without losing any health.' },
  { id: 'housekeeping', name: 'Housekeeping', text: 'Search 200 drawers.' },
  { id: 'behind_the_picture', name: 'Behind the Picture', text: 'Find what somebody has hidden behind a picture.' },
  { id: 'lucky_guess', name: 'Lucky Guess', text: 'Open the padlock of the library with a book still missing.' },
  { id: 'good_tip', name: 'Good Tip', text: 'Carry 250 gold at once.' },
  { id: 'helping_hand', name: 'Helping Hand', text: 'Help a fallen teammate up.' },
  { id: 'after_you', name: 'After You', text: 'Get past the Concierge without being touched.' },
  { id: 'below_stairs', name: 'Below Stairs', text: 'Go down into the Cellars and open Door 110.' },
  { id: 'night_shift', name: 'Night Shift', text: 'Meet everybody who works in the Cellars.' },
  { id: 'daylight', name: 'Daylight', text: 'Leave the Cellars by the winding house.' },
  { id: 'lost_and_found', name: 'Lost and Found', text: 'Buy something at Door 52.' },
];

const ids = (list) => new Set(list.map(({ id }) => id));
const KNOWN = ids(RESIDENTS);
const EARNABLE = ids(BADGES);

function readSave() {
  try {
    const value = JSON.parse(localStorage.getItem(SAVE_KEY) ?? '{}');
    return value && typeof value === 'object' ? value : {};
  } catch {
    return {};
  }
}

/** The register as it stands: { met: { id: times }, badges: [ids], drawers }. Anything unknown in the save is left out. */
export function loadRegister() {
  const saved = readSave().register;
  const met = {};
  for (const id of KNOWN) {
    const times = Math.floor(Number(saved?.met?.[id]) || 0);
    if (times > 0) met[id] = Math.min(times, 99_999);
  }
  const badges = [...new Set(Array.isArray(saved?.badges) ? saved.badges : [])].filter((id) => EARNABLE.has(id));
  return { met, badges, drawers: Math.max(0, Math.floor(Number(saved?.drawers) || 0)) };
}

function save(register) {
  try {
    localStorage.setItem(SAVE_KEY, JSON.stringify({ ...readSave(), register }));
  } catch { /* The book is a keepsake; the game goes on without it. */ }
}

/** Writes a meeting down. Returns whether it was the first one, and whether everybody of the hotel, or of the Cellars, has been met by now. */
export function meetResident(id) {
  if (!KNOWN.has(id)) return { first: false, everybody: false, below: false };
  const register = loadRegister();
  const first = !register.met[id];
  register.met[id] = (register.met[id] ?? 0) + 1;
  save(register);
  const all = (below) => RESIDENTS.filter((one) => Boolean(one.below) === below).every((one) => register.met[one.id]);
  return { first, everybody: all(false), below: all(true) };
}

/** Gives a badge once. Returns the badge when it is new, otherwise null. */
export function earnBadge(id) {
  if (!EARNABLE.has(id)) return null;
  const register = loadRegister();
  if (register.badges.includes(id)) return null;
  register.badges.push(id);
  save(register);
  return BADGES.find((badge) => badge.id === id);
}

/** Counts searched drawers over all runs. Returns the new number. */
export function countDrawer() {
  const register = loadRegister();
  register.drawers += 1;
  save(register);
  return register.drawers;
}

/** Which badges the end of a run brings: `run` is { escaped, falls, difficulty, hardRules }. */
export function badgesForEscape({ escaped, falls, difficulty, hardRules = 0, below = false }) {
  if (!escaped) return [];
  const earned = [below ? 'daylight' : 'checked_out'];
  if (!falls) earned.push('no_complaints');
  if (['Hard', 'Extreme', 'Hell'].includes(difficulty)) earned.push('hard_mattress');
  if (difficulty === 'Hell') earned.push('suite_666');
  if (hardRules >= 3) earned.push('by_the_book');
  return earned;
}
