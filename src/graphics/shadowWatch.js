// A shadow map stays right for as long as neither its lamp nor anything that casts a shadow has moved. Drawing it
// anew every frame (six views for a hanging lamp) was most of the work of a whole frame, so it is only done when the
// old one would be wrong. Watches one light and asks three.js for a new map through shadow.needsUpdate.

/** Frames between two maps: while something moves, while something only stirs, and when all is still (just in case). */
const MOVING = 2;
const STIRRING = 8;
const STILL = 120;
/** Metres a caster may be away from where the map shows it. */
const FAR_OFF = 0.04;
const HAIR = 0.002;
/** Metres a lamp or its aim may move and still only count as stirring (a torch in a hand that breathes). */
const NUDGE = 0.02;
/** A lamp that is suddenly somewhere else gets its map at once. */
const JUMP = 0.5;

/** Where a mesh stands and how it is turned: the parts of its world matrix that change when it moves. */
const PARTS = [12, 13, 14, 0, 1, 2, 5, 6, 10];

export class ShadowWatch {
  constructor(light) {
    this.light = light;
    this.drawn = new WeakMap(); // mesh → how it stood when the map was last drawn
    this.lamp = [0, 0, 0, 0, 0, 0, 0];
    this.now = [0, 0, 0, 0, 0, 0, 0];
    this.near = [];
    this.count = 0;
    this.sum = 0;
    this.waited = Infinity; // nothing drawn yet
  }

  /** Can it cast onto anything the lamp reaches? Instanced meshes stand all over their room, so they always may. */
  reaches(mesh, reach) {
    const ball = mesh.geometry.boundingSphere;
    if (!ball || mesh.isInstancedMesh) return true;
    const e = mesh.matrixWorld.elements;
    const { x, y, z } = ball.center;
    const dx = e[0] * x + e[4] * y + e[8] * z + e[12] - this.now[0];
    const dy = e[1] * x + e[5] * y + e[9] * z + e[13] - this.now[1];
    const dz = e[2] * x + e[6] * y + e[10] * z + e[14] - this.now[2];
    const far = reach + ball.radius * 2 + 1;
    return dx * dx + dy * dy + dz * dz < far * far;
  }

  /** How far a mesh is from where the map shows it, in metres. */
  drift(mesh) {
    const was = this.drawn.get(mesh);
    if (!was) return Infinity;
    const e = mesh.matrixWorld.elements;
    let shift = 0;
    for (let i = 0; i < 3; i++) shift = Math.max(shift, Math.abs(e[PARTS[i]] - was[i]));
    let turn = 0;
    for (let i = 3; i < PARTS.length; i++) turn = Math.max(turn, Math.abs(e[PARTS[i]] - was[i]));
    if (mesh.isInstancedMesh && mesh.instanceMatrix.version !== was[PARTS.length]) return Infinity;
    return Math.max(shift, turn * (mesh.geometry.boundingSphere?.radius ?? 1));
  }

  remember(mesh) {
    let was = this.drawn.get(mesh);
    if (!was) this.drawn.set(mesh, was = new Array(PARTS.length + 1));
    const e = mesh.matrixWorld.elements;
    for (let i = 0; i < PARTS.length; i++) was[i] = e[PARTS[i]];
    was[PARTS.length] = mesh.isInstancedMesh ? mesh.instanceMatrix.version : 0;
  }

  /** Once a frame, before drawing. `casters` are the meshes in sight that cast shadows. */
  update(casters) {
    const { light, now, lamp, near } = this;
    light.shadow.autoUpdate = false;
    if (!(light.intensity > 0)) { this.waited = Infinity; return; } // whatever moves in the dark, it gets a fresh map when lit
    const aim = light.target?.position ?? light.position;
    now[0] = light.position.x; now[1] = light.position.y; now[2] = light.position.z;
    now[3] = aim.x; now[4] = aim.y; now[5] = aim.z;
    now[6] = light.distance;
    let moved = 0; // the lamp, its aim and its reach
    for (let i = 0; i < now.length; i++) moved = Math.max(moved, Math.abs(now[i] - lamp[i]));
    const jumped = Math.max(Math.abs(now[0] - lamp[0]), Math.abs(now[1] - lamp[1]), Math.abs(now[2] - lamp[2])) > JUMP;

    const reach = light.distance || Infinity;
    near.length = 0;
    let sum = 0;
    let drift = 0;
    for (let i = 0; i < casters.length; i++) {
      const mesh = casters[i];
      if (!this.reaches(mesh, reach)) continue;
      near.push(mesh);
      sum += mesh.id;
      if (drift <= FAR_OFF) drift = Math.max(drift, this.drift(mesh));
    }

    this.waited += 1;
    const changed = moved > NUDGE || drift > FAR_OFF || sum !== this.sum || near.length !== this.count;
    const due = jumped ? 0 : changed ? MOVING : moved > HAIR || drift > HAIR ? STIRRING : STILL;
    if (this.waited < due) return;
    light.shadow.needsUpdate = true;
    this.waited = 0;
    this.sum = sum;
    this.count = near.length;
    for (let i = 0; i < now.length; i++) lamp[i] = now[i];
    for (let i = 0; i < near.length; i++) this.remember(near[i]);
  }
}
