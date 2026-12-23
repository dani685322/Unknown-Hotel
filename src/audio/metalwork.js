// Brass and iron: latches and bolts, the knife switches and fuses of the power house, shutters, the fuse box and the barred gate.
import { between, bufferOf, burst, creak, later, paint, pickOne, play, ring, scrape } from './foley.js';

const sound = (name, seconds, draw) => (ctx, v = 0) => bufferOf(ctx, `metal-${name}-${v}`, () => paint(seconds, name.length * 1231 + v * 17 + name.charCodeAt(0), (d, roll) => draw(d, roll, v)));

// ---------------------------------------------------------------- small brass
const click = sound('click', 0.14, (d, roll, v) => {
  const s = 1 + (v - 1) * 0.08;
  ring(d, 0, [[1180 * s, 0.014, 0.55], [2640 * s, 0.009, 0.45], [3920 * s, 0.006, 0.2], [392 * s, 0.012, 0.3]], { rise: 0.0002 });
  burst(d, roll, 0, { type: 'highpass', freq: 2600, level: 0.4, decay: 0.0015 });
  ring(d, 0.019, [[1540 * s, 0.008, 0.16], [3100 * s, 0.006, 0.09]], { rise: 0.0002 });
});
later(click, 3);

/** A latch, a bolt, a hook. `level` about 0.5 for a small one, 1.6 for one that must be heard. */
export function brassClick(ctx, out, at, level = 1) {
  play(ctx, out, click(ctx, pickOne(3)), at, { level: 0.27 * level, rate: between(0.95, 1.05) });
}

// ---------------------------------------------------------------- the power house
/** The blade bites into its copper jaws with a spit of spark. */
const bite = sound('bite', 0.42, (d, roll, v) => {
  const s = 1 + (v - 1) * 0.04;
  burst(d, roll, 0, { type: 'bandpass', freq: 2100, to: 900, q: 0.8, level: 1, rise: 0.0003, decay: 0.006 });
  ring(d, 0, [[178 * s, 0.045, 0.8], [640 * s, 0.035, 0.55], [1320 * s, 0.045, 0.34], [2480 * s, 0.032, 0.28], [3710 * s, 0.022, 0.16]], { rise: 0.0004 });
  ring(d, 0.004, [[2920 * s, 0.07, 0.07], [2946 * s, 0.07, 0.07]]);
  for (let i = 0; i < 24; i++) burst(d, roll, 0.01 + roll() * 0.08, { type: 'highpass', freq: 3800, level: 0.3 * roll(), rise: 0.0002, decay: 0.0008, length: 0.006 });
});
const sweep = sound('sweep', 0.24, (d, roll) => burst(d, roll, 0, { type: 'bandpass', freq: 600, to: 2600, q: 1.1, level: 1, rise: 0.11, decay: 0.18, length: 0.21 }));
later(bite, 3); later(sweep);

/** A knife switch swings over (0.24 s on the screen) and bites. */
export function knifeThrow(ctx, out, at) {
  play(ctx, out, sweep(ctx), at, { level: 0.05 });
  play(ctx, out, bite(ctx, pickOne(3)), at + 0.2, { level: 0.36, rate: between(0.96, 1.04) });
}

const drop = sound('catch', 1.3, (d, roll) => {
  burst(d, roll, 0, { type: 'lowpass', freq: 1400, level: 0.7, decay: 0.008 });
  ring(d, 0, [[522, 0.18, 0.55], [1438, 0.14, 0.36], [1452, 0.13, 0.18], [2625, 0.085, 0.2], [3990, 0.045, 0.1]], { rise: 0.0003 });
  ring(d, 0.075, [[522, 0.06, 0.18], [1438, 0.05, 0.13]], { rise: 0.0003 });
  burst(d, roll, 0.075, { type: 'bandpass', freq: 2000, level: 0.2, decay: 0.003 });
});
later(drop);

/** The brass catch drops off the main lever and rings on its post. */
export function catchDrops(ctx, out, at) {
  play(ctx, out, drop(ctx), at, { level: 0.22 });
}

const fuse = sound('fuse', 0.36, (d, roll, v) => {
  const s = 1 + (v - 1) * 0.05;
  scrape(d, roll, 0, 0.05, { freq: 2600, q: 1.2, level: 0.2, grain: 500 });
  ring(d, 0.052, [[206 * s, 0.028, 0.85], [1420 * s, 0.018, 0.5], [2870 * s, 0.012, 0.32], [4420 * s, 0.006, 0.14]], { rise: 0.0003 });
  burst(d, roll, 0.052, { type: 'bandpass', freq: 2400, q: 0.8, level: 0.75, decay: 0.003 });
  ring(d, 0.082, [[3480 * s, 0.02, 0.18], [1610 * s, 0.015, 0.09]], { rise: 0.0003 });
  ring(d, 0.058, [[100, 0.08, 0.25]], { rise: 0.001 });
});
later(fuse, 3);

/** A fuse is pushed home into its clips. */
export function fuseHome(ctx, out, at) {
  play(ctx, out, fuse(ctx, pickOne(3)), at, { level: 0.26, rate: between(0.95, 1.05) });
}

const slat = sound('slat', 0.09, (d, roll, v) => {
  ring(d, 0, [[690 + v * 60, 0.01, 0.5], [1740 + v * 110, 0.011, 0.4], [2920 + v * 90, 0.007, 0.2]], { rise: 0.0002 });
  burst(d, roll, 0, { type: 'bandpass', freq: 2300, q: 1, level: 0.55, decay: 0.002 });
});
const drum = sound('drum', 0.86, (d, roll) => scrape(d, roll, 0, 0.82, { freq: 260, q: 1.1, grain: 90, shape: (p) => Math.min(1, p * 10) * (1 - 0.3 * p) }));
const bump = sound('bump', 0.4, (d, roll) => {
  ring(d, 0, [[232, 0.05, 0.8], [815, 0.035, 0.4], [1930, 0.02, 0.2]]);
  burst(d, roll, 0, { type: 'lowpass', freq: 1800, level: 0.5, decay: 0.006 });
});
later(slat, 4); later(drum); later(bump);

/** A brass roller shutter rattles up into its drum. */
export function shutterRolls(ctx, out, at) {
  play(ctx, out, drum(ctx), at, { level: 0.07 });
  for (let i = 0; i < 13; i++) play(ctx, out, slat(ctx, pickOne(4)), at + (i / 13) * 0.74, { level: 0.09 * between(0.7, 1.1), rate: between(0.93, 1.06) - i * 0.006 });
  play(ctx, out, bump(ctx), at + 0.78, { level: 0.17 });
}

const ironLatch = sound('iron-latch', 0.3, (d, roll) => {
  ring(d, 0, [[142, 0.05, 0.8], [421, 0.045, 0.55], [1185, 0.035, 0.3], [2710, 0.018, 0.18]]);
  burst(d, roll, 0, { type: 'bandpass', freq: 1600, q: 0.8, level: 0.7, decay: 0.004 });
});
const groan = sound('iron-groan', 0.8, (d, roll, v) => {
  creak(d, roll, 0, 0.72, { pace: v ? (p) => 32 - 13 * p : (p) => 17 + 27 * Math.sin(Math.PI * p), modes: [[262, 26, 1], [606, 36, 0.7], [1232, 40, 0.32], [2050, 30, 0.1]], swell: (p) => Math.sin(Math.PI * p) ** 0.5, jitter: 0.06 });
  scrape(d, roll, 0, 0.72, { freq: 360, q: 0.8, level: 0.1, grain: 80 });
});
const clank = sound('clank', 1.1, (d, roll, v) => {
  ring(d, 0, [[96 + v * 9, 0.14, 1], [231 + v * 17, 0.17, 0.7], [517, 0.13, 0.45], [1093, 0.085, 0.24], [2236, 0.045, 0.11]], { rise: 0.0005 });
  burst(d, roll, 0, { type: 'lowpass', freq: 2600, level: 0.7, decay: 0.008 });
});
later(ironLatch); later(groan, 2); later(clank, 2);

/** The iron door of the fuse box: latch, groaning hinges, and the clank where it comes to rest (0.8 s, as on the screen). */
export function ironDoor(ctx, out, at, open) {
  play(ctx, out, ironLatch(ctx), at, { level: 0.2 });
  play(ctx, out, groan(ctx, open ? 0 : 1), at + 0.05, { level: 0.09, rate: between(0.93, 1.07) });
  play(ctx, out, clank(ctx, open ? 0 : 1), at + 0.8, { level: open ? 0.24 : 0.32, rate: between(0.97, 1.03) });
}

const lattice = sound('lattice', 0.88, (d, roll) => {
  const drag = (p) => Math.min(1, p * 6) * (1 - 0.35 * p);
  scrape(d, roll, 0, 0.78, { freq: 1100, q: 1.3, level: 0.35, grain: 60, shape: drag });
  scrape(d, roll, 0, 0.78, { freq: 240, q: 1.1, level: 0.5, grain: 40, shape: drag });
  for (let i = 0; i < 46; i++) { // the joints of the lattice knock on each other
    const at = roll() * 0.76;
    ring(d, at, [[900 + roll() * 2400, 0.003 + roll() * 0.006, 0.07 + roll() * 0.09], [2900 + roll() * 2200, 0.002 + roll() * 0.004, 0.05]], { rise: 0.0002 });
    burst(d, roll, at, { type: 'bandpass', freq: 1400 + roll() * 2600, q: 1.5, level: 0.2 + roll() * 0.4, rise: 0.0002, decay: 0.0015, length: 0.01 });
  }
});
later(lattice);
/** The lift's gate of iron lattice is drawn aside (0.8 s on the screen) and clashes home. */
export function latticeSlides(ctx, out, at) {
  play(ctx, out, lattice(ctx), at, { level: 0.15, rate: between(0.96, 1.04) });
  play(ctx, out, clank(ctx, 1), at + 0.78, { level: 0.2, rate: 1.18 });
}

const throwLever = sound('lever', 0.36, (d, roll) => {
  ring(d, 0, [[124, 0.05, 0.8], [310, 0.03, 0.5], [1240, 0.02, 0.22]]);
  burst(d, roll, 0, { type: 'lowpass', freq: 1400, level: 0.6, decay: 0.008 });
  ring(d, 0.06, [[95, 0.09, 0.4]], { rise: 0.002 });
});
const tooth = sound('tooth', 0.3, (d, roll, v) => {
  ring(d, 0, [[183 + v * 9, 0.04, 0.7], [612 + v * 31, 0.032, 0.4], [1525 + v * 40, 0.025, 0.32], [3120, 0.012, 0.18]], { rise: 0.0003 });
  burst(d, roll, 0, { type: 'bandpass', freq: 1700, q: 0.9, level: 0.75, decay: 0.004 });
  for (let i = 0; i < 4; i++) ring(d, 0.04 + roll() * 0.11, [[2200 + roll() * 2600, 0.012, 0.09]], { rise: 0.0003 });
});
const rest = sound('gate-rest', 1.3, (d, roll) => {
  ring(d, 0, [[72, 0.19, 1], [188, 0.23, 0.6], [432, 0.15, 0.38], [1048, 0.09, 0.18], [2310, 0.04, 0.09]], { rise: 0.0006 });
  burst(d, roll, 0, { type: 'lowpass', freq: 2000, level: 0.75, decay: 0.012 });
});
later(throwLever); later(tooth, 4); later(rest);

/** A lever is thrown, then the heavy gate goes up tooth by tooth (puzzleMethods.js takes 2.4 s for it). */
export function ironGate(ctx, out, at) {
  play(ctx, out, throwLever(ctx), at, { level: 0.14 });
  for (let i = 0; i < 9; i++) play(ctx, out, tooth(ctx, pickOne(4)), at + 0.34 + i * 0.233, { level: 0.08 * between(0.85, 1.1), rate: between(0.96, 1.04) });
  play(ctx, out, rest(ctx), at + 2.45, { level: 0.17 });
}
