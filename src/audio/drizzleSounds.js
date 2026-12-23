// What you hear of the Drizzle: a creaking cord, seven umbrellas that open one after another, rain indoors that drums on the cloth just over your
// head, their flapping flight, and a lighter that will not strike. Made with Web Audio while playing. Added to the game's SoundEngine.
import { puff, tone } from './hotelSounds.js';

/** One drop: a small high note that bends up, and a smaller one after it. */
function drop(ctx, out, at, level, pitch = 900 + Math.random() * 600) {
  tone(ctx, out, at, { from: pitch, to: pitch * 1.7, level: 0.09 * level, length: 0.07 });
  tone(ctx, out, at + 0.09, { from: pitch * 0.8, to: pitch * 1.3, level: 0.03 * level, length: 0.09 });
}

const hissing = new WeakMap(); // two seconds of noise for the rain, made once per audio context
function noise(ctx) {
  if (!hissing.has(ctx)) {
    const buffer = ctx.createBuffer(1, ctx.sampleRate * 2, ctx.sampleRate);
    const data = buffer.getChannelData(0);
    for (let i = 0; i < data.length; i++) data[i] = Math.random() * 2 - 1;
    hissing.set(ctx, buffer);
  }
  return hissing.get(ctx);
}
/** Filtered noise that holds its level until near the end, unlike a puff: rain goes on. */
function hiss(ctx, out, at, { type = 'lowpass', from, to = from, q = 0.7, level, attack = 0.05, length }) {
  const source = ctx.createBufferSource();
  source.buffer = noise(ctx);
  source.loop = true;
  const filter = ctx.createBiquadFilter();
  filter.type = type;
  filter.Q.value = q;
  filter.frequency.setValueAtTime(from, at);
  filter.frequency.exponentialRampToValueAtTime(to, at + length);
  const gain = ctx.createGain();
  gain.gain.setValueAtTime(0.0001, at);
  gain.gain.linearRampToValueAtTime(level, at + attack);
  gain.gain.setValueAtTime(level, at + Math.max(attack, length - 0.4));
  gain.gain.linearRampToValueAtTime(0.0001, at + length);
  source.connect(filter).connect(gain).connect(out);
  source.start(at, Math.random() * 1.5);
  source.stop(at + length + 0.02);
}

export const drizzleSounds = {
  /** The cord trembles for `seconds`: it creaks, the drops come faster and faster, and water gathers in the cloth. */
  playCordShiver(seconds = 2.6, near = 1) {
    if (!this.ctx || near <= 0.02) return;
    const { ctx, masterGain: out } = this;
    const at = ctx.currentTime;
    for (let i = 0; i < 6; i++) {
      const when = at + seconds * (i / 6) ** 0.8;
      const start = 150 + Math.random() * 110;
      let tick = 0;
      for (let k = 0; k < 7; k++) {
        tone(ctx, out, when + tick, { type: 'sawtooth', from: start * (1 + k * 0.045), level: 0.05 * near, attack: 0.004, length: 0.05 });
        tick += 0.04 + Math.random() * 0.035;
      }
    }
    for (let when = 0.1, gap = 0.45; when < seconds; when += gap, gap = Math.max(0.07, gap * 0.8)) drop(ctx, out, at + when, (0.4 + 0.8 * (when / seconds)) * near);
    puff(ctx, out, at, { type: 'highpass', from: 3000, to: 5200, level: 0.035 * near, attack: 0.9 * seconds, length: seconds + 0.3 });
  },
  /** Seven umbrellas, one after the other. */
  playUmbrellasOpen(near = 1) {
    if (!this.ctx || near <= 0.02) return;
    const { ctx, masterGain: out } = this;
    const at = ctx.currentTime;
    for (let i = 0; i < 7; i++) {
      const when = at + i * 0.114;
      const pitch = 1 + (Math.random() - 0.5) * 0.16;
      puff(ctx, out, when, { from: 700 * pitch, to: 180, level: (0.16 + 0.02 * i) * near, attack: 0.008, length: 0.12 });
      puff(ctx, out, when, { type: 'bandpass', from: 2400 * pitch, to: 1200, q: 2, level: 0.1 * near, attack: 0.002, length: 0.05 });
      tone(ctx, out, when + 0.01, { type: 'triangle', from: 1900 * pitch, to: 1700, level: 0.035 * near, length: 0.03 });
    }
  },
  /**
   * The rain itself, for `seconds`. `under` says whether you stand under the canopies, where it drums on the cloth over your head; `level` is how
   * loud it is where you are. Returns { setUnder(on), setLevel(level), stop() }.
   */
  playIndoorRain(seconds = 4, under = false, level = 1) {
    if (!this.ctx) return null;
    const { ctx, masterGain: out } = this;
    const at = ctx.currentTime;
    const bus = ctx.createGain();
    bus.gain.setValueAtTime(0.0001, at);
    bus.gain.linearRampToValueAtTime(Math.max(0.0001, level), at + 0.25);
    bus.connect(out);
    const long = seconds + 0.5;
    hiss(ctx, bus, at, { type: 'highpass', from: 1500, to: 1300, level: 0.2, attack: 0.2, length: long });
    hiss(ctx, bus, at, { from: 480, to: 400, level: 0.3, attack: 0.25, length: long });
    for (let i = 0; i < Math.round(14 * long); i++) {
      const pitch = 700 + Math.random() * 1200;
      puff(ctx, bus, at + Math.random() * seconds, { type: 'bandpass', from: pitch, to: pitch * 0.6, q: 1.2, level: 0.05 + Math.random() * 0.05, attack: 0.002, length: 0.06 });
    }
    const roof = ctx.createGain();
    roof.gain.value = under ? 1 : 0;
    roof.connect(bus);
    hiss(ctx, roof, at, { type: 'bandpass', from: 230, to: 200, q: 1.5, level: 0.26, attack: 0.1, length: long });
    let stopped = false;
    return {
      setUnder(on) { roof.gain.setTargetAtTime(on ? 1 : 0, ctx.currentTime, 0.1); },
      setLevel(wanted) { if (!stopped) bus.gain.setTargetAtTime(wanted, ctx.currentTime, 0.2); },
      stop() {
        if (stopped) return;
        stopped = true;
        bus.gain.cancelScheduledValues(ctx.currentTime);
        bus.gain.setTargetAtTime(0, ctx.currentTime, 0.15);
      },
    };
  },
  playUmbrellasClose(near = 1) {
    if (!this.ctx || near <= 0.02) return;
    const { ctx, masterGain: out } = this;
    const at = ctx.currentTime;
    for (let i = 0; i < 7; i++) puff(ctx, out, at + i * 0.12, { type: 'bandpass', from: 1400, to: 900, q: 1.4, level: 0.09 * near, attack: 0.02, length: 0.09 });
    drop(ctx, out, at + 0.9, 1.2 * near);
  },
  /** They fly apart: flaps from side to side, faster and faster, and the air behind them. */
  playUmbrellasScatter(near = 1) {
    if (!this.ctx || near <= 0.02) return;
    const { ctx, masterGain: out } = this;
    const at = ctx.currentTime;
    let when = at;
    for (let i = 0; i < 12; i++) {
      let to = out;
      if (ctx.createStereoPanner) {
        to = ctx.createStereoPanner();
        to.pan.value = i % 2 ? 0.6 : -0.6;
        to.connect(out);
      }
      puff(ctx, to, when, { type: 'bandpass', from: 600, to: 1300, q: 1.6, level: 0.12 * near, attack: 0.005, length: 0.05 });
      when += 0.09 * 0.93 ** i;
    }
    puff(ctx, out, at, { from: 400, to: 1800, level: 0.14 * near, attack: 0.12, length: 0.8 });
  },
  /** Tssst: the rain has put your flame out. */
  playDoused() {
    if (!this.ctx) return;
    const { ctx, masterGain: out } = this;
    const at = ctx.currentTime;
    puff(ctx, out, at, { type: 'highpass', from: 3200, to: 6400, level: 0.16, attack: 0.004, length: 0.32 });
    tone(ctx, out, at, { type: 'triangle', from: 520, to: 240, level: 0.05, length: 0.08 });
    drop(ctx, out, at + 0.22, 0.8);
  },
  /** A sharp breath in, then one out. */
  playSoaked() {
    if (!this.ctx) return;
    puff(this.ctx, this.masterGain, this.ctx.currentTime, { type: 'bandpass', from: 900, to: 500, q: 0.9, level: 0.12, attack: 0.05, length: 0.35 });
    setTimeout(() => this.playBreath?.(0.6), 500);
  },
  /** The wheel of a wet lighter turns, twice, and nothing catches. */
  playDampLighter() {
    if (!this.ctx) return;
    const { ctx, masterGain: out } = this;
    const at = ctx.currentTime;
    for (const late of [0, 0.08]) tone(ctx, out, at + late, { type: 'triangle', from: 1400, to: 900, level: 0.05, length: 0.03 });
    puff(ctx, out, at, { type: 'highpass', from: 4000, level: 0.04, length: 0.1 });
  },
};

export function installDrizzleSounds(SoundEngine) {
  Object.assign(SoundEngine.prototype, drizzleSounds);
}
