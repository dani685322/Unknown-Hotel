// Clocks: the escapement's tick and tock in a wooden case, and the tower clock that strikes somewhere above the roof.
import { between, bufferOf, burst, later, paint, play, ring } from './foley.js';

const beat = (high) => (ctx) => bufferOf(ctx, `clock-${high ? 'tick' : 'tock'}`, () => paint(0.13, high ? 701 : 702, (d, roll) => {
  burst(d, roll, 0, { type: 'bandpass', freq: high ? 3400 : 2700, q: 1.6, level: 0.9, rise: 0.0002, decay: 0.0012 }); // the pallet catches the wheel
  ring(d, 0, [[high ? 2160 : 1660, 0.006, 0.45], [high ? 432 : 336, 0.017, 0.55], [high ? 1185 : 945, 0.009, 0.25]], { rise: 0.0003 }); // the case answers
}));

later(beat(true)); later(beat(false));

/** A tick and, half a second on, its tock. `level` 1 is a clock beside you. */
export function tickTock(ctx, out, at, level = 1) {
  play(ctx, out, beat(true)(ctx), at, { level: 0.11 * level, rate: between(0.99, 1.01) });
  play(ctx, out, beat(false)(ctx), at + 0.5, { level: 0.095 * level, rate: between(0.99, 1.01) });
}

/** The wheels before the first stroke: a short rattle as the striking train lets go. */
const train = (ctx) => bufferOf(ctx, 'clock-train', () => paint(0.3, 703, (d, roll) => {
  for (let i = 0; i < 9; i++) {
    const at = i * 0.022 + roll() * 0.006;
    ring(d, at, [[1450 + roll() * 300, 0.004, 0.4], [2950 + roll() * 500, 0.003, 0.25], [520, 0.008, 0.2]], { rise: 0.0002 });
    burst(d, roll, at, { type: 'bandpass', freq: 2500, q: 1, level: 0.3, decay: 0.001 });
  }
}));

/** One stroke of the bell: the hammer, the hum below, the chord a bell has in itself, and twins that beat against each other. */
const stroke = (ctx) => bufferOf(ctx, 'clock-bell', () => paint(4.8, 704, (d, roll) => {
  const partials = [[98, 1.05, 0.5], [196, 0.85, 0.85], [233.3, 0.68, 0.6], [293.8, 0.55, 0.34], [392, 0.5, 0.62], [587.4, 0.33, 0.24], [784, 0.24, 0.14], [990, 0.16, 0.09], [1318, 0.11, 0.05]];
  for (const [f, decay, level] of partials) {
    ring(d, 0, [[f, decay, level]], { rise: 0.004 });
    ring(d, 0, [[f + 0.3 + f * 0.0015, decay * 0.9, level * 0.55]], { rise: 0.004 }); // a bell is never quite round
  }
  burst(d, roll, 0, { type: 'lowpass', freq: 2400, level: 0.3, decay: 0.006 });
  ring(d, 0, [[1490, 0.028, 0.11], [2320, 0.018, 0.07]], { rise: 0.0006 });
}, { tail: 1.4 }));

later(train); later(stroke);

/** So many strokes, `gap` seconds apart, the first after a quarter of a second. */
export function strikeBell(ctx, out, at, strokes, gap) {
  const count = Math.max(1, Math.min(12, Math.round(strokes) || 1));
  play(ctx, out, train(ctx), at + 0.02, { level: 0.06 });
  for (let i = 0; i < count; i++) play(ctx, out, stroke(ctx), at + 0.25 + i * gap, { level: 0.34, rate: between(0.999, 1.001) });
}
