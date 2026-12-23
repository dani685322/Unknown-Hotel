// What your hands do: coins, picking things up, paper and cloth, the lighter and the torch, and the match of the Night Lamp.
import { between, bufferOf, burst, later, paint, pickOne, play, ring, scrape } from './foley.js';

const sound = (name, seconds, draw, opts) => (ctx, v = 0) => bufferOf(ctx, `hand-${name}-${v}`, () => paint(seconds, name.length * 1789 + v * 19 + name.charCodeAt(0), (d, roll) => draw(d, roll, v), opts));

const coin = sound('coin', 0.34, (d, roll, v) => {
  const f = 2350 + v * 190 + roll() * 120;
  const hit = (at, s) => {
    ring(d, at, [[f, 0.03, 0.6 * s], [f * 1.47, 0.025, 0.42 * s], [f * 2.09, 0.018, 0.28 * s], [f * 2.56, 0.012, 0.16 * s], [f * 3.41, 0.008, 0.09 * s]], { rise: 0.0002 });
    burst(d, roll, at, { type: 'highpass', freq: 3600, level: 0.42 * s, rise: 0.0002, decay: 0.0016 });
  };
  hit(0, 1);
  hit(0.013 + roll() * 0.022, 0.35); // it bounces on the others
});
const pouch = sound('pouch', 0.2, (d, roll) => scrape(d, roll, 0, 0.17, { freq: 900, q: 0.7, grain: 140, shape: (p) => Math.sin(Math.PI * p) ** 1.5 }));
later(coin, 6); later(pouch);

/** So many coins, one after the other, and then into your pocket. */
export function coinsDrop(ctx, out, at, count = 4) {
  const n = Math.max(1, Math.min(8, Math.round(count) || 1));
  let when = at + 0.02;
  for (let i = 0; i < n; i++) {
    play(ctx, out, coin(ctx, pickOne(6)), when, { level: 0.3 * between(0.75, 1.1), rate: between(0.94, 1.07), pan: between(-0.12, 0.12) });
    when += between(0.04, 0.078);
  }
  if (n > 2) play(ctx, out, pouch(ctx), when + 0.02, { level: 0.11 });
}

const grab = sound('grab', 0.14, (d, roll) => {
  scrape(d, roll, 0, 0.09, { freq: 1100, q: 0.7, grain: 160 });
  ring(d, 0.03, [[240, 0.012, 0.5], [820, 0.008, 0.3]], { rise: 0.0005 });
  burst(d, roll, 0.03, { type: 'bandpass', freq: 1800, q: 1, level: 0.3, decay: 0.003 });
});
/** Three warm notes, as of a small brass chime: you have found something. */
const chime = sound('chime', 0.85, (d) => {
  [523.25, 659.25, 783.99].forEach((f, i) => ring(d, i * 0.062, [[f, 0.13, 0.6], [f * 2.01, 0.07, 0.18], [f * 3.02, 0.045, 0.07], [f * 4.23, 0.022, 0.03]], { rise: 0.006 }));
});
later(grab); later(chime);

export function pickedUp(ctx, out, at) {
  play(ctx, out, grab(ctx), at, { level: 0.14, rate: between(0.95, 1.05) });
  play(ctx, out, chime(ctx), at + 0.03, { level: 0.17 });
}

const crinkle = sound('crinkle', 0.3, (d, roll) => {
  for (let k = 0; k < 75; k++) {
    const at = roll() * 0.22;
    burst(d, roll, at, { type: 'bandpass', freq: 1700 + roll() * 4200, q: 1.5, level: roll() ** 2 * (Math.sin((Math.PI * at) / 0.22) + 0.15), rise: 0.0003, decay: 0.001 + roll() * 0.004, length: 0.02 });
  }
  scrape(d, roll, 0, 0.25, { freq: 1300, q: 0.6, level: 0.3, grain: 60 });
});
later(crinkle, 4);

/** Paper, cloth and leather. */
export function rustled(ctx, out, at, volume = 1) {
  play(ctx, out, crinkle(ctx, pickOne(4)), at, { level: 0.18 * volume, rate: between(0.9, 1.1) });
}

// ---------------------------------------------------------------- your light
const lidOpens = sound('lid', 0.12, (d, roll) => {
  ring(d, 0, [[1120, 0.018, 0.4], [2890, 0.03, 0.34], [4680, 0.018, 0.2]], { rise: 0.0002 });
  burst(d, roll, 0, { type: 'highpass', freq: 3000, level: 0.45, decay: 0.0015 });
  ring(d, 0.03, [[2650, 0.02, 0.13]], { rise: 0.0002 });
});
const flint = sound('flint', 0.16, (d, roll) => {
  for (let i = 0; i < 16; i++) burst(d, roll, i * 0.0042 + roll() * 0.002, { type: 'highpass', freq: 2600 + roll() * 2400, level: 0.55 + roll() * 0.45, rise: 0.0002, decay: 0.0012, length: 0.008 });
});
const flame = sound('flame', 0.62, (d, roll) => {
  burst(d, roll, 0, { type: 'lowpass', freq: 900, to: 260, level: 1, rise: 0.045, decay: 0.13, length: 0.58 });
  burst(d, roll, 0, { type: 'bandpass', freq: 2400, q: 0.8, level: 0.14, rise: 0.02, decay: 0.07 });
});
const lidShuts = sound('snap', 0.18, (d, roll) => {
  ring(d, 0, [[640, 0.016, 0.5], [1460, 0.028, 0.6], [3320, 0.018, 0.32], [5200, 0.008, 0.14]], { rise: 0.0002 });
  burst(d, roll, 0, { type: 'bandpass', freq: 2200, q: 0.8, level: 0.65, decay: 0.002 });
});
later(lidOpens); later(flint); later(flame); later(lidShuts);

/** A brass lighter: the lid, the flint wheel and the flame; or the lid snapping shut. */
export function lighterUsed(ctx, out, at, on) {
  if (!on) { play(ctx, out, lidShuts(ctx), at, { level: 0.14 }); return; }
  play(ctx, out, lidOpens(ctx), at, { level: 0.09 });
  play(ctx, out, flint(ctx), at + 0.16, { level: 0.07 });
  play(ctx, out, flame(ctx), at + 0.22, { level: 0.1 });
}

const switchClick = sound('switch', 0.1, (d, roll, v) => {
  const s = v ? 0.84 : 1;
  ring(d, 0, [[1720 * s, 0.006, 0.55], [3640 * s, 0.004, 0.3], [515 * s, 0.01, 0.4]], { rise: 0.0002 });
  burst(d, roll, 0, { type: 'highpass', freq: 2200, level: 0.45, decay: 0.001 });
  ring(d, 0.046, [[1350 * s, 0.005, 0.25], [2800 * s, 0.004, 0.15]], { rise: 0.0002 });
});
later(switchClick, 2);

/** The torch's switch, on or off. */
export function torchSwitched(ctx, out, at, on) {
  play(ctx, out, switchClick(ctx, on ? 0 : 1), at, { level: 0.15 }); // a small click, not as loud as a door
}

const strikeMatch = sound('match', 0.42, (d, roll) => {
  burst(d, roll, 0, { type: 'bandpass', freq: 4200, to: 2600, q: 0.8, level: 0.7, rise: 0.005, decay: 0.05, length: 0.1 });
  for (let i = 0; i < 20; i++) burst(d, roll, roll() * 0.09, { type: 'highpass', freq: 3000, level: 0.5 * roll(), rise: 0.0002, decay: 0.001, length: 0.008 });
  burst(d, roll, 0.09, { type: 'lowpass', freq: 2200, to: 500, level: 0.9, rise: 0.03, decay: 0.08, length: 0.32 });
});
const warmth = sound('warmth', 2.8, (d) => {
  for (const [f, level] of [[220, 0.5], [277.18, 0.34], [329.63, 0.34], [440, 0.14], [659.25, 0.05]]) ring(d, 0, [[f, 0.62, level], [f * 1.0036, 0.58, level * 0.6]], { rise: 0.3 });
}, { tail: 0.6 });
later(strikeMatch); later(warmth);

/** The Night Lamp: a match, and a warm glow that wakes you. */
export function lampWakes(ctx, out, at) {
  play(ctx, out, strikeMatch(ctx), at, { level: 0.13 });
  play(ctx, out, warmth(ctx), at + 0.2, { level: 0.09 });
}
