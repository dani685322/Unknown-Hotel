// The voices of the monsters, made with Web Audio while playing. A voice runs for as long as its monster is about and swells as it comes closer;
// a scare is one short blow when it has got you. Added to the game's SoundEngine.

const near = (distance, reach, floor = 0) => Math.max(floor, 1 - distance / reach);
const flat = (a, b) => Math.hypot(a.x - b.x, a.z - b.z);

/**
 * Which voices are to be heard now, how loud (0 to 1) and how strained (0 calm, 1 furious).
 * Takes the game only to look at its monsters, so it can be tested with plain objects.
 */
export function voicesOf({ playerPos: me, rushEntity: rush, figureEntity: figure, seekEntity: seek, eyesEntity: eyes, gloamEntity: gloam, screechEntity: screech }) {
  const voices = [];
  if (rush) {
    const waiting = rush.delayTimer > 0;
    const level = waiting ? 0.12 : 0.16 + near(flat(rush.mesh.position, me), 52) ** 1.7 * 0.84;
    voices.push({ kind: rush.isAmbush ? 'ambush' : rush.kind === 'clatter' ? 'clatter' : 'rush', level, strain: waiting ? 0 : near(flat(rush.mesh.position, me), 30) });
  }
  if (figure) voices.push({ kind: figure.kind === 'stoker' ? 'stoker' : 'figure', level: near(flat(figure.mesh.position, me), 20) ** 1.4, strain: figure.hunting ? 1 : 0 });
  if (seek) voices.push({ kind: 'seek', level: 0.3 + near(flat(seek.mesh.position, me), 24) * 0.7, strain: near(flat(seek.mesh.position, me), 12) });
  if (eyes) voices.push({ kind: 'eyes', level: near(flat(eyes.mesh.position, me), 17), strain: 0.3 });
  if (gloam) voices.push({ kind: 'gloam', level: near(Math.abs((gloam.front ?? me.z) - me.z), 22, 0.12), strain: 0 });
  if (screech) voices.push({ kind: 'screech', level: 0.4, strain: 0.5 });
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
  // Wind pushed through a hallway by something heavy, chugging like a train.
  rush(w, out) {
    const wind = w.filter('bandpass', 260, 0.6);
    const chug = w.gain(0.75);
    w.wobble(chug.gain, 10.5, 0.28);
    w.hiss().connect(wind).connect(w.gain(1.5)).connect(chug).connect(out);
    const roar = w.osc('sawtooth', 49);
    const low = w.filter('lowpass', 210, 1.4);
    roar.connect(w.grit(3)).connect(low).connect(w.gain(0.5)).connect(chug);
    w.osc('sine', 33).connect(w.gain(0.5)).connect(out);
    return (strain, set) => { set(wind.frequency, 240 + strain * 760); set(roar.frequency, 47 + strain * 26); set(low.frequency, 200 + strain * 520); };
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
  // Wet breath through a brass horn, and under it a growl.
  figure(w, out) {
    const breath = w.filter('bandpass', 420, 2.4);
    const lung = w.gain(0.45);
    const pace = w.wobble(lung.gain, 0.42, 0.42);
    w.hiss().connect(breath).connect(w.gain(1.4)).connect(lung).connect(out);
    const throat = w.osc('sawtooth', 43);
    const horn = w.filter('bandpass', 260, 3.2);
    w.wobble(throat.frequency, 21, 5);
    throat.connect(w.grit(2.4)).connect(horn).connect(w.gain(0.8)).connect(lung);
    return (strain, set) => { set(pace.frequency, 0.42 + strain * 1.5); set(throat.frequency, 43 + strain * 24); set(horn.frequency, 260 + strain * 330); set(breath.frequency, 420 + strain * 500); };
  },
  // A fire that draws breath through a stovepipe, and a grate that rattles with it.
  stoker(w, out) {
    const fire = w.filter('lowpass', 520, 1.1);
    const draught = w.gain(0.5);
    const pace = w.wobble(draught.gain, 0.36, 0.42);
    w.wobble(fire.frequency, 7.4, 150);
    w.hiss().connect(fire).connect(w.gain(1.9)).connect(draught).connect(out);
    const pipe = w.filter('bandpass', 196, 9);
    w.hiss().connect(pipe).connect(w.gain(4.2)).connect(draught);
    const grate = w.gain(0.02);
    w.wobble(grate.gain, 5.6, 0.02, 'square');
    [913, 1327].forEach((pitch) => w.osc('triangle', pitch).connect(grate));
    grate.connect(out);
    const belly = w.osc('sawtooth', 38);
    belly.connect(w.grit(2)).connect(w.filter('lowpass', 150, 1)).connect(w.gain(0.5)).connect(draught);
    return (strain, set) => { set(pace.frequency, 0.36 + strain * 1.7); set(fire.frequency, 520 + strain * 900); set(pipe.frequency, 196 + strain * 90); set(belly.frequency, 38 + strain * 20); };
  },
  // Something thick that boils along the floor, with a thin alarm above it.
  seek(w, out) {
    const mud = w.filter('lowpass', 170, 5);
    w.wobble(mud.frequency, 3.7, 90);
    w.hiss().connect(mud).connect(w.gain(2)).connect(out);
    const beat = w.gain(0.5);
    const pulse = w.wobble(beat.gain, 4.4, 0.45, 'square');
    const drone = w.osc('sawtooth', 73.400);
    drone.connect(w.filter('lowpass', 340, 1)).connect(w.gain(0.4)).connect(beat).connect(out);
    const thin = w.gain(0.03);
    w.osc('sine', 932).connect(thin).connect(beat);
    w.osc('sine', 988).connect(thin);
    return (strain, set) => { set(pulse.frequency, 4.2 + strain * 3.4); set(drone.frequency, 72 + strain * 20); set(thin.gain, 0.02 + strain * 0.06); };
  },
  // Many mouths whispering, none of them near.
  eyes(w, out) {
    [[1500, 5.3], [2300, 7.1], [3100, 6.2]].forEach(([pitch, rate]) => {
      const mouth = w.filter('bandpass', pitch, 5);
      const lips = w.gain(0.3);
      w.wobble(lips.gain, rate, 0.3, 'triangle');
      w.wobble(lips.gain, rate * 0.23, 0.22);
      w.hiss().connect(mouth).connect(lips).connect(w.gain(0.75)).connect(out);
    });
    const choir = w.gain(0.035);
    w.wobble(choir.gain, 0.6, 0.025);
    [440, 466.200, 554.400].forEach((pitch) => w.osc('sine', pitch).connect(choir));
    choir.connect(out);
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
  // Tiny claws and a giggle that is not there when you listen.
  screech(w, out) {
    const claws = w.gain(0.2);
    w.wobble(claws.gain, 13, 0.2, 'square');
    w.hiss().connect(w.filter('highpass', 4200, 1)).connect(claws).connect(w.gain(0.5)).connect(out);
    const giggle = w.gain(0.03);
    w.wobble(giggle.gain, 8, 0.03);
    const throat = w.osc('triangle', 640);
    w.wobble(throat.frequency, 8, 60);
    throat.connect(giggle).connect(out);
    return () => {};
  },
};
/** Balanced by measuring each one at full strength: Rush about -15 dB, the others 5 to 12 dB below. */
const LOUDNESS = { clatter: 0.48, stoker: 0.52, rush: 0.62, ambush: 1.4, figure: 1.7, seek: 0.9, eyes: 1.2, gloam: 0.3, screech: 0.7 };

/** The blow when one of them has got you: a burst of noise, a chord that bends, and what makes it theirs. */
const SCARES = {
  rush: { noise: [1400, 120], chord: [92, 138, 185, 277], bend: 1.9, type: 'sawtooth', length: 0.9 },
  ambush: { noise: [5200, 900], chord: [740, 784, 1109, 1480], bend: 0.55, type: 'sawtooth', length: 0.75 },
  screech: { noise: [6500, 2400], chord: [1244, 1318, 1865], bend: 1.35, type: 'square', length: 0.5 },
  figure: { noise: [700, 90], chord: [65, 98, 139, 208], bend: 0.62, type: 'sawtooth', length: 1.2 },
  clatter: { noise: [3600, 260], chord: [148, 211, 337, 1187], bend: 1.5, type: 'square', length: 1.0, crash: true },
  stoker: { noise: [1100, 80], chord: [55, 82, 117, 196], bend: 0.7, type: 'sawtooth', length: 1.2 },
  seek: { noise: [900, 60], chord: [110, 117, 165, 233], bend: 0.5, type: 'sawtooth', length: 1.0 },
  porter: { noise: [2600, 300], chord: [1568, 1661], bend: 1, type: 'triangle', length: 1.1, crash: true },
  linen: { noise: [3800, 500], chord: [311, 330, 466], bend: 1.7, type: 'triangle', length: 0.8 },
  sitter: { noise: [3000, 1500], chord: [554, 587, 831, 880, 1175], bend: 1.04, type: 'sawtooth', length: 1.0 },
  concierge: { noise: [4200, 700], chord: [784, 831, 1568, 1661], bend: 0.7, type: 'triangle', length: 1.1, crash: true },
  dupe: { noise: [2200, 200], chord: [156, 220, 311], bend: 1.6, type: 'square', length: 0.6 },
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
