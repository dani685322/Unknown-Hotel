// Your own footsteps, floor by floor: the heel first and then the toe, walking, running or sneaking. Every floor has a few
// painted steps (foley.js), played with small changes of pitch and loudness, so that no two are the same.
import { between, biquad, bufferOf, burst, echo, later, paint, pickOne, play, ring, scrape } from './foley.js';

const VARIANTS = 5;

/** How each floor sounds. `level`: how loud a walking step is. `paint` draws one heel or toe into `d`. */
export const FLOORS = {
  carpet: {
    level: 0.135, seconds: 0.2,
    paint(d, roll, toe) { // the sole sinks into the pile: a soft low thump and the hush of fibres
      const low = toe ? 0.35 : 1;
      ring(d, 0, [[58 + roll() * 14, 0.022, 0.75 * low], [104 + roll() * 22, 0.018, 0.5 * low], [196 + roll() * 48, 0.012, 0.32], [410 + roll() * 90, 0.007, 0.14]], { rise: 0.0035 });
      burst(d, roll, 0, { type: 'lowpass', freq: 1100 + roll() * 300, to: 420, level: 0.7, rise: 0.004, decay: toe ? 0.017 : 0.024 });
      burst(d, roll, 0.002, { type: 'bandpass', freq: 520 + roll() * 160, q: 0.9, level: 0.45, rise: 0.003, decay: 0.014 });
      burst(d, roll, 0.01, { type: 'bandpass', freq: 2100 + roll() * 900, q: 1.2, level: 0.07, rise: 0.008, decay: 0.018 });
    },
  },
  wood: {
    level: 0.17, seconds: 0.34,
    paint(d, roll, toe) { // parquet over joists: a hard heel on a board that answers from underneath
      const low = toe ? 0.3 : 1;
      ring(d, 0, [[90 + roll() * 20, 0.042, 0.55 * low], [176 + roll() * 32, 0.036, 0.9 * low], [362 + roll() * 64, 0.023, 0.55],
        [688 + roll() * 96, 0.012, 0.32], [1400 + roll() * 240, 0.006, 0.14]]);
      burst(d, roll, 0, { type: 'bandpass', freq: 2300 + roll() * 500, q: 0.8, level: toe ? 0.3 : 0.55, rise: 0.0004, decay: 0.0045 });
      burst(d, roll, 0.002, { type: 'lowpass', freq: 900, level: 0.22, decay: 0.014 });
    },
  },
  tile: {
    level: 0.27, seconds: 0.3,
    paint(d, roll, toe) { // glazed tiles: a bright clack, a little grit, and the hard walls that give it back
      const low = toe ? 0.3 : 1;
      ring(d, 0, [[118 + roll() * 22, 0.026, 0.55 * low], [1150 + roll() * 190, 0.0062, 0.38], [2480 + roll() * 360, 0.0042, 0.26], [3880 + roll() * 520, 0.003, 0.14]]);
      burst(d, roll, 0, { type: 'highpass', freq: 2200, level: 0.62, rise: 0.0003, decay: 0.0028 });
      burst(d, roll, 0.004, { type: 'bandpass', freq: 5200, q: 1, level: 0.08, rise: 0.004, decay: 0.012 });
      echo(d, [[0.029, 0.17], [0.053, 0.1], [0.088, 0.05]], { muffle: 3200 });
    },
  },
  stone: {
    level: 0.175, seconds: 0.3,
    paint(d, roll, toe) { // flags and marble: a dull heavy clop, grit under the sole, a short answer from the walls
      const low = toe ? 0.3 : 1;
      ring(d, 0, [[72 + roll() * 16, 0.028, 0.6 * low], [136 + roll() * 26, 0.022, 0.45 * low], [320 + roll() * 60, 0.013, 0.34], [610 + roll() * 110, 0.009, 0.3], [1300 + roll() * 220, 0.005, 0.16]]);
      burst(d, roll, 0, { type: 'bandpass', freq: 1650 + roll() * 300, q: 0.7, level: 0.9, rise: 0.0004, decay: 0.0048 });
      burst(d, roll, 0.006, { type: 'bandpass', freq: 3300, q: 0.8, level: toe ? 0.16 : 0.11, rise: 0.008, decay: 0.017 });
      echo(d, [[0.037, 0.13], [0.071, 0.07]], { muffle: 2400 });
    },
  },
  metal: {
    level: 0.13, seconds: 0.62, // your own steps on the plates must not cover the hunter's in the power house
    paint(d, roll, toe) { // steel plates: they ring and rattle in their frames
      const low = toe ? 0.45 : 1;
      ring(d, 0, [[62, 0.035, 0.5 * low], [146 + roll() * 14, 0.075, 0.45 * low], [316 + roll() * 22, 0.09, 0.5 * low],
        [700 + roll() * 44, 0.075, 0.32], [1266 + roll() * 74, 0.05, 0.18], [2110 + roll() * 130, 0.03, 0.1]]);
      ring(d, 0.015 + roll() * 0.008, [[905 + roll() * 60, 0.018, 0.18], [1610 + roll() * 90, 0.012, 0.11]]);
      burst(d, roll, 0, { type: 'bandpass', freq: 2700, q: 0.8, level: 0.45, decay: 0.003 });
    },
  },
  gravel: {
    level: 0.2, seconds: 0.26,
    paint(d, roll, toe) { // loose stones under a boot: many small grains that give way, and your weight behind them
      for (let i = 0; i < (toe ? 16 : 30); i++) {
        burst(d, roll, roll() ** 1.6 * 0.12, { type: 'bandpass', freq: 1500 + roll() * 4200, q: 1.6, level: 0.2 + roll() * 0.7, rise: 0.0002, decay: 0.0015 + roll() * 0.004, length: 0.03 });
      }
      ring(d, 0, [[82 + roll() * 18, 0.028, toe ? 0.2 : 0.6], [196 + roll() * 40, 0.014, 0.24]], { rise: 0.004 });
      burst(d, roll, 0, { type: 'lowpass', freq: 900, level: 0.34, rise: 0.004, decay: 0.022 });
    },
  },
  water: {
    level: 0.18, seconds: 0.36,
    paint(d, roll, toe) { // the flooded halls: a splash, its spray, and a few drops that fall back
      burst(d, roll, 0, { type: 'bandpass', freq: 650 + roll() * 200, to: 1900, q: 0.9, level: toe ? 0.5 : 0.85, rise: 0.012, decay: 0.045 });
      burst(d, roll, 0.01, { type: 'highpass', freq: 2500, level: 0.22, rise: 0.028, decay: 0.055 });
      if (!toe) ring(d, 0, [[82 + roll() * 18, 0.035, 0.5]], { rise: 0.004 });
      for (let i = 0; i < 3; i++) bloop(d, 0.06 + roll() * 0.17, 380 + roll() * 600, 0.035 + roll() * 0.06);
    },
  },
};

/** One drop back into water: a short note that rises. */
function bloop(d, at, pitch, level) {
  const from = Math.round(at * 44100);
  let turn = 0;
  for (let i = 0; i < 1500 && from + i < d.length; i++) {
    const t = i / 44100;
    turn += (2 * Math.PI * pitch * (1 + t * 15)) / 44100;
    d[from + i] += level * Math.sin(turn) * Math.exp(-t / 0.009) * Math.min(1, t / 0.0015);
  }
}

const stepSound = (floor, variant, toe) => (ctx) => bufferOf(ctx, `step-${floor}-${variant}-${toe ? 'toe' : 'heel'}`, () => {
  const { seconds, paint: draw } = FLOORS[floor];
  return paint(seconds, 40 + variant * 2 + (toe ? 1 : 0) + floor.length * 131, (d, roll) => draw(d, roll, toe));
});

/** Clothes brushing as you creep. */
const cloth = (variant) => (ctx) => bufferOf(ctx, `step-cloth-${variant}`, () => paint(0.22, 90 + variant, (d, roll) => {
  scrape(d, roll, 0, 0.2, { freq: 900 + variant * 260, q: 0.7, grain: 110, shape: (p) => Math.sin(Math.PI * p) ** 1.5 });
}));

/** Walking, running and creeping: how hard the heel lands, how the toe follows, how fast and how muffled. */
export const GAITS = {
  walk: { level: 1, toe: 0.45, gap: 0.072, rate: 1 },
  sprint: { level: 1.32, toe: 0.62, gap: 0.046, rate: 1.06 },
  crouch: { level: 0.42, toe: 0.75, gap: 0.12, rate: 0.93, cutoff: 1900 },
};

/** One step on `floor` into `out`. `foot` swaps sides, a little to the left and to the right. */
export function footstep(ctx, out, at, floor, gait = 'walk', foot = 0) {
  const kind = Object.hasOwn(FLOORS, floor) ? floor : 'carpet';
  const how = GAITS[gait] ?? GAITS.walk;
  const pan = foot % 2 ? 0.07 : -0.07;
  const variant = pickOne(VARIANTS);
  const level = FLOORS[kind].level * how.level * between(0.86, 1.12);
  play(ctx, out, stepSound(kind, variant, false)(ctx), at, { level, rate: how.rate * between(0.93, 1.07), cutoff: how.cutoff, pan });
  play(ctx, out, stepSound(kind, (variant + 1 + pickOne(VARIANTS - 1)) % VARIANTS, true)(ctx), at + how.gap + between(-0.012, 0.012),
    { level: level * how.toe, rate: how.rate * between(0.95, 1.1), cutoff: how.cutoff, pan });
  if (gait === 'crouch' && Math.random() < 0.4) play(ctx, out, cloth(pickOne(3))(ctx), at + 0.04, { level: 0.012, rate: between(0.9, 1.1) }); // under the step, or sneaking would be as loud as walking
}

/** Gravel: many small stones that give way at once. */
const gravel = (ctx, variant) => bufferOf(ctx, `step-gravel-${variant}`, () => paint(0.24, 70 + variant, (d, roll) => {
  for (let i = 0; i < 34; i++) {
    const when = roll() ** 1.6 * 0.13;
    burst(d, roll, when, { type: 'bandpass', freq: 1700 + roll() * 4600, q: 1.6, level: 0.25 + roll() * 0.75, rise: 0.0002, decay: 0.0015 + roll() * 0.004, length: 0.03 });
  }
  ring(d, 0, [[84 + roll() * 16, 0.03, 0.55]], { rise: 0.004 });
  const soft = biquad('lowpass', 420);
  for (let i = 0; i < 4400; i++) d[i] += 0.3 * soft(roll() * 2 - 1) * Math.exp(-i / 1400) * Math.min(1, i / 90);
}));

// The steps are painted ahead of time, while nothing else is going on.
for (const floor of Object.keys(FLOORS)) for (let v = 0; v < VARIANTS; v++) { later(stepSound(floor, v, false)); later(stepSound(floor, v, true)); }
for (let v = 0; v < 3; v++) later(cloth(v));
later(gravel, VARIANTS);

export function gravelStep(ctx, out, at) {
  play(ctx, out, gravel(ctx, pickOne(VARIANTS)), at, { level: 0.11 * between(0.85, 1.15), rate: between(0.92, 1.08), pan: between(-0.08, 0.08) });
}
