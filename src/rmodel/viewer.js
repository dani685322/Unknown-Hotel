// The 3D view: one thing at a time, a whole file of the game, one piece of it, a room put together from its floor plan, or a thing made by code.
// What is no longer shown is thrown away, and nothing is drawn while nothing moves.
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { createHalo } from '../graphics/Glow.js';
import { createWater } from '../graphics/water.js';
import { addGrain, findGrain, hasGrain } from '../graphics/woodGrain.js';
import { readGltfJson } from './glb.js';
import { prettify } from './names.js';

/** Lamps that the game relights (entities/monsterModels.js). */
const RELIT = { concierge: { 'glow-blue': [0.3, 0.6, 0.16], 'glow-soft': [0.05, 0.11, 0.03] } };
/** Backgrounds from the dark of a hallway to the paper of the register. */
const SHADES = ['#07120d', '#46564c', '#d8ceb8'].map((hex) => new THREE.Color(hex));
const UP = new THREE.Vector3(0, 1, 0);
/** How much of the view a thing may take up when it is first looked at. */
const FILL = 0.9;
const ASIDE = [0.55, 0.32, 1];
/** Pieces that would shut a room from above. They are left out until asked for. */
export const isCeiling = (piece) => /ceiling|roof|coffer|dome|truss|sky|^vault/.test(piece);
const materialsOf = (part) => [part.material].flat().filter(Boolean);

/** Most of the game's models are painted on their corners. Their middle colour, from a few hundred of them. */
const painted = new WeakMap();
function paintOf(geometry) {
  const colour = geometry.attributes.color;
  if (!colour) return null;
  if (!painted.has(geometry)) {
    const full = !colour.normalized ? 1 : colour.array instanceof Uint16Array ? 65535 : 255; // three.js r128 hands out the stored numbers
    const step = Math.max(1, Math.floor(colour.count / 300));
    const sum = [0, 0, 0];
    let count = 0;
    for (let i = 0; i < colour.count; i += step, count++) { sum[0] += colour.getX(i); sum[1] += colour.getY(i); sum[2] += colour.getZ(i); }
    painted.set(geometry, sum.map((value) => value / count / full));
  }
  return painted.get(geometry);
}

/** The glows and colours as the game shows them (props/hotelModels.js, entities/monsterModels.js). */
function dress(scene, { folder, creature }) {
  const room = folder === 'rooms';
  const seen = new Set();
  scene.updateMatrixWorld(true);
  scene.traverse((part) => {
    if (!part.isMesh) return;
    const { material } = part;
    if (room && hasGrain(material)) findGrain(part.geometry, part.matrixWorld.getMaxScaleOnAxis());
    if (seen.has(material)) return;
    seen.add(material);
    if (material.name.startsWith('glow') && material.emissive) material.emissiveIntensity = room ? 2.2 : creature === 'eyes' ? 1.4 : 2.4;
    if (material.name === 'glow-guide') { material.color.setRGB(1, 0.46, 0.1); material.emissive.setRGB(1, 0.46, 0.1); }
    if (room && /^glow-(chill|petrol)/.test(material.name)) for (const light of [material.color, material.emissive]) light.setRGB(light.b * 0.75, light.g, light.r);
    const light = RELIT[creature]?.[material.name];
    if (light) { material.emissive.setRGB(...light); material.color.setRGB(...light).multiplyScalar(0.4); }
    if (room && hasGrain(material)) addGrain(material);
  });
}

/** Geometries and materials of everything in `object`. Textures the game shares between many things stay. */
function release(object) {
  const geometries = new Set();
  const materials = new Set();
  object.traverse((part) => {
    if (part.isInstancedMesh) part.dispose?.();
    if (part.geometry && !part.isSprite) geometries.add(part.geometry); // every sprite shares one square
    materialsOf(part).forEach((material) => materials.add(material));
  });
  geometries.forEach((geometry) => geometry.dispose());
  materials.forEach((material) => material.dispose());
}

export class Viewer {
  constructor(stage) {
    this.stage = stage;
    this.renderer = new THREE.WebGLRenderer({ antialias: true });
    this.renderer.outputEncoding = THREE.sRGBEncoding;
    this.renderer.toneMapping = THREE.ACESFilmicToneMapping;
    this.renderer.setPixelRatio(Math.min(1.5, window.devicePixelRatio || 1));
    this.canvas = this.renderer.domElement;
    this.canvas.className = 'view3d';
    this.canvas.setAttribute('aria-label', 'The model. Drag to turn it, scroll or pinch to come closer, drag with the right button or two fingers to move.');
    stage.prepend(this.canvas);
    this.scene = new THREE.Scene();
    this.scene.background = new THREE.Color();
    this.camera = new THREE.PerspectiveCamera(36, 1, 0.01, 500);
    this.controls = new OrbitControls(this.camera, this.canvas);
    this.controls.enableDamping = true;
    this.controls.dampingFactor = 0.14;
    this.controls.screenSpacePanning = true;
    this.controls.addEventListener('change', () => { this.dirty = true; });
    this.controls.addEventListener('start', () => { this.touched = true; }); // from now on the camera is where the user put it
    const key = new THREE.DirectionalLight(0xffe6c2, 1.7);
    key.position.set(2, 4, 3);
    const rim = new THREE.DirectionalLight(0x9ab8c8, 0.7);
    rim.position.set(-3, 1.5, -2.5);
    this.scene.add(new THREE.HemisphereLight(0xfff1d8, 0x3a281c, 1), key, rim);
    this.holder = new THREE.Group();
    this.scene.add(this.holder);
    this.shown = true;
    this.wireframe = false;
    this.gridOn = true;
    this.shade = 0.12;
    this.setShade(this.shade);
    this.speed = 1;
    this.loop = true;
    this.movers = [];
    this.moving = true;
    this.ceiling = false;
    this.time = 0;
    new ResizeObserver(() => this.resize()).observe(stage);
    this.resize();
    let last = performance.now();
    const frame = (now) => {
      requestAnimationFrame(frame);
      const dt = Math.max(0, Math.min(0.1, (now - last) / 1000));
      last = now;
      if (!this.shown) return; // nothing moves or is drawn while another panel is up
      if (this.playing && this.action) { this.mixer.update(dt * this.speed); this.dirty = true; this.onTime?.(); }
      if (this.movers.length && this.moving) { this.time += dt * this.speed; this.movers.forEach((move) => move(this.time)); this.dirty = true; }
      if (this.controls.update()) this.dirty = true;
      if (!this.dirty) return;
      this.dirty = false;
      this.renderer.render(this.scene, this.camera);
    };
    requestAnimationFrame(frame);
  }

  /** Whether the 3D view is on the screen; while it is not, nothing is drawn. */
  show(shown) {
    this.shown = shown;
    this.canvas.hidden = !shown;
    if (shown) this.resize();
  }

  resize() {
    const { clientWidth: width, clientHeight: height } = this.stage;
    if (!width || !height) return;
    this.renderer.setSize(width, height, false);
    this.camera.aspect = width / height;
    this.camera.updateProjectionMatrix();
    this.dirty = true;
    if (this.framed && !this.touched) this.fit(); // a window of another shape, the same thing to see
  }

  /** Reads a GLB. Returns { scene, roots: [{ object, name, home }], clips, bytes }. */
  async read(bytes, about) {
    const json = readGltfJson(new Uint8Array(bytes));
    const gltf = await new Promise((done, failed) => new GLTFLoader().parse(bytes, '', done, failed));
    dress(gltf.scene, about);
    const order = json.scenes[json.scene ?? 0].nodes;
    const roots = gltf.scene.children.map((object) => ({ object, index: gltf.parser.associations.get(object)?.index }))
      .sort((a, b) => order.indexOf(a.index) - order.indexOf(b.index))
      .map(({ object, index }) => ({ object, name: json.nodes[index]?.name ?? object.name, home: object.position.clone() }));
    return { scene: gltf.scene, roots, clips: gltf.animations, bytes };
  }

  /** A thing that the game builds by code instead of loading it: put on the stage like a model with one piece. */
  wrap(object, name) {
    const scene = new THREE.Group();
    scene.add(object);
    return { scene, roots: [{ object, name, home: object.position.clone() }], clips: [], bytes: null, tick: object.userData.tick ?? null }; // tick: how the game moves it
  }

  /** Throws away a model that was read but is no longer wanted. */
  discard(model) {
    if (model && model !== this.model) release(model.scene);
  }

  /** Puts a model that was read on the stage, and throws away what stood there. */
  set(model) {
    if (model === this.model) return;
    this.clear();
    this.model = model;
    this.holder.add(model.scene);
    this.mixer = new THREE.AnimationMixer(model.scene);
    this.mixer.addEventListener('finished', () => { this.playing = false; this.onState?.(); });
    this.applyWireframe();
  }

  clear() {
    this.mixer?.stopAllAction();
    if (this.model) this.mixer.uncacheRoot(this.model.scene);
    this.action = null;
    this.playing = false;
    this.clearRoom();
    if (this.model) { this.holder.remove(this.model.scene); release(this.model.scene); }
    this.model = null;
    this.framed = null;
    this.dirty = true;
  }

  clearRoom() {
    this.movers = [];
    if (!this.room) return;
    this.holder.remove(this.room);
    this.room.traverse((part) => { if (part.isInstancedMesh) part.dispose?.(); if (part.userData.ofRoom) { part.material.dispose(); if (!part.isSprite) part.geometry.dispose(); } });
    this.room = null;
  }

  restoreRoots() {
    this.clearRoom();
    if (this.model.tick) this.movers = [this.model.tick];
    this.model.scene.visible = true;
    this.model.scene.traverse((part) => { part.visible = true; });
    this.model.roots.forEach(({ object, home }) => object.position.copy(home));
  }

  /** The whole file. Its pieces all stand at the same spot, so they are laid out side by side. Returns the names left out for their size. */
  whole() {
    this.restoreRoots();
    const { roots } = this.model;
    if (roots.length < 2) { this.frame(); return []; }
    this.holder.updateMatrixWorld(true);
    const items = roots.map((root) => { const box = new THREE.Box3().setFromObject(root.object); const size = box.getSize(new THREE.Vector3()); return { root, box, size, longest: Math.max(size.x, size.y, size.z) }; });
    const lengths = items.map(({ longest }) => longest).sort((a, b) => a - b);
    const median = lengths[Math.floor(lengths.length / 2)] || 1;
    const huge = items.filter(({ longest }) => longest > 6 && longest > median * 5); // a sky or a floor would leave no room for the rest
    huge.forEach(({ root }) => { root.object.visible = false; });
    const rest = items.filter((item) => !huge.includes(item));
    const gap = Math.max(0.04, rest.reduce((sum, { size }) => sum + Math.max(size.x, size.z), 0) / rest.length * 0.3);
    const area = rest.reduce((sum, { size }) => sum + (size.x + gap) * (Math.max(size.z, size.y * 0.5) + gap), 0);
    const wide = Math.max(Math.sqrt(area) * 1.5, ...rest.map(({ size }) => size.x));
    let [x, z, deep] = [0, 0, 0];
    for (const { root, box, size } of rest) {
      if (x > 0 && x + size.x > wide) { x = 0; z += deep + gap; deep = 0; }
      root.object.position.set(root.home.x + x - box.min.x, root.home.y - box.min.y, root.home.z + z - box.min.z);
      x += size.x + gap;
      deep = Math.max(deep, size.z, size.y * 0.5);
    }
    this.frame(undefined, [0.2, 0.75, 1]);
    return huge.map(({ root }) => root.name);
  }

  /** One piece alone, where it was modelled. */
  piece(name) {
    this.restoreRoots();
    this.model.roots.forEach((root) => { root.object.visible = root.name === name; });
    this.frame();
  }

  /** One node and what hangs on it; the rest of the model is hidden. */
  node(wanted) {
    this.clearRoom();
    this.model.scene.visible = true;
    this.model.roots.forEach(({ object, home }) => object.position.copy(home));
    const within = new Set();
    wanted.traverse((part) => within.add(part));
    for (let at = wanted; at; at = at.parent) within.add(at);
    this.model.scene.traverse((part) => { part.visible = within.has(part); });
    this.frame();
  }

  /** The nodes of the model, each with its depth, for the list: [{ object, name, depth, root }]. */
  nodes() {
    const list = [];
    const walk = (object, depth, root) => {
      if (object.userData.name !== undefined) list.push({ object, name: object.userData.name, depth, root });
      object.children.forEach((child) => walk(child, object.userData.name !== undefined ? depth + 1 : depth, root));
    };
    this.model?.roots.forEach(({ object, name }) => walk(object, 0, name));
    return list;
  }

  /** The room as its floor plan puts it together, with what turns in it and where its lamps hang. Returns the pieces that the file lacks. */
  assemble(plan) {
    this.restoreRoots();
    const source = new Map(this.model.roots.map(({ name, object }) => [name, object]));
    const missing = new Set();
    const room = new THREE.Group();
    const byPiece = new Map();
    for (const at of plan.placements ?? []) byPiece.set(at.piece, [...(byPiece.get(at.piece) ?? []), at]);
    this.holder.updateMatrixWorld(true);
    const spot = new THREE.Matrix4();
    const place = new THREE.Vector3();
    const turn = new THREE.Quaternion();
    const size = new THREE.Vector3();
    for (const [name, spots] of byPiece) {
      const piece = source.get(name);
      if (!piece) { missing.add(name); continue; }
      piece.traverse((part) => {
        if (!part.isMesh) return;
        const copies = new THREE.InstancedMesh(part.geometry, part.material, spots.length);
        copies.userData.piece = name;
        copies.visible = this.ceiling || !isCeiling(name);
        spots.forEach(({ x, y = 0, z, rotY = 0, sx = 1, sz = 1 }, i) => {
          spot.compose(place.set(x, y, z), turn.setFromAxisAngle(UP, rotY), size.set(sx, 1, sz));
          copies.setMatrixAt(i, spot.multiply(part.matrixWorld));
        });
        copies.frustumCulled = false; // three.js r128 would judge all copies by the place of the first one
        room.add(copies);
      });
    }
    const stand = (name, { x, y = 0, z, rotY = 0 }) => {
      const piece = source.get(name);
      if (!piece) { missing.add(name); return null; }
      const copy = piece.clone(true);
      copy.position.set(x, y, z);
      copy.rotation.y = rotY;
      room.add(copy);
      return copy;
    };
    for (const { piece, node, axis, speed, swing, ...at } of plan.moving ?? []) {
      const machine = stand(piece, at);
      let wheel = null;
      machine?.traverse((part) => { if (!wheel && part.userData.name === node) wheel = part; });
      if (wheel) this.movers.push((time) => { wheel.rotation[axis] = swing ? Math.sin(time * speed + at.x) * swing : (time * speed) % (Math.PI * 2); });
    }
    if (plan.lift && source.has('lift')) stand('lift', plan.lift);
    for (const pool of plan.water ?? []) {
      const water = createWater(pool);
      water.userData.ofRoom = true;
      this.movers.push(water.userData.tick);
      room.add(water);
    }
    for (const { x, y, z, color } of plan.lights ?? []) {
      const halo = createHalo(new THREE.Color(color).getHex(), y > 5 ? 4 : 1.8, 0.45);
      halo.position.set(x, y, z);
      halo.userData.ofRoom = true;
      room.add(halo);
    }
    this.model.scene.visible = false;
    this.room = room;
    this.holder.add(room);
    this.applyWireframe();
    const { width, length, height } = plan.size;
    this.frame(new THREE.Box3(new THREE.Vector3(-width / 2, 0, -length), new THREE.Vector3(width / 2, height, 0)), [0.45, 0.85, 0.75]);
    return [...missing];
  }

  boxOfVisible() {
    const box = new THREE.Box3();
    const one = new THREE.Box3();
    this.holder.updateMatrixWorld(true);
    this.holder.traverseVisible((part) => {
      if (!part.isMesh) return;
      if (!part.geometry.boundingBox) part.geometry.computeBoundingBox();
      box.union(one.copy(part.geometry.boundingBox).applyMatrix4(part.matrixWorld));
    });
    return box;
  }

  /** Looks at `box` (everything visible without it) from `direction`, with a floor of squares under `floor`. */
  frame(box = this.boxOfVisible(), direction = ASIDE, floor = box) {
    if (box.isEmpty()) return;
    this.framed = { box, direction };
    this.fit();
    this.layGrid(floor);
  }

  /** As close to what was framed last as lets all eight of its corners into the view. */
  fit() {
    const { box, direction } = this.framed;
    const center = box.getCenter(new THREE.Vector3());
    const radius = Math.max(box.getSize(new THREE.Vector3()).length() / 2, 0.02);
    const towards = new THREE.Vector3(...direction).normalize(); // from the middle of the thing to the camera
    const right = new THREE.Vector3().crossVectors(UP, towards).normalize();
    const above = new THREE.Vector3().crossVectors(towards, right);
    const high = Math.tan(THREE.MathUtils.degToRad(this.camera.fov / 2)) * FILL;
    const wide = high * this.camera.aspect;
    const corner = new THREE.Vector3();
    let distance = radius;
    for (let i = 0; i < 8; i++) {
      corner.set(i & 1 ? box.max.x : box.min.x, i & 2 ? box.max.y : box.min.y, i & 4 ? box.max.z : box.min.z).sub(center);
      distance = Math.max(distance, corner.dot(towards) + Math.max(Math.abs(corner.dot(right)) / wide, Math.abs(corner.dot(above)) / high));
    }
    this.camera.near = Math.max(distance / 300, 0.002);
    this.camera.far = distance * 25 + 100;
    this.camera.updateProjectionMatrix();
    this.controls.minDistance = radius * 0.08;
    this.controls.maxDistance = distance * 8;
    this.look(towards.multiplyScalar(distance).add(center), center);
    this.home = { position: this.camera.position.clone(), target: center.clone() };
    this.touched = false;
  }

  /** Frames what is visible with room for all that the clip now playing does with it, and the floor under the pose it was made in. */
  frameClip() {
    const { action } = this;
    if (!action) { this.frame(); return; }
    const at = action.time;
    const { duration } = action.getClip();
    action.stop(); // back to the pose of the file
    const floor = this.boxOfVisible();
    action.play();
    const box = new THREE.Box3();
    for (let i = 0; i <= 30; i++) {
      action.time = (duration * i) / 30;
      this.mixer.update(0);
      box.union(this.boxOfVisible());
    }
    action.time = at;
    this.mixer.update(0);
    this.frame(box, ASIDE, floor);
  }

  /** Puts the camera somewhere and stops it there: what is left of a drag is spent first. */
  look(position, target) {
    this.controls.enableDamping = false;
    this.controls.update();
    this.camera.position.copy(position);
    this.controls.target.copy(target);
    this.controls.update();
    this.controls.enableDamping = true;
    this.dirty = true;
  }

  reset() {
    if (!this.home) return;
    this.look(this.home.position, this.home.target);
    this.touched = false;
  }

  /** A floor of squares under what is shown, in a size that suits it. */
  layGrid(box) {
    if (this.grid) { this.scene.remove(this.grid); release(this.grid); }
    const span = box.getSize(new THREE.Vector3());
    const need = Math.max(span.x, span.z, span.y * 0.5, 0.2) * 1.6;
    const cell = need <= 1.2 ? 0.1 : need <= 10 ? 0.5 : need <= 60 ? 1 : 5;
    const squares = Math.ceil(need / cell / 2) * 2;
    this.grid = new THREE.GridHelper(squares * cell, squares, 0xc79a4b, 0x58705f);
    this.grid.material.transparent = true;
    this.grid.material.opacity = 0.55;
    const center = box.getCenter(new THREE.Vector3());
    this.grid.position.set(Math.round(center.x / cell) * cell, box.min.y - 0.002, Math.round(center.z / cell) * cell);
    this.grid.visible = this.gridOn;
    this.scene.add(this.grid);
    this.cell = cell;
  }

  setCeiling(on) {
    this.ceiling = on;
    this.room?.children.forEach((part) => { if (part.userData.piece) part.visible = on || !isCeiling(part.userData.piece); });
    this.dirty = true;
  }

  setGrid(on) { this.gridOn = on; if (this.grid) this.grid.visible = on; this.dirty = true; }
  setWireframe(on) { this.wireframe = on; this.applyWireframe(); }
  applyWireframe() {
    this.holder.traverse((part) => { if (part.isMesh) materialsOf(part).forEach((material) => { material.wireframe = this.wireframe; }); });
    this.dirty = true;
  }
  /** 0 is the dark of a hallway, 1 the paper of the register. */
  setShade(share) {
    this.shade = Math.max(0, Math.min(1, share));
    const [from, to, part] = this.shade < 0.5 ? [SHADES[0], SHADES[1], this.shade * 2] : [SHADES[1], SHADES[2], this.shade * 2 - 1];
    this.scene.background.copy(from).lerp(to, part);
    this.dirty = true;
  }

  // ---------------------------------------------------------------- animation clips
  playClip(name) {
    const clip = THREE.AnimationClip.findByName(this.model.clips, name);
    if (!clip) return;
    this.mixer.stopAllAction();
    this.action = this.mixer.clipAction(clip);
    this.action.reset();
    this.setLoop(this.loop);
    this.action.play();
    this.playing = true;
    this.dirty = true;
  }
  setLoop(loop) {
    this.loop = loop;
    if (!this.action) return;
    this.action.setLoop(loop ? THREE.LoopRepeat : THREE.LoopOnce, loop ? Infinity : 1);
    this.action.clampWhenFinished = true;
    this.action.paused = false;
  }
  toggle() {
    if (!this.action) return;
    if (!this.playing && !this.loop && this.action.time >= this.action.getClip().duration - 1e-3) this.action.reset();
    this.action.paused = false;
    this.playing = !this.playing;
  }
  scrub(seconds) {
    if (!this.action) return;
    this.playing = false;
    this.action.paused = false;
    this.action.enabled = true;
    this.action.time = Math.max(0, Math.min(this.action.getClip().duration, seconds));
    this.mixer.update(0);
    this.dirty = true;
  }
  /** Back to the pose the model was made in. */
  rest() {
    this.mixer?.stopAllAction();
    this.action = null;
    this.playing = false;
    this.dirty = true;
  }

  /** What is on the stage: { triangles, meshes, materials: [{ name, color, glows }] }. */
  stats() {
    let triangles = 0;
    let meshes = 0;
    const materials = new Map();
    this.holder.traverseVisible((part) => {
      if (!part.isMesh) return;
      const { geometry } = part;
      const list = geometry.index ?? geometry.attributes.position;
      if (list) triangles += (Math.min(list.count, geometry.drawRange.count) / 3) * (part.isInstancedMesh ? part.count : 1);
      meshes += 1;
      for (const material of materialsOf(part)) {
        const name = material.name || prettify(material.type);
        if (!materials.has(name)) materials.set(name, { name, material, glows: name.startsWith('glow'), sum: [0, 0, 0], weight: 0 });
        const paint = material.vertexColors ? paintOf(geometry) : null;
        if (!paint) continue;
        const kept = materials.get(name);
        const share = geometry.attributes.color.count;
        paint.forEach((value, i) => { kept.sum[i] += value * share; });
        kept.weight += share;
      }
    });
    const colourOf = ({ material, glows, sum, weight }) => {
      const colour = (glows && material.emissive ? material.emissive : material.color)?.clone(); // a shader of its own has none to show
      if (!colour) return null;
      if (weight && !(glows && material.emissive)) colour.multiply(new THREE.Color(...sum.map((value) => value / weight)));
      return `#${colour.convertLinearToSRGB().getHexString()}`;
    };
    return { triangles: Math.round(triangles), meshes, materials: [...materials.values()].map((kept) => ({ name: kept.name, color: colourOf(kept), glows: kept.glows })) };
  }

  /** The view as a PNG. */
  snapshot() {
    this.renderer.render(this.scene, this.camera);
    return new Promise((done) => this.canvas.toBlob(done, 'image/png'));
  }
}
