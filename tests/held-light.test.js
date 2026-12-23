import assert from 'node:assert/strict';
import test from 'node:test';
import * as THREE from 'three';
import { setPlainSurfaces, tintGlow, tintedGlow } from '../src/graphics/plainSurfaces.js';

const source = THREE.ShaderLib.standard.fragmentShader;
const compiled = (material) => { const shader = { fragmentShader: source }; material.onBeforeCompile(shader); return shader.fragmentShader; };

test('the light of the hand takes on the colour of the thing, with full and with simple surfaces', () => {
  assert.notEqual(tintedGlow(source), source, 'the place in the shader is still there');
  const held = new THREE.MeshStandardMaterial();
  const other = new THREE.MeshStandardMaterial();
  tintGlow(held);
  for (const plain of [false, true]) {
    setPlainSurfaces(plain);
    assert.ok(compiled(held).includes('totalEmissiveRadiance *= diffuseColor.rgb'));
    assert.ok(!compiled(other).includes('totalEmissiveRadiance *= diffuseColor.rgb'), 'nothing else changes');
    assert.equal(compiled(held).includes('RE_Direct_Plain'), plain);
    assert.notEqual(held.customProgramCacheKey(), other.customProgramCacheKey(), 'a shader of its own, not the one of everything else');
  }
  setPlainSurfaces(false);
});

test('all things in the hand share their shaders', () => {
  const [one, two] = [new THREE.MeshStandardMaterial(), new THREE.MeshStandardMaterial()];
  [one, two].forEach(tintGlow);
  assert.equal(one.customProgramCacheKey(), two.customProgramCacheKey());
});
