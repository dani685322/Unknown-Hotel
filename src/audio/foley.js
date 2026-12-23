// Our own small foley studio. A sound is painted sample by sample from noise, resonances and envelopes, once for the whole game, and then
// played back with small changes of pitch and loudness, so that no two are quite the same. Nothing is recorded or loaded from anywhere.
// The painting is pure arithmetic, so tests can look at every sample without speakers.

/** The samples of a painted sound a second. A context at another rate resamples them while playing. */
export const RATE = 44100;

/** Random numbers that are the same every time, from 0 to 1 (mulberry32). */
export function dice(seed) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6D2B79F5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

/** One second-order filter: 'lowpass', 'highpass' or 'bandpass' (0 dB at its middle). `set` moves it while it runs. */
export function biquad(type, freq, q = 0.707, rate = RATE) {
  let b0 = 0, b1 = 0, b2 = 0, a1 = 0, a2 = 0, x1 = 0, x2 = 0, y1 = 0, y2 = 0;
  const set = (middle, sharp = q) => {
    const w = (2 * Math.PI * Math.min(rate * 0.45, Math.max(10, middle))) / rate;
    const cos = Math.cos(w);
    const alpha = Math.sin(w) / (2 * sharp);
    const a0 = 1 + alpha;
    if (type === 'lowpass') { b0 = (1 - cos) / 2 / a0; b1 = (1 - cos) / a0; b2 = b0; }
    else if (type === 'highpass') { b0 = (1 + cos) / 2 / a0; b1 = -(1 + cos) / a0; b2 = b0; }
    else { b0 = alpha / a0; b1 = 0; b2 = -alpha / a0; }
    a1 = (-2 * cos) / a0;
    a2 = (1 - alpha) / a0;
  };
  set(freq, q);
  const run = (x) => {
    const y = b0 * x + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2;
    x2 = x1; x1 = x; y2 = y1; y1 = y;
    return y;
  };
  run.set = set;
  return run;
}

/** A struck thing: every resonance [hertz, seconds in which it fades to a third, strength] rings from the blow and dies away. */
export function ring(data, at, modes, { strength = 1, rise = 0.0006, rate = RATE } = {}) {
  const from = Math.max(0, Math.round(at * rate));
  for (const [freq, decay, level] of modes) {
    if (!(freq > 0 && freq < rate / 2 && decay > 0)) continue;
    const w = (2 * Math.PI * freq) / rate;
    const turn = 2 * Math.cos(w); // a sine written by recurrence: two sums a sample instead of a call to sin
    let y1 = -Math.sin(w), y2 = -Math.sin(2 * w);
    let env = 1, slow = 1;
    const fall = Math.exp(-1 / (decay * rate));
    const rising = Math.exp(-1 / (rise * rate));
    const end = Math.min(data.length - from, Math.ceil(decay * 7 * rate));
    for (let i = 0; i < end; i++) {
      const y = turn * y1 - y2;
      y2 = y1; y1 = y;
      data[from + i] += strength * level * y * env * (1 - slow);
      env *= fall;
      slow *= rising;
    }
  }
}

/** A short burst of filtered noise: the contact itself, grit, cloth, air. `to` sweeps the filter over the burst. */
export function burst(data, roll, at, { type = 'lowpass', freq, to = freq, q = 0.8, level = 1, rise = 0.001, decay, length = decay * 6, rate = RATE }) {
  const from = Math.max(0, Math.round(at * rate));
  const count = Math.min(data.length - from, Math.ceil(length * rate));
  const filter = biquad(type, freq, q, rate);
  const fall = Math.exp(-1 / (decay * rate));
  const rising = Math.exp(-1 / (rise * rate));
  let env = 1, slow = 1;
  for (let i = 0; i < count; i++) {
    if (to !== freq && i % 32 === 0) filter.set(freq * (to / freq) ** (i / count));
    data[from + i] += level * filter(roll() * 2 - 1) * env * (1 - slow);
    env *= fall;
    slow *= rising;
  }
}

/**
 * Something dragged over something else: noise through a band, grainy, faster or slower along the way.
 * `grain` is how many times a second its roughness changes, `shape` how hard it is dragged from 0 (start) to 1 (end).
 */
export function scrape(data, roll, at, length, { freq, to = freq, q = 1.4, level = 1, grain = 220, shape = (p) => Math.sin(Math.PI * p), rate = RATE }) {
  const from = Math.max(0, Math.round(at * rate));
  const count = Math.min(data.length - from, Math.ceil(length * rate));
  const filter = biquad('bandpass', freq, q, rate);
  const step = Math.max(1, Math.round(rate / grain));
  let now = 0.6, next = 0.6;
  for (let i = 0; i < count; i++) {
    if (i % step === 0) { now = next; next = 0.12 + roll() * 0.88; }
    if (to !== freq && i % 64 === 0) filter.set(freq * (to / freq) ** (i / count));
    const rough = now + ((next - now) * (i % step)) / step;
    data[from + i] += level * filter(roll() * 2 - 1) * rough * Math.max(0, shape(i / count));
  }
}

/**
 * Stick and slip: two surfaces that catch and let go, many times a second. Every slip is a tiny blow on the resonances of the wood or
 * the iron; how often it slips (`pace`, hertz, from 0 to 1 of the way) is how high it creaks. `modes`: [hertz, sharpness, strength].
 */
export function creak(data, roll, at, length, { pace, modes, level = 1, swell = (p) => Math.sin(Math.PI * p), jitter = 0.12, rate = RATE }) {
  const from = Math.max(0, Math.round(at * rate));
  const count = Math.min(data.length - from, Math.ceil(length * rate));
  if (count <= 0) return;
  const slips = new Float32Array(count);
  for (let next = 0; next < count;) {
    const p = next / count;
    slips[Math.floor(next)] = (0.45 + roll() * 0.55) * Math.max(0, swell(p)) * (roll() < 0.5 ? 1 : -1);
    next += (rate / Math.max(4, pace(p))) * (1 + (roll() * 2 - 1) * jitter);
  }
  const ringing = Math.round(rate * 0.06); // the last slips ring on for a moment
  for (const [freq, q, strength] of modes) {
    const filter = biquad('bandpass', freq, q, rate);
    const loud = level * strength * q; // a sharp resonance takes little from each blow, so it is given back
    for (let i = 0; i < count + ringing && from + i < data.length; i++) data[from + i] += loud * filter(i < count ? slips[i] : 0);
  }
}

/** Mixes one painted sound into another, so many seconds later and so much quieter: the walls of a room. */
export function echo(data, copies, { rate = RATE, muffle = 2600 } = {}) {
  const dry = data.slice();
  for (const [late, level] of copies) {
    const from = Math.round(late * rate);
    const soft = biquad('lowpass', muffle, 0.6, rate);
    for (let i = 0; from + i < data.length; i++) data[from + i] += level * soft(dry[i]);
  }
}

/** Takes away what is below hearing (a slow drift would only thump the speakers) and brings the loudest point to `peak`. */
function level(data, peak, rate) {
  const keep = 1 - (2 * Math.PI * 16) / rate;
  let before = 0, out = 0, top = 0;
  for (let i = 0; i < data.length; i++) {
    const x = data[i];
    out = x - before + keep * out;
    before = x;
    data[i] = out;
    top = Math.max(top, Math.abs(out));
  }
  const scale = top > 0 ? peak / top : 0;
  for (let i = 0; i < data.length; i++) data[i] *= scale;
  return data;
}

/**
 * `seconds` of samples that `fill(data, roll)` paints: without offset, without a click at either end (it fades in over a
 * third of a millisecond and out over `tail` seconds), with its peak at `peak`.
 */
export function paint(seconds, seed, fill, { peak = 0.9, rate = RATE, tail = 0.012 } = {}) {
  const data = new Float32Array(Math.max(2, Math.ceil(seconds * rate)));
  fill(data, dice(seed));
  level(data, peak, rate);
  const start = Math.round(rate * 0.0003);
  const end = Math.min(data.length - 1, Math.max(1, Math.round(rate * tail)));
  for (let i = 0; i < start; i++) data[i] *= i / start;
  for (let i = data.length - end; i < data.length; i++) data[i] *= (data.length - 1 - i) / end;
  return data;
}

/** The same for something that goes round and round: its end is folded back onto its start, so that the seam cannot be heard. */
export function paintLoop(seconds, seed, fill, { peak = 0.9, rate = RATE, over = 0.35 } = {}) {
  const count = Math.ceil(seconds * rate);
  const fold = Math.min(count, Math.ceil(over * rate));
  const long = new Float32Array(count + fold);
  fill(long, dice(seed));
  const data = long.slice(0, count);
  for (let i = 0; i < fold; i++) {
    const share = (i / fold) * (Math.PI / 2);
    data[i] = long[i] * Math.sin(share) + long[count + i] * Math.cos(share);
  }
  return level(data, peak, rate);
}

const painted = new Map(); // name -> samples, painted once for the whole game
const buffers = new WeakMap(); // audio context -> (name -> buffer)

const waiting = []; // painted sounds that can be made ahead of time

/** Remembers a painted sound `make(ctx, variant)` with its variants, so that preparing() can paint them while nothing else is going on. */
export function later(make, variants = 1) {
  for (let variant = 0; variant < variants; variant++) waiting.push((ctx) => make(ctx, variant));
  return make;
}

/** A stand-in for a context, when only the samples are wanted: each real context gets its buffers when it first plays them. */
const nobody = { createBuffer: () => ({ getChannelData: () => ({ set() {} }) }) };

/** Paints every remembered sound, one with each step. A test can pass a context of its own to look at them. */
export function* preparing(ctx = nobody) {
  for (const make of waiting) {
    make(ctx);
    yield;
  }
}

/** The samples of a sound, painted the first time somebody asks for them. */
export function sample(name, make) {
  let data = painted.get(name);
  if (!data) painted.set(name, data = make());
  return data;
}

/** The same as an audio buffer of this context. */
export function bufferOf(ctx, name, make, rate = RATE) {
  let own = buffers.get(ctx);
  if (!own) buffers.set(ctx, own = new Map());
  let buffer = own.get(name);
  if (!buffer) {
    const data = sample(name, make);
    buffer = ctx.createBuffer(1, data.length, rate);
    buffer.getChannelData(0).set(data);
    own.set(name, buffer);
  }
  return buffer;
}

/**
 * Plays one painted sound into `out` at the time `at`: `level` its loudness, `rate` its pitch and pace, `cutoff` how muffled,
 * `pan` from which side. The loudness is set before the sound starts, never by a ramp that could let one loud sample through.
 */
export function play(ctx, out, buffer, at, { level = 1, rate = 1, cutoff, pan } = {}) {
  const source = ctx.createBufferSource();
  source.buffer = buffer;
  if (source.playbackRate) source.playbackRate.value = rate;
  const gain = ctx.createGain();
  gain.gain.value = level;
  let from = source;
  if (cutoff) {
    const filter = ctx.createBiquadFilter();
    filter.type = 'lowpass';
    filter.Q.value = 0.5;
    filter.frequency.value = cutoff;
    from.connect(filter);
    from = filter;
  }
  from.connect(gain);
  if (pan && ctx.createStereoPanner) {
    const side = ctx.createStereoPanner();
    side.pan.value = pan;
    gain.connect(side);
    side.connect(out);
  } else gain.connect(out);
  source.start(Math.max(0, at));
  return source;
}

/** A number somewhere between two, and one of `count` variants. */
export const between = (low, high) => low + Math.random() * (high - low);
export const pickOne = (count) => Math.floor(Math.random() * count);
