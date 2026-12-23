// The small sounds of the rooms: drips, a clock, a crackling range, and in the hallways now and then something that makes you stop.
// Each room has a few of them, and each comes at its own uneven pace from its own side. Added to the game's SoundEngine.
import { puff, thunder, tone } from './hotelSounds.js';

const between = (low, high) => low + Math.random() * (high - low);
const pick = (list) => list[Math.floor(Math.random() * list.length)];

// ---------------------------------------------------------------- the sounds: each gets the context, where to play, when, and how loud
const drip = (ctx, out, at, level) => {
  const pitch = between(900, 1500);
  tone(ctx, out, at, { from: pitch, to: pitch * 1.7, level: 0.09 * level, attack: 0.002, length: 0.07 });
  tone(ctx, out, at + 0.09, { from: pitch * 0.8, to: pitch * 1.3, level: 0.03 * level, attack: 0.002, length: 0.09 });
};
const crackle = (ctx, out, at, level) => { for (let i = 0; i < 5; i++) puff(ctx, out, at + Math.random() * 0.5, { type: 'highpass', from: between(1800, 4200), level: between(0.04, 0.13) * level, attack: 0.001, length: between(0.01, 0.035) }); };
const clink = (ctx, out, at, level) => { for (const [late, pitch] of [[0, between(1500, 2300)], [0.07, between(2000, 3000)]]) { tone(ctx, out, at + late, { type: 'triangle', from: pitch, level: 0.05 * level, length: 0.5 }); tone(ctx, out, at + late, { from: pitch * 2.76, level: 0.02 * level, length: 0.3 }); } };
const creak = (ctx, out, at, level) => { const start = between(150, 260); for (let i = 0; i < 9; i++) tone(ctx, out, at + i * between(0.04, 0.075), { type: 'sawtooth', from: start * (1 + i * 0.045), level: 0.062 * level, attack: 0.004, length: 0.05 }); };
const tick = (ctx, out, at, level) => { puff(ctx, out, at, { type: 'bandpass', from: 2300, q: 5, level: 0.4 * level, attack: 0.001, length: 0.02 }); puff(ctx, out, at + 0.5, { type: 'bandpass', from: 1700, q: 5, level: 0.33 * level, attack: 0.001, length: 0.022 }); };
const thump = (ctx, out, at, level) => { tone(ctx, out, at, { from: 74, to: 40, level: 0.17 * level, attack: 0.01, length: 0.22 }); puff(ctx, out, at, { from: 320, to: 110, level: 0.08 * level, attack: 0.01, length: 0.16 }); };
const flap = (ctx, out, at, level) => { puff(ctx, out, at, { type: 'bandpass', from: 700, to: 1500, q: 0.8, level: 0.2 * level, attack: 0.07, length: 0.3 }); };
const gust = (ctx, out, at, level) => { puff(ctx, out, at, { type: 'bandpass', from: 320, to: 760, q: 1.6, level: 0.2 * level, attack: 1.2, length: 3.6 }); };
const zap = (ctx, out, at, level) => { for (let i = 0; i < 6; i++) puff(ctx, out, at + i * between(0.02, 0.05), { type: 'highpass', from: 2600, level: 0.12 * level, attack: 0.001, length: 0.018 }); tone(ctx, out, at, { type: 'sawtooth', from: 100, level: 0.05 * level, length: 0.24 }); };
const farDoor = (ctx, out, at, level) => { puff(ctx, out, at, { from: 420, to: 60, level: 0.3 * level, attack: 0.003, length: 0.5 }); tone(ctx, out, at, { from: 82, to: 44, level: 0.16 * level, length: 0.5 }); };
const stepsAbove = (ctx, out, at, level) => { const count = 4 + Math.floor(Math.random() * 4); for (let i = 0; i < count; i++) { const when = at + i * between(0.52, 0.62); tone(ctx, out, when, { from: 92, to: 50, level: 0.12 * level, length: 0.13 }); puff(ctx, out, when, { from: 260, to: 100, level: 0.09 * level, length: 0.1 }); } };
const pipes = (ctx, out, at, level) => { const count = 3 + Math.floor(Math.random() * 3); for (let i = 0; i < count; i++) { const when = at + i * between(0.17, 0.3); tone(ctx, out, when, { type: 'triangle', from: 330, to: 300, level: 0.05 * level, length: 0.3 }); tone(ctx, out, when, { from: 872, level: 0.025 * level, length: 0.24 }); } };
const scratch = (ctx, out, at, level) => { for (let i = 0; i < 4; i++) puff(ctx, out, at + i * 0.17, { type: 'bandpass', from: between(1800, 2600), to: between(900, 1300), q: 2.5, level: 0.2 * level, attack: 0.02, length: 0.14 }); };
/** A small bird: a few quick notes that slide. */
const bird = (ctx, out, at, level) => { const count = 2 + Math.floor(Math.random() * 5); const pitch = between(2600, 4200); for (let i = 0; i < count; i++) { const from = pitch * between(0.92, 1.12); tone(ctx, out, at + i * between(0.09, 0.15), { from, to: from * between(1.15, 1.45), level: 0.045 * level, attack: 0.01, length: between(0.05, 0.1) }); } };
/** A blackbird on the roof: slower, lower, like a question. */
const blackbird = (ctx, out, at, level) => { let when = at; for (const step of [0, 4, 7, 5, 9]) { if (Math.random() < 0.25) continue; const from = 1250 * 2 ** (step / 12); tone(ctx, out, when, { from, to: from * between(0.96, 1.08), level: 0.05 * level, attack: 0.02, length: between(0.14, 0.3) }); when += between(0.16, 0.32); } };
const page = (ctx, out, at, level) => { puff(ctx, out, at, { type: 'bandpass', from: 2200, to: 4600, q: 0.7, level: 0.06 * level, attack: 0.08, length: 0.24 }); };
const kettle = (ctx, out, at, level) => { tone(ctx, out, at, { from: 1900, to: 2140, level: 0.012 * level, attack: 0.8, length: 2.6 }); puff(ctx, out, at, { type: 'highpass', from: 3800, level: 0.02 * level, attack: 0.8, length: 2.6 }); };

/** The bell board of the servants: one small bell on its spring, rung from a room nobody has booked. */
const servantBell = (ctx, out, at, level) => { const pitch = pick([1568, 1760, 1976, 2349]); for (let i = 0; i < 5; i++) { tone(ctx, out, at + i * 0.13, { type: 'triangle', from: pitch, level: (0.06 * level) / (1 + i * 0.35), attack: 0.002, length: 0.5 }); tone(ctx, out, at + i * 0.13, { from: pitch * 2.7, level: (0.018 * level) / (1 + i * 0.35), length: 0.25 }); } };
/** Steam that finds its way out of an old valve. */
const steam = (ctx, out, at, level) => { puff(ctx, out, at, { type: 'highpass', from: 2400, to: 3600, level: 0.055 * level, attack: 0.12, length: 1.1 }); };

/** Small stones that come loose and roll. */
const pebbles = (ctx, out, at, level) => { let when = at; const count = 3 + Math.floor(Math.random() * 5); for (let i = 0; i < count; i++) { puff(ctx, out, when, { type: 'bandpass', from: between(900, 2200), q: 3, level: (0.2 * level) / (1 + i * 0.3), attack: 0.001, length: 0.03 }); when += between(0.05, 0.2) * (1 - i * 0.06); } };
const chain = (ctx, out, at, level) => { const count = 5 + Math.floor(Math.random() * 5); for (let i = 0; i < count; i++) { const when = at + i * between(0.06, 0.13); tone(ctx, out, when, { type: 'triangle', from: between(1300, 2100), level: 0.035 * level, attack: 0.001, length: 0.14 }); puff(ctx, out, when, { type: 'highpass', from: 3000, level: 0.03 * level, attack: 0.001, length: 0.03 }); } };
/** Water that finds a way through a pipe under the floor. */
const gurgle = (ctx, out, at, level) => { for (let i = 0; i < 7; i++) { const when = at + i * between(0.09, 0.19); const from = between(150, 340); tone(ctx, out, when, { from, to: from * between(1.3, 2.1), level: 0.07 * level, attack: 0.02, length: 0.12 }); } };
/** Three knocks on the other side of the rock. */
const knock = (ctx, out, at, level) => { for (const later of [0, 0.42, 0.84]) { tone(ctx, out, at + later, { from: 150, to: 70, level: 0.16 * level, attack: 0.002, length: 0.12 }); puff(ctx, out, at + later, { type: 'bandpass', from: 700, q: 2, level: 0.1 * level, attack: 0.001, length: 0.05 }); } };

/** Notes of a tune that somebody plays far away, as [half tones above A3, beats]. */
const TUNES = [
  [[12, 1], [16, 1], [19, 1], [24, 2], [23, 1], [19, 3], [17, 1], [16, 1], [14, 1], [12, 3]],
  [[7, 2], [12, 1], [15, 2], [14, 1], [12, 1], [11, 1], [12, 1], [7, 3], [8, 2], [7, 1], [3, 3]],
  [[0, 1], [7, 1], [12, 1], [10, 2], [8, 1], [7, 1], [5, 1], [3, 1], [2, 3]],
];
const musicBox = (ctx, out, at, level) => {
  let when = at;
  for (const [note, beats] of pick(TUNES)) {
    const pitch = 440 * 2 ** (note / 12);
    tone(ctx, out, when, { from: pitch, level: 0.05 * level, length: 1.3 });
    tone(ctx, out, when, { from: pitch * 3.01, level: 0.008 * level, length: 0.6 });
    when += beats * 0.36 * between(0.97, 1.05); // the spring is running down
  }
};
const humming = (ctx, out, at, level) => {
  let when = at;
  for (const [note, beats] of pick(TUNES)) {
    const pitch = 220 * 2 ** (note / 12);
    tone(ctx, out, when, { from: pitch * 0.985, to: pitch, level: 0.055 * level, attack: 0.12, length: beats * 0.46 + 0.15 });
    tone(ctx, out, when, { type: 'triangle', from: pitch * 2, level: 0.005 * level, attack: 0.15, length: beats * 0.42 });
    when += beats * 0.46;
  }
};

/**
 * What a guest's room sounds like down the line of the night switchboard (core/switchboard.js names them): [sound, loudness, how often, seconds between].
 * The quiet ones are lifted, and a short one comes several times, so that nobody misses it.
 */
export const CALL_SOUNDS = {
  musicBox: [musicBox, 2.2, 1, 0], stepsAbove: [stepsAbove, 1.5, 2, 0.27], kettle: [kettle, 8, 1, 0], clink: [clink, 2, 4, 0.55], thump: [thump, 2.4, 4, 0.62], flap: [flap, 1.5, 3, 0.75],
  gurgle: [gurgle, 1.7, 2, 1.2], drip: [drip, 1.6, 4, 0.62], humming: [humming, 2, 1, 0], creak: [creak, 1.7, 2, 1.1], page: [page, 5, 3, 0.8], tick: [tick, 1.2, 3, 1],
  gust: [gust, 1.6, 1, 0], thunder: [thunder, 0.4, 1, 0], pebbles: [pebbles, 2, 4, 0.6], steam: [steam, 3.4, 2, 1.25],
};

/** For every room: [sound, shortest and longest pause in seconds, loudness]. */
const HALL = [[farDoor, 24, 70, 0.5], [stepsAbove, 28, 80, 0.8], [pipes, 20, 60, 0.8], [creak, 14, 40, 0.8], [musicBox, 90, 200, 0.4]];
export const ROOM_SOUNDS = {
  standard: HALL, locked: HALL, dupe: HALL, reception: [[tick, 1, 1, 0.5], [creak, 18, 45, 0.7], [farDoor, 30, 80, 0.4]],
  dark: [[scratch, 12, 34, 0.9], [creak, 10, 26, 1], [drip, 5, 14, 0.8], [stepsAbove, 26, 60, 1]],
  // two shapes of hallways that are places of their own
  service: [[drip, 1.8, 5, 0.9], [pipes, 7, 20, 1], [steam, 9, 24, 0.9], [servantBell, 24, 60, 0.7], [farDoor, 30, 80, 0.5]],
  scullery: [[drip, 1.2, 3.6, 1], [clink, 9, 24, 0.7], [steam, 8, 22, 1], [servantBell, 26, 60, 0.6]],
  linenway: [[flap, 6, 15, 0.8], [thump, 1.5, 1.5, 0.3], [steam, 10, 26, 0.7], [servantBell, 24, 56, 0.7]],
  landing: [[stepsAbove, 12, 30, 1.1], [creak, 8, 22, 1], [servantBell, 20, 50, 0.7], [farDoor, 22, 60, 0.7]],
  backhall: [[tick, 1, 1, 0.8], [servantBell, 10, 24, 0.8], [stepsAbove, 18, 44, 0.9]],
  timeoffice: [[tick, 1, 1, 0.35], [bird, 5, 14, 0.4], [creak, 16, 40, 0.5]],
  salon: [[crackle, 0.7, 2, 0.75], [tick, 1, 1, 0.4], [creak, 14, 34, 0.7], [musicBox, 50, 110, 0.45]],
  // the Cellars: every depth, and its big rooms
  vaults: [[drip, 2, 6, 0.8], [creak, 14, 36, 0.8], [clink, 16, 44, 0.6], [farDoor, 24, 70, 0.6], [stepsAbove, 30, 80, 0.9]],
  works: [[pipes, 5, 16, 1], [steam, 6, 18, 1], [drip, 1.4, 4, 0.9], [thump, 1.9, 1.9, 0.35], [creak, 18, 40, 0.8]],
  mine: [[pebbles, 5, 16, 1], [creak, 7, 20, 1.1], [drip, 3, 9, 0.7], [chain, 14, 40, 0.8], [farDoor, 40, 100, 0.4]],
  luggage: [[chain, 11, 32, 0.7], [creak, 7, 20, 1], [stepsAbove, 16, 44, 0.9], [farDoor, 22, 60, 0.6], [servantBell, 40, 90, 0.4]],
  drowned: [[drip, 0.7, 2.4, 0.9], [gurgle, 6, 16, 1], [creak, 16, 40, 0.8], [clink, 20, 50, 0.5]],
  deep: [[pebbles, 6, 18, 1], [drip, 2.4, 7, 0.8], [gust, 9, 22, 0.9], [knock, 22, 60, 0.9], [creak, 10, 28, 1]],
  engine: [[thump, 1.2, 1.2, 0.7], [steam, 4, 12, 1.1], [pipes, 8, 22, 1], [chain, 12, 34, 0.8], [zap, 14, 40, 0.5]],
  winehall: [[drip, 1.6, 5, 0.9], [clink, 9, 26, 0.8], [creak, 8, 22, 1], [gurgle, 14, 36, 0.6]],
  cistern: [[drip, 0.5, 1.8, 1], [gurgle, 5, 13, 1], [farDoor, 26, 70, 0.5]],
  icehouse: [[drip, 1.6, 5, 0.7], [crackle, 3, 9, 0.8], [gust, 8, 18, 0.9], [knock, 24, 60, 0.7]],
  cavern: [[drip, 1, 3.4, 0.9], [gust, 7, 17, 1.2], [pebbles, 5, 15, 1], [chain, 18, 44, 0.6]],
  workshop: [[tick, 1, 1, 0.5], [creak, 7, 20, 1], [scratch, 14, 36, 0.7], [musicBox, 34, 70, 0.6]],
  lake: [[drip, 1, 3, 1], [gurgle, 5, 14, 1.1], [gust, 9, 20, 1.1], [knock, 30, 70, 0.6]],
  boilerhouse: [[thump, 1.4, 1.4, 0.5], [steam, 5, 14, 1], [pipes, 8, 22, 0.9], [crackle, 0.7, 2.2, 0.8]],
  winder: [[chain, 7, 18, 1], [zap, 6, 16, 0.6], [creak, 9, 24, 1], [steam, 8, 20, 0.9]],
  dining: [[musicBox, 20, 38, 0.9], [clink, 9, 24, 0.7], [creak, 14, 34, 0.7]],
  kitchen: [[crackle, 0.6, 1.8, 0.9], [drip, 2.2, 4.5, 0.9], [clink, 8, 20, 0.9], [farDoor, 40, 90, 0.4]],
  glasshouse: [[drip, 0.7, 2.6, 0.7], [gust, 9, 20, 1], [creak, 14, 30, 0.8]],
  laundry: [[thump, 1.5, 1.5, 0.8], [drip, 1.4, 4, 0.9], [flap, 5, 12, 0.9]],
  bath: [[drip, 0.8, 2.8, 1], [gurgle, 9, 22, 0.7], [gust, 12, 30, 0.6], [stepsAbove, 40, 90, 0.5]],
  ballroom: [[musicBox, 9, 16, 1], [creak, 7, 18, 0.7], [clink, 16, 40, 0.5]],
  theatre: [[page, 5, 15, 1], [creak, 6, 17, 0.9], [clink, 24, 60, 0.4], [humming, 50, 100, 0.5]],
  bedrooms: [[tick, 1, 1, 0.7], [humming, 22, 44, 0.8], [creak, 9, 24, 0.9]],
  longhall: [[farDoor, 14, 30, 0.7], [creak, 8, 20, 0.9], [musicBox, 45, 80, 0.35], [stepsAbove, 20, 50, 0.7]],
  dawn: [[bird, 0.7, 2.4, 0.9], [bird, 1.6, 5, 0.5], [blackbird, 3.5, 7, 1], [gust, 9, 16, 0.5]],
  lostproperty: [[tick, 1, 1, 0.45], [crackle, 0.7, 2.2, 0.6], [musicBox, 26, 50, 0.8], [kettle, 14, 30, 1]],
  library: [[page, 11, 30, 0.9], [creak, 12, 30, 0.9], [tick, 1, 1, 0.3]],
  courtyard: [[gust, 7, 15, 1.2], [creak, 16, 40, 0.8]],
  seek: [],
  finale: [[zap, 3, 9, 0.8], [pipes, 9, 24, 1], [drip, 3, 9, 0.7]], // the power house, as before the switchboard came (and as it is again)
  checkout: [[farDoor, 26, 70, 0.4], [pipes, 18, 50, 0.4]], // the lobby in the morning, if the switchboard comes back: nothing that could be taken for a call at it
};

/** What is heard in a hallway: the name of its sounds. The dark rooms keep their own. */
export const soundsOf = ({ roomType, variation, depth, setting }) => (depth ? (ROOM_SOUNDS[setting] && !['reception', 'standard', 'locked', 'dupe'].includes(roomType) ? setting : depth) : roomType !== 'dark' && ROOM_SOUNDS[variation] ? variation : roomType);

export const roomSoundMethods = {
  /** A leaking pipe, for as many seconds as it blows. */
  playSteam(near, seconds) {
    if (!this.ctx || this.ctx.state !== 'running') return;
    puff(this.ctx, this.masterGain, this.ctx.currentTime, { type: 'highpass', from: 2100, to: 3400, level: 0.02 + near * near * 0.13, attack: 0.08, length: seconds + 0.15 });
  },
  /** A drop of water that hits the floor near you. */
  playDrop(near) {
    if (!this.ctx || this.ctx.state !== 'running') return;
    drip(this.ctx, this.masterGain, this.ctx.currentTime, 0.4 + near * 0.9);
  },
  /** Call every frame with the kind of room the player is in. Writes each sound a little ahead of time. */
  updateRoomSounds(roomType) {
    if (!this.ctx || this.ctx.state !== 'running') return;
    const now = this.ctx.currentTime;
    if (roomType !== this.roomSoundsOf) { // nothing starts in the very moment of coming in
      this.roomSoundsOf = roomType;
      this.roomClocks = (ROOM_SOUNDS[roomType] ?? HALL).map(([, low, high]) => now + 0.8 + (low === high ? 0 : Math.random() * high * 0.7));
    }
    (ROOM_SOUNDS[roomType] ?? HALL).forEach(([play, low, high, level], i) => {
      if (this.roomClocks[i] > now + 0.25) return;
      const at = Math.max(now, this.roomClocks[i]);
      this.roomClocks[i] = at + between(low, high);
      const side = this.ctx.createStereoPanner();
      side.pan.value = low === high ? 0.35 : between(-0.85, 0.85); // clocks and machines stay where they are
      side.connect(this.masterGain);
      play(this.ctx, side, at, level);
      setTimeout(() => side.disconnect(), 14_000);
    });
  },
};

export function installRoomSounds(SoundEngine) {
  Object.assign(SoundEngine.prototype, roomSoundMethods);
}
