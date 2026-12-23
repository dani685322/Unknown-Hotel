// What you hear of the Wake-Up Call: tick and tock, the clang of its feet, seven small strokes, the ratchet of its spring, two little bells that
// ring twenty times a second, the button on its head, and the clock ringing itself to pieces. Made with Web Audio while playing.
// Added to the game's SoundEngine. Every sound takes a level from 0 (too far to hear) to 1.
import { puff, tone } from './hotelSounds.js';

const audible = (engine, level) => engine.ctx && level > 0.02;

export const wakeupSounds = {
  playWakeupTick(level = 1, tock = false) {
    if (!audible(this, level)) return;
    const { ctx, masterGain: out } = this;
    const at = ctx.currentTime;
    tone(ctx, out, at, { type: 'triangle', from: tock ? 2500 : 3400, to: tock ? 2300 : 3100, level: 0.08 * level, attack: 0.001, length: 0.035 });
    puff(ctx, out, at, { type: 'bandpass', from: tock ? 3200 : 4200, q: 6, level: 0.1 * level, attack: 0.001, length: 0.02 });
  },
  /** Its feet on the floor, or in the water of the Drowned Cellars, and the bells that shiver with them. */
  playWakeupClang(level = 1, wet = false) {
    if (!audible(this, level)) return;
    const { ctx, masterGain: out } = this;
    const at = ctx.currentTime;
    if (wet) puff(ctx, out, at, { from: 1200, to: 300, level: 0.12 * level, attack: 0.004, length: 0.12 });
    else tone(ctx, out, at, { type: 'triangle', from: 210, to: 120, level: 0.16 * level, attack: 0.001, length: 0.07 });
    tone(ctx, out, at, { from: 2637, level: 0.025 * level, attack: 0.002, length: 0.3 });
    tone(ctx, out, at, { from: 2349, level: 0.02 * level, attack: 0.002, length: 0.28 });
  },
  /** It strikes seven: high and small, never to be mistaken for the tower clock. */
  playWakeupSeven(level = 1) {
    if (!audible(this, level)) return;
    const { ctx, masterGain: out } = this;
    const at = ctx.currentTime + 0.05;
    for (let i = 0; i < 7; i++) {
      const when = at + i * 0.17;
      tone(ctx, out, when, { from: 1568, level: 0.12 * level, attack: 0.002, length: 0.55 });
      tone(ctx, out, when, { from: 3951, level: 0.03 * level, attack: 0.002, length: 0.22 });
      puff(ctx, out, when, { type: 'highpass', from: 5000, level: 0.04 * level, attack: 0.001, length: 0.025 });
    }
  },
  /** The alarm spring is let go: eighteen clicks of a ratchet, rising. */
  playWakeupWhirr(level = 1) {
    if (!audible(this, level)) return;
    const { ctx, masterGain: out } = this;
    const at = ctx.currentTime;
    for (let i = 0; i < 18; i++) puff(ctx, out, at + i * 0.055, { type: 'bandpass', from: 2800 + 60 * i, q: 7, level: (0.04 + 0.006 * i) * level, attack: 0.001, length: 0.012 });
    tone(ctx, out, at, { type: 'sawtooth', from: 110, to: 220, level: 0.02 * level, attack: 0.8, length: 1 });
  },
  /** Five strikes of the two bells, a quarter of a second of ringing, from strike `first` on. The game asks for more while it rings. */
  playWakeupRing(level = 1, first = 0) {
    if (!audible(this, level)) return;
    const { ctx, masterGain: out } = this;
    const at = ctx.currentTime;
    for (let k = 0; k < 5; k++) {
      const odd = (first + k) % 2;
      const when = at + k * 0.05;
      tone(ctx, out, when, { from: odd ? 2349 : 2637, level: 0.07 * level, attack: 0.001, length: 0.16 });
      tone(ctx, out, when, { from: odd ? 6340 : 7120, level: 0.02 * level, attack: 0.001, length: 0.06 });
      puff(ctx, out, when, { type: 'bandpass', from: 1900, q: 2.5, level: 0.035 * level, attack: 0.001, length: 0.025 });
    }
  },
  /** The stop on its head: the button, its lever, and the bells' last shiver. */
  playWakeupStop(level = 1) {
    if (!audible(this, level)) return;
    const { ctx, masterGain: out } = this;
    const at = ctx.currentTime;
    puff(ctx, out, at, { type: 'highpass', from: 3800, level: 0.2 * level, attack: 0.001, length: 0.015 });
    tone(ctx, out, at, { type: 'triangle', from: 900, to: 600, level: 0.06 * level, attack: 0.001, length: 0.05 });
    tone(ctx, out, at, { from: 2637, level: 0.05 * level, attack: 0.002, length: 0.9 });
    tone(ctx, out, at, { from: 2349, level: 0.04 * level, attack: 0.002, length: 0.8 });
  },
  /** A clock has shown it the time: the spring lets go slowly, and two falling notes say "not yet". */
  playWakeupTold(level = 1) {
    if (!audible(this, level)) return;
    const { ctx, masterGain: out } = this;
    const at = ctx.currentTime;
    puff(ctx, out, at, { from: 900, to: 200, level: 0.08 * level, attack: 0.1, length: 0.6 });
    tone(ctx, out, at, { from: 1568, level: 0.04 * level, attack: 0.01, length: 0.5 });
    tone(ctx, out, at + 0.25, { from: 1175, level: 0.035 * level, attack: 0.01, length: 0.6 });
  },
  /** It rings itself to pieces: the mainspring sings, the case cracks, and its wheels bounce and roll away. */
  playWakeupBurst(level = 1) {
    if (!audible(this, level)) return;
    const { ctx, masterGain: out } = this;
    const at = ctx.currentTime;
    const spring = ctx.createOscillator();
    spring.type = 'sine';
    spring.frequency.setValueAtTime(1200, at);
    spring.frequency.exponentialRampToValueAtTime(180, at + 0.45);
    const wobble = ctx.createOscillator();
    wobble.frequency.value = 28;
    const depth = ctx.createGain();
    depth.gain.value = 60;
    wobble.connect(depth);
    depth.connect(spring.frequency);
    const gain = ctx.createGain();
    gain.gain.setValueAtTime(0.0001, at);
    gain.gain.exponentialRampToValueAtTime(0.12 * level, at + 0.002);
    gain.gain.exponentialRampToValueAtTime(0.0001, at + 0.5);
    spring.connect(gain).connect(out);
    spring.start(at);
    wobble.start(at);
    spring.stop(at + 0.52);
    wobble.stop(at + 0.52);
    puff(ctx, out, at, { type: 'bandpass', from: 5200, to: 900, q: 1.2, level: 0.4 * level, attack: 0.002, length: 0.35 });
    [[2900, 0.24], [2200, 0.38], [3300, 0.5], [2500, 0.6]].forEach(([pitch, late]) => tone(ctx, out, at + late, { type: 'triangle', from: pitch, level: 0.07 * level, attack: 0.001, length: 0.06 }));
    puff(ctx, out, at + 0.4, { type: 'bandpass', from: 1400, to: 900, q: 3, level: 0.06 * level, attack: 0.05, length: 0.5 });
  },
};

export function installWakeupSounds(SoundEngine) {
  Object.assign(SoundEngine.prototype, wakeupSounds);
}
