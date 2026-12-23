// The wood of the hotel: its doors (latch, creak, the knock against the stop, the slam), drawers, wardrobes, chairs and a locked handle.
// Painted once (foley.js) and played with small changes, so that the hundredth door does not sound like the first.
import { between, bufferOf, burst, creak, later, paint, pickOne, play, ring, scrape } from './foley.js';

/** A painted sound as a buffer of this context, by name and variant. */
const sound = (name, seconds, draw) => (ctx, v = 0) => bufferOf(ctx, `wood-${name}-${v}`, () => paint(seconds, name.length * 977 + v * 13 + name.charCodeAt(0), (d, roll) => draw(d, roll, v)));

// ---------------------------------------------------------------- doors
/** The brass knob turns, and the bolt springs back into the door. */
const latch = sound('latch', 0.2, (d, roll, v) => {
  const s = 1 + (v - 1) * 0.06;
  ring(d, 0, [[1850 * s, 0.009, 0.3], [3120 * s, 0.006, 0.2], [4650 * s, 0.004, 0.1]], { rise: 0.0003 });
  burst(d, roll, 0, { type: 'highpass', freq: 3200, level: 0.2, decay: 0.002 });
  ring(d, 0.05, [[236 * s, 0.022, 0.7], [725 * s, 0.016, 0.55], [2140 * s, 0.009, 0.32], [3300 * s, 0.006, 0.18]], { rise: 0.0003 });
  burst(d, roll, 0.05, { type: 'bandpass', freq: 2300, q: 0.9, level: 0.8, rise: 0.0004, decay: 0.004 });
  ring(d, 0.069, [[1480 * s, 0.008, 0.16], [2950 * s, 0.005, 0.09]]);
});

/** Four moods of an old hinge: a swelling creak, a low groan, a high squeak, a short dry one. */
const CREAKS = [
  { seconds: 0.42, size: 1, pace: (p) => 34 + 58 * Math.sin(Math.PI * p) },
  { seconds: 0.46, size: 0.76, pace: (p) => 23 + 44 * p * p },
  { seconds: 0.32, size: 1.42, pace: (p) => 92 + 48 * Math.sin(Math.PI * p * 1.5) },
  { seconds: 0.3, size: 1.08, pace: (p) => 48 - 18 * p },
];
const hinge = sound('hinge', 0.54, (d, roll, v) => {
  const { seconds, size, pace } = CREAKS[v % CREAKS.length];
  creak(d, roll, 0, seconds, { pace, modes: [[430 * size, 14, 1], [985 * size, 22, 0.7], [1745 * size, 28, 0.42], [2880 * size, 20, 0.18]], swell: (p) => Math.sin(Math.PI * p) ** 0.7 });
  scrape(d, roll, 0, seconds, { freq: 310 * size, q: 0.8, level: 0.12, grain: 90 });
});

/** The door reaches its stop: a heavy panel, a rattle of the hardware, and one small bounce. */
const stop = sound('stop', 0.55, (d, roll, v) => {
  const s = 1 + (v - 1) * 0.05;
  ring(d, 0, [[66 * s, 0.055, 0.75], [119 * s, 0.085, 0.9], [229 * s, 0.055, 0.6], [402 * s, 0.033, 0.36], [688 * s, 0.018, 0.2]], { rise: 0.0009 });
  burst(d, roll, 0, { type: 'lowpass', freq: 1700, level: 0.75, rise: 0.0005, decay: 0.006 });
  ring(d, 0.012, [[1910 * s, 0.01, 0.07], [3040 * s, 0.007, 0.05]]);
  ring(d, 0.092, [[119 * s, 0.045, 0.2], [402 * s, 0.018, 0.08]]);
  burst(d, roll, 0.092, { type: 'lowpass', freq: 900, level: 0.14, decay: 0.006 });
});

/** Thrown shut: the whole frame shakes, the latch catches, the hall answers. */
const slam = sound('slam', 0.95, (d, roll, v) => {
  const s = 1 + v * 0.07;
  ring(d, 0, [[52 * s, 0.08, 0.75], [88 * s, 0.11, 0.85], [166 * s, 0.085, 0.9], [298 * s, 0.058, 0.68], [516 * s, 0.036, 0.48], [932 * s, 0.018, 0.28]], { rise: 0.0005 });
  burst(d, roll, 0, { type: 'lowpass', freq: 4200, to: 700, level: 1.35, rise: 0.0004, decay: 0.018 });
  ring(d, 0.03, [[2210, 0.01, 0.15], [3420, 0.008, 0.1]]);
  burst(d, roll, 0.03, { type: 'bandpass', freq: 2600, q: 2, level: 0.22, decay: 0.004 });
  [0.075, 0.118, 0.174].forEach((late, i) => ring(d, late, [[312 + i * 40, 0.012, 0.15 - i * 0.04], [1380 + i * 90, 0.006, 0.07]]));
  burst(d, roll, 0.012, { type: 'lowpass', freq: 520, level: 0.16, rise: 0.035, decay: 0.13, length: 0.85 });
});

later(latch, 3); later(hinge, CREAKS.length); later(stop, 3); later(slam, 2);

/** A door opens: the latch, its hinges, and after a third of a second (as the door swings, core/smoothing.js) the knock against the stop. */
export function doorOpening(ctx, out, at) {
  play(ctx, out, latch(ctx, pickOne(3)), at, { level: 0.2, rate: between(0.95, 1.05) });
  play(ctx, out, hinge(ctx, pickOne(CREAKS.length)), at + 0.065, { level: 0.12 * between(0.55, 1), rate: between(0.9, 1.1) });
  play(ctx, out, stop(ctx, pickOne(3)), at + 0.33, { level: 0.24 * between(0.85, 1.1), rate: between(0.94, 1.06) });
}

export function doorSlamming(ctx, out, at) {
  play(ctx, out, slam(ctx, pickOne(2)), at, { level: 0.52, rate: between(0.95, 1.05) }); // clearly more than a door that is opened
}

/** Somewhere in the house, old timber complains: slow and low. */
export function houseCreak(ctx, out, at, level = 1) {
  play(ctx, out, hinge(ctx, pickOne(CREAKS.length)), at, { level: 0.07 * level, rate: between(0.55, 0.82), cutoff: 2200 });
}

/** A door shut somewhere far off, through the walls. */
export function doorFarOff(ctx, out, at, level = 1) {
  play(ctx, out, slam(ctx, pickOne(2)), at, { level: 0.16 * level, rate: between(0.82, 0.94), cutoff: 380 });
}

/** A stack of old doors settles against the one just opened: three knocks of old wood and a dry complaint. */
export function oldDoorsSettling(ctx, out, at) {
  [[0, 0.22, 0.8], [0.13, 0.17, 0.93], [0.31, 0.12, 1.08]].forEach(([late, level, rate], i) => play(ctx, out, stop(ctx, i), at + late, { level, rate }));
  play(ctx, out, hinge(ctx, 3), at + 0.08, { level: 0.09, rate: 0.82 });
}

// ---------------------------------------------------------------- drawers
/** The wooden runners: a grainy slide, the things inside shifting. */
const slide = sound('slide', 0.22, (d, roll, v) => {
  const open = v < 3;
  const shape = open ? (p) => Math.min(1, p * 8) * (1 - p) ** 0.3 : (p) => Math.min(1, p * 4) * (0.55 + 0.45 * p);
  scrape(d, roll, 0, 0.2, { freq: open ? 520 : 780, to: open ? 830 : 500, q: 1.3, level: 1, grain: 120, shape });
  scrape(d, roll, 0, 0.2, { freq: 190, q: 1.4, level: 0.65, grain: 60, shape });
  scrape(d, roll, 0, 0.2, { freq: 2500, q: 1.6, level: 0.06, grain: 320, shape });
  for (let i = 0; i < 3; i++) ring(d, 0.03 + roll() * 0.13, [[1700 + roll() * 2100, 0.006, 0.06]]);
});
/** Where the drawer stops: pulled out (the brass handle swings) or pushed home (heavier, the handle clacks). */
const runsOut = sound('runs-out', 0.32, (d, roll, v) => {
  const s = 1 + (v - 1) * 0.06;
  ring(d, 0, [[152 * s, 0.038, 0.8], [392 * s, 0.026, 0.6], [868 * s, 0.012, 0.3]]);
  burst(d, roll, 0, { type: 'bandpass', freq: 1500, q: 0.8, level: 0.5, decay: 0.004 });
  ring(d, 0.022, [[2380 * s, 0.018, 0.1], [3720 * s, 0.012, 0.055]]);
});
const goesHome = sound('goes-home', 0.36, (d, roll, v) => {
  const s = 1 + (v - 1) * 0.06;
  ring(d, 0, [[108 * s, 0.06, 0.95], [247 * s, 0.042, 0.7], [556 * s, 0.02, 0.35]]);
  burst(d, roll, 0, { type: 'lowpass', freq: 2200, level: 0.7, decay: 0.006 });
  ring(d, 0.036, [[1960 * s, 0.016, 0.17], [3140 * s, 0.011, 0.1], [5060 * s, 0.006, 0.05]]);
  ring(d, 0.092, [[1980 * s, 0.009, 0.06], [3160 * s, 0.007, 0.035]]);
});
/** Fingers on the brass pull. */
const knob = sound('knob', 0.09, (d, roll, v) => {
  ring(d, 0, [[2100 + v * 90, 0.012, 0.35], [3380 + v * 130, 0.009, 0.2], [420, 0.012, 0.25]], { rise: 0.0003 });
  burst(d, roll, 0, { type: 'highpass', freq: 2500, level: 0.28, decay: 0.0015 });
});

later(slide, 6); later(runsOut, 3); later(goesHome, 3); later(knob, 3);

/** A drawer is quieter than a door, and what may wake in it (the Thimble) must be heard over it. */
export function drawerMoving(ctx, out, at, open) {
  const v = pickOne(3);
  play(ctx, out, knob(ctx, v), at, { level: 0.03 });
  play(ctx, out, slide(ctx, open ? v : v + 3), at + 0.008, { level: 0.07 * between(0.85, 1.1), rate: between(0.94, 1.08) });
  play(ctx, out, (open ? runsOut : goesHome)(ctx, pickOne(3)), at + 0.2, { level: (open ? 0.09 : 0.12) * between(0.85, 1.1), rate: between(0.95, 1.05) });
}

// ---------------------------------------------------------------- wardrobes and chairs
/** Coats on their hangers, swinging. */
const coats = sound('coats', 0.45, (d, roll, v) => {
  for (const [late, level] of [[0, 0.8], [0.12, 1], [0.24, 0.55]]) scrape(d, roll, late, 0.17, { freq: 650 + roll() * 700 + v * 80, q: 0.8, level, grain: 90, shape: (p) => Math.sin(Math.PI * p) ** 1.3 });
});
const hanger = sound('hanger', 0.3, (d, roll, v) => ring(d, 0, [[2650 + v * 310, 0.05, 0.5], [3980 + v * 410, 0.03, 0.3], [6100, 0.014, 0.12]], { rise: 0.0003 }));
/** Two thin doors meet and the catch takes hold. */
const shut = sound('shut', 0.5, (d, roll, v) => {
  const s = 1 + v * 0.06;
  ring(d, 0, [[116 * s, 0.055, 0.8], [204 * s, 0.065, 0.7], [352 * s, 0.038, 0.5], [612 * s, 0.02, 0.24]]);
  burst(d, roll, 0, { type: 'lowpass', freq: 2100, level: 0.6, decay: 0.006 });
  ring(d, 0.019, [[131 * s, 0.04, 0.5], [390 * s, 0.025, 0.25]]);
  burst(d, roll, 0.019, { type: 'lowpass', freq: 1600, level: 0.28, decay: 0.005 });
  ring(d, 0.046, [[1750, 0.01, 0.11], [3900, 0.006, 0.07]]);
});

later(coats, 3); later(hanger, 3); later(shut, 2);

/** In or out of a wardrobe, in time with the doors on the screen (core/closeUp.js). `level` and `cutoff` for one that is not yours. */
export function wardrobeUse(ctx, out, at, entering, { level = 1, cutoff } = {}) {
  const hear = (buffer, late, loud, rate = 1) => play(ctx, out, buffer, at + late, { level: loud * level, rate: rate * between(0.96, 1.04), cutoff });
  if (entering) {
    hear(latch(ctx, 1), 0, 0.09, 1.2);
    hear(hinge(ctx, pickOne(2)), 0.02, 0.09, 1.12);
    hear(hinge(ctx, 2), 0.07, 0.035, 0.9); // the other door
    hear(stop(ctx, pickOne(3)), 0.26, 0.075, 1.38);
    hear(coats(ctx, pickOne(3)), 0.31, 0.11);
    hear(hanger(ctx, pickOne(3)), 0.37, 0.028);
    hear(hanger(ctx, pickOne(3)), 0.47, 0.016);
    hear(hinge(ctx, 3), 0.66, 0.06, 1.25);
    hear(shut(ctx, pickOne(2)), 0.92, 0.17);
  } else {
    hear(hinge(ctx, pickOne(2)), 0, 0.09, 1.15);
    hear(stop(ctx, pickOne(3)), 0.2, 0.08, 1.3);
    hear(coats(ctx, pickOne(3)), 0.13, 0.09);
    hear(hanger(ctx, pickOne(3)), 0.22, 0.022);
    hear(shut(ctx, pickOne(2)), 0.57, 0.17);
  }
}

/** Chair legs dragged over the floor: they catch and slip. */
const legs = sound('legs', 0.34, (d, roll, v) => {
  creak(d, roll, 0, 0.22, { pace: (p) => 68 + v * 14 + 44 * Math.sin(Math.PI * p), modes: [[312 + v * 24, 9, 1], [868, 12, 0.6], [1900, 10, 0.2]], jitter: 0.35, swell: (p) => Math.sin(Math.PI * p) ** 0.6 });
  scrape(d, roll, 0, 0.22, { freq: 1200, q: 0.9, level: 0.3, grain: 150 });
});
/** The seat takes your weight, or lets go of it. */
const seat = sound('seat', 0.46, (d, roll, v) => {
  creak(d, roll, 0, 0.36, { pace: v ? (p) => 68 + 52 * p : (p) => 122 - 62 * p, modes: [[522, 18, 1], [1345, 22, 0.5], [2310, 18, 0.18]], jitter: 0.1 });
});
const thud = sound('thud', 0.3, (d, roll, v) => {
  ring(d, 0, [[88 + v * 9, 0.045, 0.9], [187, 0.028, 0.45], [430, 0.012, 0.15]], { rise: 0.001 });
  burst(d, roll, 0, { type: 'lowpass', freq: 900, level: 0.4, decay: 0.008 });
});

later(legs, 2); later(seat, 2); later(thud, 2);

export function chairMoving(ctx, out, at, down) {
  if (down) {
    play(ctx, out, legs(ctx, 0), at, { level: 0.12, rate: between(0.94, 1.06) });
    play(ctx, out, coats(ctx, 1), at + 0.18, { level: 0.05, rate: 1.2 });
    play(ctx, out, seat(ctx, 0), at + 0.34, { level: 0.075, rate: between(0.95, 1.05) });
    play(ctx, out, thud(ctx, 0), at + 0.4, { level: 0.14 });
  } else {
    play(ctx, out, seat(ctx, 1), at, { level: 0.07, rate: between(0.95, 1.05) });
    play(ctx, out, coats(ctx, 2), at + 0.06, { level: 0.045, rate: 1.25 });
    play(ctx, out, legs(ctx, 1), at + 0.2, { level: 0.1, rate: between(0.95, 1.08) });
    play(ctx, out, thud(ctx, 1), at + 0.46, { level: 0.08, rate: 1.35 });
  }
}

// ---------------------------------------------------------------- a picture on hinges
const frame = sound('frame', 0.9, (d, roll) => {
  creak(d, roll, 0, 0.82, { pace: (p) => 28 + 42 * Math.sin(Math.PI * p), modes: [[610, 18, 1], [1420, 26, 0.55], [2500, 22, 0.22]], swell: (p) => Math.sin(Math.PI * p) ** 0.8, jitter: 0.16 });
});
later(frame);

/** A framed picture swings out from the wall (0.9 s on the screen, puzzleMethods.js): a catch, thin hinges, a soft stop. */
export function pictureSwings(ctx, out, at) {
  play(ctx, out, latch(ctx, 2), at, { level: 0.17, rate: 1.3 });
  play(ctx, out, frame(ctx), at + 0.05, { level: 0.125, rate: between(0.94, 1.06) });
  play(ctx, out, thud(ctx, 1), at + 0.88, { level: 0.12, rate: 1.45 });
}

// ---------------------------------------------------------------- locked
/** The bolt hits the strike plate. */
const bolted = sound('bolted', 0.2, (d, roll, v) => {
  const s = 1 + v * 0.05;
  ring(d, 0, [[228 * s, 0.024, 0.7], [842 * s, 0.015, 0.6], [2290 * s, 0.012, 0.32], [3650 * s, 0.007, 0.18]], { rise: 0.0003 });
  burst(d, roll, 0, { type: 'bandpass', freq: 2100, q: 0.9, level: 0.65, decay: 0.004 });
});

later(bolted, 2);

/** Somebody tries the handle of a locked door: it rattles, and the door does not move. */
export function lockedHandle(ctx, out, at) {
  play(ctx, out, latch(ctx, 0), at, { level: 0.1, rate: 0.9 });
  [[0.08, 0.2], [0.21, 0.16], [0.44, 0.13]].forEach(([late, level], i) => {
    play(ctx, out, bolted(ctx, i % 2), at + late, { level, rate: between(0.94, 1.04) });
    play(ctx, out, stop(ctx, i), at + late + 0.004, { level: level * 0.35, rate: 1.5 });
  });
}
