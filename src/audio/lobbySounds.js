// What you hear in the two lobbies: the revolving door and the rain behind it, the pen and the bolt, the laundry chute, and the night switchboard.
// Whatever can be broken off runs through a gain of its own. Made with Web Audio while playing. Added to the game's SoundEngine.
import { puff, tone } from './hotelSounds.js';
import { footstep } from './footsteps.js';
import { CALL_SOUNDS } from './roomSounds.js';
import { rainOnStone } from './weatherSounds.js';

/** So long a sound on the line is heard, in seconds. After that the next one begins. */
const HEARD_FOR = 2.9;

export const lobbySounds = {
  // ---------------------------------------------------------------- coming in
  /** Everything you hear while you come in, on one tap, so that it can be cut short. */
  openArrival(seconds) {
    this.stopArrival();
    if (!this.ctx) return null;
    const out = this.arrivalOut = this.ctx.createGain();
    out.connect(this.masterGain);
    setTimeout(() => out.disconnect(), (seconds + 4) * 1000);
    return out;
  },
  stopArrival() {
    this.arrivalOut?.gain.setTargetAtTime(0, this.ctx.currentTime, 0.08);
    this.arrivalOut = null;
  },
  /** Out of the rain: it pours, the brushes of the door sweep round, and the rain is shut out behind you. */
  playComingIn(seconds) {
    const out = this.openArrival(seconds);
    if (!out) return;
    const { ctx } = this;
    const at = ctx.currentTime + 0.02;
    const rain = ctx.createGain();
    rain.gain.setValueAtTime(1, at);
    rain.gain.setTargetAtTime(0.12, at + seconds * 0.24, 0.5); // behind glass
    rain.gain.setTargetAtTime(0, at + seconds * 0.8, 0.5);
    rain.connect(out);
    const pour = ctx.createBufferSource(); // the rain on the flags outside, as in the courtyard
    pour.buffer = rainOnStone(ctx);
    pour.loop = true;
    const loud = ctx.createGain();
    loud.gain.value = 0;
    loud.gain.setValueAtTime(0, at);
    loud.gain.linearRampToValueAtTime(0.75, at + 0.05);
    pour.connect(loud).connect(rain);
    pour.start(at, Math.random() * 3);
    pour.stop(at + seconds + 1.5);
    puff(ctx, rain, at, { from: 480, to: 400, level: 0.2, attack: 0.04, length: seconds + 1 });
    for (let i = 0; i < 4; i++) this.sweep(out, at + 0.3 + i * 0.52, 1 - i * 0.16);
    [2.9, 3.35, 3.8].forEach((late, i) => footstep(ctx, out, at + late, 'stone', 'walk', i)); // three steps on marble
  },
  /** One leaf of the revolving door goes by: brushes on the floor and a breath of air. */
  sweep(out, at, level) {
    puff(this.ctx, out, at, { type: 'bandpass', from: 900, to: 2300, q: 0.7, level: 0.17 * level, attack: 0.16, length: 0.5 });
    puff(this.ctx, out, at + 0.1, { from: 260, to: 120, level: 0.2 * level, attack: 0.14, length: 0.42 });
    tone(this.ctx, out, at + 0.44, { type: 'triangle', from: 92, to: 60, level: 0.06 * level, length: 0.1 });
  },
  playRevolvingDoor(level = 1) { if (this.ctx) this.sweep(this.masterGain, this.ctx.currentTime, level); },
  /** Down the chute: sheet iron rushes past, faster and faster. */
  playChuteFall(seconds) {
    const out = this.openArrival(seconds);
    if (!out) return;
    const { ctx } = this;
    const at = ctx.currentTime + 0.02;
    puff(ctx, out, at, { type: 'bandpass', from: 500, to: 2400, q: 1.1, level: 0.4, attack: seconds * 0.6, length: seconds });
    for (let i = 0; i < 5; i++) tone(ctx, out, at + seconds * Math.sqrt(i / 5), { type: 'triangle', from: 150 + (i % 2) * 40, to: 90, level: 0.12, length: 0.12 });
  },
  /** You land in a heap of linen. */
  playSoftLanding() {
    if (!this.ctx) return;
    const { ctx, masterGain: out } = this;
    const at = ctx.currentTime;
    puff(ctx, out, at, { from: 420, to: 60, level: 0.7, attack: 0.004, length: 0.32 });
    tone(ctx, out, at, { type: 'triangle', from: 96, to: 34, level: 0.42, length: 0.3 });
    puff(ctx, out, at + 0.05, { type: 'highpass', from: 1700, to: 2600, level: 0.13, attack: 0.05, length: 0.4 });
  },
  /** A name written with a steel nib. */
  playPen() {
    if (!this.ctx) return;
    const at = this.ctx.currentTime;
    for (let i = 0; i < 9; i++) puff(this.ctx, this.masterGain, at + i * 0.075 + Math.random() * 0.02, { type: 'bandpass', from: 3300 + (i % 3) * 500, to: 2300, q: 2.4, level: 0.1, attack: 0.012, length: 0.06 });
  },
  /** On the other side of a heavy door somebody draws the bolt. */
  playBoltDrawn() {
    if (!this.ctx) return;
    const { ctx, masterGain: out } = this;
    const at = ctx.currentTime;
    puff(ctx, out, at, { type: 'bandpass', from: 700, to: 1500, q: 2.6, level: 0.24, attack: 0.05, length: 0.34 });
    for (let i = 0; i < 6; i++) tone(ctx, out, at + i * 0.05, { type: 'sawtooth', from: 190 + i * 14, to: 170, level: 0.03, length: 0.05 });
    tone(ctx, out, at + 0.34, { type: 'triangle', from: 168, to: 58, level: 0.4, attack: 0.002, length: 0.2 });
    puff(ctx, out, at + 0.34, { from: 1100, to: 170, level: 0.3, attack: 0.001, length: 0.12 });
  },

  // ---------------------------------------------------------------- the night switchboard
  /** The two bells of the switchboard. `level` is less when you are far away. */
  playBoardBell(level = 1) {
    if (!this.ctx || level <= 0.02) return;
    const at = this.ctx.currentTime;
    for (let i = 0; i < 12; i++) {
      const pitch = i % 2 ? 1245 : 1047;
      tone(this.ctx, this.masterGain, at + i * 0.062, { type: 'triangle', from: pitch, level: 0.085 * level, attack: 0.002, length: 0.3 });
      tone(this.ctx, this.masterGain, at + i * 0.062, { from: pitch * 2.74, level: 0.02 * level, attack: 0.002, length: 0.16 });
    }
  },
  /** The hook of the receiver goes up or down. */
  playReceiver(up) {
    if (!this.ctx) return;
    const at = this.ctx.currentTime;
    puff(this.ctx, this.masterGain, at, { type: 'bandpass', from: up ? 1500 : 1100, to: up ? 2300 : 600, q: 2, level: 0.22, attack: 0.001, length: 0.05 });
    tone(this.ctx, this.masterGain, at + 0.03, { type: 'triangle', from: up ? 620 : 390, level: 0.07, length: 0.07 });
  },
  /** The plug goes into its socket. */
  playPlug() {
    if (!this.ctx) return;
    const at = this.ctx.currentTime;
    puff(this.ctx, this.masterGain, at, { type: 'bandpass', from: 1900, to: 800, q: 1.8, level: 0.3, attack: 0.001, length: 0.06 });
    tone(this.ctx, this.masterGain, at + 0.02, { type: 'triangle', from: 260, to: 150, level: 0.16, length: 0.09 });
  },
  /** “Thank you!”: two small bells that agree. */
  playAnswered() {
    if (!this.ctx) return;
    const at = this.ctx.currentTime + 0.16;
    [784, 1175].forEach((pitch, i) => { tone(this.ctx, this.masterGain, at + i * 0.17, { from: pitch, level: 0.13, length: 0.8 }); tone(this.ctx, this.masterGain, at + i * 0.17, { from: pitch * 2.02, level: 0.03, length: 0.5 }); });
  },
  /** The wrong room, or nobody at all: the line drops, and somebody bangs on a door upstairs. */
  playComplaint() {
    if (!this.ctx) return;
    const { ctx, masterGain: out } = this;
    const at = ctx.currentTime + 0.12;
    [0, 0.21].forEach((late) => { tone(ctx, out, at + late, { type: 'square', from: 147, to: 139, level: 0.06, length: 0.17 }); puff(ctx, out, at + late, { type: 'bandpass', from: 700, q: 2, level: 0.12, length: 0.15 }); });
    [0.75, 0.95, 1.2].forEach((late) => { tone(ctx, out, at + late, { type: 'triangle', from: 112, to: 46, level: 0.34, attack: 0.002, length: 0.2 }); puff(ctx, out, at + late, { from: 520, to: 110, level: 0.24, attack: 0.001, length: 0.14 }); });
  },
  /** The chain before the revolving door comes down. */
  playChainFalls() {
    if (!this.ctx) return;
    const { ctx, masterGain: out } = this;
    const at = ctx.currentTime;
    puff(ctx, out, at, { type: 'bandpass', from: 2300, to: 900, q: 2, level: 0.28, attack: 0.001, length: 0.08 });
    for (let i = 0; i < 22; i++) {
      const when = at + 0.22 + 0.5 * Math.sqrt(i / 22) + Math.random() * 0.03;
      tone(ctx, out, when, { type: 'triangle', from: 900 + ((i * 7) % 9) * 170, level: 0.06, attack: 0.001, length: 0.12 });
      puff(ctx, out, when, { type: 'bandpass', from: 2600, to: 1400, q: 1.6, level: 0.08, attack: 0.001, length: 0.04 });
    }
    tone(ctx, out, at + 0.62, { type: 'triangle', from: 130, to: 52, level: 0.3, length: 0.2 });
  },

  /** You have the receiver at your ear: a quiet hiss, and everything the guest's room sends down the line. */
  openLine() {
    this.closeLine();
    if (!this.ctx) return;
    const out = this.line = this.ctx.createGain();
    out.gain.value = 1;
    out.connect(this.masterGain);
    puff(this.ctx, out, this.ctx.currentTime, { type: 'bandpass', from: 1500, q: 0.6, level: 0.012, attack: 0.05, length: 40 });
  },
  /** One of the sounds from core/switchboard.js. It fades when the next one is due, and stops when the receiver goes down. */
  playCall(name) {
    if (!this.line || !Object.hasOwn(CALL_SOUNDS, name)) return;
    const [play, level, times, gap] = CALL_SOUNDS[name];
    const { ctx } = this;
    const at = ctx.currentTime + 0.02;
    const own = ctx.createGain();
    own.gain.setValueAtTime(1, at);
    own.gain.setTargetAtTime(0, at + HEARD_FOR, 0.14);
    own.connect(this.line);
    for (let i = 0; i < times; i++) play(ctx, own, at + i * gap, level);
    setTimeout(() => own.disconnect(), 9000); // the longest tune is over by then
  },
  /** A guest who has not called: only a hum. */
  playHum() {
    if (!this.ctx) return;
    const at = this.ctx.currentTime;
    tone(this.ctx, this.masterGain, at, { from: 110, level: 0.12, attack: 0.05, length: 1.1 });
    tone(this.ctx, this.masterGain, at, { type: 'triangle', from: 220, level: 0.03, attack: 0.05, length: 1.1 });
  },
  closeLine() {
    const { line } = this;
    if (!line) return;
    this.line = null;
    line.gain.setTargetAtTime(0, this.ctx.currentTime, 0.02);
    setTimeout(() => line.disconnect(), 250);
  },
};

export function installLobbySounds(SoundEngine) {
  Object.assign(SoundEngine.prototype, lobbySounds);
}
