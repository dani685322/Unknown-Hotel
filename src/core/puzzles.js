// The hotel's puzzles as pure rules: the library's padlock, the fuse box, and which halls have a gate or a hidden niche.
// Everything comes from the run's seed, so all players of a party stand before the same puzzle.

/** Signs for the padlock, on a field of 24 by 24. Drawn on the screen, on the paper and on the lock itself. */
export const SYMBOLS = {
  key: 'M8 3a5 5 0 1 0 2.1 9.500L12 14.400v2.100h2.200v2.200h2.300V21H21v-4.200l-8.400-8.400A5 5 0 0 0 8 3zm-.5 3.200a1.700 1.700 0 1 1 0 3.400 1.700 1.700 0 0 1 0-3.400z',
  bell: 'M12 2a1.600 1.600 0 0 1 1.600 1.600v.7A6 6 0 0 1 18 10v5l2 2.500V19H4v-1.500L6 15v-5a6 6 0 0 1 4.400-5.700v-.7A1.600 1.600 0 0 1 12 2zM9.500 20.300h5a2.500 2.500 0 0 1-5 0z',
  moon: 'M15 2.500A9.600 9.600 0 1 0 21.500 16 8 8 0 0 1 15 2.500z',
  hourglass: 'M5 2h14v2.500h-1.500c0 4-2.300 5.500-4 7.500 1.700 2 4 3.500 4 7.500H19V22H5v-2.500h1.500c0-4 2.300-5.500 4-7.500-1.700-2-4-3.500-4-7.500H5z',
  eye: 'M1.500 12C4 7.500 7.800 5.500 12 5.500s8 2 10.500 6.500c-2.500 4.500-6.300 6.500-10.500 6.500S4 16.500 1.500 12zM12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8zm0 2.200a1.800 1.800 0 1 1 0 3.600 1.800 1.800 0 0 1 0-3.600z',
  candle: 'M12 1.500c2.200 2.600 2.800 3.800 2.800 5a2.800 2.800 0 0 1-5.600 0c0-1.200.6-2.400 2.800-5zM9 11h6v8h4v2.500H5V19h4z',
  crown: 'M2.500 7l4.700 4L12 4l4.800 7 4.700-4-2 10.500h-15zM4.500 19h15v2.500h-15z',
  spade: 'M12 2c3 4 8 6.500 8 11a4.200 4.200 0 0 1-7 3.200c.2 2.300 1 3.800 2.500 5.300h-7c1.500-1.500 2.300-3 2.500-5.300A4.200 4.200 0 0 1 4 13c0-4.500 5-7 8-11z',
};
export const WHEELS = 5;

function shuffled(list, rng) {
  const all = [...list];
  for (let i = all.length - 1; i > 0; i--) { const j = Math.floor(rng() * (i + 1)); [all[i], all[j]] = [all[j], all[i]]; }
  return all;
}

// ---------------------------------------------------------------- the library's padlock
/** Every book shows a sign and a digit. The order of the signs stands on a paper; without it nobody knows which digit goes where. */
export function makePadlock(rng) {
  const books = shuffled(Object.keys(SYMBOLS), rng).slice(0, WHEELS).map((symbol) => ({ symbol, digit: Math.floor(rng() * 10) }));
  const order = shuffled(books.keys(), rng);
  return { books, order, code: order.map((book) => books[book].digit) };
}

/** What a player knows so far: the wheels in order once the paper is found, before that only the books' signs and digits. */
export function padlockNotes({ books, order }, taken, paper) {
  if (paper) return order.map((book) => ({ symbol: books[book].symbol, digit: taken.has(book) ? books[book].digit : null }));
  return [...taken].sort((a, b) => a - b).filter((book) => books[book]).map((book) => ({ ...books[book] }));
}

export const turnWheel = (digits, wheel, by) => digits.map((digit, i) => (i === wheel ? (digit + by + 10) % 10 : digit));
export const padlockOpens = ({ code }, digits) => code.every((digit, i) => digit === digits[i]);

/** What to say when all five wheels are set and the lock stays shut. */
export const lockAnswer = (books, paper) => (!paper ? 'It stays shut. The signs are not in the right order yet: look for the note on a table.'
  : books < WHEELS ? `It stays shut. ${WHEELS - books} of the books are still missing.`
    : 'It stays shut. Compare each wheel with the sign above it.');

/** Where the paper may lie: on the reading tables, away from the books that can lie there too. */
export const PAPER_SPOTS = [
  { x: -4.95, y: 0.785, z: -26.05, rotY: 0.2 }, { x: 5.0, y: 0.785, z: -20.05, rotY: -0.3 },
  { x: -4.95, y: 0.785, z: -20.1, rotY: 2.9 }, { x: 4.0, y: 0.785, z: -25.95, rotY: 0.1 },
];
export const choosePaperSpot = (rng, spots = PAPER_SPOTS) => spots[Math.floor(rng() * spots.length)];

// ---------------------------------------------------------------- the power house behind Door 100
export const FUSES = 5;
/** The fuse box stands beside the lift. Fuses lie about in all corners of the room; all of this in room coordinates. */
export const FUSE_BOX = { x: 3.9, y: 0.85, z: -27.42, rotY: 0, half: 0.68, deep: 0.36 };
export const FUSE_SPOTS = [
  { x: -8.8, z: -3.4 }, { x: -8.6, z: -12.9 }, { x: 8.9, z: -9.2 }, { x: 9.0, z: -21.6 }, { x: -9.1, z: -20.2 },
  { x: -4.4, z: -17.1 }, { x: 4.4, z: -17.1 }, { x: 4.4, z: -11.9 }, { x: -4.4, z: -11.9 }, { x: 4.4, z: -3.2 }, { x: -6.6, z: -25.4 },
];
/** Five places, spread over both halves of the room. */
export function chooseFuseSpots(rng, spots = FUSE_SPOTS) {
  const left = shuffled(spots.filter(({ x }) => x < 0), rng);
  const right = shuffled(spots.filter(({ x }) => x > 0), rng);
  const more = rng() < 0.5;
  return [...left.slice(0, more ? 3 : 2), ...right.slice(0, more ? 2 : 3)];
}
/** The Figure's round through the power house: down one side, up the other, across the middle. */
export const POWER_PATROL = [
  { x: 0, z: -4.4 }, { x: 0, z: -12 }, { x: 0, z: -24.6 }, { x: 7.7, z: -24.6 }, { x: 7.9, z: -12 }, { x: 7.7, z: -4.2 }, { x: 0, z: -4.4 },
  { x: -7.7, z: -4.4 }, { x: -7.7, z: -12 }, { x: -7.7, z: -24.4 }, { x: 0, z: -24.6 }, { x: 0, z: -12 },
];

// ---------------------------------------------------------------- the lift ride at the end
export const RIDE_SECONDS = 7.5;
const clamp = (value) => Math.max(0, Math.min(1, value));
const ease = (value) => { const t = clamp(value); return t * t * (3 - 2 * t); };
/** Stepping in, turning round, the gate closing, the climb in metres and the white at the end, each at `time` seconds. */
export const liftRide = (time) => ({
  inside: ease(time / 1.1), turned: ease((time - 0.5) / 0.9), gate: time < 1.4 ? ease(time / 0.7) : 1 - ease((time - 1.4) / 0.6),
  height: time < 2.6 ? 0 : 0.55 * (time - 2.6) ** 2, white: clamp((time - RIDE_SECONDS + 1.6) / 1.3), done: time >= RIDE_SECONDS,
});
