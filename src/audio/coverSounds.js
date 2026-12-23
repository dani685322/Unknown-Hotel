// What you hear of those who come through the halls before you see them: plaster that cracks, rails that hum, glass that rings, gas that hisses.
// Made with Web Audio while playing. Added to the game's SoundEngine.
import { puff, tone } from './hotelSounds.js';

/** A tone that swells for as long as it lasts and then breaks off. */
function swell(ctx, out, at, { type = 'sine', from, to = from, level, length, detune = 0, beats = 0 }) {
  const osc = ctx.createOscillator();
  osc.type = type;
  osc.detune.value = detune;
  osc.frequency.setValueAtTime(from, at);
  osc.frequency.linearRampToValueAtTime(to, at + length);
  const gain = ctx.createGain();
  gain.gain.value = 0.0001; // not 1 until the ramp begins
  gain.gain.setValueAtTime(0.0001, at);
  gain.gain.exponentialRampToValueAtTime(level * 0.35, at + length * 0.4);
  gain.gain.exponentialRampToValueAtTime(level, at + length * 0.94);
  gain.gain.exponentialRampToValueAtTime(0.0001, at + length);
  osc.connect(gain).connect(out);
  if (beats) { // a second one close by, so that the two grind against each other
    const other = ctx.createOscillator();
    other.type = type;
    other.frequency.setValueAtTime(from + beats, at);
    other.frequency.linearRampToValueAtTime(to + beats * 1.6, at + length);
    other.connect(gain);
    other.start(at);
    other.stop(at + length + 0.02);
  }
  osc.start(at);
  osc.stop(at + length + 0.02);
}

export const coverSounds = {
  /** The ceiling gives way: single cracks that come faster and faster, and grains of plaster trickling down. */
  playPlaster(seconds = 3) {
    if (!this.ctx) return;
    const { ctx, masterGain: out } = this;
    const now = ctx.currentTime;
    const cracks = Math.round(7 + seconds * 4);
    for (let i = 0; i < cracks; i++) {
      const share = (i / cracks) ** 0.68; // closer together toward the end
      const at = now + share * seconds + Math.random() * 0.05;
      const loud = 0.12 + share * 0.3;
      puff(ctx, out, at, { type: 'bandpass', from: 1500 + Math.random() * 1900, to: 420, q: 1.4, level: loud, attack: 0.002, length: 0.05 + Math.random() * 0.09 });
      if (i % 3 === 0) tone(ctx, out, at, { type: 'triangle', from: 150 + Math.random() * 60, to: 52, level: loud * 0.9, length: 0.13 });
    }
    puff(ctx, out, now, { type: 'highpass', from: 4600, to: 3200, level: 0.045, attack: seconds * 0.85, length: seconds + 0.4 });
    swell(ctx, out, now, { type: 'triangle', from: 34, to: 47, level: 0.3, length: seconds });
  },
  /** It breaks out of the ceiling. */
  playPlasterBreak() {
    if (!this.ctx) return;
    const { ctx, masterGain: out } = this;
    const now = ctx.currentTime;
    puff(ctx, out, now, { from: 2600, to: 160, level: 0.6, length: 0.7 });
    tone(ctx, out, now, { type: 'triangle', from: 88, to: 29, level: 0.55, length: 0.5 });
    [0.1, 0.19, 0.31, 0.46].forEach((late) => puff(ctx, out, now + late, { type: 'bandpass', from: 900 + Math.random() * 900, to: 300, q: 1.2, level: 0.24, length: 0.12 }));
  },

  /** Iron sings when something heavy is on its way. */
  playRails(seconds = 2.5) {
    if (!this.ctx) return;
    const { ctx, masterGain: out } = this;
    const now = ctx.currentTime;
    swell(ctx, out, now, { type: 'triangle', from: 97, to: 104, level: 0.3, length: seconds, beats: 1.7 });
    swell(ctx, out, now, { from: 391, to: 415, level: 0.1, length: seconds, beats: 3.1 });
    swell(ctx, out, now, { from: 1173, to: 1246, level: 0.028, length: seconds, beats: 5.3 });
    for (let at = 0.15, gap = 0.52; at < seconds; at += gap, gap = Math.max(0.12, gap * 0.8)) { // the joints knock, faster and faster
      const loud = 0.03 + (at / seconds) * 0.11;
      tone(ctx, out, now + at, { type: 'triangle', from: 1741, to: 1690, level: loud, length: 0.12 });
      tone(ctx, out, now + at, { from: 152, to: 84, level: loud * 1.4, length: 0.07 });
    }
  },

  /** A wet finger on the rim of a glass, louder until it comes out of the mirror. */
  playGlassRing(seconds = 2.4) {
    if (!this.ctx) return;
    const { ctx, masterGain: out } = this;
    const now = ctx.currentTime;
    swell(ctx, out, now, { from: 783, to: 796, level: 0.13, length: seconds, beats: 2.2 });
    swell(ctx, out, now, { from: 1864, to: 1890, level: 0.05, length: seconds, beats: 3.6 });
    swell(ctx, out, now, { from: 3322, to: 3370, level: 0.016, length: seconds, beats: 6.1 });
  },
  /** It slips out of the glass, and one of its candles goes out. */
  playCandleOut() {
    if (!this.ctx) return;
    const { ctx, masterGain: out } = this;
    const now = ctx.currentTime;
    puff(ctx, out, now, { from: 900, to: 240, level: 0.22, attack: 0.02, length: 0.24 });
    [2093, 2637, 3520].forEach((pitch, i) => tone(ctx, out, now + i * 0.035, { from: pitch, to: pitch * 0.985, level: 0.05, length: 0.5 }));
  },
  /** A tall mirror is turned round on its foot. */
  playMirrorTurn() {
    if (!this.ctx) return;
    const { ctx, masterGain: out } = this;
    const now = ctx.currentTime;
    tone(ctx, out, now, { type: 'sawtooth', from: 96, to: 148, level: 0.05, attack: 0.08, length: 0.42 });
    puff(ctx, out, now, { type: 'bandpass', from: 640, to: 1100, q: 5, level: 0.16, attack: 0.1, length: 0.44 });
    tone(ctx, out, now + 0.44, { type: 'triangle', from: 132, to: 58, level: 0.3, length: 0.14 });
    puff(ctx, out, now + 0.44, { from: 700, to: 200, level: 0.16, length: 0.09 });
  },
  /** Something hot: a hand on the glass, or a beam of gas light on your shoulders. */
  playSinge(level = 1) {
    if (!this.ctx) return;
    const { ctx, masterGain: out } = this;
    const now = ctx.currentTime;
    puff(ctx, out, now, { type: 'highpass', from: 3800, to: 5600, level: 0.13 * level, attack: 0.01, length: 0.24 });
    puff(ctx, out, now + 0.05, { type: 'bandpass', from: 2200, to: 1300, q: 3, level: 0.08 * level, length: 0.12 });
  },

  /** A chandelier comes down on its chain, and the gas is lit. */
  playGasDown() {
    if (!this.ctx) return;
    const { ctx, masterGain: out } = this;
    const now = ctx.currentTime;
    for (let i = 0; i < 9; i++) tone(ctx, out, now + i * 0.17, { type: 'triangle', from: 940 - i * 34 + Math.random() * 40, to: 700, level: 0.07, length: 0.06 });
    tone(ctx, out, now + 1.6, { type: 'triangle', from: 110, to: 61, level: 0.24, length: 0.3 });
    puff(ctx, out, now + 1.7, { from: 300, to: 1500, level: 0.2, attack: 0.09, length: 0.36 });
  },
  /** The gas hisses while it stops to turn the other way. */
  playGasHiss(seconds = 0.8, level = 1) {
    if (!this.ctx) return;
    const { ctx, masterGain: out } = this;
    const now = ctx.currentTime;
    puff(ctx, out, now, { type: 'highpass', from: 2400, to: 4400, level: 0.24 * level, attack: 0.05, length: seconds });
    puff(ctx, out, now, { type: 'bandpass', from: 1700, to: 2600, q: 4, level: 0.13 * level, attack: 0.09, length: seconds * 0.9 });
    tone(ctx, out, now + seconds * 0.9, { type: 'triangle', from: 480, to: 230, level: 0.12 * level, length: 0.12 }); // the tap
  },
};

export function installCoverSounds(SoundEngine) {
  Object.assign(SoundEngine.prototype, coverSounds);
}
