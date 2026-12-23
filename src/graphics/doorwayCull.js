// The open rooms behind you (and ahead, when you walk back) can be seen only through the doorways between: whatever no
// doorway lets the camera see is left out. Hidden from the picture only, and only while three.js gathers what to draw, so
// shadow maps, the light pool and the game itself see every object as it is.
import * as THREE from 'three';

/** The hole createEndWall() leaves for a door: half its width and its height, in metres. */
export const DOORWAY = { half: 1.2, top: 3.52 };
/** Metres. Nearer than this to the wall of a doorway the lens may cut the wall: then everything beyond it is drawn. */
const CLOSE = 0.3;
/** Metres a doorway is taken to be wider and higher than it is. */
const SPARE = 0.05;
/**
 * Metres. Anything that reaches a wall, even just the tip of a door handle or the end of a floor board that lies flat in
 * it, counts as part of the room on the other side too: it can show there.
 */
const TOUCHES = 0.001;

const ALL = 'all'; // a doorway that hides nothing

/**
 * The part of the plane z = `near` through which the doorway at (`x`, z = `far`) is seen from `eye`, cut with `window`.
 * Null: nothing is seen through it.
 */
function through(window, eye, near, x, far) {
  if (window === null || window === ALL) return window;
  const scale = (near - eye.z) / (far - eye.z);
  const left = Math.max(window.x0, eye.x + (x - DOORWAY.half - SPARE - eye.x) * scale);
  const right = Math.min(window.x1, eye.x + (x + DOORWAY.half + SPARE - eye.x) * scale);
  const low = Math.max(window.y0, eye.y + (-SPARE - eye.y) * scale);
  const high = Math.min(window.y1, eye.y + (DOORWAY.top + SPARE - eye.y) * scale);
  return left < right && low < high ? { z: window.z, x0: left, x1: right, y0: low, y1: high } : null;
}

/** Four planes through the eye and the edges of a window, four numbers each: a x + b y + c z + d >= 0 inside. */
function pyramid(eye, { z, x0, x1, y0, y1 }) {
  const deep = z - eye.z;
  const reach = Math.abs(deep);
  const side = Math.sign(deep);
  const planes = new Float64Array([
    reach, 0, -side * (x0 - eye.x), 0, -reach, 0, side * (x1 - eye.x), 0,
    0, reach, -side * (y0 - eye.y), 0, 0, -reach, side * (y1 - eye.y), 0,
  ]);
  for (let i = 0; i < 16; i += 4) planes[i + 3] = -(planes[i] * eye.x + planes[i + 1] * eye.y + planes[i + 2] * eye.z);
  return planes;
}

/** Whether a box (its middle and half its size) lies wholly outside one of the planes, so that none of it is in the pyramid. */
function outside(planes, x, y, z, hx, hy, hz) {
  for (let i = 0; i < 16; i += 4) {
    const a = planes[i], b = planes[i + 1], c = planes[i + 2];
    if (a * x + b * y + c * z + planes[i + 3] + Math.abs(a) * hx + Math.abs(b) * hy + Math.abs(c) * hz < 0) return true;
  }
  return false;
}

/** The box round a box of its own measure where it stands: writes its middle and half its size to `out` from `at`. */
function placed({ min, max }, m, out, at) {
  const x = (min.x + max.x) / 2, y = (min.y + max.y) / 2, z = (min.z + max.z) / 2;
  const a = (max.x - min.x) / 2, b = (max.y - min.y) / 2, c = (max.z - min.z) / 2;
  out[at] = m[0] * x + m[4] * y + m[8] * z + m[12];
  out[at + 1] = m[1] * x + m[5] * y + m[9] * z + m[13];
  out[at + 2] = m[2] * x + m[6] * y + m[10] * z + m[14];
  out[at + 3] = Math.abs(m[0]) * a + Math.abs(m[4]) * b + Math.abs(m[8]) * c;
  out[at + 4] = Math.abs(m[1]) * a + Math.abs(m[5]) * b + Math.abs(m[9]) * c;
  out[at + 5] = Math.abs(m[2]) * a + Math.abs(m[6]) * b + Math.abs(m[10]) * c;
  return out;
}
const one = new Float64Array(6);

/** Only what keeps its shape can be judged by it: a mesh whose points never move, or a sprite. */
function keepsShape(object) {
  if (object.isSprite) return true;
  if (!object.isMesh || object.isSkinnedMesh) return false;
  const { geometry } = object;
  const position = geometry.attributes.position;
  if (!position || position.version > 0 || geometry.morphAttributes.position?.length) return false;
  return object.isInstancedMesh || object.frustumCulled; // meshes set apart from three.js's own test were set apart for a reason
}

export class DoorwayCull {
  constructor() {
    this.hidden = [];
    this.copies = new WeakMap(); // instanced mesh → the box of each of its copies, in the world
    this.windows = new Map(); // room number → what of that room can be seen
    this.walls = new Map(); // room number → z of its wall towards the eye
    this.eye = new THREE.Vector3();
    this.view = new THREE.Frustum();
    this.matrix = new THREE.Matrix4();
    this.room = new THREE.Box3();
  }

  /**
   * Hides what the doorways keep from `camera`. `rooms`: the rooms in the scene ({ roomNum, origin, width, length, height,
   * group, sunk, roomType, seen }) in a row along -z. `hotel`: the floor plan, whose entranceX says where each room's door from
   * behind stands. A room with seen === false is out of the picture as a whole (cullRooms in the game).
   */
  conceal(camera, rooms, hotel) {
    this.restore();
    const eye = this.eye.setFromMatrixPosition(camera.matrixWorld);
    const here = rooms.find((room) => eye.z <= room.origin.z && eye.z > room.origin.z - room.length && Math.abs(eye.x) < room.width / 2 && eye.y > 0 && eye.y < room.height);
    if (!here || rooms.length < 2) return;
    const byNumber = new Map(rooms.map((room) => [room.roomNum, room]));
    this.windows.clear();
    this.walls.clear();
    this.look(eye, here, byNumber, hotel, -1);
    this.look(eye, here, byNumber, hotel, 1);
    if (!this.windows.size) return;
    this.view.setFromProjectionMatrix(this.matrix.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse));
    for (const room of rooms) {
      if (room === here || room.seen === false) continue;
      this.here = here.roomNum;
      this.number = room.roomNum;
      this.side = Math.sign(room.roomNum - here.roomNum);
      // A room wholly outside the view (behind your back, say) is left to three.js: looking through it would cost more than it saves.
      const wall = this.walls.get(room.roomNum);
      this.room.min.set(-room.width / 2, room.sunk ? -20 : -1, this.side < 0 ? wall : room.origin.z - room.length);
      this.room.max.set(room.width / 2, room.height, this.side < 0 ? room.origin.z : wall);
      if (this.view.intersectsBox(this.room)) this.walk(room.group);
    }
  }

  /** The windows into the rooms on one side (-1: behind, the lower numbers; 1: ahead), from the nearest doorway outwards. */
  look(eye, here, byNumber, hotel, side) {
    let window = null;
    let near = 0;
    for (let number = here.roomNum + side; byNumber.has(number); number += side) {
      const boundary = side < 0 ? number + 1 : number; // the wall between this room and the one before it on the way here
      const { entranceX } = hotel[boundary];
      const z = byNumber.get(boundary).origin.z;
      this.walls.set(number, z);
      const front = byNumber.get(number - side); // the room on our side of that wall
      // Under a wall lies the void: where both sides have water or a drop, one can see under it. And the yard has no roof.
      const under = front.sunk && this.further(byNumber, number, side, (room) => room.sunk);
      const over = front.roomType === 'courtyard' && this.further(byNumber, number, side, (room) => room.height > front.height);
      if (number === here.roomNum + side) {
        near = z;
        window = under || over || Math.abs(z - eye.z) < CLOSE ? ALL
          : { z, x0: entranceX - DOORWAY.half - SPARE, x1: entranceX + DOORWAY.half + SPARE, y0: -SPARE, y1: DOORWAY.top + SPARE };
      } else if (!under && !over) window = through(window, eye, near, entranceX, z); // what the nearer doorways hide stays hidden either way
      if (window !== ALL) this.windows.set(number, window && pyramid(eye, window));
    }
  }

  further(byNumber, number, side, test) {
    for (let room = byNumber.get(number); room; room = byNumber.get(room.roomNum + side)) if (test(room)) return true;
    return false;
  }

  /** Goes through one room. Returns whether nothing under `object` can be seen; hides the drawn things that cannot. */
  walk(object) {
    if (!object.visible) return true;
    let unseen = true;
    const { children } = object;
    for (let i = 0; i < children.length; i++) unseen = this.walk(children[i]) && unseen;
    if (object.isLight) return false;
    if (!(object.isMesh || object.isSprite || object.isLine || object.isPoints)) return unseen;
    // Walls, floor and ceiling stay: they cost little, and through a hair-thin crack between two of them another one shows.
    if (object.userData.shell || !keepsShape(object) || !this.outsideAll(object)) return false;
    if (unseen) {
      object.visible = false;
      this.hidden.push(object);
    }
    return unseen;
  }

  /** Whether no doorway shows any part of an object of the room being walked through. */
  outsideAll(object) {
    if (object.isInstancedMesh) {
      const boxes = this.boxesOf(object);
      for (let i = 0; i < boxes.length; i += 6) if (this.seen(boxes, i)) return false;
      return true;
    }
    const e = object.matrixWorld.elements;
    if (object.isSprite) {
      const reach = 0.75 * Math.max(Math.hypot(e[0], e[1], e[2]), Math.hypot(e[4], e[5], e[6]));
      one.set([e[12], e[13], e[14], reach, reach, reach]);
    } else {
      const { geometry } = object;
      if (!geometry.boundingBox) geometry.computeBoundingBox();
      placed(geometry.boundingBox, e, one, 0);
    }
    return !this.seen(one, 0);
  }

  /**
   * Whether the box at `at` of `boxes` (middle, half size) can be seen. One that reaches into a room nearer to the eye is
   * judged as part of that room.
   */
  seen(boxes, at) {
    const { here, side } = this;
    let room = this.number;
    const z = boxes[at + 2];
    const hz = boxes[at + 5];
    if (side < 0) while (room < here && z - hz <= this.walls.get(room) + TOUCHES) room++;
    else while (room > here && z + hz >= this.walls.get(room) - TOUCHES) room--;
    if (room === here) return true;
    const planes = this.windows.get(room);
    if (planes === undefined) return true; // nothing hides that room
    return planes !== null && !outside(planes, boxes[at], boxes[at + 1], z, boxes[at + 3], boxes[at + 4], hz);
  }

  boxesOf(mesh) {
    const e = mesh.matrixWorld.elements;
    let known = this.copies.get(mesh);
    const version = mesh.instanceMatrix.version;
    if (known && known.version === version && known.count === mesh.count && known.x === e[12] && known.y === e[13] && known.z === e[14]) return known.boxes;
    const { geometry } = mesh;
    if (!geometry.boundingBox) geometry.computeBoundingBox();
    const boxes = new Float64Array(mesh.count * 6);
    const copy = new THREE.Matrix4();
    for (let i = 0; i < mesh.count; i++) {
      mesh.getMatrixAt(i, copy);
      placed(geometry.boundingBox, copy.premultiply(mesh.matrixWorld).elements, boxes, i * 6);
    }
    this.copies.set(mesh, { version, count: mesh.count, x: e[12], y: e[13], z: e[14], boxes });
    return boxes;
  }

  /** Shows again what was hidden. */
  restore() {
    for (let i = 0; i < this.hidden.length; i++) this.hidden[i].visible = true;
    this.hidden.length = 0;
  }
}

/**
 * Lets `scene` be drawn through the doorways: hidden just before three.js gathers what to draw, shown again as soon as it has
 * (it gathers, then draws the shadow maps, which is where they come back). `view()` gives { camera, rooms, hotel } or null.
 */
export function cullBehindDoorways(renderer, scene, view) {
  const cull = new DoorwayCull();
  const { render } = renderer.shadowMap;
  renderer.shadowMap.render = function renderShadows(...args) {
    cull.restore();
    return render.apply(this, args);
  };
  scene.onBeforeRender = (_renderer, _scene, camera) => {
    const now = view();
    if (now && camera === now.camera) cull.conceal(camera, now.rooms, now.hotel);
  };
  return cull;
}
