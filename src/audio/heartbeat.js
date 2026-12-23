// A heartbeat made by code: "lub" and "dub", the two sounds of a real heart. No recording is used.

/** One of the two sounds as samples from -1 to 1. Small laptop speakers cannot play very deep notes, so a soft knock rides on top. */
export function heartSound(kind, rate = 44100) {
  const lub = kind === 'lub';
  const [from, to, fade, long] = lub ? [96, 48, 0.055, 0.26] : [132, 70, 0.034, 0.2];
  const samples = new Float32Array(Math.round(rate * long));
  let seed = lub ? 11 : 29;
  const noise = () => { seed = (seed * 16807) % 2147483647; return seed / 1073741823.5 - 1; };
  const soften = 1 - Math.exp((-2 * Math.PI * 190) / rate);
  let once = 0, twice = 0, turn = 0, top = 0;
  for (let i = 0; i < samples.length; i++) {
    const t = i / rate;
    turn += (2 * Math.PI * (to + (from - to) * Math.exp(-t / 0.035))) / rate;
    once += soften * (noise() - once);
    twice += soften * (once - twice);
    const body = Math.sin(turn) * Math.exp(-t / fade);
    const knock = Math.sin(turn * 2.7) * Math.exp(-t / (fade * 0.9)) + 0.5 * Math.sin(turn * 4.1) * Math.exp(-t / (fade * 0.5));
    const rush = twice * 2.6 * Math.exp(-t / (fade * 0.65));
    const rise = 1 - Math.exp(-t / 0.005);
    const end = Math.min(1, (samples.length - 1 - i) / (rate * 0.03));
    samples[i] = Math.tanh(1.8 * rise * (body + (lub ? 0.85 : 0.45) * knock + rush)) * end;
    top = Math.max(top, Math.abs(samples[i]));
  }
  const scale = (lub ? 0.95 : 0.75) / top;
  for (let i = 0; i < samples.length; i++) samples[i] *= scale;
  return samples;
}

/** How long after the "lub" the "dub" comes: closer together when the heart races. */
export const dubAfter = (gap) => Math.min(0.29, gap * 0.42);
