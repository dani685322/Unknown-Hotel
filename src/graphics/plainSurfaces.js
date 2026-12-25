// Simple surfaces for weak computers: light only falls on things, nothing shines and nothing has a grain you can feel.
// Changes the shader of every MeshStandardMaterial at once, also of those that are made later.
import * as THREE from 'three';
import './darkLights.js'; // with full surfaces too: no sums for a lamp that adds nothing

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

const everySurface = {
  onBeforeCompile(shader) { if (plain) shader.fragmentShader = plainShader(shader.fragmentShader); },
  customProgramCacheKey: () => (plain ? 'plain' : 'full'),
};
Object.assign(THREE.MeshStandardMaterial.prototype, everySurface);
/** For materials that change more of their shader: what every surface does first, and the name that goes with it. */
export const surfaceShader = everySurface.onBeforeCompile;
export const surfaceKey = everySurface.customProgramCacheKey;

/** The glow of a surface takes on its own colour. A plain glow would lie over everything like grey dust. */
export const tintedGlow = (source) => source.replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\n\ttotalEmissiveRadiance *= diffuseColor.rgb;');

/** Gives one material a tinted glow, with simple surfaces as well as with full ones. All of these share their shaders. */
export function tintGlow(material) {
  material.onBeforeCompile = (shader) => { everySurface.onBeforeCompile(shader); shader.fragmentShader = tintedGlow(shader.fragmentShader); };
  material.customProgramCacheKey = () => `${everySurface.customProgramCacheKey()}-tinted`;
}

/** The renderer builds its shaders anew when the number of lights changes, which always happens together with this. */
export function setPlainSurfaces(on) { plain = Boolean(on); }
