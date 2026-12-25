// A lamp that adds nothing to a point is passed over there: the lantern or torch that is not lit, the moon indoors,
// a lamp at rest or out of reach. Three.js r128 does all the sums for each of them all the same. The picture stays.
import * as THREE from 'three';

const CALL = 'RE_Direct( directLight, geometry, material, reflectedLight );';

// Two tests in each light loop. `directLight.visible` would not do for the second: the dark moon counts as visible.
THREE.ShaderChunk.lights_fragment_begin = THREE.ShaderChunk.lights_fragment_begin
  // A dark lamp: not even its direction is worked out.
  .replace(/(point|spot|directional)Light = \1Lights\[ i \];/g, '$& if ( $1Light.color != vec3( 0.0 ) ) {')
  // A lamp that does not reach this point, or a torch that looks elsewhere.
  .split(CALL).join(`if ( directLight.color != vec3( 0.0 ) ) ${CALL} }`);
