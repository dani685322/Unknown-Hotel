// Our own chase theme: a gallop in six-eight time with a harpsichord, a clock and a ring of keys. All of it is made by code.

const BEATS = 132; // dotted quarters a minute
export const BAR = 120 / BEATS; // seconds
export const BARS = 24;

const hz = (note) => 440 * 2 ** ((note - 69) / 12);
// The harmony of eight bars: D minor, B flat, A, G minor, and the odd E flat before the way back.
const CHORDS = { d: [38, 45, 62, 65, 69], b: [34, 41, 58, 62, 65], a: [33, 40, 57, 61, 64], g: [31, 38, 55, 58, 62], e: [39, 46, 55, 58, 63] };
const ROUND = 'ddbadgea';
// The tune: for every bar [eighth, note, how many eighths].
const TUNE = [
  [[0, 74, 2], [2, 69, 1], [3, 74, 2], [5, 76, 1]], [[0, 77, 1], [1, 76, 1], [2, 74, 1], [3, 73, 3]],
  [[0, 74, 2], [2, 70, 1], [3, 74, 2], [5, 77, 1]], [[0, 76, 1], [1, 73, 1], [2, 69, 1], [3, 76, 3]],
  [[0, 77, 2], [2, 74, 1], [3, 77, 2], [5, 81, 1]], [[0, 79, 1], [1, 77, 1], [2, 74, 1], [3, 70, 3]],
  [[0, 75, 1], [1, 79, 1], [2, 82, 1], [3, 79, 2], [5, 75, 1]], [[0, 73, 1], [1, 76, 1], [2, 79, 1], [3, 81, 3]],
];

/** Makes the theme a bar at a time (it takes a second or so in all), and returns its samples at the end. */
export function* chaseThemeMaking(rate = 22050) {
  const out = new Float32Array(Math.round(BARS * BAR * rate));
  let seed = 4321;
  const noise = () => { seed = (seed * 16807) % 2147483647; return seed / 1073741823.5 - 1; };
  // What rings past the end comes round to the start, so the theme can play in a circle without a gap.
  const add = (at, seconds, level, wave) => {
    const from = Math.round(at * rate);
    const count = Math.round(seconds * rate);
    for (let i = 0; i < count; i++) out[(from + i) % out.length] += level * wave(i / rate, i);
  };
  const fade = (t, seconds, attack = 0.004) => Math.min(1, t / attack) * Math.min(1, (seconds - t) / 0.02);
  const pluck = (at, note, seconds, level) => { // a plucked string, as in a harpsichord
    const ring = Float32Array.from({ length: Math.max(2, Math.round(rate / hz(note))) }, noise);
    add(at, seconds + 0.2, level, (t, i) => {
      const k = i % ring.length;
      const value = ring[k];
      ring[k] = (value + ring[(k + 1) % ring.length]) * 0.4975;
      return value * Math.min(1, (seconds + 0.2 - t) / 0.05);
    });
  };
  const drum = (at, level) => { let turn = 0; add(at, 0.22, level, (t) => { turn += (2 * Math.PI * (46 + 110 * Math.exp(-t / 0.03))) / rate; return Math.tanh(1.6 * Math.sin(turn)) * Math.exp(-t / 0.07); }); };
  const brush = (at, level) => { let last = 0; add(at, 0.09, level, (t) => { const n = noise(); const high = n - last; last = n; return high * 0.6 * Math.exp(-t / 0.024); }); };
  const bass = (at, note, seconds, level) => { const f = 2 * Math.PI * hz(note); add(at, seconds, level, (t) => fade(t, seconds) * Math.tanh(1.5 * (Math.sin(f * t) + 0.5 * Math.sin(2 * f * t) + 0.25 * Math.sin(3 * f * t))) * Math.exp(-t / 0.5)); };
  const bow = (at, note, seconds, level) => { // strings: three saws a little out of tune
    const f = hz(note); let soft = 0;
    add(at, seconds, level, (t) => { let sum = 0; for (const off of [0.996, 1, 1.005]) sum += 2 * ((t * f * off) % 1) - 1; soft += 0.35 * (sum / 3 - soft); return soft * fade(t, seconds, 0.03); });
  };
  const keys = (at, level) => { for (let k = 0; k < 6; k++) { const f = 2600 + (noise() + 1) * 1900; add(at + k * 0.028 + (noise() + 1) * 0.008, 0.16, level, (t) => Math.sin(2 * Math.PI * f * t) * Math.sin(2 * Math.PI * f * 1.47 * t) * Math.exp(-t / 0.045)); } };

  const eighth = BAR / 6;
  for (let bar = 0; bar < BARS; bar++) {
    const at = bar * BAR;
    const part = bar < 4 ? 'start' : bar < 12 ? 'tune' : bar < 20 ? 'run' : 'climb';
    const chord = CHORDS[part === 'climb' ? 'a' : ROUND[bar % 8]];
    const lift = part === 'climb' ? bar - 20 : 0;
    for (let i = 0; i < 6; i++) add(at + i * eighth, 0.025, i % 3 ? 0.05 : 0.1, (t) => noise() * Math.exp(-t / 0.004)); // the clock
    drum(at, 0.75); drum(at + 3 * eighth, 0.6);
    if (part !== 'start') { brush(at + 2 * eighth, 0.2); brush(at + 5 * eighth, 0.26); }
    for (const [i, up] of [[0, 0], [2, 12], [3, 7], [5, 12]]) bass(at + i * eighth, chord[0] + up + lift, eighth * 0.95, 0.24);
    if (bar % 2 === 1) keys(at + 4 * eighth, 0.11);
    if (part === 'tune') for (const [i, note, long] of TUNE[bar - 4]) { pluck(at + i * eighth, note, long * eighth, 0.34); pluck(at + i * eighth, note - 12, long * eighth, 0.14); }
    if (part === 'run') {
      [chord[2], chord[3], chord[4], chord[2] + 12, chord[4], chord[3]].forEach((note, i) => pluck(at + i * eighth, note + 12, eighth, 0.3));
      for (const [, note, long] of TUNE[bar - 12].slice(0, 1)) bow(at, note - 12, long * eighth * 2.4, 0.2);
      for (const i of [2, 5]) for (const note of chord.slice(2)) bow(at + i * eighth, note, eighth * 0.8, 0.075);
    }
    if (part === 'climb') {
      for (let i = 0; i < 6; i++) pluck(at + i * eighth, 69 + lift * 2 + [0, 4, 7, 10, 7, 4][i], eighth, 0.3);
      for (const note of [57, 61, 64, 67]) bow(at, note + lift, BAR * 0.96, 0.05 + 0.02 * lift);
      if (lift === 3) for (let i = 0; i < 12; i++) brush(at + i * eighth * 0.5, 0.1 + i * 0.02);
    }
    yield;
  }
  // A little room around it, and nothing louder than full.
  const delay = Math.round(0.107 * rate);
  const dry = out.slice();
  for (let i = 0; i < out.length; i++) out[i] += 0.22 * dry[(i - delay + out.length) % out.length] + 0.12 * dry[(i - delay * 2 + out.length) % out.length];
  let top = 0;
  for (let i = 0; i < out.length; i++) { out[i] = Math.tanh(out[i]); top = Math.max(top, Math.abs(out[i])); }
  for (let i = 0; i < out.length; i++) out[i] *= 0.92 / top;
  return out;
}

/** The whole theme at once, for a sound file or a test. */
export function chaseTheme(rate = 22050) {
  const steps = chaseThemeMaking(rate);
  for (;;) { const { done, value } = steps.next(); if (done) return value; }
}
