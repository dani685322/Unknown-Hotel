// Builds every shader the hotel uses while the title screen is up, and hands the graphics card every shape and picture,
// a few meshes per frame, so nothing has to be built or sent in the middle of a run.
import * as THREE from 'three';

/**
 * How fast to go: the meshes of one frame at most, and how many frames lie between two that may need a new shader,
 * which is what a weak computer feels. On the title screen as fast as it can, in a run without getting in the way,
 * and seldom while the models are still loading, so that they do not have to wait.
 */
const PACES = { title: { meshes: 48, shaderEvery: 1 }, playing: { meshes: 12, shaderEvery: 3 }, loading: { meshes: 12, shaderEvery: 6 } };
/** How much of new shapes one frame takes to the graphics card, in bytes. */
const SHAPES = 1.5e6;

const isDrawn = (part) => part.isMesh || part.isPoints || part.isLine || part.isSprite;
/** What three.js r128 builds another shader for, as far as the game's materials differ. */
const shaderOf = (part, material, shadows) => [
  material.type, part.type, part.isInstancedMesh, Boolean(part.instanceColor), shadows && part.castShadow,
  material.side, material.vertexColors && part.geometry.attributes.color?.itemSize, material.flatShading, material.fog, material.toneMapped, material.morphTargets, material.sizeAttenuation, material.alphaTest,
  ...['map', 'bumpMap', 'normalMap', 'emissiveMap', 'alphaMap', 'envMap'].map((name) => material[name]?.encoding), // whether there is one, and in what colours
  material.customProgramCacheKey(), material.vertexShader, material.fragmentShader,
].join();
const bytesOf = ({ attributes, index }) => [...Object.values(attributes), index].reduce((sum, one) => sum + ((one?.data ?? one)?.array.byteLength ?? 0), 0);

export class ShaderWarmup {
  /** `samples` returns objects that together use every kind of material in the game. */
  constructor(renderer, scene, camera, samples) {
    this.renderer = renderer;
    this.scene = scene;
    this.camera = camera;
    this.samples = samples;
    this.pinned = 0;
    this.firsts = null; // one mesh for every shader, once the samples have been sorted
    this.others = null; // the other meshes, which need no shader of their own
    this.current = null;
  }

  get done() {
    return this.firsts !== null && !this.firsts.length && !this.others.length && !this.current;
  }

  /** Start again after a setting that changes every shader (shadows, or post-processing on and off). */
  restart() {
    this.clear();
    this.firsts = null;
    this.pinned = 0;
  }

  clear() {
    if (this.current) this.scene.remove(this.current);
    this.current = null;
  }

  /** Takes the samples apart. A shape in a material it has been seen in already is left out. */
  sort() {
    const { enabled } = this.renderer.shadowMap;
    const seen = new Set();
    const shaders = new Map(); // shader → the meshes that are drawn with it
    this.samples().forEach((sample) => sample.traverse((part) => {
      part.frustumCulled = false;
      part.visible = true;
      if (!isDrawn(part)) return;
      const materials = [part.material].flat();
      const same = [part.geometry.uuid, ...materials.map((material) => material.uuid), part.isInstancedMesh, Boolean(part.instanceColor), part.castShadow].join();
      if (seen.has(same)) return;
      seen.add(same);
      const shader = materials.map((material) => shaderOf(part, material, enabled)).join('|');
      if (shaders.has(shader)) shaders.get(shader).push(part); else shaders.set(shader, [part]);
    }));
    this.firsts = [...shaders.values()].map((list) => list[0]);
    this.others = [...shaders.values()].flatMap((list, group) => list.slice(1).map((part) => ({ part, group })));
    this.started = 0; // how many of the shaders have been drawn
    this.wait = 0;
  }

  /** Call before drawing a frame: puts the next meshes in view, too small to see. */
  next(pace = 'title') {
    this.clear();
    if (!this.firsts) this.sort();
    const { meshes, shaderEvery } = PACES[pace];
    const batch = [];
    let bytes = 0;
    const take = (part) => { bytes += bytesOf(part.geometry); batch.push(part); };
    this.wait -= 1;
    if (this.wait <= 0 && this.firsts.length) {
      take(this.firsts.shift());
      this.started += 1;
      this.wait = shaderEvery;
    }
    // Then meshes whose shader is there already, as many as the frame can take. They keep their shadows too: left out,
    // the first room with such a shape had a hitch of about 140 ms at 4x throttle.
    while (batch.length < meshes && bytes < SHAPES && this.others[0]?.group < this.started) {
      const { part } = this.others.shift();
      take(part);
    }
    if (!batch.length) return false;
    const holder = new THREE.Group();
    holder.add(...batch);
    holder.scale.setScalar(0.00002); // even a whole hall is thinner than a pixel
    holder.position.set(0, 0, -1).applyMatrix4(this.camera.matrixWorld);
    this.scene.add(holder);
    this.current = holder;
    return true;
  }

  /**
   * Call after drawing a frame. Three.js throws a shader away when the last material using it is disposed, which
   * happens at every door, and then builds the same one again for the next room. Counting one extra user keeps it.
   */
  keep() {
    const { programs } = this.renderer.info;
    if (!programs || programs.length === this.pinned) return;
    programs.forEach((program) => {
      if (program.keptForHotel) return;
      program.keptForHotel = true;
      program.usedTimes += 1;
    });
    this.pinned = programs.length;
  }
}
