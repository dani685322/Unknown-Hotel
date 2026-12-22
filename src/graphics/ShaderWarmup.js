// Builds every shader the hotel uses while the title screen is up, one small piece per frame,
// so nothing has to be built in the middle of a run.
import * as THREE from 'three';

export class ShaderWarmup {
  /** `samples` returns objects that together use every kind of material in the game. */
  constructor(renderer, scene, camera, samples) {
    this.renderer = renderer;
    this.scene = scene;
    this.camera = camera;
    this.samples = samples;
    this.pinned = 0;
    this.queue = null;
    this.current = null;
  }

  get done() {
    return this.queue !== null && !this.queue.length && !this.current;
  }

  /** Start again after a setting that changes every shader (shadows, or post-processing on and off). */
  restart() {
    this.clear();
    this.queue = null;
    this.pinned = 0;
  }

  clear() {
    if (this.current) this.scene.remove(this.current);
    this.current = null;
  }

  /** Call before drawing a frame: puts the next few samples in view, too small to see. */
  next(count = 1) {
    this.clear();
    if (!this.queue) {
      this.queue = this.samples();
      this.queue.forEach((object) => object.traverse((part) => { part.frustumCulled = false; part.visible = true; }));
    }
    const samples = this.queue.splice(0, count);
    if (!samples.length) return false;
    const holder = new THREE.Group();
    holder.add(...samples);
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
