// Gives sculpted wood a fine grain. The models carry only colours at their corners, so a large flat side would look like plastic.
// Only on 'medium' and 'high'; weaker presets keep the shader they had.
import * as THREE from 'three';

const SIDE = 256;
/** Metres. Smaller parts, such as books, knobs and the ends of boards, stay smooth. */
const SHORTEST = 0.42;
let picture = null;
let wanted = true;

/** Takes effect when the shaders are next built, which happens together with the number of lights. */
export function setWoodGrain(on) { wanted = Boolean(on); }

/** Streaks that run upwards and repeat without a seam: red holds fine pores, green the broad figure of the wood. */
function grainPicture() {
  if (picture) return picture;
  const data = new Uint8Array(SIDE * SIDE * 4);
  let seed = 7;
  const random = () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647; };
  const field = (wide, high) => {
    const spots = Float32Array.from({ length: wide * high }, random);
    const at = (x, y) => spots[(y % high) * wide + (x % wide)];
    const smooth = (t) => t * t * (3 - 2 * t);
    return (u, v) => {
      const x = u * wide, y = v * high, i = Math.floor(x), j = Math.floor(y), a = smooth(x - i), b = smooth(y - j);
      return (at(i, j) * (1 - a) + at(i + 1, j) * a) * (1 - b) + (at(i, j + 1) * (1 - a) + at(i + 1, j + 1) * a) * b;
    };
  };
  const hair = field(128, 5), pores = field(200, 34), wave = field(6, 3), bands = field(26, 2);
  for (let y = 0; y < SIDE; y++) for (let x = 0; x < SIDE; x++) {
    const u = x / SIDE, v = y / SIDE, drift = (wave(u, v) - 0.5) * 0.09, i = (y * SIDE + x) * 4;
    const across = (u + drift + 1) % 1;
    const pore = pores(across, v);
    data[i] = 255 * Math.min(1, Math.max(0, 0.62 * hair(across, v) + 0.38 * (pore > 0.72 ? 0 : 0.8) + 0.06));
    data[i + 1] = 255 * bands(across, v);
    data[i + 3] = 255;
  }
  picture = new THREE.DataTexture(data, SIDE, SIDE, THREE.RGBAFormat);
  picture.wrapS = picture.wrapT = THREE.RepeatWrapping;
  picture.magFilter = THREE.LinearFilter;
  picture.minFilter = THREE.LinearMipmapLinearFilter;
  picture.generateMipmaps = true;
  picture.anisotropy = 4;
  picture.needsUpdate = true;
  return picture;
}

const VERTEX = `#include <begin_vertex>
	vGrainAt = position;
	vGrainSide = abs( normal );
	vGrainBoard = grainBoard.xy;
	#ifdef USE_INSTANCING
		vGrainAt += instanceMatrix[ 3 ].xyz * 0.37;
	#endif`;
// Cloth, paper and carpets share the material with the wood: only orange-brown colours get a grain.
const FRAGMENT = `#include <color_fragment>
	if ( vGrainBoard.y > 0.5 ) {
		vec2 along = vGrainBoard.x < 0.5 ? vec2( vGrainSide.y > vGrainSide.z ? vGrainAt.z : vGrainAt.y, vGrainAt.x )
			: vGrainBoard.x < 1.5 ? vec2( vGrainSide.x > vGrainSide.z ? vGrainAt.z : vGrainAt.x, vGrainAt.y )
			: vec2( vGrainSide.x > vGrainSide.y ? vGrainAt.y : vGrainAt.x, vGrainAt.z );
		float strong = max( diffuseColor.r, 0.0001 );
		float green = diffuseColor.g / strong, blue = diffuseColor.b / strong;
		float wood = smoothstep( 0.16, 0.26, green ) * ( 1.0 - smoothstep( 0.5, 0.6, green ) ) * ( 1.0 - smoothstep( 0.42, 0.6, blue ) ) * smoothstep( 0.02, 0.1, green - blue );
		float pores = texture2D( grainPicture, along * vec2( 2.6, 0.55 ) ).r;
		float figure = texture2D( grainPicture, along * vec2( 0.9, 0.17 ) + 0.31 ).g;
		diffuseColor.rgb *= 1.0 + wood * ( ( pores - 0.5 ) * 0.62 + ( figure - 0.5 ) * 0.5 );
	}`;
const PARS = 'varying vec2 vGrainBoard;\nvarying vec3 vGrainAt;\nvarying vec3 vGrainSide;\n';

/**
 * Boards are islands in the mesh, because colour or shading breaks at their edges. Each vertex learns the longest
 * direction of its island (0, 1 or 2 for x, y or z) and whether the island is long enough to show a grain.
 * `scale` turns the geometry's own measure into metres.
 */
export function findGrain(geometry, scale = 1) {
  if (geometry.attributes.grainBoard) return geometry;
  const { position } = geometry.attributes;
  const index = geometry.index?.array;
  const parent = new Int32Array(position.count);
  for (let i = 0; i < parent.length; i++) parent[i] = i;
  const root = (i) => { while (parent[i] !== i) { parent[i] = parent[parent[i]]; i = parent[i]; } return i; };
  const corners = index?.length ?? position.count;
  for (let i = 0; i < corners; i += 3) {
    const a = root(index ? index[i] : i);
    parent[root(index ? index[i + 1] : i + 1)] = a;
    parent[root(index ? index[i + 2] : i + 2)] = a;
  }
  const box = new Float32Array(position.count * 6).fill(Infinity); // lowest x y z, then the highest ones turned round
  for (let i = 0; i < position.count; i++) {
    const from = root(i) * 6;
    const p = [position.getX(i), position.getY(i), position.getZ(i)];
    for (let k = 0; k < 3; k++) {
      if (p[k] < box[from + k]) box[from + k] = p[k];
      if (-p[k] < box[from + 3 + k]) box[from + 3 + k] = -p[k];
    }
  }
  const values = new Uint8Array(position.count * 4); // four to a vertex: graphics cards like it so
  for (let i = 0; i < position.count; i++) {
    const from = root(i) * 6;
    const x = -box[from + 3] - box[from], y = -box[from + 4] - box[from + 1], z = -box[from + 5] - box[from + 2];
    values[i * 4] = y * 1.05 >= Math.max(x, z) ? 1 : x >= z ? 0 : 2; // what is as wide as it is high grows upwards
    values[i * 4 + 1] = Math.max(x, y, z) * scale >= SHORTEST ? 1 : 0;
  }
  geometry.setAttribute('grainBoard', new THREE.BufferAttribute(values, 4));
  return geometry;
}

const WOODS = new Set(['wood', 'darkwood', 'walnut']);
export const hasGrain = (material) => WOODS.has(material.name);

export function addGrain(material) {
  const standard = THREE.MeshStandardMaterial.prototype; // graphics/plainSurfaces.js has its say there
  const shows = () => wanted && standard.customProgramCacheKey.call(material) !== 'plain';
  material.onBeforeCompile = (shader) => {
    standard.onBeforeCompile.call(material, shader);
    if (!shows()) return;
    shader.uniforms.grainPicture = { value: grainPicture() };
    shader.vertexShader = `attribute vec4 grainBoard;\n${PARS}${shader.vertexShader.replace('#include <begin_vertex>', VERTEX)}`;
    shader.fragmentShader = `uniform sampler2D grainPicture;\n${PARS}${shader.fragmentShader.replace('#include <color_fragment>', FRAGMENT)}`;
  };
  material.customProgramCacheKey = () => `${standard.customProgramCacheKey.call(material)}${shows() ? '-grain' : ''}`;
}
