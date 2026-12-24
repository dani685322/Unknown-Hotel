// The first step into the Hotel's library (Door 050), once in a run: the lamps sink, the desk bell rings, and there stands the Hush
// down the aisle. He listens, turns away into the shelves, and the books are yours to carry. Any key skips it. Added to the game's class.
import * as THREE from 'three';
import { floorOfRun } from '../world/floors.js';

export const LIBRARY_SCENE = { dims: 0.25, bell: 0.9, listens: 1.7, turns: 3.9, over: 5.4 };
/** Where he stands to be seen, in the room's own metres: in the middle of the aisle from the door. */
const STANDS = { x: 0.3, z: -11.5 };

export const libraryMethods = {
  /** A new run, a resumed one or a party rejoined: whoever saved at or past the library has met him, and whoever comes back to the
   *  same hotel does not meet him twice. */
  openLibraryScene(saved, sameHotel = false) {
    const met = sameHotel && this.libraryMet === true;
    this.libraryScene = null;
    this.libraryMet = met || (Boolean(saved) && Number(saved.currentRoomNum) >= 50 && saved.libraryMet !== false);
  },

  /** Every frame while you are up. Same contract as the arrival: true while it has the camera. */
  updateLibraryScene(dt) {
    const scene = this.libraryScene;
    if (!scene) { this.watchForLibrary(); return false; }
    scene.time += dt;
    const t = scene.time;
    const { room, hunter } = scene;
    if (this.figureEntity !== hunter || this.currentRoomData !== room) { this.endLibraryScene(); return false; }
    const once = (name, when, what) => { if (t >= when && !scene.told.has(name)) { scene.told.add(name); what(); } };
    once('dims', LIBRARY_SCENE.dims, () => { room.dimTo = 0.15; });
    once('bell', LIBRARY_SCENE.bell, () => this.sound.playDeskBell?.());
    once('listens', LIBRARY_SCENE.listens, () => hunter.creature.play('listen', { fade: 0.3, next: 'listen' }));
    once('turns', LIBRARY_SCENE.turns, () => hunter.creature.play('prowl', { fade: 0.3 }));
    if (t >= LIBRARY_SCENE.turns) this.walkFigure(hunter, scene.away, 2.2, dt);
    const move = hunter.mesh.position;
    if (t >= LIBRARY_SCENE.turns) hunter.mesh.rotation.y = Math.atan2(scene.away.x - move.x, scene.away.z - move.z);
    hunter.creature.update(dt, t >= LIBRARY_SCENE.turns ? 2.2 : 0);
    this.tellHunter?.(hunter, dt, t >= LIBRARY_SCENE.turns ? 'prowl' : 'listen'); // a leader's entrance is seen by all

    const eye = { x: this.playerPos.x, y: 1.7, z: this.playerPos.z };
    const at = hunter.mesh.position;
    const want = Math.atan2(-(at.x - eye.x), -(at.z - eye.z));
    const share = 1 - Math.exp(-dt * 4);
    this.yaw += Math.atan2(Math.sin(want - this.yaw), Math.cos(want - this.yaw)) * share;
    this.pitch += (-0.04 - this.pitch) * share;
    this.camera.position.set(eye.x, eye.y, eye.z);
    if (t >= LIBRARY_SCENE.over) this.endLibraryScene();
    return true;
  },

  /** Once you are through the door and the Hush is there, he shows himself. */
  watchForLibrary() {
    const room = this.currentRoomData;
    const hunter = this.figureEntity;
    if (this.libraryMet || !this.isAlive || this.down || floorOfRun(this.sessionSeed) !== 1 || room?.errands?.kind !== 'library' || !hunter || hunter.errands) return;
    const x = this.playerPos.x - room.origin.x;
    const z = this.playerPos.z - room.origin.z;
    if (z > -1.2 || z < -10 || Math.abs(x) > room.width / 2) return; // come in from somewhere else: no scene then
    this.libraryMet = true;
    this.halt?.(); // no footsteps for him to hear
    this.mercy = Math.max(this.mercy ?? 0, LIBRARY_SCENE.over + 1);
    hunter.mesh.position.set(room.origin.x + STANDS.x, 0, room.origin.z + STANDS.z);
    hunter.mesh.rotation.y = Math.atan2(this.playerPos.x - hunter.mesh.position.x, this.playerPos.z - hunter.mesh.position.z);
    hunter.heard = null;
    hunter.creature.play('listen', { next: 'listen' });
    // Off he goes to the point of his round farthest to one side, and walks on from there.
    const next = hunter.patrol.reduce((far, point, i) => (Math.abs(point.x - room.origin.x) > Math.abs(hunter.patrol[far].x - room.origin.x) && point.z > room.origin.z - 24 ? i : far), 0);
    hunter.next = next;
    this.libraryScene = { time: 0, told: new Set(), room, hunter, away: new THREE.Vector3(hunter.patrol[next].x, 0, hunter.patrol[next].z) };
    this.tellPuzzle?.('scene', { id: this.errandName?.() }); // in a party the others' hunter does not listen for you meanwhile
  },

  /** A teammate's entrance has begun: for as long as it holds them, and a moment after, he does not hear them, and he forgets what he
   *  heard of them on their way in. */
  hearLibraryScene(msg, from) {
    const id = this.multiplayer.party ? from : String(msg.id ?? from);
    const mate = this.multiplayer.remotePlayers?.get(id);
    if (mate) mate.silentUntil = performance.now() + (LIBRARY_SCENE.over + 3) * 1000;
    const f = this.figureEntity;
    if (f && !f.errands && this.currentRoomData?.errands?.kind === 'library') f.heard = null;
  },

  skipLibraryScene() { if (this.libraryScene) this.libraryScene.time = LIBRARY_SCENE.over; },

  endLibraryScene() {
    const scene = this.libraryScene;
    if (!scene) return;
    this.libraryScene = null;
    delete scene.room.dimTo;
    if (this.figureEntity === scene.hunter) scene.hunter.creature.play('prowl', { fade: 0.3 });
    scene.hunter.deaf = 3; // a key still held from before the scene must not bring him straight to you
    this.mercy = Math.max(this.mercy ?? 0, 3); // nor may he be standing on you when it ends
    this.showBanner('🔒 Crouch [C]: the Hush hears, but cannot see.', 4200);
  },
};
