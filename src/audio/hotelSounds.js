// Footsteps, doors, drawers and music, all made with Web Audio while playing: there are no sound files to load.
// Added to the game's SoundEngine. Everything takes a context, so tests can render it without speakers.
import { SPECIAL_ROOMS } from '../world/specialRooms.js';
import { chaseThemeMaking } from './chaseTheme.js';

const noiseBuffers = new WeakMap();
/** Two seconds of white noise, made once per audio context. */
function noise(ctx) {
  if (!noiseBuffers.has(ctx)) {
    const buffer = ctx.createBuffer(1, ctx.sampleRate * 2, ctx.sampleRate);
    const data = buffer.getChannelData(0);
    for (let i = 0; i < data.length; i++) data[i] = Math.random() * 2 - 1;
    noiseBuffers.set(ctx, buffer);
  }
  return noiseBuffers.get(ctx);
}

/** A burst of filtered noise: scuffs, creaks, cloth, paper. */
export function puff(ctx, out, at, { type = 'lowpass', from, to = from, q = 0.8, level, attack = 0.004, length }) {
  const source = ctx.createBufferSource();
  source.buffer = noise(ctx);
  source.loop = true; // long sounds, such as thunder, are longer than the noise
  const filter = ctx.createBiquadFilter();
  filter.type = type;
  filter.Q.value = q;
  filter.frequency.setValueAtTime(from, at);
  filter.frequency.exponentialRampToValueAtTime(Math.max(30, to), at + length);
  const gain = ctx.createGain();
  gain.gain.setValueAtTime(0.0001, at);
  gain.gain.exponentialRampToValueAtTime(level, at + attack);
  gain.gain.exponentialRampToValueAtTime(0.0001, at + length);
  source.connect(filter).connect(gain).connect(out);
  source.start(at, Math.random() * 1.5);
  source.stop(at + length + 0.02);
}

/** A tone that dies away: knocks, bells, plucked strings. */
export function tone(ctx, out, at, { type = 'sine', from, to = from, level, attack = 0.003, length, detune = 0 }) {
  const osc = ctx.createOscillator();
  osc.type = type;
  osc.detune.value = detune;
  osc.frequency.setValueAtTime(from, at);
  if (to !== from) osc.frequency.exponentialRampToValueAtTime(to, at + length);
  const gain = ctx.createGain();
  gain.gain.setValueAtTime(0.0001, at);
  gain.gain.exponentialRampToValueAtTime(level, at + attack);
  gain.gain.exponentialRampToValueAtTime(0.0001, at + length);
  osc.connect(gain).connect(out);
  osc.start(at);
  osc.stop(at + length + 0.02);
}

/** Thunder that rolls for four seconds. */
export function thunder(ctx, out, at, level) {
  puff(ctx, out, at, { from: 300, to: 60, level: 2 * level, attack: 0.25, length: 3.4 });
  puff(ctx, out, at + 0.6, { from: 170, to: 45, level: 1.7 * level, attack: 0.5, length: 3.8 });
}

/** What the floor of each kind of room is made of. */
export const floorOf = (roomType) => ({ courtyard: 'stone', finale: 'metal', library: 'carpet', seek: 'wood' }[roomType] ?? SPECIAL_ROOMS[roomType]?.floor ?? 'carpet');

const STEPS = {
  carpet: (ctx, out, at, soft) => { puff(ctx, out, at, { from: 420, to: 160, level: 0.2 * soft, length: 0.11 }); tone(ctx, out, at, { from: 86, to: 42, level: 0.14 * soft, length: 0.09 }); },
  wood: (ctx, out, at, soft) => { tone(ctx, out, at, { type: 'triangle', from: 168, to: 70, level: 0.2 * soft, length: 0.08 }); puff(ctx, out, at, { type: 'bandpass', from: 900, to: 380, q: 1.6, level: 0.12 * soft, length: 0.07 }); },
  stone: (ctx, out, at, soft) => { puff(ctx, out, at, { type: 'bandpass', from: 1900, to: 700, q: 0.9, level: 0.2 * soft, length: 0.06 }); tone(ctx, out, at, { from: 110, to: 55, level: 0.1 * soft, length: 0.06 }); puff(ctx, out, at + 0.02, { type: 'highpass', from: 3200, level: 0.035 * soft, attack: 0.02, length: 0.14 }); },
  water: (ctx, out, at, soft) => { puff(ctx, out, at, { type: 'bandpass', from: 700, to: 1900, q: 0.8, level: 0.2 * soft, attack: 0.012, length: 0.17 }); puff(ctx, out, at + 0.07, { type: 'highpass', from: 2600, level: 0.06 * soft, attack: 0.02, length: 0.2 }); tone(ctx, out, at + 0.03, { from: 260, to: 520, level: 0.05 * soft, attack: 0.01, length: 0.1 }); },
  metal: (ctx, out, at, soft) => { tone(ctx, out, at, { type: 'triangle', from: 240, to: 196, level: 0.11 * soft, length: 0.2 }); tone(ctx, out, at, { from: 623, to: 610, level: 0.03 * soft, length: 0.26 }); puff(ctx, out, at, { type: 'bandpass', from: 1500, to: 800, level: 0.12 * soft, length: 0.05 }); },
};

// ---------------------------------------------------------------- music
// Slow chords in the background, as steps of a scale above a low note. Each mood drifts between its chords without a beat.
const semitone = (root, steps) => root * 2 ** (steps / 12);
const MOODS = {
  standard: { root: 55, chords: [[0, 7, 15], [-2, 5, 13], [-4, 3, 12], [-5, 7, 11]], bar: 11, level: 0.05, cutoff: 420 },
  dark: { root: 46.2, chords: [[0, 6, 13], [1, 7, 12], [0, 5, 11]], bar: 14, level: 0.055, cutoff: 260 },
  library: { root: 58.3, chords: [[0, 7, 14], [3, 10, 14], [-4, 3, 12]], bar: 13, level: 0.034, cutoff: 520 },
  courtyard: { root: 65.4, chords: [[0, 7, 16], [-3, 4, 12], [5, 9, 16], [-5, 2, 11]], bar: 12, level: 0.036, cutoff: 760 },
  finale: { root: 49, chords: [[0, 7, 12], [1, 8, 13], [3, 10, 15], [0, 7, 14]], bar: 8, level: 0.055, cutoff: 600 },
};
MOODS.longhall = { root: 43.7, chords: [[0, 6, 11], [0, 5, 13], [-1, 6, 12]], bar: 15, level: 0.05, cutoff: 340 };
MOODS.dawn = { root: 65.4, chords: [[0, 7, 16], [5, 12, 21], [-3, 9, 16], [7, 14, 23], [0, 12, 19]], bar: 7, level: 0.075, cutoff: 1500 };
MOODS.cellar = { root: 41.2, chords: [[0, 7, 13], [-1, 6, 12], [0, 5, 11], [-4, 3, 13]], bar: 14, level: 0.055, cutoff: 300 }; // the halls under the hotel
MOODS.locked = MOODS.dupe = MOODS.reception = MOODS.standard;

/** One chord that swells and fades over `bar` seconds, overlapping the next. */
function pad(ctx, out, at, mood, steps) {
  const filter = ctx.createBiquadFilter();
  filter.type = 'lowpass';
  filter.frequency.setValueAtTime(mood.cutoff * 0.6, at);
  filter.frequency.linearRampToValueAtTime(mood.cutoff, at + mood.bar * 0.5);
  filter.frequency.linearRampToValueAtTime(mood.cutoff * 0.6, at + mood.bar * 1.3);
  const swell = ctx.createGain();
  swell.gain.setValueAtTime(0.0001, at);
  swell.gain.linearRampToValueAtTime(mood.level, at + mood.bar * 0.45);
  swell.gain.linearRampToValueAtTime(0.0001, at + mood.bar * 1.3);
  filter.connect(swell).connect(out);
  steps.forEach((step, voice) => [-5, 6].forEach((detune) => {
    const osc = ctx.createOscillator();
    osc.type = voice === 0 ? 'triangle' : 'sawtooth';
    osc.frequency.value = semitone(mood.root * (voice === 0 ? 1 : 2), step);
    osc.detune.value = detune + voice * 2;
    const part = ctx.createGain();
    part.gain.value = voice === 0 ? 0.62 : 0.2;
    osc.connect(part).connect(filter);
    osc.start(at);
    osc.stop(at + mood.bar * 1.3 + 0.05);
  }));
}

/** One bar of the chase, in rolling threes like a hoop on boards: a wooden thump on every turn, low brass that leans into the next one, and keys between the beats. */
export const CHASE_BAR = 60 / 132 * 4;
const PUSH = [0, 0, 0, 0, 0, 3, 0, 0, 0, 5, 3, 1];
/** Our own chase theme (chaseTheme.js) is made at this rate. Until it is ready, the bars above play. */
const THEME_RATE = 22050;
function chaseBar(ctx, out, at, bar) {
  const beat = CHASE_BAR / 4;
  const third = beat / 3;
  const root = [49, 49, 58.27, 43.65][bar % 4];
  for (let i = 0; i < 4; i++) {
    tone(ctx, out, at + i * beat, { type: 'triangle', from: 112, to: 43, level: 0.36, length: 0.19 });
    puff(ctx, out, at + i * beat, { type: 'bandpass', from: 520, to: 210, q: 1.6, level: 0.15, length: 0.09 });
    puff(ctx, out, at + i * beat + third * 2, { type: 'bandpass', from: 380, to: 170, q: 1.6, level: 0.09, length: 0.07 });
  }
  const brass = ctx.createBiquadFilter(); // it opens a little more with every bar of four
  brass.type = 'lowpass';
  brass.Q.value = 2.2;
  brass.frequency.setValueAtTime(420 + (bar % 4) * 170, at);
  brass.frequency.linearRampToValueAtTime(760 + (bar % 4) * 260, at + CHASE_BAR);
  brass.connect(out);
  PUSH.forEach((step, i) => tone(ctx, brass, at + i * third, { type: 'sawtooth', from: semitone(root * 2, step), level: [0.1, 0.055, 0.12][i % 3], attack: 0.014, length: third * 0.92 }));
  [1, 4, 5, 7, 10, 11].forEach((i) => { // two keys that strike each other
    const pitch = 2150 + ((i * 5 + bar * 3) % 7) * 190;
    tone(ctx, out, at + i * third, { type: 'triangle', from: pitch, level: 0.026, length: 0.12 });
    tone(ctx, out, at + i * third + 0.012, { from: pitch * 1.47, level: 0.018, length: 0.17 });
  });
  if (bar % 4 === 3) [0, 7, 10].forEach((step, i) => tone(ctx, brass, at + beat * 2, { type: 'sawtooth', from: semitone(root * 4, step), level: 0.05, attack: beat * 1.3, length: beat * 1.95, detune: i * 6 - 6 })); // horns, once in four
}

export const hotelSounds = {
  now() { return this.ctx.currentTime; },

  playFootstep(crouching = false, floor = this.floor ?? 'carpet') {
    if (this.ctx) (STEPS[floor] ?? STEPS.carpet)(this.ctx, this.masterGain, this.now(), crouching ? 0.32 : 0.85 + Math.random() * 0.25);
  },

  /** A step on gravel. */
  playGravel() {
    if (!this.ctx) return;
    const at = this.now();
    for (let i = 0; i < 6; i++) puff(this.ctx, this.masterGain, at + Math.random() * 0.13, { type: 'bandpass', from: 2400 + Math.random() * 2600, q: 1.4, level: 0.05 + Math.random() * 0.06, attack: 0.003, length: 0.03 + Math.random() * 0.04 });
    puff(this.ctx, this.masterGain, at, { from: 380, to: 140, level: 0.1, length: 0.1 });
  },

  /** A heavy hotel door: the latch, a creak, and air. */
  playDoorOpen() {
    if (!this.ctx) return;
    const { ctx, masterGain: out } = this;
    const at = this.now();
    tone(ctx, out, at, { type: 'square', from: 310, to: 170, level: 0.12, length: 0.04 });
    puff(ctx, out, at, { type: 'bandpass', from: 2300, to: 1200, q: 2, level: 0.3, length: 0.05 });
    const creak = 300 + Math.random() * 90;
    for (let i = 0; i < 9; i++) tone(ctx, out, at + 0.07 + i * (0.026 + i * 0.0032), { type: 'sawtooth', from: creak + i * 13, to: creak * 0.8, level: 0.07 * (1 - i / 11), length: 0.03 });
    puff(ctx, out, at + 0.05, { from: 700, to: 170, level: 0.34, attack: 0.08, length: 0.5 });
  },

  playDrawerSlide(open = true) {
    if (!this.ctx) return;
    const { ctx, masterGain: out } = this;
    const at = this.now();
    puff(ctx, out, at, { type: 'bandpass', from: open ? 520 : 900, to: open ? 950 : 480, q: 1.1, level: 0.24, attack: 0.03, length: 0.2 });
    tone(ctx, out, at + 0.17, { type: 'triangle', from: open ? 150 : 118, to: 62, level: 0.24, length: 0.09 });
    [0, 0.045].forEach((later) => tone(ctx, out, at + 0.17 + later, { from: 1900 + later * 9000, level: 0.018, length: 0.06 })); // brass handles
  },

  /** In or out of a wardrobe: hinges, hanging coats, and the doors falling to. */
  playCloset(entering = true) {
    if (!this.ctx) return;
    const { ctx, masterGain: out } = this;
    const at = this.now();
    for (let i = 0; i < 7; i++) tone(ctx, out, at + i * 0.031, { type: 'sawtooth', from: 420 + i * 22, to: 330, level: 0.026, length: 0.03 });
    puff(ctx, out, at + 0.16, { type: 'bandpass', from: 1500, to: 600, level: 0.13, attack: 0.09, length: 0.34 });
    const shut = at + (entering ? 0.8 : 0.5);
    tone(ctx, out, shut, { type: 'triangle', from: 135, to: 52, level: 0.3, length: 0.14 });
    puff(ctx, out, shut, { from: 900, to: 200, level: 0.16, length: 0.1 });
  },

  playCoins(count = 4) {
    if (!this.ctx) return;
    const at = this.now();
    for (let i = 0; i < Math.min(8, count); i++) {
      const pitch = 2100 + Math.random() * 1500;
      [1, 1.51, 2.36].forEach((part, n) => tone(this.ctx, this.masterGain, at + 0.05 + i * 0.062, { from: pitch * part, level: 0.085 / (n + 1), length: 0.16 }));
    }
  },

  /** Paper, cloth and leather: taking a letter, a bandage, a book. */
  playRustle(volume = 1) {
    if (!this.ctx || volume <= 0.02) return;
    const at = this.now();
    [0, 0.07, 0.12].forEach((later) => puff(this.ctx, this.masterGain, at + later, { type: 'highpass', from: 2400, to: 3600, level: 0.1 * volume, attack: 0.02, length: 0.09 }));
  },

  /** A small brass click: a latch, a bolt, a hook. */
  playLockClick(level = 1) {
    if (!this.ctx) return;
    const at = this.now();
    puff(this.ctx, this.masterGain, at, { type: 'bandpass', from: 2600, to: 1500, q: 2.2, level: 0.16 * level, attack: 0.002, length: 0.05 });
    tone(this.ctx, this.masterGain, at, { type: 'triangle', from: 1180 + Math.random() * 120, level: 0.05 * level, length: 0.06 });
  },
  /** A lock springs open, and a bolt falls back. */
  playUnlock() {
    if (!this.ctx) return;
    const at = this.now();
    [0, 0.13].forEach((late) => tone(this.ctx, this.masterGain, at + late, { type: 'triangle', from: 760 + late * 2400, level: 0.13, length: 0.22 }));
    puff(this.ctx, this.masterGain, at, { type: 'bandpass', from: 1900, to: 700, q: 1.6, level: 0.26, length: 0.12 });
    puff(this.ctx, this.masterGain, at + 0.92, { from: 900, to: 160, level: 0.3, length: 0.24 });
    tone(this.ctx, this.masterGain, at + 0.92, { type: 'triangle', from: 410, to: 300, level: 0.12, length: 0.35 });
  },
  /** A guest door is locked from inside: the key turns, and the bolt falls into the frame. */
  playKeyTurn(level = 1) {
    if (!this.ctx) return;
    const { ctx, masterGain: out } = this;
    const at = this.now() + Math.random() * 0.12;
    for (let i = 0; i < 3; i++) puff(ctx, out, at + i * 0.055, { type: 'bandpass', from: 3100 - i * 260, q: 4, level: 0.09 * level, attack: 0.001, length: 0.022 });
    puff(ctx, out, at + 0.24, { type: 'bandpass', from: 1500, to: 620, q: 2, level: 0.24 * level, attack: 0.001, length: 0.06 });
    tone(ctx, out, at + 0.24, { type: 'triangle', from: 196, to: 92, level: 0.17 * level, length: 0.1 });
  },
  /** The Latchkey wakes: from all along the hall keys fly to it and thread themselves on, more and more of them, for so many seconds. */
  playKeysGather(seconds = 3.2) {
    if (!this.ctx || !(seconds > 0.3)) return;
    const { ctx, masterGain: out } = this;
    const at = this.now();
    puff(ctx, out, at, { type: 'bandpass', from: 900, to: 2600, q: 1.2, level: 0.16, attack: seconds * 0.7, length: seconds });
    for (let i = 0; i < 26; i++) {
      const when = at + seconds * Math.sqrt((i + 0.6) / 26) * 0.97; // the last ones come fastest
      const pitch = 1650 + ((i * 7) % 11) * 170 + i * 14;
      tone(ctx, out, when, { type: 'triangle', from: pitch, level: 0.09 + i * 0.003, attack: 0.002, length: 0.2 });
      tone(ctx, out, when + 0.008, { from: pitch * 1.53, level: 0.045, length: 0.26 });
    }
  },
  /** The ring stands up and falls into its first turn. */
  playHoopDrop() {
    if (!this.ctx) return;
    const { ctx, masterGain: out } = this;
    const at = this.now();
    tone(ctx, out, at, { type: 'triangle', from: 140, to: 40, level: 0.42, length: 0.34 });
    puff(ctx, out, at, { from: 900, to: 120, level: 0.4, attack: 0.002, length: 0.26 });
    [523, 791, 1187, 1733].forEach((pitch, i) => tone(ctx, out, at + 0.01 * i, { type: 'triangle', from: pitch, to: pitch * 0.985, level: 0.055, length: 0.9 - i * 0.12 }));
  },
  /** Two leaves fall together, and a brass bolt goes home. `level` is less when it happens far away. */
  playBolt(level = 1) {
    if (!this.ctx) return;
    const { ctx, masterGain: out } = this;
    const at = this.now();
    puff(ctx, out, at + 0.24, { from: 1000, to: 90, level: 0.5 * level, attack: 0.002, length: 0.24 });
    tone(ctx, out, at + 0.24, { type: 'triangle', from: 124, to: 46, level: 0.3 * level, length: 0.24 });
    puff(ctx, out, at + 0.36, { type: 'bandpass', from: 2300, to: 1500, q: 3, level: 0.26 * level, attack: 0.001, length: 0.06 });
    tone(ctx, out, at + 0.42, { type: 'triangle', from: 940, to: 880, level: 0.12 * level, length: 0.24 });
  },
  /** One of the keys fits: the bolt springs back and both leaves fly open. */
  playBoltGives(level = 1) {
    if (!this.ctx) return;
    const { ctx, masterGain: out } = this;
    const at = this.now();
    tone(ctx, out, at, { type: 'triangle', from: 1320, to: 1180, level: 0.13 * level, length: 0.12 });
    puff(ctx, out, at + 0.05, { type: 'bandpass', from: 1700, to: 500, q: 1.4, level: 0.42 * level, attack: 0.001, length: 0.12 });
    puff(ctx, out, at + 0.12, { from: 760, to: 80, level: 0.6 * level, attack: 0.002, length: 0.34 });
    tone(ctx, out, at + 0.12, { type: 'triangle', from: 150, to: 44, level: 0.3 * level, length: 0.26 });
  },
  /** Knuckles on a door, quick and frightened. */
  playKnocking() {
    if (!this.ctx) return;
    const { ctx, masterGain: out } = this;
    const at = this.now();
    for (let i = 0; i < 4; i++) {
      tone(ctx, out, at + i * 0.13, { type: 'triangle', from: 210, to: 96, level: 0.26, length: 0.09 });
      puff(ctx, out, at + i * 0.13, { type: 'bandpass', from: 820, to: 420, q: 1.8, level: 0.2, attack: 0.001, length: 0.05 });
    }
  },
  /** A lever, then a heavy gate going up tooth by tooth. */
  playGate() {
    if (!this.ctx) return;
    const at = this.now();
    puff(this.ctx, this.masterGain, at, { from: 700, to: 180, level: 0.34, length: 0.2 });
    tone(this.ctx, this.masterGain, at + 0.05, { type: 'square', from: 95, to: 60, level: 0.09, length: 0.25 });
    for (let i = 0; i < 9; i++) {
      const tooth = at + 0.34 + i * 0.233;
      puff(this.ctx, this.masterGain, tooth, { type: 'bandpass', from: 1500, to: 600, q: 1.8, level: 0.2, length: 0.09 });
      tone(this.ctx, this.masterGain, tooth, { type: 'sawtooth', from: 140 + (i % 2) * 24, to: 96, level: 0.05, length: 0.16 });
    }
    puff(this.ctx, this.masterGain, at + 2.45, { from: 420, to: 70, level: 0.42, length: 0.4 });
  },
  /** The iron door of the fuse box: the latch, hinges that groan under its weight, and the clank where it comes to rest. */
  playBoxDoor(open = true) {
    if (!this.ctx) return;
    const { ctx, masterGain: out } = this;
    const at = this.now();
    tone(ctx, out, at, { type: 'square', from: 230, to: 130, level: 0.1, length: 0.05 });
    for (let i = 0; i < 10; i++) tone(ctx, out, at + 0.06 + i * 0.072, { type: 'sawtooth', from: 150 + (open ? i : 9 - i) * 9, to: 118, level: 0.032, length: 0.085 });
    puff(ctx, out, at, { from: 430, to: 110, level: 0.2, attack: 0.25, length: 0.85 });
    const end = at + (open ? 0.92 : 0.66);
    puff(ctx, out, end, { from: 1300, to: 170, level: 0.34, length: 0.22 });
    tone(ctx, out, end, { type: 'triangle', from: 114, to: 54, level: 0.28, length: 0.36 });
  },
  /** A brass roller shutter rattles up into its drum. */
  playShutter() {
    if (!this.ctx) return;
    const at = this.now();
    for (let i = 0; i < 12; i++) puff(this.ctx, this.masterGain, at + i * 0.062, { type: 'bandpass', from: 2300 - i * 40, to: 1300, q: 2.4, level: 0.11, length: 0.045 });
    tone(this.ctx, this.masterGain, at + 0.78, { type: 'triangle', from: 320, to: 210, level: 0.14, length: 0.2 });
  },
  /** A knife switch: the blade swings, bites into its jaws, and hums. */
  playKnifeSwitch() {
    if (!this.ctx) return;
    const at = this.now();
    puff(this.ctx, this.masterGain, at, { type: 'highpass', from: 2400, to: 4200, level: 0.06, attack: 0.06, length: 0.16 });
    puff(this.ctx, this.masterGain, at + 0.19, { type: 'bandpass', from: 2100, to: 700, q: 1.6, level: 0.42, length: 0.08 });
    tone(this.ctx, this.masterGain, at + 0.19, { type: 'triangle', from: 190, to: 70, level: 0.32, length: 0.14 });
    tone(this.ctx, this.masterGain, at + 0.2, { type: 'sawtooth', from: 99, to: 97, level: 0.05, attack: 0.03, length: 0.45 });
  },
  /** The brass catch drops off the main lever and rings on its post. */
  playCatch() {
    if (!this.ctx) return;
    const at = this.now() + 0.4;
    puff(this.ctx, this.masterGain, at, { from: 900, to: 180, level: 0.3, length: 0.16 });
    [1, 2.76].forEach((part, i) => tone(this.ctx, this.masterGain, at + 0.02, { type: 'triangle', from: 520 * part, level: 0.12 / (i + 1), length: 0.6 }));
  },
  /** The main switch falls, then the machines wake up one after the other. */
  playPowerUp() {
    if (!this.ctx) return;
    const at = this.now();
    puff(this.ctx, this.masterGain, at, { from: 2400, to: 200, level: 0.5, length: 0.3 });
    tone(this.ctx, this.masterGain, at, { type: 'square', from: 120, to: 48, level: 0.16, length: 0.4 });
    [0, 0.5, 1.1].forEach((late, i) => tone(this.ctx, this.masterGain, at + 0.2 + late, { type: 'sawtooth', from: 28 + i * 6, to: 74 + i * 25, level: 0.05, attack: 0.6, length: 2.4 }));
  },
  /** Something heavy throws itself against the lift's gate. */
  playFigureSlam() {
    if (!this.ctx) return;
    const at = this.now();
    puff(this.ctx, this.masterGain, at, { from: 900, to: 70, level: 0.62, length: 0.45 });
    for (let i = 0; i < 6; i++) puff(this.ctx, this.masterGain, at + 0.05 + i * 0.055, { type: 'bandpass', from: 2200 - i * 180, to: 900, q: 3, level: 0.2 - i * 0.025, length: 0.12 });
    tone(this.ctx, this.masterGain, at + 0.12, { type: 'sawtooth', from: 210, to: 70, level: 0.14, attack: 0.05, length: 0.9 });
  },
  /** A silver cover on its dish. */
  playSilver() {
    if (!this.ctx) return;
    const at = this.now();
    [[1480, 0.09, 0.5], [2217, 0.05, 0.42], [3729, 0.025, 0.3]].forEach(([pitch, level, length]) => tone(this.ctx, this.masterGain, at, { from: pitch, level, length }));
    puff(this.ctx, this.masterGain, at, { type: 'highpass', from: 3400, level: 0.07, attack: 0.001, length: 0.04 });
  },
  /** A shovel rings against iron. */
  playShovel() {
    if (!this.ctx) return;
    const at = this.now();
    [0, 0.11].forEach((late, i) => {
      [[612, 0.13], [1433, 0.07], [2390, 0.03]].forEach(([pitch, level]) => tone(this.ctx, this.masterGain, at + late, { type: 'triangle', from: pitch * (1 + i * 0.03), level: level * (1 - i * 0.45), length: 0.5 }));
      puff(this.ctx, this.masterGain, at + late, { type: 'bandpass', from: 2100, to: 900, q: 1.6, level: 0.14 * (1 - i * 0.5), attack: 0.001, length: 0.06 });
    });
  },
  /** A sack of coal: the thud, and lumps that settle. */
  playSack() {
    if (!this.ctx) return;
    const at = this.now();
    puff(this.ctx, this.masterGain, at, { from: 520, to: 90, level: 0.42, attack: 0.004, length: 0.22 });
    for (let i = 0; i < 6; i++) puff(this.ctx, this.masterGain, at + 0.05 + i * 0.045 + Math.random() * 0.03, { type: 'bandpass', from: 900 + Math.random() * 900, q: 2, level: 0.09, attack: 0.001, length: 0.03 });
  },
  /** One heavy footfall of the Butler or the Stoker; `level` is 0 far off to 1 right beside you. */
  playHunterStep(level = 1) {
    if (!this.ctx) return;
    const at = this.now();
    const loud = Math.min(1, Math.max(0, level));
    tone(this.ctx, this.masterGain, at, { type: 'sine', from: 78, to: 36, level: 0.06 + 0.22 * loud, attack: 0.006, length: 0.32 });
    puff(this.ctx, this.masterGain, at, { from: 520, to: 90, level: 0.03 + 0.1 * loud, length: 0.16 });
  },
  /** Your own breath: in, and out again a little deeper. */
  playBreath(level = 1) {
    if (!this.ctx) return;
    const at = this.now();
    puff(this.ctx, this.masterGain, at, { type: 'bandpass', from: 1500, to: 2100, q: 1.6, level: 0.05 * level, attack: 0.18, length: 0.42 });
    puff(this.ctx, this.masterGain, at + 0.5, { type: 'bandpass', from: 1300, to: 620, q: 1.4, level: 0.07 * level, attack: 0.1, length: 0.6 });
  },
  /** Something small starts up in a drawer. */
  playSkitter() {
    if (!this.ctx) return;
    const at = this.now();
    for (let i = 0; i < 11; i++) puff(this.ctx, this.masterGain, at + i * 0.034 + Math.random() * 0.012, { type: 'highpass', from: 3600 + Math.random() * 1600, level: 0.11, attack: 0.001, length: 0.022 });
  },
  /** A door thrown shut from the other side. */
  playDoorSlam() {
    if (!this.ctx) return;
    const at = this.now();
    puff(this.ctx, this.masterGain, at, { from: 1300, to: 90, level: 0.6, attack: 0.002, length: 0.28 });
    tone(this.ctx, this.masterGain, at, { type: 'triangle', from: 120, to: 42, level: 0.34, length: 0.3 });
    puff(this.ctx, this.masterGain, at + 0.06, { type: 'bandpass', from: 2400, to: 1500, q: 3, level: 0.1, length: 0.09 });
  },
  /** A page of the guest register. */
  playPage() {
    if (!this.ctx) return;
    const at = this.now();
    puff(this.ctx, this.masterGain, at, { type: 'bandpass', from: 2400, to: 5200, q: 0.7, level: 0.12, attack: 0.09, length: 0.26 });
    puff(this.ctx, this.masterGain, at + 0.2, { type: 'bandpass', from: 1400, to: 700, q: 0.9, level: 0.1, attack: 0.01, length: 0.12 });
  },
  /** A seal is pressed into wax, and somebody rings the desk bell. */
  playSeal() {
    if (!this.ctx) return;
    const at = this.now();
    puff(this.ctx, this.masterGain, at, { from: 420, to: 110, level: 0.3, length: 0.14 });
    [0.12, 0.3].forEach((late, i) => { tone(this.ctx, this.masterGain, at + late, { from: 1760 + i * 440, level: 0.1, length: 0.9 }); tone(this.ctx, this.masterGain, at + late, { from: 3520 + i * 880, level: 0.03, length: 0.5 }); });
  },
  /** The way down: a motor that slows, ropes, and the bump at the bottom. */
  playLiftDown() {
    if (!this.ctx) return;
    const at = this.now();
    const out = this.liftOut = this.ctx.createGain(); // all of it on one tap, so that it can be cut short
    out.connect(this.masterGain);
    setTimeout(() => out.disconnect(), 6000);
    tone(this.ctx, out, at, { type: 'sawtooth', from: 74, to: 50, level: 0.05, attack: 0.3, length: 3.1 });
    puff(this.ctx, out, at, { from: 300, to: 200, level: 0.16, attack: 0.3, length: 3.1 });
    for (let i = 0; i < 4; i++) tone(this.ctx, out, at + 0.5 + i * 0.62, { type: 'triangle', from: 210, to: 185, level: 0.03, length: 0.2 });
    puff(this.ctx, out, at + 3, { from: 520, to: 70, level: 0.36, attack: 0.004, length: 0.3 });
    puff(this.ctx, out, at + 3.6, { type: 'bandpass', from: 700, to: 1500, q: 1.2, level: 0.16, attack: 0.25, length: 1.1 });
    puff(this.ctx, out, at + 4.7, { from: 700, to: 160, level: 0.2, attack: 0.004, length: 0.16 });
  },
  /** Somebody skipped the ride. */
  stopLiftDown() {
    this.liftOut?.gain.setTargetAtTime(0, this.now(), 0.05);
    this.liftOut = null;
  },
  /** The little bell on a counter. */
  playDeskBell() {
    if (!this.ctx) return;
    const at = this.now();
    puff(this.ctx, this.masterGain, at, { type: 'highpass', from: 4000, level: 0.08, attack: 0.001, length: 0.03 });
    [[2093, 0.16, 1.4], [4186, 0.05, 0.8], [5587, 0.025, 0.5]].forEach(([pitch, level, length]) => tone(this.ctx, this.masterGain, at, { from: pitch, level, length }));
  },
  /** One second of a clock that is running out. */
  playTick(level = 1) {
    if (!this.ctx) return;
    const at = this.now();
    puff(this.ctx, this.masterGain, at, { type: 'bandpass', from: 2300, q: 5, level: 0.42 * level, attack: 0.001, length: 0.022 });
    puff(this.ctx, this.masterGain, at + 0.5, { type: 'bandpass', from: 1700, q: 5, level: 0.32 * level, attack: 0.001, length: 0.022 });
  },
  /** A key that winds a spring, one notch at a time. */
  playWind() {
    if (!this.ctx) return;
    const at = this.now();
    for (const late of [0, 0.05]) puff(this.ctx, this.masterGain, at + late, { type: 'bandpass', from: 1900 + Math.random() * 500, q: 4, level: 0.2, attack: 0.001, length: 0.03 });
    tone(this.ctx, this.masterGain, at, { type: 'triangle', from: 210, to: 260, level: 0.05, length: 0.08 });
  },
  /** Every bell on the servants' board, for three seconds: somebody is wanted. */
  playShiftBells(level = 1) {
    if (!this.ctx) return;
    const at = this.now();
    for (let i = 0; i < 26; i++) {
      const pitch = [1175, 1319, 1480, 1661, 1865, 2217][(i * 5) % 6];
      tone(this.ctx, this.masterGain, at + i * 0.115, { type: 'triangle', from: pitch, level: 0.05 * level, attack: 0.002, length: 0.42 });
      tone(this.ctx, this.masterGain, at + i * 0.115, { from: pitch * 2.7, level: 0.014 * level, length: 0.22 });
    }
  },
  /** The lever of a time clock comes down on a card. */
  playStamp() {
    if (!this.ctx) return;
    const at = this.now();
    puff(this.ctx, this.masterGain, at, { type: 'bandpass', from: 900, to: 300, q: 1.4, level: 0.4, attack: 0.001, length: 0.09 });
    tone(this.ctx, this.masterGain, at + 0.02, { type: 'triangle', from: 150, to: 60, level: 0.35, length: 0.16 });
    tone(this.ctx, this.masterGain, at + 0.24, { from: 1760, level: 0.12, length: 0.9 });
  },
  /** The bell of the lift. */
  playLiftBell() {
    if (!this.ctx) return;
    const at = this.now();
    [0, 0.42].forEach((late) => { tone(this.ctx, this.masterGain, at + late, { from: 1318, level: 0.16, length: 1.1 }); tone(this.ctx, this.masterGain, at + late, { from: 2637, level: 0.05, length: 0.7 }); });
  },
  /** The ride up: gate, motor, and the light at the end. */
  playLiftMotor() {
    if (!this.ctx) return;
    const at = this.now();
    puff(this.ctx, this.masterGain, at + 1.9, { type: 'bandpass', from: 1600, to: 500, q: 1.2, level: 0.34, length: 0.3 });
    tone(this.ctx, this.masterGain, at + 2.5, { type: 'sawtooth', from: 46, to: 88, level: 0.06, attack: 0.5, length: 5 });
    puff(this.ctx, this.masterGain, at + 2.5, { from: 240, to: 900, level: 0.12, attack: 1.4, length: 5 });
    [261.6, 329.6, 392, 523.3].forEach((note, i) => tone(this.ctx, this.masterGain, at + 5.4 + i * 0.16, { from: note, level: 0.07, attack: 0.5, length: 3 }));
  },

  /** One turn of a dry trolley wheel. `level` from 0 (far away) to 1; `stop` is the wheel locking. */
  playSqueak(level = 1, stop = false) {
    if (!this.ctx || level <= 0.02) return;
    const at = this.now();
    const pitch = 1250 + Math.random() * 160;
    tone(this.ctx, this.masterGain, at, { type: 'triangle', from: pitch, to: pitch * (stop ? 0.55 : 1.32), level: 0.075 * level, attack: 0.03, length: stop ? 0.5 : 0.19 });
    tone(this.ctx, this.masterGain, at, { type: 'sawtooth', from: pitch * 2.01, to: pitch * 2.6, level: 0.014 * level, attack: 0.03, length: 0.16 });
    puff(this.ctx, this.masterGain, at + 0.2, { from: 210, to: 90, level: 0.12 * level, attack: 0.02, length: 0.2 });
  },

  /** The Concierge's own bell: once when he calls a room, and once more when you have to stand at its door. */
  playConciergeBell(times = 1, late = 0) {
    if (!this.ctx) return;
    const at = this.now() + late;
    for (let i = 0; i < times; i++) {
      const when = at + i * 0.2;
      puff(this.ctx, this.masterGain, when, { type: 'highpass', from: 3600, level: 0.12, attack: 0.001, length: 0.03 });
      [[1568, 0.24, 1.7], [3140, 0.09, 1.1], [4720, 0.05, 0.7], [784, 0.05, 2.2]].forEach(([pitch, level, length]) => tone(this.ctx, this.masterGain, when, { from: pitch, level, length }));
    }
  },
  /** He glides: a breath of cold air and a glass that sings. Louder the nearer he is. */
  playGlide(level = 1) {
    if (!this.ctx || level <= 0.02) return;
    const at = this.now();
    puff(this.ctx, this.masterGain, at, { type: 'bandpass', from: 420, to: 520, q: 1.8, level: 0.16 * level, attack: 0.2, length: 0.6 });
    tone(this.ctx, this.masterGain, at, { from: 392, to: 400, level: 0.03 * level, attack: 0.2, length: 0.6 });
    tone(this.ctx, this.masterGain, at, { from: 415, to: 409, level: 0.022 * level, attack: 0.2, length: 0.6 });
  },

  /** A pale flower closes, or the Drip twitches: a whip through leaves, and a creak that tightens. */
  playSnap(level = 1) {
    if (!this.ctx || level <= 0.02) return;
    const at = this.now();
    puff(this.ctx, this.masterGain, at, { type: 'highpass', from: 1600, to: 5200, level: 0.34 * level, attack: 0.004, length: 0.11 });
    puff(this.ctx, this.masterGain, at + 0.07, { from: 900, to: 160, level: 0.3 * level, attack: 0.003, length: 0.16 });
    for (let i = 0; i < 7; i++) tone(this.ctx, this.masterGain, at + 0.12 + i * 0.05, { type: 'sawtooth', from: 170 + i * 22, level: 0.03 * level, length: 0.045 });
  },
  /** Somebody at the window: one thin note, like a wet finger on a glass. */
  playWatcher() {
    if (!this.ctx) return;
    const at = this.now();
    tone(this.ctx, this.masterGain, at, { from: 1870, to: 1760, level: 0.05, attack: 0.25, length: 1.5 });
    tone(this.ctx, this.masterGain, at, { from: 1978, to: 1865, level: 0.03, attack: 0.3, length: 1.4 });
  },

  /** Stiff paint and heavy skirts: the Sitter has moved. */
  playCreep(level = 1) {
    if (!this.ctx || level <= 0.02) return;
    const at = this.now();
    puff(this.ctx, this.masterGain, at, { type: 'bandpass', from: 700, to: 380, q: 1.4, level: 0.2 * level, attack: 0.06, length: 0.24 });
    for (let i = 0; i < 4; i++) tone(this.ctx, this.masterGain, at + 0.05 + i * 0.045 + Math.random() * 0.02, { type: 'square', from: 130 + Math.random() * 90, level: 0.03 * level, length: 0.02 });
  },

  /** A lamp bursts: a crack, then splinters raining on the carpet. */
  playGlass() {
    if (!this.ctx) return;
    const at = this.now();
    puff(this.ctx, this.masterGain, at, { type: 'highpass', from: 2600, level: 0.34, length: 0.09 });
    for (let i = 0; i < 10; i++) tone(this.ctx, this.masterGain, at + 0.03 + Math.random() * 0.45, { from: 2600 + Math.random() * 4200, level: 0.05 * Math.random() + 0.012, length: 0.07 + Math.random() * 0.12 });
  },

  /** Rain, thunder far away. */
  playThunder(level = 1) {
    if (this.ctx) thunder(this.ctx, this.masterGain, this.now() + 0.7 + Math.random() * 1.4, level); // it is some way off
  },

  // ---------------------------------------------------------------- music
  /** Which music the hotel plays: the name of a mood, 'chase', or null for none. Changes with a short fade. */
  setMusic(name) {
    if (!this.ctx || name === this.musicName) return;
    this.musicName = name;
    const now = this.now();
    if (this.musicOut) {
      const old = this.musicOut;
      old.gain.cancelScheduledValues(now);
      old.gain.setTargetAtTime(0, now, name === 'chase' ? 0.12 : 0.9);
      const theme = this.themeSource;
      this.themeSource = null;
      setTimeout(() => { theme?.stop(); old.disconnect(); }, 6000);
      this.musicOut = null;
    }
    if (!name) return;
    this.musicOut = this.ctx.createGain();
    this.musicOut.gain.value = this.musicLevel ?? 1;
    this.musicOut.connect(this.masterGain);
    this.musicNext = now + 0.05;
    this.musicBar = 0;
    if (name === 'chase' && this.themeSamples) this.themeSource = this.playTheme(this.musicOut, this.musicNext);
  },

  /** Makes our chase theme a bar at a time while nothing else is going on. Until it is ready, the plain beat plays. */
  prepareChaseTheme(wait = 60) {
    if (this.themeMaking) return;
    const steps = this.themeMaking = chaseThemeMaking(THEME_RATE);
    const next = () => { const { done, value } = steps.next(); if (done) this.themeSamples = value; else setTimeout(next, wait); };
    setTimeout(next, wait);
  },
  /** The theme, going round and round until the music changes. */
  playTheme(out, at) {
    if (!this.themeBuffer) {
      this.themeBuffer = this.ctx.createBuffer(1, this.themeSamples.length, THEME_RATE);
      this.themeBuffer.getChannelData(0).set(this.themeSamples);
    }
    const source = this.ctx.createBufferSource();
    const level = this.ctx.createGain();
    source.buffer = this.themeBuffer;
    source.loop = true;
    level.gain.value = 0.55;
    source.connect(level).connect(out);
    source.start(at);
    return source;
  },

  setMusicLevel(level) {
    this.musicLevel = Math.max(0, Math.min(1, Number(level) || 0));
    if (this.musicOut) this.musicOut.gain.setTargetAtTime(this.musicLevel, this.now(), 0.1);
  },

  /** Writes the music a little ahead of time. Called every frame; does nothing most of the time. */
  updateMusic() {
    if (!this.ctx || !this.musicOut || this.musicLevel === 0 || this.ctx.state !== 'running') return;
    if (this.musicNext < this.now() - 1) this.musicNext = this.now() + 0.05; // back from a hidden tab
    while (this.musicNext < this.now() + 0.6) {
      this.musicNext += this.writeBar(this.ctx, this.musicOut, this.musicNext, this.musicName, this.musicBar);
      this.musicBar += 1;
    }
  },

  /** Writes one bar and returns how long it is. */
  writeBar(ctx, out, at, name, bar) {
    if (name === 'chase') { if (!this.themeSource) chaseBar(ctx, out, at, bar); return CHASE_BAR; }
    const mood = MOODS[name] ?? MOODS.standard;
    pad(ctx, out, at, mood, mood.chords[bar % mood.chords.length]);
    // Now and then a lonely note from a music box, never on the same beat.
    if (bar % 3 === 1) { const step = mood.chords[bar % mood.chords.length][1 + (bar % 2)] + 36; [0, 0.9, 2.1].slice(0, 1 + (bar % 3)).forEach((later, i) => tone(ctx, out, at + mood.bar * 0.4 + later, { from: semitone(mood.root, step - i * 3), level: 0.012, length: 2.4 })); }
    return mood.bar;
  },
};

export function installHotelSounds(SoundEngine) {
  Object.assign(SoundEngine.prototype, hotelSounds);
}
