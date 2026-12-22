// Simple surfaces for weak computers: light only falls on things, nothing shines and nothing has a grain you can feel.
// Changes the shader of every MeshStandardMaterial at once, also of those that are made later.
import * as THREE from 'three';

let plain = false;

/** What the full shader calls for every lamp, without highlights. Metal keeps some of its colour, or it would turn black. */
const PLAIN_LIGHT = `
struct PhysicalMaterial { vec3 diffuseColor; float specularRoughness; vec3 specularColor; };
void RE_Direct_Plain( const in IncidentLight directLight, const in GeometricContext geometry, const in PhysicalMaterial material, inout ReflectedLight reflectedLight ) {
	reflectedLight.directDiffuse += saturate( dot( geometry.normal, directLight.direction ) ) * directLight.color * material.diffuseColor;
}
void RE_IndirectDiffuse_Plain( const in vec3 irradiance, const in GeometricContext geometry, const in PhysicalMaterial material, inout ReflectedLight reflectedLight ) {
	reflectedLight.indirectDiffuse += irradiance * RECIPROCAL_PI * material.diffuseColor;
}
#define RE_Direct RE_Direct_Plain
#define RE_IndirectDiffuse RE_IndirectDiffuse_Plain
`;
const PLAIN_MATERIAL = `
PhysicalMaterial material;
material.diffuseColor = diffuseColor.rgb * ( 1.0 - 0.45 * metalnessFactor );
`;
const without = ['roughnessmap_pars_fragment', 'roughnessmap_fragment', 'normal_fragment_maps', 'aomap_fragment'];

/** The plain version of a fragment shader; everything else about it stays. */
export function plainShader(source) {
  let text = source
    .replace('#include <lights_physical_pars_fragment>', PLAIN_LIGHT)
    .replace('#include <lights_physical_fragment>', PLAIN_MATERIAL);
  for (const chunk of without) text = text.replace(`#include <${chunk}>`, '');
  return text;
}

Object.assign(THREE.MeshStandardMaterial.prototype, {
  onBeforeCompile(shader) { if (plain) shader.fragmentShader = plainShader(shader.fragmentShader); },
  customProgramCacheKey: () => (plain ? 'plain' : 'full'),
});

/** The renderer builds its shaders anew when the number of lights changes, which always happens together with this. */
export function setPlainSurfaces(on) { plain = Boolean(on); }
