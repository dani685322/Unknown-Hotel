// The sound list of RModel: every sound of the game is in it, and each one can be started and stopped. The audio context here only counts what is started.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import test from 'node:test';
import { SoundEngine } from '../src/audio/soundEngine.js';
import { hotelSounds } from '../src/audio/hotelSounds.js';
import { buildVoice, monsterSoundMethods } from '../src/audio/monsterSounds.js';
import { coverSounds } from '../src/audio/coverSounds.js';
import { smallSounds } from '../src/audio/smallSounds.js';
import { lobbySounds } from '../src/audio/lobbySounds.js';
import { CALL_SOUNDS, ROOM_SOUNDS, roomSoundMethods } from '../src/audio/roomSounds.js';
import { drizzleSounds } from '../src/audio/drizzleSounds.js';
import { wakeupSounds } from '../src/audio/wakeupSounds.js';
import { auditorSounds } from '../src/audio/auditorSounds.js';
import { runnerSounds } from '../src/audio/runnerSounds.js';
import { weatherSounds } from '../src/audio/weatherSounds.js';
import { FLOORS as FOOTSTEP_FLOORS } from '../src/audio/footsteps.js';
import { RESIDENTS } from '../src/data/register.js';
import { ITEM_NAMES } from '../src/data/itemNames.js';
import { SPECIAL_ROOMS } from '../src/world/specialRooms.js';
import { DEPTHS } from '../src/world/wings.js';
import { FLOORS } from '../src/world/floors.js';
import { placeNames } from '../src/rmodel/catalog.js';
import { littleSounds, moodKeys, musicKeys, scareKeys, soundEntries, voiceKeys } from '../src/rmodel/sounds.js';
import { SoundDesk } from '../src/rmodel/sounddesk.js';

const audioDir = new URL('../src/audio/', import.meta.url);
const audio = Object.fromEntries(fs.readdirSync(audioDir).map((name) => [`../audio/${name}`, fs.readFileSync(new URL(name, audioDir), 'utf8')]));
const source = (name) => audio[`../audio/${name}.js`];
const voicePanel = class { chime() { const at = this.audio.currentTime; const tone = this.audio.createOscillator(); tone.connect(this.audio.destination); tone.start(at); } };

const entries = soundEntries({
  Engine: SoundEngine,
  modules: [
    ['The house', hotelSounds], ['Small', smallSounds], ['Halls', coverSounds], ['Drizzle', drizzleSounds], ['Wake-Up', wakeupSounds], ['Auditor', auditorSounds],
    ['Runner', runnerSounds], ['Lobbies', lobbySounds], ['Monsters', monsterSoundMethods], ['Rooms', roomSoundMethods], ['Storm', weatherSounds],
  ],
  audio, ROOM_SOUNDS, CALL_SOUNDS, FLOORS: FOOTSTEP_FLOORS, residents: RESIDENTS, items: ITEM_NAMES, special: SPECIAL_ROOMS, depths: DEPTHS, places: placeNames(FLOORS), voicePanel,
});

/** An audio context that only counts what is started. */
function fakeContext() {
  const param = () => ({ value: 0, setValueAtTime() { return this; }, linearRampToValueAtTime() { return this; }, exponentialRampToValueAtTime() { return this; }, setTargetAtTime(value) { this.target = value; return this; }, cancelScheduledValues() { return this; } });
  const ctx = { sampleRate: 22050, currentTime: 5, state: 'running', started: 0 };
  const node = () => ({ connect: (to) => to, disconnect() {}, start() { ctx.started += 1; }, stop() {}, gain: param(), frequency: param(), detune: param(), Q: param(), pan: param(), playbackRate: param() });
  Object.assign(ctx, {
    destination: node(), createGain: node, createOscillator: node, createBiquadFilter: node, createBufferSource: node, createWaveShaper: node, createStereoPanner: node,
    createBuffer: (channels, length, rate) => { const data = new Float32Array(Math.ceil(length)); return { length: data.length, sampleRate: rate, duration: data.length / rate, getChannelData: () => data }; },
  });
  return ctx;
}

function engineOn(ctx) {
  const engine = new SoundEngine();
  engine.ctx = ctx;
  engine.masterGain = ctx.createGain();
  engine.ambientOsc = ctx.createOscillator();
  engine.ambientGain = ctx.createGain();
  engine.themeMaking = true; // the chase theme takes seconds to make; not here
  return engine;
}

test('every play method of the engine is in the list, and every entry has a name and its own id', () => {
  const calls = entries.map((one) => one.sub).join('\n');
  const methods = Object.getOwnPropertyNames(SoundEngine.prototype).filter((name) => name.startsWith('play') && !['playTheme', 'playHeldLight'].includes(name));
  assert.ok(methods.length > 90, `${methods.length} methods`);
  for (const method of methods) assert.match(calls, new RegExp(`\\b${method}\\(`), method);
  assert.equal(new Set(entries.map((one) => one.id)).size, entries.length);
  for (const one of entries) assert.ok(one.name && one.group && one.sub, one.id);
});

test('the voices, scares, moods and music that the audio files keep to themselves are all found', () => {
  const voices = voiceKeys(source('monsterSounds'));
  assert.ok(voices.length >= 10 && voices.includes('tries') && voices.includes('auditor'), voices.join());
  for (const kind of voices) assert.ok(buildVoice(fakeContext(), kind), kind);
  const scares = scareKeys(source('monsterSounds'));
  for (const kind of ['rush', 'turnkey', 'hush', 'livery', 'other']) assert.ok(scares.includes(kind), kind);
  const moods = moodKeys(source('soundEngine'));
  for (const kind of ['dark', 'library', 'dawn', 'standard', 'engine']) assert.ok(moods.includes(kind), kind);
  const music = musicKeys(source('hotelSounds'));
  for (const kind of ['standard', 'dark', 'library', 'courtyard', 'finale', 'longhall', 'dawn', 'cellar']) assert.ok(music.includes(kind), kind);
  const little = new Set(littleSounds(source('roomSounds'), ROOM_SOUNDS).values());
  for (const name of ['drip', 'creak', 'tick', 'musicBox', 'farDoor', 'bird', 'blackbird', 'servantBell', 'chain', 'knock']) assert.ok(little.has(name), name);
  for (const room of Object.values(ROOM_SOUNDS)) for (const [play] of room) assert.ok(littleSounds(source('roomSounds'), ROOM_SOUNDS).has(play), 'every little sound has a name');
});

test('every entry starts something that is heard, and stops again', (t) => {
  t.mock.timers.enable({ apis: ['setTimeout'] }); // nodes are thrown away later by timers; the test need not wait for that
  const ctx = fakeContext();
  for (const entry of entries) {
    const engine = engineOn(ctx);
    const options = Object.fromEntries((entry.options ?? []).map(({ key, value }) => [key, value]));
    const before = ctx.started;
    entry.begin?.(engine, options);
    entry.play?.(engine, options);
    for (let i = 0; i < 3; i++) { entry.tick?.(engine, options); ctx.currentTime += 1; }
    assert.ok(ctx.started > before, `${entry.name} starts nothing`);
    entry.end?.(engine);
    ctx.currentTime += 30;
  }
});

test('the desk plays one sound at a time into a gain of its own, and Stop ends it', () => {
  const ctx = fakeContext();
  const engine = engineOn(ctx);
  const main = engine.masterGain;
  const desk = new SoundDesk(class { constructor() { return engine; } });
  const heard = [];
  engine.init = () => {};
  assert.ok(desk.play({ name: 'one', loop: true, begin: (e) => heard.push(e.masterGain), end: () => heard.push('end of one') }));
  assert.notEqual(heard[0], main, 'it plays into its own gain');
  assert.equal(engine.masterGain, main, 'and the true one is back afterwards');
  const bus = desk.current.bus;
  desk.play({ name: 'two', loop: true, play: () => heard.push('two') });
  assert.deepEqual(heard.slice(1), ['end of one', 'two']);
  assert.equal(bus.gain.target, 0);
  desk.stop();
  assert.equal(desk.current, null);
  clearInterval(desk.timer);
});
