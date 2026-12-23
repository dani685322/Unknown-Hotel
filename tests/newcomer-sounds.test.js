// The sounds of the four newcomers, rendered against an audio context that only writes down what is asked of it (the Night Auditor's also in auditor-sounds).
import assert from 'node:assert/strict';
import test from 'node:test';
import { auditorSounds } from '../src/audio/auditorSounds.js';
import { drizzleSounds } from '../src/audio/drizzleSounds.js';
import { runnerSounds } from '../src/audio/runnerSounds.js';
import { wakeupSounds } from '../src/audio/wakeupSounds.js';

function fakeAudio() {
  const made = [];
  const param = (value = 0) => ({
    value, events: [],
    setValueAtTime(v, t) { this.events.push([v, t]); }, exponentialRampToValueAtTime(v, t) { this.events.push([v, t]); }, linearRampToValueAtTime(v, t) { this.events.push([v, t]); },
    setTargetAtTime(v, t) { this.events.push([v, t]); }, cancelScheduledValues() {},
  });
  const node = (kind, more = {}) => { const one = { kind, connect: (target) => target, start(t) { one.startAt = t; }, stop(t) { one.stopAt = t; }, ...more }; made.push(one); return one; };
  const ctx = {
    currentTime: 10, sampleRate: 8000,
    createOscillator: () => node('osc', { frequency: param(440), detune: param(0), type: 'sine' }),
    createGain: () => node('gain', { gain: param(1) }),
    createBiquadFilter: () => node('filter', { frequency: param(350), Q: param(1), type: 'lowpass' }),
    createBufferSource: () => node('source', { buffer: null, loop: false }),
    createStereoPanner: () => node('panner', { pan: param(0) }),
    createBuffer: (channels, length) => ({ getChannelData: () => new Float32Array(length) }),
  };
  return { ctx, made, master: node('master') };
}
const engineWith = (sounds) => { const { ctx, made, master } = fakeAudio(); return { engine: { ctx, masterGain: master, ...sounds }, made }; };

/** Every sound with the arguments the game gives it: [name, args, seconds it may last at most]. */
const SOUNDS = [
  [drizzleSounds, 'playCordShiver', [2.6, 1], 3.4], [drizzleSounds, 'playUmbrellasOpen', [1], 1.2], [drizzleSounds, 'playIndoorRain', [4, true, 1], 5.2],
  [drizzleSounds, 'playUmbrellasClose', [1], 1.5], [drizzleSounds, 'playUmbrellasScatter', [1], 1.2], [drizzleSounds, 'playDoused', [], 0.6], [drizzleSounds, 'playSoaked', [], 0.6], [drizzleSounds, 'playDampLighter', [], 0.3],
  [wakeupSounds, 'playWakeupTick', [1, false], 0.1], [wakeupSounds, 'playWakeupClang', [1, false], 0.4], [wakeupSounds, 'playWakeupClang', [1, true], 0.4], [wakeupSounds, 'playWakeupSeven', [1], 1.7],
  [wakeupSounds, 'playWakeupWhirr', [1], 1.1], [wakeupSounds, 'playWakeupRing', [1, 5], 0.4], [wakeupSounds, 'playWakeupStop', [1], 1], [wakeupSounds, 'playWakeupTold', [1], 1], [wakeupSounds, 'playWakeupBurst', [1], 1],
  [auditorSounds, 'playAuditorLamp', [1], 1.9], [auditorSounds, 'playAuditorBell', [1, 3], 1], [auditorSounds, 'playTypeBars', [1], 0.3], [auditorSounds, 'playAuditorClank', [1], 0.3], [auditorSounds, 'playCashDrawer', [1], 0.9],
  [auditorSounds, 'playNoSale', [1], 1.2], [auditorSounds, 'playReceiptPunch', [1], 1.2], [auditorSounds, 'playPaperTear', [1], 0.5],
  [runnerSounds, 'playRunnerStir', [2, 1], 2.4], [runnerSounds, 'playRunnerRoll', [3, 1], 3.2], [runnerSounds, 'playRunnerTuck', [1], 0.9], [runnerSounds, 'playRunnerRock', [1], 0.3], [runnerSounds, 'playRunnerSqueeze', [1], 0.5], [runnerSounds, 'playRunnerUnroll', [1], 1.4],
];
/** Sounds whose first argument is how long they last: their level comes second. */
const LEVEL_SECOND = ['playCordShiver', 'playRunnerStir', 'playRunnerRoll'];

test('every sound of the four newcomers plays, stays below a shout, and is over in time', () => {
  for (const [sounds, name, args, longest] of SOUNDS) {
    const { engine, made } = engineWith(sounds);
    engine[name](...args);
    const gains = made.filter(({ kind }) => kind === 'gain').flatMap(({ gain }) => gain.events.map(([value]) => value));
    assert.ok(gains.length > 0, `${name} makes no sound`);
    assert.ok(Math.max(...gains) <= (name === 'playIndoorRain' ? 1 : 0.45), `${name} is too loud: ${Math.max(...gains)}`);
    const ends = made.filter(({ stopAt }) => stopAt !== undefined).map(({ stopAt }) => stopAt - 10);
    assert.ok(ends.length && Math.max(...ends) <= longest, `${name} goes on for ${Math.max(...ends).toFixed(2)} s`);
    assert.ok(made.filter(({ kind }) => kind === 'osc').every(({ frequency }) => frequency.events.every(([hz]) => hz > 20 && hz < 20000)), `${name} plays something nobody hears`);
  }
});

test('without sound, or too far away to hear, the game goes on in silence', () => {
  for (const [sounds, name, args] of SOUNDS) {
    assert.doesNotThrow(() => ({ ctx: null, ...sounds })[name](...args), name);
    const { engine, made } = engineWith(sounds);
    if (['playDoused', 'playSoaked', 'playDampLighter', 'playIndoorRain'].includes(name)) continue; // these are always your own
    engine[name](...args.map((value, i) => (i === (LEVEL_SECOND.includes(name) ? 1 : 0) ? 0 : value)));
    assert.equal(made.length, 1, `${name} at level 0`); // only the master
  }
});

test('the rain can be turned up under the umbrellas and stops when told', () => {
  const { engine, made } = engineWith(drizzleSounds);
  const rain = engine.playIndoorRain(4, false, 0.5);
  const gains = made.filter(({ kind }) => kind === 'gain');
  rain.setUnder(true);
  assert.ok(gains.some(({ gain }) => gain.events.some(([value, at]) => value === 1 && at === 10)), 'the drumming on the cloth comes up');
  rain.stop();
  rain.stop(); // twice is no harm
  rain.setLevel(1);
  assert.ok(gains[0].gain.events.at(-1)[0] === 0, 'and stays stopped');
});
