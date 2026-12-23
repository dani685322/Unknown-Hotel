// The morning after: out of the front door, down the drive and through the gate, while the sun comes up. Nothing hunts you any more.
// The place comes from blender/dawn_room.py. Added to the game's class.
import * as THREE from 'three';
import { copyPiece, hasSetPieces } from './props/hotelModels.js';
import { furnishSetRoom, setPlan } from './world/setRooms.js';
import { createCreature } from './entities/monsterModels.js';
import { dress } from './entities/outfit.js';
import { approach, share } from './core/smoothing.js';

const WALK = 3.6;
const RUN = 6.2;
/** Nobody has to walk: after this many seconds you leave all the same. */
export const DAWN_SECONDS = 100;
export const LEAVING_SECONDS = 4.2;
/** And this long you see the hotel through the closed gate before the end page comes. */
const LOOKING_SECONDS = 3.2;
const FAR = 400; // metres behind the lobby, where no room of the hotel stands
const clamp = (value) => Math.max(0, Math.min(1, value));
const ease = (value) => { const t = clamp(value); return t * t * (3 - 2 * t); };
const HOLD = { KeyW: 'forward', ArrowUp: 'forward', KeyS: 'backward', ArrowDown: 'backward', KeyA: 'left', ArrowLeft: 'left', KeyD: 'right', ArrowRight: 'right' };

/**
 * The shape in the turret: once you have looked at it and then away, it is gone. `dot` is how straight you look at it (1: exactly).
 * Returns whether it is still there.
 */
export function shapeStays(state, dot, dt) {
  if (state.gone) return false;
  if (dot > 0.985) state.seen = (state.seen ?? 0) + dt;
  if ((state.seen ?? 0) > 0.5 && dot < 0.8) state.gone = true;
  return !state.gone;
}

export const dawnMethods = {
  /** Steps out of the revolving door, or of the coal cage, into the morning. `finish` is called at the gate. Returns false when the place could not be loaded. */
  startDawn(finish) {
    const plan = setPlan('dawn');
    if (!plan || !hasSetPieces('dawn')) return false;
    this.clearAllEntities();
    this.activeRooms.forEach((room) => this.scene.remove(room.group));
    this.multiplayer.remotePlayers.forEach((avatar) => { avatar.group.visible = false; });
    const group = new THREE.Group();
    group.position.z = FAR;
    const { tickers } = furnishSetRoom(group, 'dawn');
    const { gate, window: friendly, shape, sun } = plan;
    const add = (piece, x, y, z, rotY = 0) => {
      const model = copyPiece(`dawn:${piece}`);
      if (!model) return null;
      model.position.set(x, y, z);
      model.rotation.y = rotY;
      group.add(model);
      return model;
    };
    const leaves = [add('gate_leaf_left', gate.leftX, 0, gate.z, gate.openRotLeft), add('gate_leaf_right', gate.rightX, 0, gate.z, gate.openRotRight)];
    const dark = shape ? add('shape', shape.x, shape.y, shape.z, shape.rotY ?? 0) : null;
    let keeper = null;
    if (friendly) {
      keeper = createCreature('keeper');
      keeper.mesh.position.set(friendly.x, friendly.floorY ?? friendly.y - 0.95, friendly.z + 0.45);
      keeper.mesh.rotation.y = friendly.rotY ?? Math.PI;
      keeper.play('idle');
      group.add(keeper.mesh);
    }
    // Whoever got out with you is waiting at the gate.
    const mates = [...this.multiplayer.remotePlayers.values()].slice(0, 3).map((avatar, i) => {
      const mate = createCreature('explorer', { accent: avatar.accent ?? 0xc79a4b });
      if (avatar.outfit) dress(mate, avatar.outfit, avatar.accent);
      mate.mesh.position.set([-1.9, 2.0, -2.6][i], 0, gate.z + [3.2, 2.7, 5][i]);
      mate.mesh.rotation.y = [0.25, -0.3, 0.45][i];
      mate.play('idle');
      group.add(mate.mesh);
      return mate;
    });
    this.scene.add(group);

    const { fog, hemiLight, lights } = this;
    const { moon } = lights;
    this.dawn = {
      group, plan, tickers, leaves, dark, keeper, mates, finish, time: 0, leaving: 0, shape: {}, wave: 2.5, step: 0,
      room: { colliders: plan.colliders.map(({ minX, maxX, minZ, maxZ }) => ({ minX, maxX, minZ: minZ + FAR, maxZ: maxZ + FAR })) },
      before: { hemi: hemiLight.intensity, moon: moon.color.getHex(), fog },
    };
    this.scene.fog.color.setHex(0xc79a9c);
    this.scene.fog.density = 0.0062;
    this.scene.background.copy(this.scene.fog.color);
    group.traverse((part) => { if (part.isMesh && part.material.fog && /^glow-(sky|sun)/.test(part.material.name)) { part.material.fog = false; part.material.needsUpdate = true; } }); // these belong to this place alone
    const from = sun ?? { x: 0.25, y: 0.32, z: -1, color: '#ffbe84' }; // where it stands, and the light of the sky around it
    hemiLight.color.set(from.sky ?? '#c9b8d8');
    hemiLight.groundColor.set(from.ground ?? '#3c3a48');
    hemiLight.intensity = (from.ambient ?? 0.95) * 0.62; // the game's own exposure is brighter than Blender's
    moon.color.set(from.color ?? '#ffbe84');
    moon.intensity = (from.intensity ?? 1.5) * 0.85;
    moon.position.set(from.x * 60, from.y * 60, FAR - 26 + from.z * 60);
    moon.target.position.set(0, 0, FAR - 26);
    lights.snap();
    this.playerPos.set(0, 1.7, FAR - 1.6);
    this.yaw = 0;
    this.pitch = 0.04;
    this.camHeight = 1.7;
    Object.assign(this.moveState, { forward: false, backward: false, left: false, right: false });
    this.viewmodel.root.visible = false;
    document.getElementById('hud-layer').classList.add('hidden');
    this.sound.setMusic('dawn');
    this.sound.setRoomMood('dawn');
    this.sound.floor = 'stone';
    this.dawnSays('Seven minutes past six. It has stopped raining.', 5200);
    return true;
  },

  /** A line at the foot of the picture, like the last page of a story. */
  dawnSays(text, ms) {
    let line = document.getElementById('dawn-line');
    if (!line) {
      line = document.createElement('p');
      line.id = 'dawn-line';
      line.setAttribute('role', 'status');
      document.body.append(line);
    }
    line.textContent = text;
    line.classList.add('is-shown');
    clearTimeout(this.dawnLineTimer);
    this.dawnLineTimer = setTimeout(() => line.classList.remove('is-shown'), ms);
  },

  dawnKey(event) {
    if (event.ctrlKey || event.metaKey || this.dawn.over) return;
    if (this.isMenuOpen()) { if (event.code === 'KeyO' && !event.repeat) this.closeOptions(); return; } // Escape closes the window, not the morning
    if (HOLD[event.code]) { this.moveState[HOLD[event.code]] = true; return; }
    if (event.code === 'ShiftLeft' || event.code === 'ShiftRight') this.isSprinting = true;
    else if (['Enter', 'Escape', 'KeyX'].includes(event.code) && !event.repeat && this.dawn.time > 1) this.dawn.leaving = Math.max(this.dawn.leaving, LEAVING_SECONDS - 1.2);
  },

  /** After the end: the hotel seen from the road, through the closed gate. */
  lookBack(dt, elapsed) {
    const d = this.dawn;
    d.time += dt;
    if (!d.told && d.time > LOOKING_SECONDS) { d.told = true; d.finish(); }
    const { gate } = d.plan;
    this.camera.position.set(0.35 * Math.sin(d.time * 0.13), 1.75, FAR + gate.z - 3.4);
    this.camera.rotation.set(0, 0, 0);
    this.camera.lookAt(0, 6.4, FAR);
    d.leaves.forEach((leaf) => { if (leaf) leaf.rotation.y = 0; });
    d.tickers.forEach((prop) => prop.userData.tick?.(elapsed));
    this.sound.updateMusic();
    this.sound.updateRoomSounds('dawn');
    document.getElementById('ride-white')?.style.setProperty('opacity', String(clamp(1 - d.time / 1.6)));
  },

  updateDawn(dt, elapsed) {
    const d = this.dawn;
    if (d.over) { this.lookBack(dt, elapsed); return; }
    const { gate, size, shape } = d.plan;
    d.time += dt;
    const p = this.playerPos;
    if (!d.leaving) {
      const strafe = (this.moveState.right ? 1 : 0) - (this.moveState.left ? 1 : 0);
      const forward = (this.moveState.forward ? 1 : 0) - (this.moveState.backward ? 1 : 0);
      const length = Math.hypot(strafe, forward);
      const speed = length ? (this.isSprinting ? RUN : WALK) / length : 0;
      this.walk((-Math.sin(this.yaw) * forward + Math.cos(this.yaw) * strafe) * speed, (-Math.cos(this.yaw) * forward - Math.sin(this.yaw) * strafe) * speed, dt);
      if (length) {
        d.step -= dt * (this.isSprinting ? 1.5 : 1);
        if (d.step <= 0) { d.step = 0.52; this.sound.playGravel?.(); }
      }
      p.x = Math.max(-size.width / 2 + 1, Math.min(size.width / 2 - 1, p.x));
      p.z = Math.min(FAR - 0.9, p.z);
      this.resolveFurnitureCollisions(d.room);
      this.lastX = p.x; // for walk(): where you stood, so that only a real teleport stops you short
      this.lastZ = p.z;
      if (p.z <= FAR + gate.z + 1 || d.time > DAWN_SECONDS) { d.leaving = 0.001; this.sound.playGate(); this.dawnSays('Thank you for staying with us.', 5000); }
    } else {
      // Out on the road: a few last steps by themselves, and the gate falls shut behind you.
      d.leaving += dt;
      p.z -= dt * 1.5 * (1 - ease(d.leaving / LEAVING_SECONDS));
      this.yaw += Math.atan2(Math.sin(-this.yaw), Math.cos(-this.yaw)) * share(dt, 1.6);
      this.pitch = approach(this.pitch, 0.09, dt, 1.6);
    }
    const shut = ease(d.leaving / 2.2);
    d.leaves.forEach((leaf, i) => { if (leaf) leaf.rotation.y = (i ? gate.openRotRight : gate.openRotLeft) * (1 - shut); });
    this.camera.position.set(p.x, 1.7 + Math.sin(d.time * 1.3) * 0.006, p.z);
    const look = new THREE.Vector3(-Math.sin(this.yaw) * Math.cos(this.pitch), Math.sin(this.pitch), -Math.cos(this.yaw) * Math.cos(this.pitch));
    this.camera.rotation.set(0, 0, 0);
    this.camera.lookAt(this.camera.position.clone().add(look));
    // Somebody waves from the first floor, now and then.
    d.wave -= dt;
    if (d.wave <= 0) { d.wave = 4.6; d.keeper?.play('greet', { next: 'idle' }); d.mates.forEach((mate, i) => setTimeout(() => { if (this.dawn === d) mate.play(['wave', 'cheer', 'beckon'][i], { next: 'idle' }); }, 350 * i)); }
    d.keeper?.update(dt);
    d.mates.forEach((mate) => mate.update(dt));
    if (d.dark && shape) {
      const toward = new THREE.Vector3(shape.x, shape.y + 1, shape.z + FAR).sub(this.camera.position).normalize();
      d.dark.visible = shapeStays(d.shape, look.dot(toward), dt);
    }
    d.tickers.forEach((prop) => prop.userData.tick?.(elapsed));
    this.sound.updateMusic();
    this.sound.updateRoomSounds('dawn');
    const white = Math.max(1 - d.time / 2.4, ease((d.leaving - LEAVING_SECONDS + 1.6) / 1.4));
    document.getElementById('ride-white')?.style.setProperty('opacity', String(clamp(white)));
    if (d.leaving >= LEAVING_SECONDS) {
      d.over = true; // the place stays behind the end page until another run begins
      d.time = 0;
      document.getElementById('dawn-line')?.classList.remove('is-shown');
      if (document.pointerLockElement) document.exitPointerLock();
    }
  },

  /** Takes the morning down again, at the end of it or because another run begins. */
  leaveDawn() {
    const d = this.dawn;
    if (!d) return;
    this.dawn = null;
    this.disposeRoomResources({ group: d.group });
    this.hemiLight.intensity = d.before.hemi;
    this.lights.moon.color.setHex(d.before.moon);
    this.lights.moon.intensity = 0;
    this.scene.fog.color.setHex(0x050304);
    this.scene.background.copy(this.scene.fog.color);
    this.viewmodel.root.visible = true;
    document.getElementById('ride-white')?.style.setProperty('opacity', '0');
    document.getElementById('dawn-line')?.classList.remove('is-shown');
  },
};

export function installDawn(GameClass) {
  Object.assign(GameClass.prototype, dawnMethods);
}
