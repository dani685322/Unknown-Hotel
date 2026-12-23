// The storm outside: thunder close and far off, and rain and wind where you can hear them, in the open courtyard or at a hallway window.
// The loops go quiet by themselves when nobody asks for them any more, and stop. Added to the game's SoundEngine.
import { between, biquad, bufferOf, burst, later, paint, paintLoop, pickOne, play, ring } from './foley.js';

// ---------------------------------------------------------------- thunder
/** The sky tearing: one hard clap and the splintering after it. */
const crack = (ctx, v) => bufferOf(ctx, `thunder-crack-${v}`, () => paint(1.1, 810 + v, (d, roll) => {
  burst(d, roll, 0, { type: 'highpass', freq: 650, level: 1, rise: 0.0015, decay: 0.028 });
  for (let i = 0; i < 10; i++) {
    burst(d, roll, 0.014 + roll() * 0.3 * (i / 10 + 0.2), { type: 'bandpass', freq: 420 + roll() * 2500, q: 0.9, level: 0.85 - i * 0.06, rise: 0.001, decay: 0.012 + roll() * 0.04 });
  }
  burst(d, roll, 0.02, { type: 'lowpass', freq: 3600, to: 260, level: 0.55, rise: 0.02, decay: 0.22, length: 1 });
}, { tail: 0.3 }));

/** The long roll after it: dark noise that swells again and again as it travels, and the weight underneath. */
const LOW_RATE = 22050; // nothing high in it, so half the samples are enough
const rumble = (ctx, v) => bufferOf(ctx, `thunder-roll-${v}`, () => paint(5.6, 830 + v, (d, roll) => {
  const rolls = [[0.02, 1, 0.55]];
  for (let i = 0; i < 6; i++) rolls.push([0.35 + roll() * 3.7, 0.3 + roll() * 0.7, 0.16 + roll() * 0.42]);
  const dark = biquad('lowpass', 420, 0.7, LOW_RATE);
  let brown = 0;
  for (let i = 0; i < d.length; i++) {
    const t = i / LOW_RATE;
    if (i % 128 === 0) dark.set(210 + 520 * Math.exp(-t / 1.4));
    const white = roll() * 2 - 1;
    brown = brown * 0.97 + white * 0.16;
    let swell = 0;
    for (const [at, size, long] of rolls) if (t > at) swell += size * Math.min(1, (t - at) / 0.08) * Math.exp(-(t - at) / long);
    d[i] = dark(brown + white * 0.25) * swell * Math.exp(-t / 3.6);
  }
  ring(d, 0.08, [[37, 0.9, 0.035], [56, 0.7, 0.022]], { rise: 0.25, rate: LOW_RATE });
}, { rate: LOW_RATE, tail: 1.4 }), LOW_RATE);

/** Thunder: from 0.7 on it is close by, with its clap; below that it rolls somewhere far away behind the walls. */
export function thunder(ctx, out, at, level) {
  const v = pickOne(3);
  if (level >= 0.7) {
    play(ctx, out, crack(ctx, v), at, { level: 0.3 * level, rate: between(0.9, 1.1) });
    play(ctx, out, rumble(ctx, v), at + 0.08, { level: 0.48 * level, rate: between(0.92, 1.04) });
  } else play(ctx, out, rumble(ctx, v), at + 0.1, { level: 0.56 * level, rate: between(0.78, 0.9), cutoff: 380 });
}

// ---------------------------------------------------------------- rain and wind
/** Rain on the flags of the courtyard: its steady hush, thousands of single drops, and the puddles. */
export const rainOnStone = (ctx) => bufferOf(ctx, 'rain-stone', () => paintLoop(4, 860, (d, roll) => {
  const hush = biquad('bandpass', 2700, 0.45), body = biquad('lowpass', 800, 0.6);
  for (let i = 0; i < d.length; i++) d[i] = 0.09 * hush(roll() * 2 - 1) + 0.05 * body(roll() * 2 - 1);
  for (let k = 0; k < 850; k++) {
    const size = roll() ** 3;
    burst(d, roll, roll() * 4.3, { type: 'bandpass', freq: 1300 + roll() * 5000, q: 2.5, level: 0.14 + size * 0.75, rise: 0.0002, decay: 0.0012 + size * 0.004, length: 0.024 });
  }
  for (let k = 0; k < 60; k++) ring(d, roll() * 4.25, [[420 + roll() * 900, 0.006 + roll() * 0.01, 0.05 + roll() * 0.08]], { rise: 0.001 });
}));

/** The same rain heard on a pane of glass: softer, with the single taps clear. */
const rainOnGlass = (ctx) => bufferOf(ctx, 'rain-glass', () => paintLoop(4, 861, (d, roll) => {
  const hush = biquad('lowpass', 1500, 0.6);
  for (let i = 0; i < d.length; i++) d[i] = 0.06 * hush(roll() * 2 - 1);
  for (let k = 0; k < 230; k++) {
    const size = roll() ** 2.5;
    const at = roll() * 4.3;
    burst(d, roll, at, { type: 'highpass', freq: 2500 + roll() * 2500, level: 0.1 + size * 0.45, rise: 0.0002, decay: 0.0008 + size * 0.0015, length: 0.012 });
    ring(d, at, [[2900 + roll() * 2600, 0.0025 + size * 0.003, 0.05 + size * 0.2], [1100 + roll() * 700, 0.004, size * 0.12]], { rise: 0.0002 });
  }
}));

const white = (ctx) => bufferOf(ctx, 'storm-noise', () => paintLoop(3, 862, (d, roll) => { for (let i = 0; i < d.length; i++) d[i] = roll() * 2 - 1; }));

later(crack, 3); later(rumble, 3); later(rainOnStone); later(rainOnGlass); later(white);

/** Builds the loops of one place into a gain of their own, silent until it is told how loud to be. */
export function buildStorm(ctx, out, place) {
  const running = [];
  const level = ctx.createGain();
  level.gain.value = 0;
  let side = null;
  if (ctx.createStereoPanner) {
    side = ctx.createStereoPanner();
    level.connect(side);
    side.connect(out);
  } else level.connect(out);
  const gain = (value, into) => { const node = ctx.createGain(); node.gain.value = value; node.connect(into); return node; };
  const filter = (type, frequency, q, into) => {
    const node = ctx.createBiquadFilter();
    node.type = type;
    node.frequency.value = frequency;
    node.Q.value = q;
    node.connect(into);
    return node;
  };
  const loop = (buffer, rate, offset, into) => {
    const source = ctx.createBufferSource();
    source.buffer = buffer;
    source.loop = true;
    if (source.playbackRate) source.playbackRate.value = rate;
    source.connect(into);
    source.start(ctx.currentTime, offset);
    running.push(source);
  };
  /** Makes `target` swing round its value by `depth`, `rate` times a second: that is what turns a hiss into wind. */
  const sway = (rate, depth, target) => {
    const wave = ctx.createOscillator();
    wave.frequency.value = rate;
    wave.connect(gain(depth, target));
    wave.start(ctx.currentTime);
    running.push(wave);
  };
  const wing = (pan) => {
    if (!ctx.createStereoPanner) return level;
    const node = ctx.createStereoPanner();
    node.pan.value = pan;
    node.connect(level);
    return node;
  };
  if (place === 'courtyard') {
    loop(rainOnStone(ctx), 1, 0, gain(0.13, wing(-0.7)));
    loop(rainOnStone(ctx), 0.965, 1.9, gain(0.12, wing(0.7)));
    const gust = gain(0.11, level);
    const tone = filter('bandpass', 430, 0.9, gust);
    loop(white(ctx), 1, 0, tone);
    sway(0.061, 170, tone.frequency);
    sway(0.173, 70, tone.frequency);
    sway(0.093, 0.07, gust.gain);
    sway(0.231, 0.025, gust.gain);
    const thin = gain(0.028, level);
    const whistle = filter('bandpass', 860, 16, thin);
    loop(white(ctx), 0.91, 1.3, whistle);
    sway(0.113, 140, whistle.frequency);
    sway(0.071, 0.028, thin.gain);
  } else {
    loop(rainOnGlass(ctx), 1, 0, gain(0.1, level));
    const gust = gain(0.06, level);
    const muffled = filter('lowpass', 320, 0.8, gust);
    loop(white(ctx), 1, 0.7, muffled);
    sway(0.079, 90, muffled.frequency);
    sway(0.137, 0.04, gust.gain);
    const thin = gain(0.015, level);
    const whistle = filter('bandpass', 1180, 22, thin);
    loop(white(ctx), 1.07, 2.1, whistle);
    sway(0.089, 110, whistle.frequency);
    sway(0.149, 0.015, thin.gain);
  }
  return { place, out: level, side, running, wanted: ctx.currentTime, told: -1, armed: -Infinity, level: 0 };
}

/**
 * What of the storm is heard where the player stands: the open courtyard, or the nearest window of the hallway (a little to
 * its side, and louder the nearer it is). Takes the game only to look at it, so it can be tested with plain objects.
 */
export function stormAround(game, room) {
  if (!room || game.floorNow === 2) return { place: null, near: 0, side: 0 }; // the Cellars have no windows
  if (room.roomType === 'courtyard') return { place: 'courtyard', near: 1, side: 0 };
  const me = game.playerPos;
  let best = 9, x = 0, z = 0;
  for (const window of room.windows ?? []) {
    const dx = window.x + room.origin.x - me.x;
    const dz = window.z + room.origin.z - me.z;
    const far = Math.hypot(dx, dz);
    if (far < best) { best = far; x = dx; z = dz; }
  }
  if (!(best < 9)) return { place: null, near: 0, side: 0 };
  const yaw = game.yaw ?? 0;
  return { place: 'window', near: Math.min(1, (9 - best) / 7), side: (x * Math.cos(yaw) - z * Math.sin(yaw)) / Math.max(0.5, best) };
}

export const weatherSounds = {
  /** Call every frame with stormAround(game, room). The loops are made when first heard, and stop when their place is gone. */
  updateStorm({ place = null, near = 0, side = 0 } = {}) {
    if (!this.ctx || this.ctx.state !== 'running') return;
    const now = this.ctx.currentTime;
    const want = place ? Math.max(0, Math.min(1, Number(near) || 0)) : 0;
    if (this.storm && ((want > 0 && this.storm.place !== place) || now - this.storm.wanted > 3)) this.stopStorm();
    if (!(want > 0)) return; // what is left fades by itself
    const storm = this.storm ??= buildStorm(this.ctx, this.masterGain, place);
    storm.wanted = now;
    if (!(now - storm.armed < 2)) { // if nobody asks again, the loops stop by themselves (a menu, the end of a run)
      storm.armed = now;
      storm.running.forEach((node) => node.stop(now + 8));
    }
    if (now - storm.told < 0.1 && Math.abs(want - storm.level) < 0.04) return;
    storm.told = now;
    storm.level = want;
    storm.out.gain.cancelScheduledValues(now);
    storm.out.gain.setTargetAtTime(want, now, 0.35);
    storm.out.gain.setTargetAtTime(0, now + 0.7, 0.4); // if nobody says any more (a menu, the end of a run), it fades away
    storm.side?.pan.setTargetAtTime(Math.max(-1, Math.min(1, side)) * 0.6, now, 0.25);
  },
  /** Fades the storm out and stops its loops. */
  stopStorm() {
    const storm = this.storm;
    if (!storm) return;
    this.storm = null;
    const now = this.ctx.currentTime;
    storm.out.gain.cancelScheduledValues(now);
    storm.out.gain.setTargetAtTime(0, now, 0.15);
    storm.running.forEach((node) => node.stop(now + 1.2));
    setTimeout(() => storm.out.disconnect(), 1500);
  },
};

export function installWeatherSounds(SoundEngine) {
  Object.assign(SoundEngine.prototype, weatherSounds);
}
