import assert from 'node:assert/strict';
import test from 'node:test';
import { auditorSounds, auditorVoice, auditorVoiceOf } from '../src/audio/auditorSounds.js';

/** An audio context that only writes down what is asked of it. */
function fakeAudio() {
  const made = [];
  const param = (value = 0) => ({ value, events: [], setValueAtTime(v, t) { this.events.push([v, t]); }, exponentialRampToValueAtTime(v, t) { this.events.push([v, t]); }, linearRampToValueAtTime(v, t) { this.events.push([v, t]); } });
  const node = (kind, more = {}) => { const one = { kind, connect: (target) => target, start(t) { one.startAt = t; }, stop(t) { one.stopAt = t; }, ...more }; made.push(one); return one; };
  const ctx = {
    currentTime: 10, sampleRate: 8000,
    createOscillator: () => node('osc', { frequency: param(440), detune: param(0), type: 'sine' }),
    createGain: () => node('gain', { gain: param(1) }),
    createBiquadFilter: () => node('filter', { frequency: param(350), Q: param(1), type: 'lowpass' }),
    createBufferSource: () => node('source', { buffer: null, loop: false }),
    createBuffer: (channels, length) => ({ getChannelData: () => new Float32Array(length) }),
  };
  return { engine: { ctx, masterGain: node('master'), ...auditorSounds }, made };
}

test('every sound of the Night Auditor plays, stays below a shout, and is over within two seconds', () => {
  for (const name of Object.keys(auditorSounds)) {
    const { engine, made } = fakeAudio();
    engine[name]();
    const gains = made.filter(({ kind }) => kind === 'gain').flatMap(({ gain }) => gain.events.map(([value]) => value));
    assert.ok(gains.length > 0, `${name} makes no sound`);
    assert.ok(Math.max(...gains) <= 0.45, `${name} is too loud: ${Math.max(...gains)}`);
    const ends = made.filter(({ stopAt }) => stopAt !== undefined).map(({ stopAt }) => stopAt - 10);
    assert.ok(ends.length && Math.max(...ends) < 2, `${name} goes on for ${Math.max(...ends).toFixed(2)} s`);
    assert.ok(made.filter(({ kind }) => kind === 'osc').every(({ frequency }) => frequency.events.every(([hz]) => hz > 20 && hz < 20000)), `${name} plays something nobody hears`);
  }
  const quiet = { ctx: null, ...auditorSounds };
  for (const name of Object.keys(auditorSounds)) assert.doesNotThrow(() => quiet[name](), 'without sound the game goes on');
});

test('its bell rises with the bill up to an octave, and NO SALE falls', () => {
  const pitchOf = (rise) => { const { engine, made } = fakeAudio(); engine.playAuditorBell(1, rise); return made.find(({ kind }) => kind === 'osc').frequency.events[0][0]; };
  assert.ok(pitchOf(3) > pitchOf(0) && Math.abs(pitchOf(12) / pitchOf(0) - 2) < 1e-9 && pitchOf(40) === pitchOf(12) && pitchOf(-5) < pitchOf(0));
  assert.equal(pitchOf('loud'), pitchOf(0));
});

test('its voice hums while it is about, louder as it comes, strained while it counts, and stops when it has gone', () => {
  const parts = [];
  const piece = (kind) => { const one = { kind, frequency: { value: 0 }, gain: { value: 0 }, connect: (target) => target }; parts.push(one); return one; };
  const w = { osc: () => piece('osc'), gain: () => piece('gain'), hiss: () => piece('hiss'), filter: () => piece('filter'), wobble: () => piece('lfo') };
  const strain = auditorVoice(w, piece('out'));
  const set = [];
  strain(1, (param, value) => set.push(value));
  assert.ok(set.length >= 2 && set.every(Number.isFinite));
  const at = (z, mode = 'walks', time = 0) => auditorVoiceOf({ mesh: { position: { x: 0, z } }, state: { mode, time } }, { x: 0, z: 0 });
  assert.ok(at(-20).level < at(-8).level && at(-8).level < at(-1).level && at(-1).level <= 1);
  assert.ok(at(-60).level > 0, 'it is heard from the far end of a long hall');
  assert.deepEqual([at(-3, 'counts').strain, at(-3).strain], [1, 0]);
  assert.ok(at(-3, 'leaves', 0.8).level < at(-3, 'leaves', 0.1).level);
  assert.equal(at(-3, 'gone'), null);
});
