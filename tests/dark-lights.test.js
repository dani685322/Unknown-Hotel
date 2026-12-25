import assert from 'node:assert/strict';
import test from 'node:test';
import * as THREE from 'three';
import '../src/graphics/plainSurfaces.js'; // the game comes to the patch through here

const count = (text, part) => text.split(part).length - 1;

test('every light loop passes over a lamp that adds nothing', () => {
  const chunk = THREE.ShaderChunk.lights_fragment_begin;
  for (const kind of ['point', 'spot', 'directional']) {
    assert.ok(chunk.includes(`${kind}Light = ${kind}Lights[ i ]; if ( ${kind}Light.color != vec3( 0.0 ) ) {`), `${kind}: the dark lamp`);
  }
  assert.equal(count(chunk, 'if ( directLight.color != vec3( 0.0 ) ) RE_Direct('), 3, 'the lamp out of reach, in all three');
  assert.equal(count(chunk, 'RE_Direct('), 3, 'no call is left without its test');
  assert.equal(count(chunk, '{'), count(chunk, '}'), 'what is opened is closed again');
});
