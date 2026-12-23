// What you hear of the Night Auditor: the type bars it walks on, the little bell of its totals, the clank of its crank, its cash drawer, NO SALE,
// a punched receipt and the strip it tears off, and while it is about the hum of its lamp and the ticking of its keys. Made with Web Audio while
// playing, from the same two makers as every other sound of the hotel. Added to the game's SoundEngine like smallSounds.js.
import { puff, tone } from './hotelSounds.js';

/** Nothing for a level too small to hear (Web Audio cannot ramp a gain to nothing). */
const audible = (engine, level) => engine.ctx && level > 0.02;

/** Its bell: brighter and smaller than the desk bell, with an iron partial that does not fit, as small bells have. */
const BELL = 2794; // F7

export const auditorSounds = {
  /** Its lamp is switched on: a click, the bell, and a low hum that swells in and dies away while the voice takes over. */
  playAuditorLamp(level = 1) {
    if (!audible(this, level)) return;
    const { ctx, masterGain: out } = this;
    const at = ctx.currentTime;
    puff(ctx, out, at, { type: 'highpass', from: 3200, level: 0.12 * level, attack: 0.001, length: 0.03 });
    tone(ctx, out, at + 0.01, { type: 'square', from: 1400, to: 900, level: 0.02 * level, attack: 0.001, length: 0.02 });
    tone(ctx, out, at + 0.05, { from: 100, level: 0.05 * level, attack: 0.35, length: 1.4 });
    tone(ctx, out, at + 0.05, { type: 'triangle', from: 200, level: 0.018 * level, attack: 0.4, length: 1.2 });
    this.playAuditorBell(0.8 * level, 0, 0.3);
  },
  /** The bell of a total. `rise` in semitones, so that every gold more on the bill rings a little higher, up to an octave; NO SALE rings lower. `late` in seconds. */
  playAuditorBell(level = 1, rise = 0, late = 0) {
    if (!audible(this, level)) return;
    const { ctx, masterGain: out } = this;
    const at = ctx.currentTime + late;
    const pitch = BELL * 2 ** (Math.max(-12, Math.min(12, Number(rise) || 0)) / 12);
    puff(ctx, out, at, { type: 'bandpass', from: 4300, q: 6, level: 0.07 * level, attack: 0.001, length: 0.015 }); // the striker
    [[1, 0.11, 0.9], [2.76, 0.045, 0.45], [5.4, 0.018, 0.22]].forEach(([part, loud, length]) => {
      if (pitch * part < 16000) tone(ctx, out, at, { from: pitch * part, level: loud * level, attack: 0.002, length }); // higher than that nobody hears it
    });
  },
  /** One step: eight type bars strike the floor one after the other, each a little higher, over the weight of the machine. */
  playTypeBars(level = 1) {
    if (!this.ctx || level <= 0.02) return;
    const { ctx, masterGain: out } = this;
    const at = ctx.currentTime;
    for (let i = 0; i < 8; i++) {
      const when = at + i * 0.014 + Math.random() * 0.004;
      puff(ctx, out, when, { type: 'bandpass', from: 3200 + (i % 4) * 350, q: 4, level: 0.09 * level, attack: 0.001, length: 0.022 });
      tone(ctx, out, when, { type: 'triangle', from: 1250 + i * 37, to: (1250 + i * 37) * 0.92, level: 0.03 * level, attack: 0.001, length: 0.035 });
    }
    tone(ctx, out, at, { from: 120, to: 70, level: 0.08 * level, attack: 0.002, length: 0.06 });
  },
  /** The crank goes round and catches: a low iron clank and a short ratchet. At each clank of the count clip. */
  playAuditorClank(level = 1) {
    if (!audible(this, level)) return;
    const { ctx, masterGain: out } = this;
    const at = ctx.currentTime;
    tone(ctx, out, at, { type: 'triangle', from: 210, to: 96, level: 0.3 * level, attack: 0.002, length: 0.16 });
    puff(ctx, out, at, { from: 1400, to: 300, level: 0.22 * level, attack: 0.001, length: 0.09 });
    for (let i = 1; i <= 4; i++) puff(ctx, out, at + 0.03 + i * 0.018, { type: 'bandpass', from: 2600, q: 5, level: 0.07 * level, attack: 0.001, length: 0.012 });
  },
  /** The cash drawer shoots out and slams back. Call it when the charge begins: the rattle starts at once and the bang comes 0.3 s later, with the drawer. */
  playCashDrawer(level = 1) {
    if (!audible(this, level)) return;
    const { ctx, masterGain: out } = this;
    const at = ctx.currentTime;
    puff(ctx, out, at + 0.08, { type: 'bandpass', from: 900, to: 1800, q: 1.2, level: 0.16 * level, attack: 0.03, length: 0.22 });
    tone(ctx, out, at + 0.3, { type: 'triangle', from: 150, to: 62, level: 0.4 * level, attack: 0.002, length: 0.14 });
    puff(ctx, out, at + 0.3, { from: 2400, to: 400, level: 0.35 * level, attack: 0.001, length: 0.08 });
    for (let i = 0; i < 6; i++) tone(ctx, out, at + 0.32 + i * 0.03 + Math.random() * 0.02, { from: 3200 + Math.random() * 2400, level: 0.035 * level, attack: 0.001, length: 0.18 }); // the coins in it
    puff(ctx, out, at + 0.5, { type: 'bandpass', from: 1600, to: 800, q: 1.2, level: 0.1 * level, attack: 0.02, length: 0.12 }); // and back in
  },
  /** NO SALE: two bells that fall, and the keys spring back up. */
  playNoSale(level = 1) {
    if (!audible(this, level)) return;
    const { ctx, masterGain: out } = this;
    const at = ctx.currentTime;
    this.playAuditorBell(level, 0);
    this.playAuditorBell(0.8 * level, -5, 0.16);
    for (let i = 0; i < 6; i++) puff(ctx, out, at + 0.34 + i * 0.022, { type: 'bandpass', from: 2900 - i * 120, q: 4, level: 0.06 * level, attack: 0.001, length: 0.018 });
  },
  /** A receipt is punched, and the bell says it is paid. */
  playReceiptPunch(level = 1) {
    if (!audible(this, level)) return;
    const { ctx, masterGain: out } = this;
    const at = ctx.currentTime;
    puff(ctx, out, at, { type: 'bandpass', from: 1800, q: 2, level: 0.25 * level, attack: 0.001, length: 0.03 });
    tone(ctx, out, at, { type: 'triangle', from: 400, to: 180, level: 0.12 * level, attack: 0.001, length: 0.05 });
    this.playAuditorBell(level, 7, 0.25);
  },
  /** As it bows it tears off the strip. */
  playPaperTear(level = 1) {
    if (!audible(this, level)) return;
    const { ctx, masterGain: out } = this;
    const at = ctx.currentTime;
    puff(ctx, out, at, { type: 'bandpass', from: 1100, to: 2400, q: 0.9, level: 0.18 * level, attack: 0.01, length: 0.32 });
    puff(ctx, out, at + 0.04, { type: 'highpass', from: 3000, level: 0.06 * level, attack: 0.01, length: 0.25 });
  },
};

export function installAuditorSounds(SoundEngine) {
  Object.assign(SoundEngine.prototype, auditorSounds);
}

/**
 * Its voice while it is about, for VOICES in monsterSounds.js: the hum of its lamp, a buzz above it, and the ticking of its keys, which hurries as it counts.
 * Built from the parts of `workshop` there, like the other voices; returns what changes with the strain.
 */
export function auditorVoice(w, out) {
  w.osc('sine', 100).connect(w.gain(0.05)).connect(out);
  const buzz = w.osc('triangle', 200);
  buzz.connect(w.gain(0.012)).connect(out);
  const keys = w.gain(0.04);
  const tick = w.wobble(keys.gain, 7, 0.04, 'square');
  w.hiss().connect(w.filter('bandpass', 3100, 3)).connect(w.gain(0.6)).connect(keys).connect(out);
  return (strain, set) => { set(tick.frequency, 7 + strain * 9); set(buzz.frequency, 200 + strain * 40); };
}

/** How it is heard from where you stand, for voicesOf: louder the nearer it is, strained while it counts. `auditor` is { mesh, state }. */
export function auditorVoiceOf({ mesh, state }, me) {
  if (!state || state.mode === 'gone') return null;
  const away = Math.hypot(mesh.position.x - me.x, mesh.position.z - me.z);
  const fades = state.mode === 'leaves' ? Math.max(0, 1 - state.time) : 1;
  return { kind: 'auditor', level: (0.06 + Math.max(0, 1 - away / 26) * 0.6) * fades, strain: state.mode === 'counts' ? 1 : state.mode === 'charges' ? 0.6 : 0 };
}
