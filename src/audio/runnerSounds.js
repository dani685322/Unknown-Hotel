// What you hear of the Runner: its fringe brushing the floor, the brass rod creaking, the heavy roll with a knock of the rod at every turn, the
// tongue coming down over somebody, the roll creaking as they rock inside it and squeezing them, and at last the carpet running flat again.
// Made with Web Audio while playing. Added to the game's SoundEngine. Every sound takes a level from 0 (too far to hear) to 1.
import { puff, tone } from './hotelSounds.js';

const audible = (engine, level) => engine.ctx && level > 0.02;

export const runnerSounds = {
  /** The warning: the fringe brushing faster and louder for `seconds`, the rod creaking twice, a low rustle swelling under it. */
  playRunnerStir(seconds = 2, level = 1) {
    if (!audible(this, level)) return;
    const { ctx, masterGain: out } = this;
    const now = ctx.currentTime;
    const long = Math.max(0.5, Math.min(4, seconds));
    for (let at = 0.05, gap = 0.32; at < long; at += gap, gap = Math.max(0.09, gap * 0.85)) {
      puff(ctx, out, now + at, { type: 'bandpass', from: 3000 + Math.random() * 700, to: 1700, q: 1.3, level: (0.03 + 0.12 * (at / long)) * level, attack: 0.012, length: 0.1 + 0.04 * Math.random() });
    }
    tone(ctx, out, now + long * 0.45, { type: 'triangle', from: 212, to: 178, level: 0.05 * level, attack: 0.03, length: 0.3 });
    tone(ctx, out, now + long * 0.82, { type: 'triangle', from: 196, to: 160, level: 0.08 * level, attack: 0.03, length: 0.34 });
    puff(ctx, out, now, { type: 'lowpass', from: 260, to: 520, level: 0.09 * level, attack: long * 0.85, length: long + 0.15 });
  },
  /** The heavy roll over the floor for `seconds`, with a knock of the rod for every turn. */
  playRunnerRoll(seconds = 3, level = 1) {
    if (!audible(this, level)) return;
    const { ctx, masterGain: out } = this;
    const now = ctx.currentTime;
    const long = Math.max(0.6, Math.min(12, seconds));
    puff(ctx, out, now, { type: 'lowpass', from: 300, to: 420, level: 0.16 * level, attack: 0.5, length: long });
    puff(ctx, out, now + 0.6, { type: 'highpass', from: 2600, to: 3800, level: 0.035 * level, attack: 0.4, length: Math.max(0.5, long - 0.6) }); // the pile brushing
    for (const at of [0.4, ...Array.from({ length: Math.max(0, Math.floor((long - 0.8) / 0.3)) }, (_, i) => 0.8 + i * 0.3)]) {
      tone(ctx, out, now + at, { type: 'triangle', from: 76, to: 44, level: 0.15 * level, length: 0.1 });
      puff(ctx, out, now + at, { type: 'bandpass', from: 640, to: 320, q: 1.5, level: 0.05 * level, length: 0.06 });
    }
  },
  /** The tongue rises and comes down over somebody. */
  playRunnerTuck(level = 1) {
    if (!audible(this, level)) return;
    const { ctx, masterGain: out } = this;
    const now = ctx.currentTime;
    puff(ctx, out, now + 0.1, { type: 'lowpass', from: 1900, to: 240, level: 0.4 * level, attack: 0.05, length: 0.42 });
    tone(ctx, out, now + 0.5, { type: 'triangle', from: 96, to: 38, level: 0.36 * level, length: 0.3 });
    puff(ctx, out, now + 0.52, { type: 'bandpass', from: 520, to: 240, q: 1, level: 0.2 * level, length: 0.22 });
  },
  /** The roll creaks as somebody rocks inside it. */
  playRunnerRock(level = 1) {
    if (!audible(this, level)) return;
    const { ctx, masterGain: out } = this;
    const now = ctx.currentTime;
    puff(ctx, out, now, { type: 'bandpass', from: 540, to: 330, q: 2.2, level: 0.14 * level, attack: 0.02, length: 0.22 });
    tone(ctx, out, now, { type: 'triangle', from: 120, to: 96, level: 0.06 * level, length: 0.18 });
  },
  /** It squeezes, once a second while it lies still with you inside. */
  playRunnerSqueeze(level = 1) {
    if (!audible(this, level)) return;
    const { ctx, masterGain: out } = this;
    const now = ctx.currentTime;
    tone(ctx, out, now, { type: 'sawtooth', from: 66, to: 58, level: 0.03 * level, attack: 0.06, length: 0.36 });
    puff(ctx, out, now, { type: 'bandpass', from: 310, to: 220, q: 3, level: 0.07 * level, attack: 0.08, length: 0.32 });
  },
  /** It lets go, unwinds, and lies flat. */
  playRunnerUnroll(level = 1) {
    if (!audible(this, level)) return;
    const { ctx, masterGain: out } = this;
    const now = ctx.currentTime;
    puff(ctx, out, now, { type: 'bandpass', from: 700, to: 2300, q: 0.9, level: 0.22 * level, attack: 0.2, length: 1.05 });
    tone(ctx, out, now + 0.1, { type: 'triangle', from: 170, to: 118, level: 0.045 * level, attack: 0.1, length: 0.9 }); // the rod spinning
    puff(ctx, out, now + 1.06, { type: 'lowpass', from: 1500, to: 240, level: 0.34 * level, attack: 0.006, length: 0.2 });
    tone(ctx, out, now + 1.06, { type: 'triangle', from: 84, to: 40, level: 0.2 * level, length: 0.16 });
  },
};

export function installRunnerSounds(SoundEngine) {
  Object.assign(SoundEngine.prototype, runnerSounds);
}
