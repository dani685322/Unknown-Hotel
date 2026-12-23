// The night switchboard in the last room. Four guests call, one after the other. You lift the receiver, hear two sounds out of a room,
// and put the cord into the socket with the name of that room. Only then does the revolving door turn. Pure.
//
// What has happened is one list, the book: for every ring the room somebody plugged in, or null when nobody answered in time.
// Everything else is read off it: who is calling now, how many have complained. So two players who do something in the same moment
// only have to agree on one list, and nobody can answer the same call twice.
import { createSeededRng } from '../world/legacyRoomGeneration.js';

export const BOARD = {
  calls: 4,
  first: 5, next: 3.5, again: 8, // quiet seconds before the first ring, after a right answer, and after a complaint
  patience: 25, least: 18, // seconds a guest waits, and the least on any difficulty
  stays: 10, // a guest who hears somebody pick up waits at least this much longer, once for every ring
  hurry: 8, // seconds before the end at which the lamp blinks faster
  cord: 2.5, // metres you can walk about with the receiver at your ear: nobody has to keep still, also when the Porter is about
};
/** When the two sounds of a room are heard, in seconds after lifting, and after how many they begin again. */
export const HEARD_AT = [0.3, 2.9];
export const ROUND = 6.5;
const LONGEST_STEP = 0.5; // a page that was asleep must not cost anybody a call
const MOST_RINGS = 250; // so many lines fit into the book, which is hours of wrong answers. The server passes on 4096 letters at most, and this many just fit

/**
 * The eight names on the board, in the order of the sockets. `play` is the name of a sound; no sound belongs to two rooms.
 * `says` describes it for everybody who plays without sound, and never gives away the name itself.
 */
export const ROOMS = {
  ballroom: { name: 'Ballroom', sounds: [{ play: 'musicBox', says: 'Slow music is playing for a dance.' }, { play: 'stepsAbove', says: 'Many feet go round and round.' }] },
  kitchen: { name: 'Kitchen', sounds: [{ play: 'kettle', says: 'A kettle begins to whistle.' }, { play: 'clink', says: 'Somebody is stacking plates.' }] },
  laundry: { name: 'Laundry', sounds: [{ play: 'thump', says: 'A heavy washing drum turns and thumps.' }, { play: 'flap', says: 'Wet sheets flap on a line.' }] },
  bath: { name: 'Swimming Bath', sounds: [{ play: 'gurgle', says: 'Water gurgles away down a drain.' }, { play: 'drip', says: 'Drops fall on tiles, and it echoes.' }] },
  theatre: { name: 'Little Theatre', sounds: [{ play: 'humming', says: 'A singer hums behind a curtain.' }, { play: 'creak', says: 'The boards of a stage creak.' }] },
  library: { name: 'Library', sounds: [{ play: 'page', says: 'The pages of a book are turned.' }, { play: 'tick', says: 'A clock ticks where nobody speaks.' }] },
  courtyard: { name: 'Courtyard', sounds: [{ play: 'gust', says: 'Wind blows under the open sky.' }, { play: 'thunder', says: 'Thunder rolls far away in the rain.' }] },
  boilerhouse: { name: 'Boiler House', sounds: [{ play: 'pebbles', says: 'Coal is shovelled onto a heap.' }, { play: 'steam', says: 'Steam hisses out of a valve.' }] },
};
export const SOCKETS = Object.keys(ROOMS);

/** Who comes down to complain: the Gazelier, then the Porter, then the Rosace, and then the first again. */
export const COMPLAINERS = ['eyes', 'porter', 'rush'];

const waiting = (left) => (left > 1 ? `${['', '', 'Two', 'Three'][left] ?? left} more guests are waiting.` : 'One more guest is waiting.');
export const SAYS = {
  begins: 'Four guests are calling. Nobody leaves before they are answered.',
  tip: 'Lift the receiver and listen. What you hear tells you which room is calling.',
  rings: 'The switchboard is ringing. Lift the receiver!', again: 'The same guest is calling again.',
  hurry: 'The guest is losing patience!', dropped: 'The cord is too short. You have dropped the receiver.',
  hum: 'Only a hum. Nobody is calling just now.', nobody: 'No lamp is lit. Wait until it rings.',
  right: (left) => `“Thank you!” ${waiting(left)}`,
  wrong: 'That was the wrong room. Somebody is coming down to complain.',
  late: 'Nobody answered. Somebody is coming down to complain.',
  open: 'The line is quiet. The door turns.',
};

/** Four different rooms out of the eight, the same for everybody who shares the seed. */
export function callsOf(seed) {
  const rng = createSeededRng((seed ^ 0x3c6ef372) >>> 0);
  const left = [...SOCKETS];
  return Array.from({ length: BOARD.calls }, () => left.splice(Math.floor(rng() * left.length), 1)[0]);
}

export function createBoard(seed, difficulty = {}) {
  const patience = Math.max(BOARD.least, Math.round(BOARD.patience * (Number(difficulty.warning) || 1)));
  return {
    calls: callsOf(seed), patience, book: [], open: false,
    quiet: BOARD.first, left: patience, // seconds until it rings, and then until the guest gives up
    told: false, // whether the screen knows that it rings. The word of the leader may come before our own clock gets there
    lifted: -1, heard: -1, // the last ring at which somebody picked up, and the last call that somebody has listened to
    hearing: null, // seconds since you lifted the receiver yourself, or null. This one is nobody else's business
  };
}

/** What a book says: how many calls are answered, and how many guests have complained. */
export function readBook(calls, book) {
  const answered = book.reduce((count, room) => count + (room !== null && room === calls[count] ? 1 : 0), 0);
  return { answered, complaints: book.length - answered };
}
export const isRinging = (board) => !board.open && board.quiet <= 0;
/** The room that is calling now or will ring next, or null when all are answered. */
export const callerOf = (board) => board.calls[readBook(board.calls, board.book).answered] ?? null;

/** What the last line of the book means: 'right', 'wrong', 'late', or 'start' while it is empty. */
function lastLine({ calls, book }) {
  if (!book.length) return 'start';
  if (readBook(calls, book).answered > readBook(calls, book.slice(0, -1)).answered) return 'right';
  return book.at(-1) === null ? 'late' : 'wrong';
}
const QUIET_AFTER = { start: BOARD.first, right: BOARD.next, wrong: BOARD.again, late: BOARD.again };

/** The guest has gone, one way or the other: everything is made ready for the next ring. */
function turnPage(board) {
  board.open = readBook(board.calls, board.book).answered >= board.calls.length;
  board.quiet = QUIET_AFTER[lastLine(board)];
  board.left = board.patience;
  board.hearing = null;
  board.told = false;
}

/** The last line as an event for the screen. `guessed`: right, and nobody had listened to this guest before. */
function tellLast(board) {
  const { answered, complaints } = readBook(board.calls, board.book);
  const kind = lastLine(board);
  const room = board.book.at(-1);
  if (kind !== 'right') return [{ kind, room, complaints, visitor: COMPLAINERS[(complaints - 1) % COMPLAINERS.length], says: SAYS[kind] }];
  const left = board.calls.length - answered;
  const right = { kind, room, left, guessed: board.heard < answered - 1, says: left ? SAYS.right(left) : SAYS.open };
  return left ? [right] : [right, { kind: 'open', says: SAYS.open }];
}

function write(board, room) {
  board.book.push(room);
  turnPage(board);
  return tellLast(board);
}

/**
 * One step. Returns what has happened: 'rings', 'sound', 'hurry', 'dropped', 'late'. Every event has `says`, a sentence for the screen.
 * `away` is how far you stand from the board. Only the leader's clock (`leads`) may say that nobody answered; the others wait for word.
 */
export function stepBoard(board, dt, { leads = true, away = 0 } = {}) {
  if (board.open || !(dt > 0)) return [];
  const time = Math.min(dt, LONGEST_STEP);
  if (board.quiet > 0) {
    board.told = false;
    board.quiet = Math.max(0, board.quiet - time);
    if (board.quiet > 0) return [];
  }
  if (!board.told) {
    board.told = true;
    const again = ['wrong', 'late'].includes(lastLine(board));
    return [{ kind: 'rings', again, says: again ? SAYS.again : SAYS.rings }];
  }
  const events = [];
  if (board.hearing !== null && away > BOARD.cord) { board.hearing = null; events.push({ kind: 'dropped', says: SAYS.dropped }); }
  if (board.hearing !== null) {
    const before = board.hearing;
    board.hearing += time;
    ROOMS[callerOf(board)].sounds.forEach((sound, i) => {
      const rounds = (at) => Math.floor((at - HEARD_AT[i]) / ROUND);
      if (rounds(board.hearing) > rounds(before)) events.push({ kind: 'sound', ...sound });
    });
  }
  const before = board.left;
  board.left = Math.max(0, board.left - time);
  if (before > BOARD.hurry && board.left <= BOARD.hurry) events.push({ kind: 'hurry', says: SAYS.hurry });
  if (board.left <= 0 && leads && board.book.length < MOST_RINGS) events.push(...write(board, null));
  return events;
}

/** Lifts the receiver. The guest hears it and waits a little longer, but only once: nobody can keep him on the line for ever. */
export function lift(board) {
  if (!isRinging(board)) return [{ kind: 'hum', says: SAYS.hum }];
  if (board.hearing === null) board.hearing = 0;
  if (board.lifted < board.book.length) board.left = Math.max(board.left, BOARD.stays);
  board.lifted = board.book.length;
  board.heard = readBook(board.calls, board.book).answered;
  return [{ kind: 'lifted', says: SAYS.tip }];
}
export const putDown = (board) => { board.hearing = null; };

/** The sentences for everything you have heard since you lifted the receiver. They stay on the screen as long as you hold it. */
export function captionsOf(board) {
  const room = board.hearing === null || !isRinging(board) ? null : callerOf(board);
  return room ? ROOMS[room].sounds.filter((_, i) => board.hearing >= HEARD_AT[i]).map(({ says }) => says) : [];
}

/** Puts the cord into a socket. Nothing happens while no guest is calling; otherwise it counts, right or wrong. */
export function plug(board, room) {
  if (!Object.hasOwn(ROOMS, room) || board.open) return [];
  if (!isRinging(board)) return [{ kind: 'nobody', says: SAYS.nobody }];
  return board.book.length < MOST_RINGS || room === callerOf(board) ? write(board, room) : []; // the right answer counts even in a full book
}

/** You wake up in this room after a fall: what is answered stays answered, and it is quiet for a moment. */
export function restBoard(board) {
  if (board.open) return;
  board.quiet = Math.max(board.quiet, BOARD.first);
  board.left = board.patience;
  board.hearing = null;
}

// ---------------------------------------------------------------- the party
const short = (seconds) => Math.round(seconds * 100) / 100;
/** What the others have to know: sent after every lift and plug, and by the leader every few seconds. */
export const boardState = ({ book, quiet, left, lifted, heard }) => ({ book: [...book], quiet: short(quiet), left: short(left), lifted, heard });

const within = (value, low, high) => Number.isFinite(value) && value >= low && value <= high;
/** Whatever comes over the network or out of a save, or null if it makes no sense. */
export function readBoard(state) {
  if (!state || typeof state !== 'object' || !Array.isArray(state.book) || state.book.length > MOST_RINGS + BOARD.calls) return null;
  if (!state.book.every((room) => room === null || (typeof room === 'string' && Object.hasOwn(ROOMS, room)))) return null;
  if (!within(state.quiet, 0, BOARD.again) || !within(state.left, 0, 60)) return null;
  const whole = (value, high) => (Number.isInteger(value) && value >= 0 && value <= high ? value : -1);
  return { book: [...state.book], quiet: state.quiet, left: state.left, lifted: whole(state.lifted, state.book.length), heard: whole(state.heard, BOARD.calls - 1) };
}

/**
 * Which of two books counts, for everybody the same: at the first line where they differ the right answer wins over a wrong one,
 * and a wrong one over none at all. If one only goes on where the other ends, the longer one counts. Above 0: the first.
 */
export function compareBooks(calls, one, other) {
  let answered = 0;
  for (let i = 0; i < Math.min(one.length, other.length); i++) {
    if (one[i] !== other[i]) {
      const worth = (room) => (room === calls[answered] ? 2 : room === null ? 0 : 1);
      return worth(one[i]) - worth(other[i]) || (one[i] < other[i] ? 1 : -1);
    }
    if (one[i] === calls[answered]) answered += 1;
  }
  return one.length - other.length;
}

/**
 * Joins what somebody else knows to our own. Returns the events of the last line that is new to us, for the screen.
 * `trusted`: it comes from the leader, or we have asked for it. Anybody else can be two lines ahead of us at most.
 */
export function mergeBoard(board, state, { fromLeader = false, trusted = fromLeader } = {}) {
  const theirs = readBoard(state);
  if (!theirs || (!trusted && theirs.book.length > board.book.length + 2)) return [];
  const better = compareBooks(board.calls, theirs.book, board.book) > 0;
  board.heard = Math.max(board.heard, theirs.heard);
  if (better) { board.book = theirs.book; board.lifted = -1; turnPage(board); }
  const same = compareBooks(board.calls, theirs.book, board.book) === 0;
  if (same && !board.open) {
    if (better || fromLeader) { board.quiet = theirs.quiet; board.left = Math.min(theirs.left, board.patience + BOARD.stays); }
    if (theirs.lifted === board.book.length && board.lifted < theirs.lifted) { board.lifted = theirs.lifted; board.left = Math.max(board.left, Math.min(theirs.left, board.patience)); }
  }
  return better ? tellLast(board) : [];
}
