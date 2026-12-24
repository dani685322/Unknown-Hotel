// The voices of the monsters, made with Web Audio while playing. A voice runs for as long as its monster is about and swells as it comes closer;
// a scare is one short blow when it has got you. Added to the game's SoundEngine.
import { auditorVoice, auditorVoiceOf } from './auditorSounds.js';

const near = (distance, reach, floor = 0) => Math.max(floor, 1 - distance / reach);
const flat = (a, b) => Math.hypot(a.x - b.x, a.z - b.z);

/** From how far away you feel your heart, and from where on it beats as fast as it can (metres). */
export const HEART = { from: 14, full: 2, slow: 1.15, fast: 0.34 };
/** Your heart while somebody hunts you: nothing when he is far away, slow and soft at first, fast and loud when he is close. */
export function heartOf(distance) {
  if (!(distance < HEART.from)) return null;
  const fear = Math.min(1, (HEART.from - distance) / (HEART.from - HEART.full));
  return { gap: HEART.slow + (HEART.fast - HEART.slow) * fear, level: 0.35 + 0.65 * fear };
}

/**
 * Which voices are to be heard now, how loud (0 to 1) and how strained (0 calm, 1 furious).
 * Takes the game only to look at its monsters, so it can be tested with plain objects.
 */
export function voicesOf({ playerPos: me, rushEntity: rush, seekEntity: seek, eyesEntity: eyes, gloamEntity: gloam, screechEntity: screech, liveryEntity: livery, auditorEntity: auditor }) {
  const voices = [];
  if (rush) {
    const waiting = rush.delayTimer > 0;
    // While it waits: the Girandole rings in the mirror it is in, the others are only just to be heard.
    const level = waiting ? (rush.isAmbush ? 0.08 + near(flat(rush.mesh.position, me), 24) * 0.3 : 0.12) : 0.16 + near(flat(rush.mesh.position, me), 52) ** 1.7 * 0.84;
    voices.push({ kind: rush.isAmbush ? 'ambush' : rush.kind === 'clatter' ? 'clatter' : 'rush', level, strain: waiting ? 0 : near(flat(rush.mesh.position, me), 30) });
  }
  if (seek && seek.mode !== 'halted') { // you hear it roll through the whole hall, and try its keys at a bolted door
    const away = flat(seek.mesh.position, me);
    voices.push({ kind: seek.mode === 'rattles' ? 'tries' : 'seek', level: seek.mode === 'gathers' ? 0.08 : 0.22 + near(away, 34) ** 1.3 * 0.78, strain: near(away, 20) });
  }
  if (eyes) voices.push({ kind: 'eyes', level: near(flat(eyes.mesh.position, me), 17), strain: 0.3 });
  if (gloam) voices.push({ kind: 'gloam', level: near(Math.abs((gloam.front ?? me.z) - me.z), 22, 0.12), strain: 0 });
  if (livery) voices.push({ kind: 'livery', level: 0.14 + near(Math.abs(livery.mesh.position.z - me.z), 45) ** 1.5 * 0.86, strain: near(Math.abs(livery.mesh.position.z - me.z), 14) });
  if (screech) voices.push({ kind: 'screech', level: 0.4, strain: 0.5 });
  const counts = auditor?.state && auditorVoiceOf(auditor, me);
  if (counts) voices.push(counts);
  return voices.filter(({ level }) => level > 0.01);
}

const loops = new WeakMap();
function noiseLoop(ctx) {
  if (!loops.has(ctx)) {
    const buffer = ctx.createBuffer(1, ctx.sampleRate * 3, ctx.sampleRate);
    const data = buffer.getChannelData(0);
    for (let i = 0; i < data.length; i++) data[i] = Math.random() * 2 - 1;
    loops.set(ctx, buffer);
  }
  const source = ctx.createBufferSource();
  source.buffer = loops.get(ctx);
  source.loop = true;
  return source;
}

/** A small box of parts for building a voice; everything it makes is stopped together. */
function workshop(ctx) {
  const running = [];
  const gain = (value) => { const node = ctx.createGain(); node.gain.value = value; return node; };
  return {
    running,
    gain,
    osc(type, frequency, detune = 0) { const node = ctx.createOscillator(); node.type = type; node.frequency.value = frequency; node.detune.value = detune; running.push(node); return node; },
    hiss() { const node = noiseLoop(ctx); running.push(node); return node; },
    filter(type, frequency, q = 0.8) { const node = ctx.createBiquadFilter(); node.type = type; node.frequency.value = frequency; node.Q.value = q; return node; },
    /** Makes `target` swing around its value by `depth`, `rate` times a second. */
    wobble(target, rate, depth, type = 'sine') { const lfo = this.osc(type, rate); const amount = gain(depth); lfo.connect(amount).connect(target); return lfo; },
    grit(amount) {
      const node = ctx.createWaveShaper();
      const curve = new Float32Array(257);
      for (let i = 0; i < 257; i++) { const x = i / 128 - 1; curve[i] = Math.tanh(x * amount); }
      node.curve = curve;
      return node;
    },
  };
}

/** Each voice: builds its parts into `out` and returns what changes with the strain. */
const VOICES = {
  // A millstone of plaster that turns along the ceiling: it grinds, it knocks against the beams, and what it breaks off rains down.
  rush(w, out) {
    const stone = w.filter('lowpass', 420, 1.2);
    const turn = w.gain(0.7);
    const pace = w.wobble(turn.gain, 6.2, 0.3, 'triangle');
    w.hiss().connect(stone).connect(w.gain(1.9)).connect(turn).connect(out);
    const knock = w.gain(0.2);
    const beams = w.wobble(knock.gain, 8.7, 0.2, 'square');
    w.hiss().connect(w.filter('bandpass', 780, 2.2)).connect(w.gain(1.5)).connect(knock).connect(out);
    const crumbs = w.filter('highpass', 3600, 0.7);
    w.hiss().connect(crumbs).connect(w.gain(0.16)).connect(out);
    w.osc('triangle', 37).connect(w.gain(0.55)).connect(out);
    return (strain, set) => { set(stone.frequency, 380 + strain * 900); set(pace.frequency, 5.6 + strain * 3); set(beams.frequency, 8 + strain * 5); set(crumbs.frequency, 3900 - strain * 1300); };
  },
  // Iron on iron: wheels that jump the rails, a rattle of keys, and the ground that shakes.
  clatter(w, out) {
    const rattle = w.gain(0.35);
    w.wobble(rattle.gain, 13.7, 0.34, 'square');
    w.wobble(rattle.gain, 9.1, 0.2, 'square');
    const iron = w.filter('bandpass', 2300, 2.6);
    w.hiss().connect(iron).connect(w.gain(2.1)).connect(rattle).connect(out);
    const ring = w.gain(0.055);
    w.wobble(ring.gain, 11.3, 0.05, 'square');
    [1187, 1741, 2633].forEach((pitch) => w.osc('triangle', pitch).connect(ring)); // no harmony between them: that is what makes it iron
    ring.connect(out);
    const wheels = w.osc('sawtooth', 58);
    const low = w.filter('lowpass', 240, 1.6);
    const jump = w.gain(0.55);
    w.wobble(jump.gain, 7.2, 0.35, 'square');
    wheels.connect(w.grit(4)).connect(low).connect(jump).connect(out);
    w.osc('sine', 36).connect(w.gain(0.45)).connect(out);
    return (strain, set) => { set(iron.frequency, 2000 + strain * 1500); set(wheels.frequency, 55 + strain * 34); set(low.frequency, 230 + strain * 560); };
  },
  // Glass and mirrors: higher, with two tones that grind against each other.
  ambush(w, out) {
    const wind = w.filter('bandpass', 1100, 1.6);
    const shiver = w.gain(0.6);
    w.wobble(shiver.gain, 17, 0.4, 'triangle');
    w.hiss().connect(wind).connect(w.gain(0.9)).connect(shiver).connect(out);
    const a = w.osc('sawtooth', 138);
    const b = w.osc('sawtooth', 145.500);
    const cut = w.filter('bandpass', 700, 1.1);
    a.connect(cut);
    b.connect(cut);
    cut.connect(w.gain(0.42)).connect(shiver);
    w.osc('sine', 2093).connect(w.gain(0.035)).connect(shiver);
    return (strain, set) => { set(wind.frequency, 1000 + strain * 1700); set(a.frequency, 134 + strain * 70); set(b.frequency, 141 + strain * 86); };
  },
  // A brass hoop on floorboards: a rumble that swells once in every turn, the boards that knock under it, and forty keys swinging along.
  seek(w, out) {
    const boards = w.filter('lowpass', 230, 1.3);
    const turn = w.gain(0.62);
    const pace = w.wobble(turn.gain, 1.9, 0.34);
    w.hiss().connect(boards).connect(w.gain(2.3)).connect(turn).connect(out);
    const hoop = w.osc('triangle', 61);
    hoop.connect(w.gain(0.42)).connect(turn);
    const knock = w.gain(0.13);
    const planks = w.wobble(knock.gain, 8, 0.13, 'square');
    w.hiss().connect(w.filter('bandpass', 560, 3.4)).connect(w.gain(1.9)).connect(knock).connect(out);
    const keys = w.gain(0.02);
    const swing = w.wobble(keys.gain, 5.7, 0.02, 'triangle');
    [1873, 2411, 3307, 4139].forEach((pitch) => w.osc('triangle', pitch).connect(keys)); // forty keys never agree on a note
    keys.connect(out);
    return (strain, set) => { set(pace.frequency, 1.9 + strain * 1.1); set(boards.frequency, 210 + strain * 430); set(hoop.frequency, 58 + strain * 20); set(planks.frequency, 7 + strain * 7); set(swing.frequency, 5 + strain * 5); };
  },
  // The same ring in front of a bolted door: it tries one key after the other, and leans on the wood.
  tries(w, out) {
    const keys = w.gain(0.035);
    const hand = w.wobble(keys.gain, 6.3, 0.035, 'square');
    w.wobble(keys.gain, 2.1, 0.02);
    [1721, 2273, 2963, 3719].forEach((pitch) => w.osc('triangle', pitch).connect(keys));
    keys.connect(out);
    const lock = w.gain(0.2);
    w.wobble(lock.gain, 4.7, 0.2, 'square');
    w.hiss().connect(w.filter('bandpass', 2500, 4)).connect(w.gain(1.5)).connect(lock).connect(out);
    const wood = w.gain(0.3);
    w.wobble(wood.gain, 1.7, 0.3);
    w.hiss().connect(w.filter('lowpass', 170, 2)).connect(w.gain(2.1)).connect(wood).connect(out);
    return (strain, set) => { set(hand.frequency, 5.4 + strain * 2.6); };
  },
  // Gas that burns in nine globes: a steady breath, small flames that flutter, and brass that creaks as it turns.
  eyes(w, out) {
    w.hiss().connect(w.filter('bandpass', 2100, 0.9)).connect(w.gain(0.34)).connect(out);
    const flames = w.gain(0.3);
    w.wobble(flames.gain, 9.3, 0.13, 'triangle');
    w.wobble(flames.gain, 2.7, 0.1);
    w.hiss().connect(w.filter('lowpass', 340, 1.1)).connect(w.gain(1.7)).connect(flames).connect(out);
    const brass = w.gain(0.02);
    w.wobble(brass.gain, 0.7, 0.02);
    const creak = w.osc('sawtooth', 171);
    w.wobble(creak.frequency, 1.3, 14);
    creak.connect(w.filter('bandpass', 860, 6)).connect(w.gain(4)).connect(brass).connect(out);
    w.osc('sine', 98).connect(w.gain(0.07)).connect(out);
    return () => {};
  },
  // A long cold sigh.
  gloam(w, out) {
    const air = w.filter('lowpass', 330, 2.2);
    const sigh = w.gain(0.55);
    w.wobble(sigh.gain, 0.19, 0.35);
    w.wobble(air.frequency, 0.13, 130);
    w.hiss().connect(air).connect(w.gain(1.6)).connect(sigh).connect(out);
    w.osc('sine', 58.300).connect(w.gain(0.4)).connect(sigh);
    return () => {};
  },
  // Ten pairs of boots that are not there, and a jingle of small bells after every step.
  livery(w, out) {
    const step = w.gain(0.3);
    const beat = w.wobble(step.gain, 2.5, 0.3, 'square');
    w.hiss().connect(w.filter('lowpass', 190, 1.6)).connect(w.gain(2.6)).connect(step).connect(out);
    const cloth = w.filter('bandpass', 760, 0.9);
    w.hiss().connect(cloth).connect(w.gain(0.35)).connect(step);
    const bells = w.gain(0.03);
    const shake = w.wobble(bells.gain, 5, 0.03, 'square');
    [1397, 1720, 2093, 2489, 3136].forEach((pitch) => w.osc('triangle', pitch).connect(bells));
    bells.connect(out);
    w.osc('sine', 41).connect(w.gain(0.35)).connect(out);
    return (strain, set) => { set(beat.frequency, 2.5 + strain * 0.8); set(shake.frequency, 5 + strain * 1.6); set(cloth.frequency, 760 + strain * 500); };
  },
  // The Night Auditor's lamp humming, and its keys ticking, faster as it counts (audio/auditorSounds.js).
  auditor: auditorVoice,
  // Seven keys that swing, although you do not move, and porcelain that knocks against them.
  screech(w, out) {
    const keys = w.gain(0.03);
    w.wobble(keys.gain, 1.25, 0.022);
    w.wobble(keys.gain, 5.3, 0.012, 'triangle');
    [2093, 2637, 3322, 4435].forEach((pitch) => w.osc('triangle', pitch).connect(keys));
    keys.connect(out);
    const china = w.gain(0.05);
    w.wobble(china.gain, 2.5, 0.05, 'square');
    w.hiss().connect(w.filter('bandpass', 2900, 7)).connect(w.gain(1.4)).connect(china).connect(out);
    return () => {};
  },
};
/** Balanced by measuring each one at full strength: Rush about -15 dB, the others 5 to 12 dB below. */
const LOUDNESS = { clatter: 0.48, rush: 0.44, ambush: 1.4, seek: 0.62, tries: 1.1, eyes: 0.9, gloam: 0.3, screech: 0.7, livery: 0.9, auditor: 2 };

/** The blow when one of them has got you: a burst of noise, a chord that bends, and what makes it theirs. */
const SCARES = {
  rush: { noise: [2600, 110], chord: [55, 73, 98], bend: 0.5, type: 'triangle', length: 1.0, crash: true }, // half a ceiling on your shoulders
  ambush: { noise: [6200, 2100], chord: [1568, 1661, 2349, 3136], bend: 0.93, type: 'triangle', length: 0.95 }, // a tray of glasses
  screech: { noise: [6500, 2400], chord: [1244, 1318, 1865], bend: 1.35, type: 'square', length: 0.5 },
  figure: { noise: [700, 90], chord: [65, 98, 139, 208], bend: 0.62, type: 'sawtooth', length: 1.2 },
  hush: { noise: [7200, 3800], chord: [233, 247, 466, 494, 988], bend: 0.5, type: 'sawtooth', length: 1.3 }, // a shush that turns into a scream through a brass horn
  clatter: { noise: [3600, 260], chord: [148, 211, 337, 1187], bend: 1.5, type: 'square', length: 1.0, crash: true },
  stoker: { noise: [1100, 80], chord: [55, 82, 117, 196], bend: 0.7, type: 'sawtooth', length: 1.2 },
  seek: { noise: [3300, 220], chord: [147, 523, 831, 1397], bend: 0.72, type: 'triangle', length: 1.0, crash: true },
  porter: { noise: [2600, 300], chord: [1568, 1661], bend: 1, type: 'triangle', length: 1.1, crash: true },
  turnkey: { noise: [2800, 160], chord: [82, 116, 463, 622, 1109], bend: 0.6, type: 'square', length: 1.2, crash: true }, // an iron door slammed, and every key with it
  linen: { noise: [3800, 500], chord: [311, 330, 466], bend: 1.7, type: 'triangle', length: 0.8 },
  sitter: { noise: [3000, 1500], chord: [554, 587, 831, 880, 1175], bend: 1.04, type: 'sawtooth', length: 1.0 },
  concierge: { noise: [4200, 700], chord: [784, 831, 1568, 1661], bend: 0.7, type: 'triangle', length: 1.1, crash: true },
  livery: { noise: [1800, 140], chord: [98, 1397, 1720, 2093], bend: 0.8, type: 'triangle', length: 1.2, crash: true },
  auditor: { noise: [2400, 400], chord: [208, 1397, 1865, 2794], bend: 0.85, type: 'triangle', length: 0.9, crash: true }, // a cash drawer full of coins, in your face
  other: { noise: [2000, 300], chord: [185, 280, 425, 620], bend: 1.4, type: 'sawtooth', length: 0.65 },
};

/** For measuring how loud a voice is: builds it into any audio context. */
export function buildVoice(ctx, kind, strain = 1) {
  const w = workshop(ctx);
  const out = w.gain(LOUDNESS[kind]);
  VOICES[kind](w, out)(strain, (target, value) => { target.value = value; });
  w.running.forEach((node) => node.start(0));
  return out;
}

export const monsterSoundMethods = {
  /** Call every frame with voicesOf(game): starts, moves and fades the voices. */
  updateVoices(wanted) {
    if (!this.ctx || this.ctx.state !== 'running') return;
    const now = this.ctx.currentTime;
    this.voices ??= new Map();
    for (const { kind, level, strain } of wanted) {
      let voice = this.voices.get(kind);
      if (!voice) {
        const w = workshop(this.ctx);
        const out = w.gain(0);
        out.connect(this.masterGain);
        const shape = VOICES[kind](w, out);
        w.running.forEach((node) => node.start(now));
        voice = { out, shape, running: w.running };
        this.voices.set(kind, voice);
      }
      voice.wanted = now;
      voice.out.gain.setTargetAtTime(level * LOUDNESS[kind], now, 0.09);
      voice.shape(strain, (target, value) => target.setTargetAtTime(value, now, 0.12));
    }
    this.voices.forEach((voice, kind) => {
      if (now - voice.wanted < 0.2) return;
      voice.out.gain.setTargetAtTime(0, now, 0.16);
      voice.running.forEach((node) => node.stop(now + 1.2));
      setTimeout(() => voice.out.disconnect(), 1500);
      this.voices.delete(kind);
    });
  },

  playScare(kind) {
    if (!this.ctx) return;
    const { noise, chord, bend, type, length, crash } = SCARES[kind] ?? SCARES.other;
    const now = this.ctx.currentTime;
    const w = workshop(this.ctx);
    const out = w.gain(0);
    out.gain.setValueAtTime(0.0001, now);
    out.gain.exponentialRampToValueAtTime(0.95, now + 0.012);
    out.gain.exponentialRampToValueAtTime(0.5, now + length * 0.45);
    out.gain.exponentialRampToValueAtTime(0.0001, now + length);
    out.connect(this.masterGain);
    const cut = w.filter('bandpass', noise[0], 0.7);
    cut.frequency.setValueAtTime(noise[0], now);
    cut.frequency.exponentialRampToValueAtTime(noise[1], now + length);
    w.hiss().connect(cut).connect(w.gain(1.3)).connect(out);
    const body = w.gain(0.5 / Math.sqrt(chord.length));
    chord.forEach((pitch, i) => {
      const osc = w.osc(type, pitch, (i % 2 ? 1 : -1) * 9);
      osc.frequency.setValueAtTime(pitch, now);
      osc.frequency.exponentialRampToValueAtTime(pitch * bend, now + length * 0.8);
      osc.connect(body);
    });
    body.connect(out);
    if (crash) [0.09, 0.2, 0.34].forEach((late) => { // suitcases
      const thud = w.osc('triangle', 130);
      const hit = w.gain(0);
      hit.gain.setValueAtTime(0.0001, now + late);
      hit.gain.exponentialRampToValueAtTime(0.6, now + late + 0.006);
      hit.gain.exponentialRampToValueAtTime(0.0001, now + late + 0.16);
      thud.frequency.setValueAtTime(130, now + late);
      thud.frequency.exponentialRampToValueAtTime(48, now + late + 0.16);
      thud.connect(hit).connect(out);
    });
    w.running.forEach((node) => { node.start(now); node.stop(now + length + 0.05); });
  },

  /** The Hush asks for quiet: a long "shhh" through its horn, louder the nearer it stands (`near` 0 to 1). */
  playShush(near = 1) {
    if (!this.ctx || !(near > 0.02)) return;
    const now = this.ctx.currentTime;
    const w = workshop(this.ctx);
    const out = w.gain(0);
    out.gain.setValueAtTime(0.0001, now);
    out.gain.exponentialRampToValueAtTime(0.34 * near, now + 0.18);
    out.gain.setValueAtTime(0.34 * near, now + 0.75);
    out.gain.exponentialRampToValueAtTime(0.0001, now + 1.25);
    out.connect(this.masterGain);
    const tube = w.filter('bandpass', 4600, 2.2);
    tube.frequency.setValueAtTime(5200, now);
    tube.frequency.exponentialRampToValueAtTime(3400, now + 1.2);
    w.hiss().connect(tube).connect(w.gain(1.6)).connect(out);
    w.running.forEach((node) => { node.start(now); node.stop(now + 1.3); });
  },

  /** You fall to the floor. */
  playFall() {
    if (!this.ctx) return;
    const now = this.ctx.currentTime;
    const w = workshop(this.ctx);
    [[0, 0.5, 90], [0.16, 0.3, 64]].forEach(([late, level, pitch]) => {
      const out = w.gain(0);
      out.gain.setValueAtTime(0.0001, now + late);
      out.gain.exponentialRampToValueAtTime(level, now + late + 0.008);
      out.gain.exponentialRampToValueAtTime(0.0001, now + late + 0.3);
      out.connect(this.masterGain);
      const body = w.osc('triangle', pitch);
      body.frequency.setValueAtTime(pitch, now + late);
      body.frequency.exponentialRampToValueAtTime(30, now + late + 0.28);
      body.connect(out);
      w.hiss().connect(w.filter('lowpass', 420)).connect(w.gain(0.5)).connect(out);
    });
    w.running.forEach((node) => { node.start(now); node.stop(now + 0.6); });
  },
};

export function installMonsterSounds(SoundEngine) {
  Object.assign(SoundEngine.prototype, monsterSoundMethods);
}
