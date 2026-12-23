// What you hear of the small residents and of the night itself: keys that jingle by themselves, three knocks behind the coats, needles on the
// floor, old doors that lean on each other, and the clock that strikes. Made with Web Audio while playing. Added to the game's SoundEngine.
import { puff, tone } from './hotelSounds.js';
import { strikeBell } from './clockwork.js';
import { oldDoorsSettling } from './woodwork.js';

export const smallSounds = {
  /** Five keys on one ring, one after the other. */
  playKeys(level = 1) {
    if (!this.ctx) return;
    const { ctx, masterGain: out } = this;
    const at = ctx.currentTime;
    [2349, 3136, 2637, 3520, 2093].forEach((pitch, i) => {
      const when = at + i * 0.075 + Math.random() * 0.02;
      tone(ctx, out, when, { type: 'triangle', from: pitch, level: 0.1 * level, attack: 0.002, length: 0.24 });
      tone(ctx, out, when + 0.006, { from: pitch * 1.51, level: 0.045 * level, attack: 0.002, length: 0.32 });
    });
  },
  /** Two small porcelain hands close, and the keys jump. */
  playPinch() {
    if (!this.ctx) return;
    const { ctx, masterGain: out } = this;
    const at = ctx.currentTime;
    [0, 0.05].forEach((late) => {
      puff(ctx, out, at + late, { type: 'bandpass', from: 3400, to: 2100, q: 3, level: 0.32, attack: 0.001, length: 0.035 });
      tone(ctx, out, at + late, { type: 'triangle', from: 1480, to: 1390, level: 0.16, attack: 0.001, length: 0.09 });
    });
    this.playKeys(0.7);
  },
  /** Knuckles in a glove on the inside of the wood. In time with his hand. */
  playThreeKnocks() {
    if (!this.ctx) return;
    const { ctx, masterGain: out } = this;
    const at = ctx.currentTime;
    [0.46, 0.66, 0.86].forEach((late) => {
      tone(ctx, out, at + late, { type: 'triangle', from: 172, to: 78, level: 0.42, attack: 0.002, length: 0.13 });
      puff(ctx, out, at + late, { from: 760, to: 210, level: 0.3, attack: 0.001, length: 0.06 });
    });
  },
  /** One needle taps on the floorboards. `level` from 0 (far away) to 1. */
  playNeedleTick(level = 1) {
    if (!this.ctx || level <= 0.02) return;
    const at = this.ctx.currentTime;
    [[0, 3150], [0.5, 2640]].forEach(([late, pitch]) => {
      tone(this.ctx, this.masterGain, at + late, { type: 'triangle', from: pitch, level: 0.17 * level, attack: 0.001, length: 0.05 });
      puff(this.ctx, this.masterGain, at + late, { type: 'bandpass', from: 2700, q: 5, level: 0.3 * level, attack: 0.001, length: 0.02 });
    });
  },
  /** Six needles in a hurry. */
  playNeedles(level = 1) {
    if (!this.ctx || level <= 0.02) return;
    const at = this.ctx.currentTime;
    for (let i = 0; i < 5; i++) tone(this.ctx, this.masterGain, at + i * 0.036, { type: 'triangle', from: 2700 + ((i * 3) % 5) * 260, level: 0.06 * level, attack: 0.001, length: 0.03 });
  },
  /** A stack of old doors settles against the one that has just been opened. */
  playOldDoors() {
    if (this.ctx) oldDoorsSettling(this.ctx, this.masterGain, this.ctx.currentTime + 0.32);
  },
  /** The tower clock, somewhere above the roof: so many strokes, `gap` seconds apart. */
  playClockStrike(strokes, gap) {
    if (this.ctx) strikeBell(this.ctx, this.masterGain, this.ctx.currentTime, strokes, gap);
  },
};

export function installSmallSounds(SoundEngine) {
  Object.assign(SoundEngine.prototype, smallSounds);
}
