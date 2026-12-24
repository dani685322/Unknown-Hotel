// Plays one entry of sounds.js at a time through the game's own SoundEngine. Everything a sound makes goes through a gain of its own,
// so that Stop cuts it off, even a sound of one shot that has already been written ahead of time.
import { quiet } from './sounds.js';

const TICK = 40; // ms between two calls of a sound that goes on
const SILENT_FOR = 3000; // ms of silence after which a sound of one shot is taken to be over

export class SoundDesk {
  constructor(Engine, onChange = () => {}) {
    this.engine = new Engine();
    this.onChange = onChange;
    this.current = null;
    this.volume = 0.55;
  }

  /** Wakes the audio, which a browser allows only after a click. Returns false when there is no audio at all. */
  wake() {
    const e = this.engine;
    if (e.ctx) { e.init(); return true; } // resumes
    e.volume = this.volume;
    e.init();
    if (!e.ctx) return false;
    e.ambientGain.gain.value = 0; // the hum of the hallway only when a room is chosen
    e.setAir(1500, 0.001); // made now, while the true master gain is in place
    e.air.gain.gain.cancelScheduledValues(0);
    e.air.gain.gain.value = 0;
    quiet(e);
    this.meter = e.ctx.createAnalyser();
    this.meter.fftSize = 1024;
    e.masterGain.connect(this.meter);
    this.samples = new Float32Array(this.meter.fftSize);
    return true;
  }

  setVolume(volume) {
    this.volume = volume;
    this.engine.setVolume(volume);
  }

  /** Calls `fn` with the engine speaking into the gain of what is playing. */
  through(fn) {
    const e = this.engine;
    const main = e.masterGain;
    e.masterGain = this.current.bus;
    try { fn?.(e, this.current.options); } catch (error) { console.error(`${this.current.entry.name}:`, error); this.current.failed = error; } finally { e.masterGain = main; }
  }

  play(entry, options = {}) {
    this.stop();
    if (!this.wake()) return false;
    const bus = this.engine.ctx.createGain();
    bus.connect(this.engine.masterGain);
    const now = performance.now();
    this.current = { entry, bus, options, since: now, heard: now };
    this.through((e, o) => { entry.begin?.(e, o); entry.play?.(e, o); entry.tick?.(e, o); });
    this.timer ??= setInterval(() => this.step(), TICK);
    this.onChange();
    return !this.current?.failed;
  }

  step() {
    const playing = this.current;
    if (!playing) { clearInterval(this.timer); this.timer = null; return; }
    const { entry } = playing;
    if (entry.tick) this.through(entry.tick);
    if (entry.loop) return;
    const now = performance.now();
    if (entry.seconds) { if (now - playing.since > entry.seconds * 1000) this.stop(); return; }
    if (this.level() > 0.0002) playing.heard = now; // some sounds are very soft
    else if (now - playing.heard > SILENT_FOR) this.stop();
  }

  /** How loud it is at this moment, 0 to 1. */
  level() {
    if (!this.meter) return 0;
    this.meter.getFloatTimeDomainData(this.samples);
    return Math.sqrt(this.samples.reduce((sum, value) => sum + value * value, 0) / this.samples.length);
  }

  stop() {
    const playing = this.current;
    if (!playing) return;
    this.through(playing.entry.end);
    this.current = null;
    const { bus } = playing;
    bus.gain.setTargetAtTime(0, this.engine.ctx.currentTime, 0.02);
    setTimeout(() => bus.disconnect(), 250);
    this.onChange();
  }
}
