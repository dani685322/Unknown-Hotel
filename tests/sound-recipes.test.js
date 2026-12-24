// Every sound recipe, run against an audio context that only writes down what is asked of it: nothing fails, everything that is
// started reaches the speakers, loudness stays within bounds, no painted sound clicks, and the loops stop when their place is gone.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import test from 'node:test';
import { installCoverSounds } from '../src/audio/coverSounds.js';
import { biquad, dice, paint, paintLoop, preparing, ring } from '../src/audio/foley.js';
import { FLOORS } from '../src/audio/footsteps.js';
import { floorOf, floorUnder, installHotelSounds, puff, tone } from '../src/audio/hotelSounds.js';
import { installLobbySounds } from '../src/audio/lobbySounds.js';
import { installMonsterSounds } from '../src/audio/monsterSounds.js';
import { CALL_SOUNDS, ROOM_SOUNDS, installRoomSounds } from '../src/audio/roomSounds.js';
import { installSmallSounds } from '../src/audio/smallSounds.js';
import { installWeatherSounds, stormAround } from '../src/audio/weatherSounds.js';

class SoundEngine {}
[installHotelSounds, installMonsterSounds, installCoverSounds, installSmallSounds, installLobbySounds, installRoomSounds, installWeatherSounds].forEach((install) => install(SoundEngine));

/** An audio context that records its nodes, their connections and everything that is scheduled on them. */
function recorder({ sampleRate = 48000 } = {}) {
  const ctx = { sampleRate, currentTime: 10, state: 'running', nodes: [], buffers: [] };
  const param = (value) => {
    const p = { isParam: true, value, events: [] };
    const plan = (type, v, t) => {
      assert.ok(Number.isFinite(v) && Number.isFinite(t) && t >= 0, `${type} ${v} at ${t}`);
      if (!p.events.length) p.before = p.value; // what it is worth until the first event
      p.events.push({ type, v, t });
      return p;
    };
    p.setValueAtTime = (v, t) => plan('set', v, t);
    p.linearRampToValueAtTime = (v, t) => plan('linear', v, t);
    p.exponentialRampToValueAtTime = (v, t) => { assert.ok(v > 0, 'an exponential ramp cannot reach zero'); return plan('exp', v, t); };
    p.setTargetAtTime = (v, t, over) => { assert.ok(over > 0); return plan('target', v, t); };
    p.cancelScheduledValues = () => p;
    return p;
  };
  const node = (kind, more = {}) => {
    const n = { kind, outs: [], ...more }; // kind, because a recipe sets type on filters and oscillators
    n.connect = (to) => { n.outs.push(to); return to; };
    n.disconnect = () => { n.gone = true; };
    ctx.nodes.push(n);
    return n;
  };
  const source = (kind, more) => {
    const n = node(kind, { started: null, stopped: null, ...more });
    n.start = (at = 0, offset = 0) => {
      assert.ok(Number.isFinite(at) && at >= ctx.currentTime - 1e-9, `${kind} starts in the past: ${at}`);
      assert.ok(Number.isFinite(offset) && offset >= 0);
      n.started = at;
    };
    n.stop = (at) => { assert.ok(Number.isFinite(at)); n.stopped = at; };
    return n;
  };
  return Object.assign(ctx, {
    createGain: () => node('gain', { gain: param(1) }),
    createOscillator: () => source('oscillator', { frequency: param(440), detune: param(0) }),
    createBufferSource: () => source('buffer', { buffer: null, loop: false, playbackRate: param(1) }),
    createBiquadFilter: () => node('filter', { frequency: param(350), Q: param(1) }),
    createStereoPanner: () => node('panner', { pan: param(0) }),
    createWaveShaper: () => node('shaper', { curve: null }),
    createBuffer: (channels, length, rate) => {
      assert.ok(Number.isInteger(length) && length > 0 && rate >= 8000);
      const data = new Float32Array(length);
      const buffer = { length, sampleRate: rate, getChannelData: () => data };
      ctx.buffers.push(buffer);
      return buffer;
    },
  });
}

function engine() {
  const ctx = recorder();
  const sound = Object.assign(new SoundEngine(), { ctx, masterGain: ctx.createGain() });
  return { ctx, sound };
}

/** Whether what starts here is heard (it reaches the master) or shapes something that is (it reaches a setting of a node). */
const arrives = (from, master, seen = new Set()) => from === master || from.isParam || (!seen.has(from) && seen.add(from) && from.outs.some((to) => arrives(to, master, seen)));

function assertSound({ ctx, sound }, what) {
  const sources = ctx.nodes.filter((n) => n.started !== undefined && n.started !== null);
  assert.ok(sources.length > 0, `${what}: nothing was started`);
  for (const source of sources) {
    assert.ok(arrives(source, sound.masterGain), `${what}: a ${source.kind} is not connected to the speakers`);
    if (source.kind === 'oscillator') assert.ok(Number.isFinite(source.frequency.value) && source.frequency.value >= 0);
    if (source.kind !== 'buffer') continue;
    assert.ok(source.buffer, `${what}: a source without a sound`);
    const data = source.buffer.getChannelData(0);
    let top = 0;
    for (const value of data) top = Math.max(top, Math.abs(value));
    assert.ok(top <= 1.0001 && Number.isFinite(top), `${what}: a sample of ${top}`);
    assert.ok(source.playbackRate.value > 0.4 && source.playbackRate.value < 2, `${what}: rate ${source.playbackRate.value}`);
    if (!source.loop) assert.ok(Math.abs(data[0]) < 0.02 && Math.abs(data[data.length - 1]) < 0.02, `${what}: it would click (${data[0]}, ${data[data.length - 1]})`);
  }
  for (const node of ctx.nodes.filter((n) => n.kind === 'gain' && !n.outs.some((to) => to.isParam))) { // not the ones that only sway a setting
    const values = [node.gain.value, ...node.gain.events.map((e) => e.v)];
    assert.ok(values.every((v) => Number.isFinite(v) && v >= 0 && v <= 4.5), `${what}: a gain of ${values.join(', ')}`);
    const [first] = node.gain.events;
    if (first) assert.ok(node.gain.before <= first.v + 1e-9, `${what}: a gain stands at ${node.gain.before} until its ramp begins, and one sample would click`);
  }
  // A painted sound is never played louder than it was painted.
  for (const source of sources.filter((n) => n.kind === 'buffer' && !n.loop)) {
    let next = source;
    let level = 1;
    for (let steps = 0; next !== sound.masterGain && steps < 12; steps++) {
      next = next.outs[0];
      if (next?.kind === 'gain' && next !== sound.masterGain) level *= next.gain.value;
    }
    assert.ok(level <= 1, `${what}: played at ${level}`);
  }
}

const CALLS = [
  ...Object.keys(FLOORS).flatMap((floor) => [['playFootstep', false, floor], ['playFootstep', true, floor], ['playFootstep', false, floor, true]]),
  ['playFootstep', false, 'no such floor'], ['playGravel'],
  ['playDoorOpen'], ['playDoorSlam'], ['playOldDoors'], ['playDrawerSlide', true], ['playDrawerSlide', false], ['playDrawerSlide'],
  ['playCloset', true], ['playCloset', false], ['playClosetFar', 0.8], ['playChair', true], ['playChair', false], ['playLocked'],
  ['playCoins', 1], ['playCoins', 4], ['playCoins', 40], ['playCoins', 6.5], ['playPickupChime'], ['playRustle'], ['playRustle', 0.5],
  ['playHeldLight', 'lighter', true], ['playHeldLight', 'lighter', false], ['playHeldLight', 'flashlight', true], ['playHeldLight', 'flashlight', false], ['playWake'],
  ['playLockClick', 0.5], ['playLockClick', 1.6], ['playFuse'], ['playUnlock'], ['playKeyTurn'], ['playKeysGather', 3], ['playHoopDrop'], ['playBolt'], ['playBoltGives'],
  ['playKnocking'], ['playGate'], ['playSlideGate'], ['playPicture'], ['playBoxDoor', true], ['playBoxDoor', false], ['playShutter'], ['playKnifeSwitch'], ['playCatch'], ['playPowerUp'],
  ['playFigureSlam'], ['playSilver'], ['playShovel'], ['playSack'], ['playHunterStep'], ['playBreath'], ['playSkitter'], ['playPage'], ['playSeal'],
  ['playLiftDown'], ['playDeskBell'], ['playTick', 0.75], ['playWind'], ['playShiftBells'], ['playStamp'], ['playLiftBell'], ['playLiftMotor'],
  ['playSqueak'], ['playConciergeBell', 1], ['playGlide'], ['playSnap'], ['playWatcher'], ['playCreep'], ['playGlass'], ['playThunder', 1], ['playThunder', 0.34],
  ['playKeys'], ['playPinch'], ['playThreeKnocks'], ['playNeedleTick'], ['playNeedles'], ['playClockStrike', 12, 0.5],
  ['playRevolvingDoor'], ['playSoftLanding'], ['playPen'], ['playBoltDrawn'], ['playBoardBell'], ['playReceiver', true], ['playPlug'], ['playAnswered'],
  ['playComplaint'], ['playChainFalls'], ['playHum'], ['playComingIn', 5.2], ['playChuteFall', 2.6],
  ['playPlaster', 3], ['playPlasterBreak'], ['playRails', 2.5], ['playGlassRing', 2.4], ['playCandleOut'], ['playMirrorTurn'], ['playSinge'], ['playGasDown'], ['playGasHiss'],
  ['playSteam', 1, 2], ['playDrop', 1], ['playScare', 'rush'], ['playScare', 'no such one'], ['playFall'],
];

test('every recipe runs, is heard, stays within bounds and cannot click', () => {
  const { setTimeout: later } = globalThis;
  globalThis.setTimeout = () => 0; // the tidying up later is not what is tested
  try {
    for (const [method, ...args] of CALLS) {
      for (let time = 0; time < 3; time++) { // a few times, because of the variants
        const made = engine();
        made.sound[method](...args);
        assertSound(made, `${method}(${args.join(', ')})`);
      }
    }
  } finally { globalThis.setTimeout = later; }
});

test('every room sound and every sound down the telephone can be played', () => {
  const sounds = new Map([...Object.values(ROOM_SOUNDS).flat().map(([play]) => [play.name, play]), ...Object.entries(CALL_SOUNDS).map(([name, [play]]) => [name, play])]);
  for (const [name, play] of sounds) {
    const made = engine();
    play(made.ctx, made.sound.masterGain, made.ctx.currentTime, 1);
    assertSound(made, name);
  }
});

test('nothing is played before there is an audio context', () => {
  const silent = new SoundEngine();
  for (const [method, ...args] of CALLS) silent[method](...args);
  silent.updateStorm({ place: 'courtyard', near: 1 });
  silent.stopStorm();
});

test('puff and tone keep their gain at nothing until their ramp begins', () => {
  const { ctx, sound } = engine();
  puff(ctx, sound.masterGain, ctx.currentTime + 0.07, { from: 500, level: 0.2, length: 0.1 });
  tone(ctx, sound.masterGain, ctx.currentTime + 0.07, { from: 500, level: 0.2, length: 0.1 });
  for (const node of ctx.nodes.filter((n) => n.kind === 'gain' && n.gain.events.length)) assert.ok(node.gain.before <= 0.0001, `${node.gain.before}`);
});

test('no two footsteps are the same, and they are heel and toe', () => {
  const { ctx, sound } = engine();
  const heard = [];
  for (let step = 0; step < 10; step++) {
    const before = ctx.nodes.length;
    sound.playFootstep(false, 'wood');
    const sources = ctx.nodes.slice(before).filter((n) => n.kind === 'buffer');
    assert.equal(sources.length, 2, 'the heel and the toe');
    assert.ok(sources[1].started > sources[0].started + 0.03);
    heard.push(sources.map((n) => `${ctx.buffers.indexOf(n.buffer)}@${n.playbackRate.value.toFixed(5)}`).join(' '));
  }
  assert.equal(new Set(heard).size, heard.length);
});

test('running lands harder than walking, sneaking far softer', () => {
  const loudness = (crouching, sprinting) => {
    let sum = 0;
    for (let i = 0; i < 40; i++) {
      const { ctx, sound } = engine();
      sound.playFootstep(crouching, 'stone', sprinting);
      sum += ctx.nodes.find((n) => n.kind === 'gain' && n !== sound.masterGain).gain.value;
    }
    return sum / 40;
  };
  assert.ok(loudness(false, true) > loudness(false, false) * 1.15);
  assert.ok(loudness(true, false) < loudness(false, false) * 0.6);
});

test('creeping is quieter than walking on every floor, and your clothes brush under the step', () => {
  // The energy above 500 Hz, which is what the ear mostly goes by: a creeping step is low and dull, and cloth is not.
  const heardOf = (source, master) => {
    let gain = 1;
    for (let next = source.outs[0]; next && next !== master; next = next.outs[0]) if (next.kind === 'gain') gain *= next.gain.value;
    const filter = biquad('highpass', 500);
    let energy = 0;
    for (const sample of source.buffer.getChannelData(0)) energy += (filter(sample) * gain) ** 2;
    return energy / source.playbackRate.value;
  };
  const random = Math.random;
  Math.random = dice(5);
  try {
    for (const floor of Object.keys(FLOORS)) {
      let walking = 0, creeping = 0, brushes = 0;
      for (let step = 0; step < 30; step++) {
        for (const crouching of [false, true]) {
          const { ctx, sound } = engine();
          sound.playFootstep(crouching, floor);
          const [heel, toe, cloth] = ctx.nodes.filter((n) => n.kind === 'buffer').map((n) => heardOf(n, sound.masterGain));
          if (crouching) creeping += heel + toe + (cloth ?? 0); else walking += heel + toe;
          if (cloth === undefined) continue;
          brushes += 1;
          assert.ok(cloth < heel + toe, `${floor}: the cloth is louder than the step`);
        }
      }
      assert.ok(brushes > 4, `${brushes} brushes of cloth`);
      assert.ok(creeping < walking * 0.45, `${floor}: creeping comes to ${(creeping / walking).toFixed(2)} of walking`);
    }
  } finally { Math.random = random; }
});

test('each floor sounds like what is there', () => {
  assert.equal(floorUnder({ roomType: 'bath', setting: 'bath', floorKind: 'carpet' }), 'tile');
  assert.equal(floorUnder({ roomType: 'backhall', setting: 'backhall' }), 'tile');
  assert.equal(floorUnder({ roomType: 'standard', floorKind: 'stone' }), 'tile', 'the halls behind the scenes are tiled');
  assert.equal(floorUnder({ roomType: 'standard', floorKind: 'wood' }), 'wood');
  assert.equal(floorUnder({ roomType: 'standard', floorKind: 'carpet' }), 'carpet');
  assert.equal(floorUnder({ roomType: 'reception', setting: 'lobby' }), 'stone');
  assert.equal(floorUnder({ roomType: 'standard', depth: 'vaults', floorKind: 'ground' }), 'stone');
  assert.equal(floorUnder({ roomType: 'standard', depth: 'drowned', flooded: true, floorKind: 'ground' }), 'water');
  assert.equal(floorUnder({ roomType: 'standard', depth: 'mine', floorKind: 'ground' }), 'gravel', 'the Diggings and the Deep lie on gravel');
  assert.equal(floorUnder({ roomType: 'finale', setting: 'finale', floorKind: 'carpet' }), 'metal');
  assert.equal(floorOf('courtyard'), 'stone');
  assert.equal(floorOf('library'), 'carpet');
  for (const floor of ['carpet', 'wood', 'tile', 'stone', 'metal', 'gravel', 'water']) assert.ok(FLOORS[floor], floor);
});

test('the storm is heard in the courtyard and near a window, from the right side, and not in the Cellars', () => {
  const origin = { x: 0, y: 0, z: -40 };
  const room = { roomType: 'standard', origin, windows: [{ x: 5, z: -10 }, { x: -5, z: -30 }] };
  const game = { floorNow: 1, yaw: 0, playerPos: { x: 4, z: -50 } };
  const at = stormAround(game, room);
  assert.equal(at.place, 'window');
  assert.equal(at.near, 1);
  assert.ok(at.side > 0.5, `the window is to the right: ${at.side}`);
  assert.ok(stormAround({ ...game, yaw: Math.PI }, room).side < -0.5, 'turned round, it is to the left');
  assert.ok(stormAround({ ...game, playerPos: { x: 0, z: -56 } }, room).near < 0.6, 'farther off, it is quieter');
  assert.equal(stormAround({ ...game, playerPos: { x: 0, z: -90 } }, room).place, null);
  assert.equal(stormAround({ ...game, floorNow: 2 }, room).place, null);
  assert.equal(stormAround(game, { roomType: 'courtyard' }).place, 'courtyard');
  assert.equal(stormAround(game, undefined).place, null);
});

test('the rain loops are made once, and stop when their place is gone', () => {
  const { setTimeout: later } = globalThis;
  globalThis.setTimeout = () => 0;
  try {
    const { ctx, sound } = engine();
    for (let frame = 0; frame < 600; frame++) { ctx.currentTime = 10 + frame / 60; sound.updateStorm({ place: 'courtyard', near: 1 }); }
    const courtyard = ctx.nodes.filter((n) => n.started !== null && n.started !== undefined);
    assert.ok(courtyard.length > 0 && courtyard.length < 14, `${courtyard.length} sources, made once`);
    assert.ok(courtyard.every((n) => n.stopped >= ctx.currentTime + 5 && (n.kind !== 'buffer' || n.loop)), 'while you stay, they go on');
    assert.ok(courtyard.every((n) => n.stopped <= ctx.currentTime + 8), 'and they would stop by themselves');
    assertSound({ ctx, sound }, 'the courtyard');
    ctx.currentTime = 21;
    sound.updateStorm({ place: 'window', near: 0.5, side: -1 });
    assert.ok(courtyard.every((n) => n.stopped < 23), 'the courtyard is gone with its loops');
    const window = ctx.nodes.filter((n) => n.started === 21);
    assert.ok(window.length > 0);
    ctx.currentTime = 22;
    sound.updateStorm({ place: null });
    assert.ok(window.every((n) => n.stopped > 23), 'a moment of nothing only fades it');
    ctx.currentTime = 25;
    sound.updateStorm({ place: null });
    assert.ok(window.every((n) => n.stopped < 27), 'then its loops stop');
    assert.equal(sound.storm, null);
  } finally { globalThis.setTimeout = later; }
});

test('the storm says nothing while the sound is asleep, and fades by itself when nobody asks', () => {
  const { ctx, sound } = engine();
  ctx.state = 'suspended';
  sound.updateStorm({ place: 'courtyard', near: 1 });
  assert.equal(ctx.nodes.length, 1, 'only the master');
  ctx.state = 'running';
  sound.updateStorm({ place: 'courtyard', near: 1 });
  const level = sound.storm.out.gain;
  assert.ok(level.events.some((e) => e.v === 0 && e.t > ctx.currentTime), 'a fade is always waiting, in case no more is said');
});

test('close thunder cracks, far thunder is only a muffled roll', () => {
  const sources = (level) => { const made = engine(); made.sound.playThunder(level); return made.ctx.nodes; };
  assert.equal(sources(1).filter((n) => n.kind === 'buffer').length, 2);
  const far = sources(0.34);
  assert.equal(far.filter((n) => n.kind === 'buffer').length, 1);
  assert.ok(far.some((n) => n.kind === 'filter' && n.frequency.value < 400));
});

test('every painted sound can be made ahead of time, one at a time, and none of them clicks or is too loud', () => {
  const ctx = recorder();
  let steps = 0;
  for (const done of preparing(ctx)) { assert.equal(done, undefined); steps += 1; }
  assert.ok(steps > 120, `${steps} sounds`);
  assert.equal(ctx.buffers.length, steps);
  for (const buffer of ctx.buffers) {
    const data = buffer.getChannelData(0);
    let top = 0;
    for (const value of data) top = Math.max(top, Math.abs(value));
    assert.ok(top > 0.05 && top <= 1.0001, `a sound with its loudest sample at ${top}`);
    if (data.length < buffer.sampleRate * 3) assert.ok(Math.abs(data[0]) < 0.02 && Math.abs(data[data.length - 1]) < 0.02, `it would click (${data[0]}, ${data.at(-1)})`);
  }
});

test('painted sounds are the same every time, without offset or click', () => {
  const make = () => paint(0.05, 7, (d, roll) => { for (let i = 0; i < d.length; i++) d[i] = 0.5 + roll() - 0.5; ring(d, 0.01, [[440, 0.01, 1]]); });
  const data = make();
  assert.deepEqual(data, make());
  assert.equal(data[0], 0);
  assert.equal(data[data.length - 1], 0);
  assert.ok(Math.max(...data.map(Math.abs)) <= 0.9001);
  assert.ok(Math.abs(data.reduce((sum, v) => sum + v, 0) / data.length) < 0.08);
  const loop = paintLoop(0.2, 3, (d, roll) => { for (let i = 0; i < d.length; i++) d[i] = Math.sin(i / 30) + (roll() - 0.5) * 0.01; });
  const step = Math.max(...Array.from(loop.slice(1), (v, i) => Math.abs(v - loop[i])));
  assert.ok(Math.abs(loop[0] - loop[loop.length - 1]) <= step * 1.5, 'no seam where it goes round');
});

test('the game installs the weather and tells it every frame where you stand', () => {
  const game = fs.readFileSync(new URL('../src/legacyGame.js', import.meta.url), 'utf8');
  assert.ok(fs.readFileSync(new URL('../src/audio/soundEngine.js', import.meta.url), 'utf8').includes('installWeatherSounds(SoundEngine);'));
  assert.ok(/this\.sound\.updateStorm\?\.\(stormAround\(this, standsIn\)\)/.test(game));
  assert.ok(game.includes('this.sound.floor = floorUnder(standsIn);'));
});
