// Soft, depth-faded floating motes. Replaces the old square PointsMaterial dust,
// whose near-camera particles ballooned into large grey squares.
import * as THREE from 'three';

const vertexShader = `
  attribute float aPhase;
  attribute float aScale;
  uniform float uSize;
  uniform float uTime;
  uniform float uPixelScale;
  uniform vec2 uLimits;
  varying float vAlpha;
  void main() {
    vec4 mv = modelViewMatrix * vec4(position, 1.0);
    float dist = -mv.z;
    float twinkle = 0.55 + 0.45 * sin(uTime * 1.6 + aPhase * 6.2831);
    // Fade out right in front of the lens and far away; clamp the on-screen size.
    float near = smoothstep(0.35, 1.6, dist);
    float far = 1.0 - smoothstep(10.0, 19.0, dist);
    vAlpha = twinkle * near * far;
    gl_PointSize = clamp(uSize * aScale * uPixelScale / max(dist, 0.001), uLimits.x, uLimits.y);
    gl_Position = projectionMatrix * mv;
  }
`;

const fragmentShader = `
  uniform vec3 uColor;
  uniform float uOpacity;
  varying float vAlpha;
  void main() {
    vec2 p = gl_PointCoord - 0.5;
    float d = length(p) * 2.0;
    float soft = smoothstep(1.0, 0.0, d);
    gl_FragColor = vec4(uColor, soft * soft * vAlpha * uOpacity);
    if (gl_FragColor.a < 0.003) discard;
  }
`;

export function createDustField(count = 260) {
  const positions = new Float32Array(count * 3);
  const phases = new Float32Array(count);
  const scales = new Float32Array(count);
  for (let i = 0; i < count; i++) {
    positions[i * 3] = (Math.random() - 0.5) * 18;
    positions[i * 3 + 1] = Math.random() * 4.5;
    positions[i * 3 + 2] = (Math.random() - 0.5) * 26;
    phases[i] = Math.random();
    scales[i] = 0.55 + Math.random() * 0.9;
  }
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.BufferAttribute(positions, 3));
  geometry.setAttribute('aPhase', new THREE.BufferAttribute(phases, 1));
  geometry.setAttribute('aScale', new THREE.BufferAttribute(scales, 1));

  const material = new THREE.ShaderMaterial({
    uniforms: {
      uColor: { value: new THREE.Color(0xffd89e) },
      uSize: { value: 0.055 },
      uOpacity: { value: 0.75 },
      uTime: { value: 0 },
      uPixelScale: { value: 500 },
      uLimits: { value: new THREE.Vector2(1.6, 9) },
    },
    vertexShader,
    fragmentShader,
    transparent: true,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
  });
  // Keep the PointsMaterial-style API the room builder already uses (material.color / material.size).
  Object.defineProperty(material, 'color', { get: () => material.uniforms.uColor.value });
  Object.defineProperty(material, 'size', {
    get: () => material.uniforms.uSize.value,
    set: (value) => { material.uniforms.uSize.value = value; },
  });

  const points = new THREE.Points(geometry, material);
  points.frustumCulled = false;
  return points;
}

export function updateDustField(points, elapsed, renderer, camera) {
  const uniforms = points.material.uniforms;
  uniforms.uTime.value = elapsed;
  // gl_PointSize is in device pixels: convert world size to pixels using the canvas height and FOV.
  const height = renderer.domElement.height;
  uniforms.uPixelScale.value = height / (2 * Math.tan(THREE.MathUtils.degToRad(camera.fov) / 2));
  const scale = height / 720;
  uniforms.uLimits.value.set(1.6 * scale, 9 * scale);
}
