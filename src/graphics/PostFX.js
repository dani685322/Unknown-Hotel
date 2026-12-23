// HD post-processing for the first-person hotel.
//
// Three.js r128 renders into off-screen targets as linear colour and does NOT apply the
// sRGB output conversion when a composer is active. The old pipeline therefore showed a
// much darker, muddier image in HD mode than in Fast mode. The final pass below applies
// the missing sRGB encoding together with the colour grade, vignette, film grain and
// fear/damage effects, and the composer renders into a multisampled target for clean edges.
import * as THREE from 'three';
import { EffectComposer } from 'three/examples/jsm/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/examples/jsm/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/examples/jsm/postprocessing/UnrealBloomPass.js';
import { ShaderPass } from 'three/examples/jsm/postprocessing/ShaderPass.js';

export const GradeShader = {
  uniforms: {
    tDiffuse: { value: null },
    uTime: { value: 0 },
    uVignette: { value: 0.55 },
    uGrain: { value: 0.045 },
    uAberration: { value: 0.0009 },
    uSaturation: { value: 1.0 },
    uDamage: { value: 0 },
    uFear: { value: 0 },
    uTint: { value: new THREE.Vector3(1.0, 1.0, 1.0) },
    uLift: { value: new THREE.Vector3(0.012, 0.006, 0.004) },
  },
  vertexShader: `
    varying vec2 vUv;
    void main() {
      vUv = uv;
      gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
    }
  `,
  fragmentShader: `
    uniform sampler2D tDiffuse;
    uniform float uTime;
    uniform float uVignette;
    uniform float uGrain;
    uniform float uAberration;
    uniform float uSaturation;
    uniform float uDamage;
    uniform float uFear;
    uniform vec3 uTint;
    uniform vec3 uLift;
    varying vec2 vUv;

    float hash(vec2 p) {
      vec3 p3 = fract(vec3(p.xyx) * 0.1031);
      p3 += dot(p3, p3.yzx + 33.33);
      return fract((p3.x + p3.y) * p3.z);
    }

    vec3 linearToSRGB(vec3 c) {
      c = clamp(c, 0.0, 1.0);
      return mix(c * 12.92, 1.055 * pow(c, vec3(1.0 / 2.4)) - 0.055, step(vec3(0.0031308), c));
    }

    void main() {
      vec2 centered = vUv - 0.5;
      float radial = dot(centered, centered);

      // Radial chromatic aberration grows with fear and damage.
      float ab = uAberration * (1.0 + uFear * 3.0 + uDamage * 5.0) * (0.35 + radial * 3.2);
      vec2 dir = centered * ab;
      vec3 col;
      col.r = texture2D(tDiffuse, vUv + dir).r;
      col.g = texture2D(tDiffuse, vUv).g;
      col.b = texture2D(tDiffuse, vUv - dir).b;

      // Warm shadows lift keeps the dark corridors readable instead of crushing to black.
      col += uLift * (1.0 - clamp(dot(col, vec3(0.2126, 0.7152, 0.0722)) * 3.0, 0.0, 1.0));
      col *= uTint;

      // Saturation: low health and fear drain colour, damage flashes push red.
      float luma = dot(col, vec3(0.2126, 0.7152, 0.0722));
      col = mix(vec3(luma), col, uSaturation);
      // What the lamps reach turns candle-warm, the dim places keep a little of the night, so it is not all one orange.
      col *= mix(vec3(0.93, 0.99, 1.09), vec3(1.035, 1.0, 0.945), smoothstep(0.01, 0.28, luma));
      col = mix(col, vec3(col.r * 1.5 + 0.05, col.g * 0.35, col.b * 0.3), uDamage * 0.55);

      // Gentle filmic contrast curve around mid grey (applied in linear space).
      col = mix(col, col * col * (3.0 - 2.0 * min(col, vec3(1.0))), 0.22);

      // Vignette (pulses slightly with fear).
      float vig = smoothstep(0.1, 0.62 + (1.0 - uVignette) * 0.2, radial * (1.7 + uFear * 1.1));
      col *= 1.0 - vig * uVignette;

      vec3 srgb = linearToSRGB(col);

      // Animated film grain + 1/255 dither to break up banding in the dark gradients.
      float n = hash(vUv * vec2(1920.0, 1080.0) + fract(uTime * 7.31) * 313.7) - 0.5;
      float grainAmount = uGrain * (1.15 - luma * 0.9);
      srgb += n * grainAmount;
      srgb += (hash(gl_FragCoord.xy + uTime) - 0.5) / 255.0;

      gl_FragColor = vec4(srgb, 1.0);
    }
  `,
};

const samplesFor = (renderer) => Math.min(renderer.getPixelRatio() >= 1.4 ? 2 : 4, renderer.capabilities.maxSamples || 4);

function createRenderTarget(renderer, width, height) {
  const pixelRatio = renderer.getPixelRatio();
  const w = Math.max(1, Math.floor(width * pixelRatio));
  const h = Math.max(1, Math.floor(height * pixelRatio));
  const options = { minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, format: THREE.RGBAFormat };
  const gl2 = renderer.capabilities.isWebGL2;
  if (gl2 && typeof THREE.WebGLMultisampleRenderTarget === 'function') {
    const halfFloat = renderer.extensions.has('EXT_color_buffer_float') || renderer.extensions.has('EXT_color_buffer_half_float');
    try {
      const target = new THREE.WebGLMultisampleRenderTarget(w, h, {
        ...options,
        type: halfFloat ? THREE.HalfFloatType : THREE.UnsignedByteType,
      });
      target.samples = samplesFor(renderer);
      return target;
    } catch (error) {
      console.warn('Multisampled render target unavailable; using a plain target.', error);
    }
  }
  return new THREE.WebGLRenderTarget(w, h, options);
}

export class PostFX {
  constructor(renderer, scene, camera) {
    this.renderer = renderer;
    const size = renderer.getSize(new THREE.Vector2());
    this.composer = new EffectComposer(renderer, createRenderTarget(renderer, size.x, size.y));
    this.composer.addPass(new RenderPass(scene, camera));
    this.bloomPass = new UnrealBloomPass(new THREE.Vector2(size.x, size.y), 0.3, 0.7, 0.82);
    // The bloom is all soft edges: on a dense screen it is worked out as if the screen were not, which also keeps its
    // glow as wide as on an ordinary one. The composer hands every pass its size in device pixels.
    const resize = this.bloomPass.setSize.bind(this.bloomPass);
    this.bloomPass.setSize = (width, height) => {
      const dense = Math.max(1, renderer.getPixelRatio());
      resize(width / dense, height / dense);
    };
    this.composer.addPass(this.bloomPass);
    this.gradePass = new ShaderPass(GradeShader);
    this.composer.addPass(this.gradePass);
    // Given its own render target, the r128 composer mistakes device pixels for CSS pixels and would apply the
    // pixel ratio twice. Restate the size in CSS pixels before anything is drawn.
    this.composer.setSize(size.x, size.y);
    this.composer.setPixelRatio(renderer.getPixelRatio());
    this.uniforms = this.gradePass.uniforms;
    this.baseBloom = 0.3;
    this.damage = 0;
    this.fear = 0;
    this.saturation = 1;
  }

  setSize(width, height) {
    this.composer.setSize(width, height);
  }

  setPixelRatio(pixelRatio) {
    this.composer.setPixelRatio(pixelRatio);
  }

  /** @param {{dt:number, elapsed:number, hpFraction:number, fear:number, hurt:number}} state */
  update({ dt, elapsed, hpFraction, fear = 0, hurt = 0 }) {
    const smooth = 1 - Math.exp(-dt * 5);
    this.fear += (fear - this.fear) * smooth;
    this.damage += (hurt - this.damage) * (1 - Math.exp(-dt * 9));
    const lowHealth = 1 - Math.max(0, Math.min(1, hpFraction * 1.6));
    const targetSaturation = 0.97 - lowHealth * 0.55 - this.fear * 0.25;
    this.saturation += (targetSaturation - this.saturation) * smooth;
    this.uniforms.uTime.value = elapsed % 1000;
    this.uniforms.uFear.value = this.fear;
    this.uniforms.uDamage.value = Math.max(0, Math.min(1, this.damage));
    this.uniforms.uSaturation.value = this.saturation;
    this.uniforms.uVignette.value = 0.5 + lowHealth * 0.28 + this.fear * 0.12;
    const grading = this.grainEnabled !== false;
    this.uniforms.uGrain.value = grading ? 0.032 : 0; // lighter: the weave and the wood carry the fine detail now
    this.uniforms.uAberration.value = grading ? 0.0009 : 0;
  }

  /** Grain off also disables the heavy vignette/aberration flavour but keeps the sRGB conversion. */
  setGrainEnabled(enabled) {
    this.grainEnabled = Boolean(enabled);
  }

  setBloomStrength(strength) {
    this.baseBloom = strength;
    this.bloomPass.strength = strength;
    this.bloomPass.enabled = strength > 0; // switched off it must not cost anything either
  }

  render() {
    // Where the screen's dots are small, two samples a dot smooth an edge as well as four do on a coarse screen.
    const samples = samplesFor(this.renderer);
    for (const target of [this.composer.renderTarget1, this.composer.renderTarget2]) {
      if (target.samples === undefined || target.samples === samples) continue;
      target.samples = samples;
      target.dispose(); // built anew with the next use
    }
    this.composer.render();
  }

  dispose() {
    this.composer.renderTarget1?.dispose();
    this.composer.renderTarget2?.dispose();
    this.composer.passes.forEach((pass) => pass.dispose?.());
  }
}
