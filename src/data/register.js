// The guest register: which monsters you have met, and the badges you have earned. Kept in this browser, next to the other save data.
const SAVE_KEY = 'unknown-hotel.save-data';

/** Everyone who lives in the hotel, in the order of the book. `from` is the first door behind which you may meet them; `below` marks those of the Cellars, `floor` those of a floor of its own. */
export const RESIDENTS = [
  { id: 'rush', name: 'The Rosace', from: 4, room: 'the hallways', about: 'Once the plaster rose above the grand stair. When the ceiling cracks and dust falls, it is already on its way.', survive: 'Stand where something holds the ceiling: in a door frame, under an arch, or in a wardrobe.' },
  { id: 'screech', name: 'The Latchling', from: 1, room: 'the dark rooms', about: 'A porcelain page from the key desk. In the dark it climbs on to any bunch of keys that jingles past.', survive: 'When your keys jingle by themselves, stand still for a moment. It keeps a coin and lets go.' },
  { id: 'timothy', name: 'Thimble', from: 1, room: 'a drawer', about: 'Mends by night what the laundry tears, on six darning needles. Always short of money for buttons.', survive: 'He borrows five gold and runs for the far corner. Catch him while he ticks there [E], and he pays you back double.' },
  { id: 'dupe', name: 'The Miscount', from: 4, room: 'the halls with two doors', about: 'Copies doors down to the last hinge, but makes them the wrong way round.', survive: 'Look at the number and at the handle. On a false door both are the wrong way round.' },
  { id: 'eyes', name: 'The Gazelier', from: 5, room: 'under the ceiling', about: 'A gas chandelier that comes down to see who is walking about so late.', survive: 'Its light burns, its shadow does not. Walk with the dark between its beams, and mind the hiss: then it turns the other way.' },
  { id: 'drizzle', name: 'The Drizzle', from: 10, room: 'the hallways in the evening', about: 'Seven umbrellas that nobody came back for, hung up by their crooks to dry. That was years ago, and they are still wet.', survive: 'When they open, it rains in the hall. Stand right under them, by a door or in a wardrobe: an umbrella is still an umbrella. A light held up at them sends them flying.' },
  { id: 'runner', name: 'The Runner', from: 10, room: 'down the middle of a hall', about: 'The red and gold carpet of the grand stair. It was sent down to be put away years ago, and it still puts away whatever is standing on it.', survive: 'Walk beside it, not on it. When its tassels stir, step off to the side. Whoever it rolls up rocks out with A and D, or waits for a friend to unroll it [E].' },
  { id: 'hide', name: 'The Lodger', from: 1, room: 'every wardrobe', about: 'He took the wardrobe years ago and has paid for it. He does not mind a visitor who pays his share.', survive: 'When he knocks, pay the rent [Q] or climb out. He waits while something is after you.' },
  { id: 'gloam', name: 'Gloam', from: 8, room: 'the end of the hall', about: 'What is left in a room when the last lamp has gone out. It rolls toward the door, and has done so for years.', survive: 'It cannot bear a flame. Keep your light burning, or hide until it has rolled away.' },
  { id: 'ambush', name: 'The Girandole', from: 12, room: 'the hallways', about: 'The mirror frame from the ballroom. It has lost its glass and looks for it in every other mirror.', survive: 'It goes from one mirror to the other. Turn them to the wall [E], but not while the glass burns.' },
  { id: 'porter', name: 'The Porter', from: 14, room: 'the service lift', about: 'Collects luggage that nobody has claimed. Whatever stands still is luggage.', survive: 'Keep walking while his wheels squeak, and get round him. Never hide: he looks into the wardrobes.' },
  { id: 'concierge', name: 'The Concierge', from: 85, room: 'the Long Corridor', about: 'Knows every guest by the sound of their steps. He has two faces, so that nobody has to see him turn his back.', survive: 'When he calls a number, stand at that door before he rings again.' },
  { id: 'linen', name: 'Linen', from: 22, room: 'the ceiling', about: 'A chambermaid, or what the laundry has given back of her. She looks for somebody who has left the light on.', survive: 'Put your light out when something rustles overhead, and wait until she has crawled past.' },
  { id: 'sitter', name: 'The Sitter', from: 30, room: 'an empty frame', about: 'Sat for her portrait for eleven years. Now she would like to see how she looks from outside.', survive: 'She only moves when nobody looks at her. Keep your eyes on her and walk backwards to the door.' },
  { id: 'seek', name: 'The Latchkey', from: 71, room: 'the Long Way Round', about: 'The ring with every key of the hotel, except the one that fits. You have that one.', survive: 'It is fast on the straight and helpless at a bolted door. Shut the doors behind you: at a wall it needs a moment.' },
  { id: 'turnkey', name: 'The Turnkey', from: 45, room: 'the Run Chase', about: 'The night jailer of a hotel that never had a jail. Every key that was ever lost in these halls has gone to make him up again.', survive: 'He runs nearly as fast as you. Hold Shift, open every door, and do not stop until the Key Office.' },
  { id: 'figure', name: 'The Butler', from: 37, room: 'the dining hall', about: 'He has served dinner here every night since the hotel opened, and nobody has ever found a fault.', survive: 'Whoever sits is a guest: take a chair when he comes. In the power house at six he cannot see and walks to every step he hears, so crouch.' },
  { id: 'hush', name: 'The Hush', from: 50, room: 'the library', about: 'Somebody asked for silence in the library so many times that it grew an ear to hear them with. It has not stopped listening since, and it does not like what it hears.', survive: 'It cannot see. Crouch [C] and it only finds you by walking into you; keep a bookcase between you, or hide in a wardrobe.' },
  { id: 'auditor', name: 'The Night Auditor', from: 51, room: 'the hallways after midnight', about: 'An adding machine that goes over the books while the house sleeps. It walks on its type bars, and every step adds a line to somebody\'s bill.', survive: 'It comes for whoever carries the most gold. Settle up [Q] or show it a receipt. Or step out of its way while it counts, and pull the crank on its side [E] before it counts again.' },
  { id: 'wakeup', name: 'The Wake-Up Call', from: 59, room: 'the halls in the small hours', about: 'A brass alarm clock from the night desk. Somebody once asked to be woken at seven, and it has gone from door to door ever since, looking for the room.', survive: 'When it strikes seven, go to it and press the stop on its head [E] before it rings, or the whole house hears it. Show it a clock, and it sees that it is not seven yet.' },
  { id: 'clatter', name: 'Clatter', from: 4, below: true, room: 'the halls under the hotel', about: 'A luggage truck that was sent down with far too many trunks and never came up again.', survive: 'It cannot leave the rails. When they hum, stand against the wall.' },
  { id: 'drip', name: 'The Drip', from: 4, below: true, room: 'the ceilings of the Cellars', about: 'Has been hanging there for so long that the water has taken it for stone. It loves warm faces.', survive: 'Water that falls, falls from something. Walk round it, and when it twitches, stop: it falls where you were going.' },
  { id: 'stoker', name: 'The Stoker', from: 77, below: true, room: 'the boiler house', about: 'Keeps the whole hotel warm. He has not seen daylight since the fire went into him, and does not miss it.', survive: 'He cannot bear an open furnace: open one, and be elsewhere. In the Winding House he walks to every step he hears, so crouch.' },
  { id: 'livery', name: 'The Livery', from: 'S01', floor: 3, room: 'the Back Stairs', about: 'Ten coats that were never handed back. When a bell rings they fall in, pair by pair, and nobody has ever told them that the shift is over.', survive: 'You cannot hide from it. Keep walking, and wind every clock you see: each one sends a pair back to its shift.' },
];

/** What can be earned. The texts say what it takes. */
export const BADGES = [
  { id: 'first_night', name: 'First Night', text: 'Reach Door 10.' },
  { id: 'half_board', name: 'Half Board', text: 'Reach midnight at Door 050.' },
  { id: 'checked_out', name: 'Checked Out', text: 'Leave the hotel at six in the morning.' },
  { id: 'no_complaints', name: 'No Complaints', text: 'Leave the hotel without falling once.' },
  { id: 'hard_mattress', name: 'Hard Mattress', text: 'Leave the hotel on Hard or above.' },
  { id: 'suite_666', name: 'Suite 666', text: 'Leave the hotel on Hell.' },
  { id: 'by_the_book', name: 'By the Book', text: 'Leave the hotel with three of the harder house rules.' },
  { id: 'sociable', name: 'Sociable', text: 'Meet everybody who lives here.' },
  { id: 'sleepwalker', name: 'Sleepwalker', text: 'Pass 20 doors in a row without losing any health.' },
  { id: 'housekeeping', name: 'Housekeeping', text: 'Search 200 drawers.' },
  { id: 'behind_the_picture', name: 'Behind the Picture', text: 'Find what somebody has hidden behind a picture.' },
  { id: 'lucky_guess', name: 'Lucky Guess', text: 'From the nights of the old padlock and switchboard.', retired: true }, // shown only to those who have it
  { id: 'good_tip', name: 'Good Tip', text: 'Carry 250 gold at once.' },
  { id: 'helping_hand', name: 'Helping Hand', text: 'Help a fallen teammate up.' },
  { id: 'after_you', name: 'After You', text: 'Answer every call of the Concierge in time.' },
  { id: 'snooze', name: 'Snooze', text: 'Press the stop of a Wake-Up Call within two seconds of it striking seven.' },
  { id: 'below_stairs', name: 'Below Stairs', text: 'Go down into the Cellars and open Door C17.' },
  { id: 'night_shift', name: 'Night Shift', text: 'Meet everybody who works in the Cellars.' },
  { id: 'daylight', name: 'Daylight', text: 'Leave the Cellars by the winding house.' },
  { id: 'clocked_out', name: 'Clocked Out', text: 'Reach the Time Office at the end of the Back Stairs.' },
  { id: 'on_time', name: 'On Time', text: 'Clock out with no more than one pair of coats behind you.' },
  { id: 'lost_and_found', name: 'Lost and Found', text: 'Bring Mister Lost something that somebody misses.' },
];

/** The badges the book shows to somebody who has `badges`: one that nobody can earn any more only to its owner. */
export const shownBadges = (badges) => BADGES.filter(({ id, retired }) => !retired || badges.includes(id));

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
  const all = (below) => RESIDENTS.filter((one) => !one.floor && Boolean(one.below) === below).every((one) => register.met[one.id]);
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

/** Which badges the end of a run brings: `run` is { escaped, falls, difficulty, hardRules, floor, late }. */
export function badgesForEscape({ escaped, falls, difficulty, hardRules = 0, below = false, floor = below ? 2 : 1, late = false }) {
  if (!escaped) return [];
  if (floor === 3) return late ? ['clocked_out'] : ['clocked_out', 'on_time'];
  const earned = [floor === 2 ? 'daylight' : 'checked_out'];
  if (!falls) earned.push('no_complaints');
  if (['Hard', 'Extreme', 'Hell'].includes(difficulty)) earned.push('hard_mattress');
  if (difficulty === 'Hell') earned.push('suite_666');
  if (hardRules >= 3) earned.push('by_the_book');
  return earned;
}
