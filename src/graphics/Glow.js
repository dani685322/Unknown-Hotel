// Cheap fake lighting: additive halo sprites and soft light shafts. They add the
// feeling of light without adding real scene lights (each real light costs every fragment).
import * as THREE from 'three';

let haloTexture = null;
let shaftTexture = null;

function getHaloTexture() {
  if (haloTexture) return haloTexture;
  const size = 128;
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = size;
  const ctx = canvas.getContext('2d');
  const gradient = ctx.createRadialGradient(size / 2, size / 2, 0, size / 2, size / 2, size / 2);
  gradient.addColorStop(0, 'rgba(255,255,255,1)');
  gradient.addColorStop(0.12, 'rgba(255,255,255,0.75)');
  gradient.addColorStop(0.35, 'rgba(255,255,255,0.22)');
  gradient.addColorStop(0.7, 'rgba(255,255,255,0.05)');
  gradient.addColorStop(1, 'rgba(255,255,255,0)');
  ctx.fillStyle = gradient;
  ctx.fillRect(0, 0, size, size);
  haloTexture = new THREE.CanvasTexture(canvas);
  return haloTexture;
}

function getShaftTexture() {
  if (shaftTexture) return shaftTexture;
  const canvas = document.createElement('canvas');
  canvas.width = 8;
  canvas.height = 128;
  const ctx = canvas.getContext('2d');
  // v = 0 at the bottom of the cone (floor), v = 1 at the lamp: bright near the source, fading out.
  const gradient = ctx.createLinearGradient(0, 128, 0, 0);
  gradient.addColorStop(0, 'rgba(255,255,255,0)');
  gradient.addColorStop(0.55, 'rgba(255,255,255,0.18)');
  gradient.addColorStop(1, 'rgba(255,255,255,0.7)');
  ctx.fillStyle = gradient;
  ctx.fillRect(0, 0, 8, 128);
  shaftTexture = new THREE.CanvasTexture(canvas);
  return shaftTexture;
}

/** Additive billboard halo. Shares one texture; the material is per-sprite so tint/opacity can differ. */
export function createHalo(color = 0xffc66b, size = 1.2, opacity = 0.55) {
  const material = new THREE.SpriteMaterial({
    map: getHaloTexture(),
    color,
    transparent: true,
    opacity,
    blending: THREE.AdditiveBlending,
    depthWrite: false,
    fog: false,
  });
  const sprite = new THREE.Sprite(material);
  sprite.scale.set(size, size, 1);
  sprite.userData.baseOpacity = opacity;
  sprite.userData.isGlow = true;
  return sprite;
}

/** Soft open cone of light that widens toward the floor. Group origin is at the lamp. */
export function createLightShaft(color = 0xffb85c, height = 3.4, radius = 1.5, opacity = 0.075) {
  const geometry = new THREE.ConeGeometry(radius, height, 24, 1, true);
  geometry.translate(0, -height / 2, 0); // apex at the lamp (y = 0), base on the floor (y = -height)
  // Fresnel-style falloff keeps the cone's silhouette soft instead of showing a hard edge.
  const material = new THREE.ShaderMaterial({
    uniforms: {
      uColor: { value: new THREE.Color(color) },
      uOpacity: { value: opacity },
      uMap: { value: getShaftTexture() },
    },
    vertexShader: `
      varying vec3 vNormal;
      varying vec3 vView;
      varying vec2 vUv;
      void main() {
        vUv = uv;
        vec4 mv = modelViewMatrix * vec4(position, 1.0);
        vNormal = normalize(normalMatrix * normal);
        vView = normalize(-mv.xyz);
        gl_Position = projectionMatrix * mv;
      }
    `,
    fragmentShader: `
      uniform vec3 uColor;
      uniform float uOpacity;
      uniform sampler2D uMap;
      varying vec3 vNormal;
      varying vec3 vView;
      varying vec2 vUv;
      void main() {
        float facing = abs(dot(normalize(vNormal), normalize(vView)));
        float soft = pow(facing, 2.2);
        float along = texture2D(uMap, vUv).a;
        gl_FragColor = vec4(uColor, uOpacity * soft * along * 2.2);
      }
    `,
    transparent: true,
    blending: THREE.AdditiveBlending,
    depthWrite: false,
    side: THREE.DoubleSide,
  });
  // Mirror the MeshBasicMaterial `opacity` property so flicker code can drive it.
  Object.defineProperty(material, 'opacity', {
    get: () => material.uniforms.uOpacity.value,
    set: (value) => { material.uniforms.uOpacity.value = value; },
  });
  const mesh = new THREE.Mesh(geometry, material);
  mesh.position.y = 0;
  mesh.userData.baseOpacity = opacity;
  mesh.userData.isGlow = true;
  mesh.renderOrder = 2;
  return mesh;
}
