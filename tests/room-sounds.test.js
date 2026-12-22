import assert from 'node:assert/strict';
import test from 'node:test';
import { ROOM_SOUNDS, roomSoundMethods } from '../src/audio/roomSounds.js';
import { SPECIAL_ROOMS } from '../src/world/specialRooms.js';

/** An audio context that only counts what is asked of it. */
function silentContext() {
  const param = () => ({ value: 0, setValueAtTime() {}, exponentialRampToValueAtTime(value) { assert.ok(value > 0, 'an exponential ramp cannot reach zero'); }, setTargetAtTime() {}, linearRampToValueAtTime() {} });
  const node = (more = {}) => ({ connect(to) { return to; }, disconnect() {}, ...more });
  const ctx = { state: 'running', currentTime: 0, sampleRate: 8000, made: 0 };
  const source = (more) => { ctx.made++; return node({ start(at) { assert.ok(at >= ctx.currentTime - 1e-9 && Number.isFinite(at)); }, stop() {}, ...more }); };
  return Object.assign(ctx, {
    createOscillator: () => source({ frequency: param(), detune: param() }), createBufferSource: () => source({}), createGain: () => node({ gain: param() }),
    createBiquadFilter: () => node({ frequency: param(), Q: param() }), createStereoPanner: () => node({ pan: param() }),
    createBuffer: (_, length) => ({ getChannelData: () => new Float32Array(length) }),
  });
}

test('every big room has sounds of its own', () => {
  Object.keys(SPECIAL_ROOMS).forEach((kind) => assert.ok(ROOM_SOUNDS[kind]?.length >= 3, kind));
  Object.entries(ROOM_SOUNDS).forEach(([room, sounds]) => sounds.forEach(([play, low, high, level]) => assert.ok(typeof play === 'function' && low > 0 && high >= low && level > 0 && level <= 1.3, room)));
});

test('the sounds come at a calm pace, in every room, for minutes', () => {
  const { setTimeout: later } = globalThis;
  globalThis.setTimeout = () => 0; // the tidying up is not what is tested here
  try {
    for (const room of Object.keys(ROOM_SOUNDS)) {
      const ctx = silentContext();
      const sound = { ctx, masterGain: {}, ...roomSoundMethods };
      for (; ctx.currentTime < 120; ctx.currentTime += 1 / 30) sound.updateRoomSounds(room);
      assert.ok(ctx.made / 120 < 26, `${room}: ${(ctx.made / 120).toFixed(1)} notes a second`);
      if (ROOM_SOUNDS[room].length) assert.ok(ctx.made > 10, room);
    }
  } finally { globalThis.setTimeout = later; }
});
