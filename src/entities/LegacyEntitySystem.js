import { lampsOut } from '../data/houseRules.js';
import * as THREE from 'three';
import { createCreature, SEND_OFF } from './monsterModels.js';
import { createWalkGrid, defaultPatrol, findPath, lineClear, walkPath } from './pathing.js';
import { chaseSpeed, distanceAlong, measureRoute, placeAlong, touchesArm } from './chase.js';
import { screechSpot } from '../core/runRules.js';
import { HUNTER_SPEED, STEP_SHAKE, feetHeard, hearAt, listenOn, loudest, mateSteps, stepJolt, stepOn } from '../core/hearing.js';
import { share } from '../core/smoothing.js';
import { roomAt } from '../world/hotelLayout.js';
import { lampMethods } from './lamps.js';
import { GUESTS, guestMethods } from './guests.js';
import { conciergeMethods } from './concierge.js';
import { smallOneMethods } from './smallOnes.js';
import { frightMethods } from './frights.js';
import { dripMethods } from './drips.js';
import { steamMethods } from './steam.js';
import { chooseEntityEncounter } from '../world/legacyRoomGeneration.js';
import { castOf } from '../world/floors.js';
import { createHalo } from '../graphics/Glow.js';
import { heartOf } from '../audio/monsterSounds.js';
import { RoomLight } from '../graphics/LightPool.js';

let gloamTexture = null;
function getGloamTexture() {
    if (gloamTexture) return gloamTexture;
    const size = 128;
    const canvas = document.createElement('canvas');
    canvas.width = canvas.height = size;
    const ctx = canvas.getContext('2d');
    const gradient = ctx.createRadialGradient(size / 2, size / 2, 0, size / 2, size / 2, size / 2);
    gradient.addColorStop(0, 'rgba(12,5,24,1)');
    gradient.addColorStop(0.45, 'rgba(10,4,20,0.75)');
    gradient.addColorStop(1, 'rgba(8,3,16,0)');
    ctx.fillStyle = gradient;
    ctx.fillRect(0, 0, size, size);
    gloamTexture = new THREE.CanvasTexture(canvas);
    return gloamTexture;
}

const ARM_REACH = 2.25;

// How each creature fills the screen when it gets you: the height of its face, and how close it comes (both in metres).
const JUMPSCARES = {
  rush: { clip: 'scream', face: 0, near: 2.3 }, ambush: { clip: 'scream', face: 0, near: 2.5 }, screech: { clip: 'bite', face: 0, near: 0.85 },
  figure: { clip: 'grab', face: 2.45, near: 2.0 }, seek: { clip: 'grab', face: 2.0, near: 1.6 },
  porter: { clip: 'grab', face: 1.96, near: 2.05 }, linen: { clip: 'grab', face: 1.8, near: 1.3 }, sitter: { clip: 'grab', face: 1.98, near: 1.6 },
  concierge: { clip: 'grab', face: 2.2, near: 0.52 },
  clatter: { clip: 'scream', face: 0, near: 2.4 }, stoker: { clip: 'grab', face: 2.3, near: 2.1 },
};
const JUMPSCARE_SECONDS = 0.85;
const SEEK_RISE_SECONDS = 2.4;
const RUSH_WARNING_SECONDS = 2.3;

/** The walls that divide a room from side to side. Nobody can look or be looked at through them; furniture is lower than that. */
export function innerWalls(room) {
  if (!room || (room.roomType !== 'bedrooms' && !['arches', 'screens'].includes(room.variation))) return [];
  room.innerWalls ??= (room.colliders ?? []).filter(({ minX, maxX, minZ, maxZ }) => maxX - minX > 2.5 && maxZ - minZ > 0.45 && maxZ - minZ < 0.8);
  return room.innerWalls;
}
const AMBUSH_TURN_SECONDS = 0.25;
const EYES_HARMLESS_SECONDS = 1.0;
const FIGURE_REPLAN_SECONDS = 0.3;
const JUMPSCARE_SCALE = 0.3; // small and close looks the same as big and far, without poking through walls

export const legacyEntityMethods = {
            disposeEntityMesh(mesh) {
                if (!mesh) return;
                mesh.parent?.remove(mesh);
                mesh.traverse((object) => {
                    if (!object.geometry?.userData.shared) object.geometry?.dispose();
                    const materials = Array.isArray(object.material) ? object.material : [object.material];
                    materials.forEach((material) => { if (!material?.userData.shared) material?.dispose(); });
                });
            },
            /** Seek's wall arms and falling chandeliers stop with it instead of hanging in mid-air. */
            settleSeekHazards() {
                this.seekEntity?.arms?.forEach((arm) => { arm.group.visible = false; });
                this.currentRoomData?.roomLights?.forEach((entry) => {
                    if (!entry.fall || entry.dead) return;
                    entry.dead = true;
                    entry.group.position.x = entry.hangsAt?.x ?? 0;
                    entry.group.position.y = Math.min(entry.group.position.y, 0.75);
                });
            },
            /** A beaten monster is harmless at once, but its body stays where it is and plays one last clip before it goes. */
            sendOff(slot, kind) {
                const { mesh, creature } = this[slot];
                this[slot] = null;
                const { clip, seconds } = SEND_OFF[kind];
                if (!creature) { this.disposeEntityMesh(mesh); return; }
                creature.play(clip, { fade: 0.08, next: '' });
                const lights = [];
                mesh.traverse((part) => { if (part.isRoomLight) lights.push({ light: part, intensity: part.intensity }); });
                (this.leavingEntities ??= []).push({ mesh, creature, lights, left: seconds, seconds });
            },
            updateLeavingEntities(dt) {
                if (!this.leavingEntities?.length) return;
                this.leavingEntities = this.leavingEntities.filter((entry) => {
                    entry.left -= dt;
                    if (entry.left <= 0) { this.disposeEntityMesh(entry.mesh); return false; }
                    entry.creature.update(dt);
                    entry.lights.forEach(({ light, intensity }) => { light.intensity = intensity * (entry.left / entry.seconds); });
                    return true;
                });
            },
            clearLeavingEntities() {
                this.leavingEntities?.forEach((entry) => this.disposeEntityMesh(entry.mesh));
                this.leavingEntities = [];
            },
            /** What a hit costs at this run's difficulty. Being caught outright (100) is deadly on every level. */
            scaledDamage(amount) {
                const damage = this.difficulty?.damage ?? 1;
                if (damage === 1 || amount >= 100) return amount;
                return Number.isInteger(amount) ? Math.round(amount * damage) : amount * damage;
            },
            /** Whether a monster that announces itself with a banner is about: other news must not replace that warning. */
            hasAnnouncedMonster() {
                return Boolean(this.rushEntity || this.eyesEntity || this.gloamEntity || this.seekEntity || this.porterEntity || this.linenEntity || this.sitterEntity);
            },
            /** Whether nobody may touch you where you stand: the shop, and the Concierge's corridor, where there is nowhere to hide. */
            atPeace() { return ['lostproperty', 'longhall'].includes(this.roomOfPlayer?.()?.roomType); },
            clearAllEntities() {
                this.clearFrights?.();
                this.settleSeekHazards();
                this.clearLeavingEntities();
                [this.rushEntity, this.screechEntity, this.eyesEntity, this.figureEntity, this.seekEntity, this.gloamEntity].forEach(ent => {
                    if (ent && ent.mesh) this.disposeEntityMesh(ent.mesh);
                });
                this.currentRoomData?.roomLights?.forEach((entry) => { if (!entry.dead) entry.dim = lampsOut(this.difficulty?.rules, this.currentRoomData.roomType) ? 0 : 1; });
                this.rushEntity = null; this.screechEntity = null; this.eyesEntity = null; this.figureEntity = null; this.seekEntity = null; this.gloamEntity = null;
                this.clearGuests?.();
                this.clearConcierge?.();
                this.clearSmallOnes?.();
                document.getElementById('screech-indicator').classList.add('hidden');
                document.getElementById('vignette-layer').classList.remove('eyes-aura', 'hide-warning');
            },
            /**
             * Eyes, Figure, Seek and Screech belong to one room. Every player runs this when a room is built (clients too),
             * before the new room spawns anything, so nothing follows the run through the next door.
             */
            clearRoomBoundEntities() {
                if (this.seekEntity) {
                    this.settleSeekHazards(); // arms and chandeliers must not hang in mid-air
                    this.showBanner('🚪 The door slams behind you. You escaped Seek!');
                }
                this.clearLeavingEntities();
                this.clearGuests?.();
                this.clearConcierge?.();
                this.clearSmallOnes?.();
                for (const slot of ['eyesEntity', 'figureEntity', 'seekEntity', 'screechEntity']) {
                    if (this[slot]) this.disposeEntityMesh(this[slot].mesh);
                    this[slot] = null;
                }
                document.getElementById('screech-indicator').classList.add('hidden');
                document.getElementById('vignette-layer').classList.remove('eyes-aura', 'hide-warning');
            },
            evaluateRoomEntitySpawns(roomObj, quiet = false) { // `quiet`: only here, because the others have theirs already
                if (roomObj.roomType === 'seek') {
                    if (this.multiplayer.party && !this.isAlive) { if (!quiet) this.multiplayer.broadcast({ type: 'spawnEntity', entityType: 'seek', room: this.currentRoomNum }); }
                    else this.spawnSeekChase(roomObj, quiet);
                    return;
                }
                if (['library', 'finale', 'lostproperty', 'longhall'].includes(roomObj.roomType)) return; // the Figure has these to himself, and the shop is safe

                const encounter = chooseEntityEncounter({
                    roomType: roomObj.roomType,
                    variation: roomObj.variation,
                    roomNum: this.currentRoomNum,
                    sessionSeed: this.sessionSeed,
                    lastEntityRoom: this.lastEntityRoom,
                    chance: this.difficulty?.chance ?? 1,
                    pause: this.difficulty?.pause,
                });
                if (!encounter) return;

                if (encounter !== 'screech') this.lastEntityRoom = this.currentRoomNum; // it keeps to its dark rooms and gives no quiet afterwards
                if (this.multiplayer.party && !this.isAlive) { // a fallen leader's game stands still, but the others still get their monster
                    if (!quiet) this.multiplayer.broadcast({ type: 'spawnEntity', entityType: encounter, room: this.currentRoomNum });
                    return;
                }
                if (encounter === 'screech') {
                    setTimeout(() => { if (this.isAlive && this.currentRoomData === roomObj) this.spawnScreech(quiet); }, 1600);
                } else if (encounter === 'ambush') {
                    this.spawnRushOrAmbush(true, quiet);
                } else if (encounter === 'rush') {
                    this.spawnRushOrAmbush(false, quiet);
                } else if (encounter === 'eyes') {
                    this.spawnEyes(roomObj, quiet);
                } else if (encounter === 'gloam') {
                    this.spawnGloam(roomObj, quiet);
                } else if (Object.hasOwn(GUESTS, encounter)) {
                    this.spawnGuest(encounter, quiet);
                }
            },
            /**
             * Gloam: a bank of creeping darkness that sweeps from the exit door back toward the entrance.
             * Lamps die ahead of it. Anything without a flame is smothered: keep a lit lighter/flashlight
             * (which burns fuel faster while it is near) or hide in a wardrobe until it passes.
             */
            spawnGloam(roomObj, fromNetwork = false) {
                if (this.gloamEntity || !roomObj || roomObj.roomType === 'library') return;
                if (!fromNetwork) this.multiplayer.broadcast({ type: 'spawnEntity', entityType: 'gloam', room: this.currentRoomNum });
                const group = new THREE.Group();
                const material = new THREE.SpriteMaterial({ map: getGloamTexture(), transparent: true, opacity: 0, depthWrite: false, fog: false });
                const blobs = [];
                // Keep the blob count low: every sprite is a full-screen-sized transparent layer when close.
                const creature = createCreature('gloam');
                creature.play('roll');
                creature.mesh.scale.x = roomObj.width / 10.5;
                creature.mesh.traverse((part) => { part.frustumCulled = false; });
                group.add(creature.mesh);
                for (let i = 0; i < 6; i++) {
                    const blob = new THREE.Sprite(material);
                    const size = 3.2 + Math.random() * 2.6;
                    blob.scale.set(size, size, 1);
                    blob.position.set((Math.random() - 0.5) * roomObj.width * 0.95, 0.5 + Math.random() * 4.4, 0.6 - Math.random() * 4);
                    blobs.push(blob);
                    group.add(blob);
                }
                // Pale pinpoints drifting inside the dark, so it reads as something alive.
                for (let i = 0; i < 5; i++) {
                    const eye = createHalo(0xb8a4ff, 0.3, 0.8);
                    eye.position.set((Math.random() - 0.5) * roomObj.width * 0.8, 1.2 + Math.random() * 2.4, -Math.random() * 3);
                    group.add(eye);
                }
                const startZ = roomObj.origin.z - roomObj.length + 0.5;
                group.position.set(0, 0, startZ);
                this.scene.add(group);
                this.sound.playLightFlicker();
                this.showBanner('🕯️ The lamps are dying, one by one. Keep a flame lit or hide in a wardrobe!', 5000);
                this.maybeShowGuidingHint?.('gloam');
                this.gloamEntity = { id: this.nextEntityId('gloam'), mesh: group, creature, blobs, material, room: roomObj, front: startZ, speed: 4.4, delay: 2.4 * (this.difficulty?.warning ?? 1), age: 0 };
                this.updateHUD();
            },
            /** Smoothly dims chandeliers for Rush (lights going out ahead of it) and Gloam (dead behind its front). */
            updateRoomLightDim(dt) {
                const room = this.currentRoomData;
                if (!room?.roomLights) return;
                const rush = this.rushEntity;
                const gloam = this.gloamEntity?.room === room ? this.gloamEntity : null;
                const smooth = 1 - Math.exp(-dt * 7);
                this.activeRooms?.forEach((other) => { // the halls behind you go dark as well
                    if (other !== room) other.roomLights?.forEach((entry) => { entry.dim = (entry.dim ?? 1) + ((entry.dead || lampsOut(this.difficulty?.rules, other.roomType) ? 0 : rush ? 0.2 : 1) - (entry.dim ?? 1)) * smooth; });
                });
                room.roomLights.forEach((entry) => {
                    // The first second really flickers, about three times a second: faster is not safe for everyone's eyes.
                    if (rush && !entry.dead && !lampsOut(this.difficulty?.rules, room.roomType) && rush.delayTimer > (rush.warning ?? RUSH_WARNING_SECONDS) - 1) {
                        entry.dim = Math.floor(rush.delayTimer / 0.17) % 2 ? 0.15 : 1;
                        return;
                    }
                    let target = lampsOut(this.difficulty?.rules, room.roomType) ? 0 : room.dimTo ?? 1; // the power house has hardly any light until the switch is thrown
                    if (entry.dead) target = 0;
                    else {
                        if (rush) target = Math.min(target, rush.delayTimer > 0 ? 0.55 + 0.45 * Math.max(0, rush.delayTimer / (rush.warning ?? RUSH_WARNING_SECONDS)) : 0.3);
                        if (gloam) {
                            const lightZ = room.origin.z + (entry.group?.position.z ?? 0);
                            if (lightZ < gloam.front - 1.5) target = Math.min(target, 0.04);
                            else if (lightZ < gloam.front + 4) target = Math.min(target, 0.5);
                        }
                    }
                    entry.dim = (entry.dim ?? 1) + (target - (entry.dim ?? 1)) * smooth;
                });
            },
            updateGloam(dt) {
                const gl = this.gloamEntity;
                if (!gl) return;
                if (gl.room !== this.currentRoomData) {
                    this.disposeEntityMesh(gl.mesh);
                    this.gloamEntity = null;
                    return;
                }
                gl.age += dt;
                if (gl.delay > 0) gl.delay -= dt;
                else {
                    gl.front += gl.speed * dt;
                    gl.material.opacity = Math.min(0.92, gl.material.opacity + dt * 1.3);
                }
                gl.mesh.position.z = gl.front;
                gl.creature.update(dt);
                gl.blobs.forEach((child, index) => {
                    child.position.x += Math.sin(gl.age * 0.9 + index) * dt * 0.35;
                    child.position.y += Math.cos(gl.age * 0.7 + index * 1.7) * dt * 0.18;
                });
                if (gl.delay <= 0) {
                    const inside = this.playerPos.z < gl.front + 0.6 && this.playerPos.z > gl.front - 5.6 && !this.atPeace();
                    const item = this.inventory[this.selectedSlot];
                    const lit = item && ['lighter', 'flashlight'].includes(item.id) && this.itemLightOn && item.charges > 0;
                    if (inside && !this.isHiding) {
                        this.screenShake = Math.max(this.screenShake, 0.03);
                        if (lit) {
                            if (!this.difficulty?.rules?.includes('night_light')) item.charges = Math.max(0, item.charges - dt * 5);
                            gl.creature.play('recoil', { fade: 0.15, next: 'roll' }); // it cannot bear the flame
                            this.sound.playHeartbeat();
                        } else {
                            this.damagePlayer(24 * dt, 'Gloam', 'Gloam smothers anything without a flame. Keep your lighter lit, or hide in a wardrobe while it passes!');
                        }
                    }
                }
                if (gl.front - 5.6 > gl.room.origin.z + 2) {
                    this.disposeEntityMesh(gl.mesh);
                    this.gloamEntity = null;
                    this.showBanner('The darkness drains away. The lamps flicker back on.');
                    this.updateHUD();
                }
            },
            /** Grasping shadow arms line the Seek corridor walls and chandeliers can tear loose above the path. */
            buildSeekHazards(roomObj) {
                const arms = [];
                const material = new THREE.MeshStandardMaterial({ color: 0x040306, roughness: 0.4, metalness: 0.2, emissive: 0x1a0612, emissiveIntensity: 0.6 });
                const fingerGeometry = new THREE.ConeGeometry(0.035, 0.34, 6);
                (roomObj.plan?.hands ?? []).forEach(({ x, z, rotY }, i) => {
                    const dx = Math.sin(rotY), dz = Math.cos(rotY);
                    const group = new THREE.Group();
                    group.position.set(x, 1.25 + (i % 3) * 0.25, z);
                    group.rotation.y = rotY - Math.PI / 2; // the arm is built along +x
                    const limb = new THREE.Mesh(new THREE.CylinderGeometry(0.1, 0.17, 1, 8), material);
                    limb.rotation.z = Math.PI / 2;
                    const hand = new THREE.Group();
                    hand.add(new THREE.Mesh(new THREE.SphereGeometry(0.2, 10, 8), material));
                    for (let f = 0; f < 5; f++) {
                        const finger = new THREE.Mesh(fingerGeometry, material);
                        const angle = (f / 5) * Math.PI - Math.PI / 2;
                        finger.rotation.z = -Math.PI / 2;
                        finger.position.set(0.26, Math.sin(angle) * 0.17, Math.cos(angle) * 0.17);
                        finger.rotation.x = angle * 0.5;
                        hand.add(finger);
                    }
                    group.add(limb, hand);
                    group.visible = false;
                    roomObj.group.add(group);
                    arms.push({ group, limb, hand, base: { x, z: roomObj.origin.z + z, dx, dz }, ext: 0, state: 'idle', hold: 0, hit: false });
                });
                return arms;
            },
            updateSeekHazards(dt) {
                const sk = this.seekEntity;
                const room = this.currentRoomData;
                if (!sk || !room || room.roomType !== 'seek') return;
                const px = this.playerPos.x, pz = this.playerPos.z;
                sk.arms?.forEach((arm) => {
                    if (arm.state === 'idle' && Math.hypot(px - arm.base.x, pz - arm.base.z) < 6) {
                        arm.state = 'out'; arm.group.visible = true;
                    }
                    if (arm.state === 'out') { arm.ext = Math.min(1, arm.ext + dt * 5.5); if (arm.ext >= 1) { arm.state = 'hold'; arm.hold = 0.45; } }
                    else if (arm.state === 'hold') { arm.hold -= dt; if (arm.hold <= 0) arm.state = 'back'; }
                    else if (arm.state === 'back') { arm.ext = Math.max(0, arm.ext - dt * 2.2); if (arm.ext <= 0) { arm.state = 'done'; arm.group.visible = false; } }
                    if (arm.state === 'idle' || arm.state === 'done') return;
                    const reach = ARM_REACH * arm.ext;
                    arm.limb.scale.y = Math.max(0.001, reach);
                    arm.limb.position.x = reach / 2;
                    arm.hand.position.x = reach;
                    arm.hand.rotation.x = Math.sin(performance.now() * 0.02) * 0.25;
                    if (!arm.hit && arm.ext > 0.65 && !this.isHiding) {
                        // Anything along the whole limb, from the wall to the fingertips, can grab the player.
                        if (touchesArm(this.playerPos, arm.base, reach, 0.5)) {
                            arm.hit = true;
                            this.slowTimer = 0.9;
                            this.screenShake = Math.max(this.screenShake, 0.2);
                            this.sound.playHeartbeat();
                            this.damagePlayer(10, 'Shadow arms', 'Keep away from the walls in the Seek hall: they are full of grasping hands.');
                            this.showBanner(`🖐️ Shadow hands grabbed you! (-${this.scaledDamage(10)} Vitality)`);
                        }
                    }
                });
                room.roomLights.forEach((entry) => {
                    if (entry.dead || !entry.hangsAt) return; // only the chandeliers can be torn down
                    const lightZ = room.origin.z + entry.group.position.z;
                    const beside = px - entry.hangsAt.x;
                    if (!entry.fall && sk.chaseTime > 0.3 && Math.hypot(beside, pz - lightZ) < 3.4) {
                        entry.fall = { t: 0, v: 0 };
                        this.sound.playLightFlicker();
                    }
                    if (!entry.fall) return;
                    const fall = entry.fall;
                    fall.t += dt;
                    if (fall.t < 0.85) {
                        entry.group.position.x = entry.hangsAt.x + Math.sin(fall.t * 60) * 0.05;
                    } else {
                        fall.v += 24 * dt;
                        entry.group.position.y -= fall.v * dt;
                        if (entry.group.position.y <= 0.75) {
                            entry.group.position.y = 0.75;
                            entry.dead = true;
                            entry.group.position.x = entry.hangsAt.x;
                            this.screenShake = Math.max(this.screenShake, 0.3);
                            this.sound.playDoorOpen();
                            if (Math.hypot(beside, pz - lightZ) < 1.7 && !this.isHiding) {
                                this.damagePlayer(28, this.floorNow === 2 ? 'Falling lamp' : 'Falling chandelier', 'Seek brings the ceiling down. Do not linger under the lamps while it chases you!');
                                this.showBanner(`💥 A ${this.floorNow === 2 ? 'lamp' : 'chandelier'} crashed down on you! (-${this.scaledDamage(28)} Vitality)`);
                            }
                        }
                    }
                });
            },
            spawnRushOrAmbush(isAmbush = false, fromNetwork = false) {
                if (this.rushEntity || !this.currentRoomData) return;
                if (!fromNetwork) {
                    this.multiplayer.broadcast({ type: 'spawnEntity', entityType: isAmbush ? 'ambush' : 'rush', room: this.currentRoomNum });
                }

                this.sound.playLightFlicker(); // updateRoomLightDim makes the lamps flicker with it
                this.maybeShowGuidingHint?.(isAmbush ? 'ambush' : 'rush');
                this.showBanner(isAmbush ? '🟢 Lights flickered wildly... AMBUSH is rebounding!' : castOf('rush', this.sessionSeed) === 'clatter' ? '⚡ Iron rattles in the dark... Hide in a Wardrobe [E] NOW!' : '⚡ The lights flickered... Hide in a Wardrobe [E] NOW!');

                const group = new THREE.Group();
                const kind = isAmbush ? 'ambush' : castOf('rush', this.sessionSeed);
                const creature = createCreature(kind);
                creature.play('fly');
                const face = creature.mesh;
                // Models look toward +z, but the first charge runs toward -z.
                face.rotation.y = Math.PI;
                const glow = new RoomLight(isAmbush ? 0x3dffa2 : 0xff6a24, 3.4, 22);
                glow.priority = 6;
                glow.position.set(0, 0.2, 2.1); // in front of the face, so it lights itself
                face.add(glow);
                group.add(face);
                // Seen from the far end of the halls: fire that the haze does not swallow. It fades as he comes close and his face takes over.
                const blaze = createHalo(isAmbush ? 0x4dffae : 0xff5a1c, 5.2, 0.9);
                blaze.material.fog = false;
                blaze.userData.isGlow = false;
                blaze.position.z = 1.9;
                const eyes = [-0.42, 0.42].map((x) => {
                    const eye = createHalo(isAmbush ? 0xd8fff0 : 0xffd9a0, 0.75, 1);
                    eye.material.fog = false;
                    eye.userData.isGlow = false;
                    eye.position.set(x, 0.42, 2.1); // before his face, not inside it
                    return eye;
                });
                face.add(blaze, ...eyes);

                const auraGeo = new THREE.BufferGeometry();
                const pArr = new Float32Array(80 * 3);
                for (let i = 0; i < 80; i++) {
                    const a = Math.random() * Math.PI * 2, r = 1.0 + Math.random() * 1.4;
                    pArr[i * 3] = Math.cos(a) * r; pArr[i * 3 + 1] = Math.sin(a) * r; pArr[i * 3 + 2] = (Math.random() - 0.5) * 1.5;
                }
                auraGeo.setAttribute('position', new THREE.BufferAttribute(pArr, 3));
                const auraPts = new THREE.Points(auraGeo, new THREE.PointsMaterial({ color: isAmbush ? 0x4be8a0 : 0xff8a3c, size: 0.07, transparent: true, opacity: 0.85 }));
                group.add(auraPts);

                const warning = RUSH_WARNING_SECONDS * (this.difficulty?.warning ?? 1);
                // It starts at the far end of the rooms standing open behind you, so you can see it come down the hall.
                const halls = this.openRooms?.() ?? [];
                const startZ = halls.length > 1 ? halls[Math.max(0, halls.length - 3)].originZ - 1.5 : this.currentRoomData.origin.z + 25;
                const endZ = this.currentRoomData.origin.z - this.currentRoomData.length - 4;
                group.position.set(0, 1.9, startZ);
                this.scene.add(group);

                this.rushEntity = { id: this.nextEntityId(isAmbush ? 'ambush' : 'rush'), kind, isAmbush, mesh: group, face, creature, auraPts, far: [blaze, ...eyes], startZ, endZ, dir: -1, reboundsLeft: isAmbush ? 3 : 0, speed: isAmbush ? 28 : 21, delayTimer: warning, warning };
                this.updateHUD();
            },
            spawnScreech(fromNetwork = false) {
                if (this.screechEntity || !this.isAlive) return;
                if (!fromNetwork) this.multiplayer.broadcast({ type: 'spawnEntity', entityType: 'screech', room: this.currentRoomNum });
                this.sound.playScreechPsst();
                document.getElementById('screech-indicator').classList.remove('hidden');

                const behindAngle = this.yaw + Math.PI + (Math.random() - 0.5) * 1.1;
                const creature = createCreature('screech');
                creature.play('whisper');
                const { mesh } = creature;
                const glow = new RoomLight(0xffe2b0, 1.5, 4.5);
                glow.priority = 6;
                glow.position.set(0.25, 0.3, 1.1);
                mesh.add(glow);
                const offset = { x: -Math.sin(behindAngle) * 2.7, z: -Math.cos(behindAngle) * 2.7 };
                const spot = screechSpot(this.playerPos, offset, this.roomOfPlayer());
                mesh.position.set(spot.x, this.playerPos.y + 0.22, spot.z);
                mesh.lookAt(this.camera.position);
                this.scene.add(mesh);

                this.screechEntity = { id: this.nextEntityId('screech'), mesh, creature, offset, timer: 2.8 * (this.difficulty?.warning ?? 1), stareProgress: 0 };
                this.updateHUD();
            },
            spawnEyes(roomObj, fromNetwork = false) {
                if (this.eyesEntity) return;
                if (!fromNetwork) this.multiplayer.broadcast({ type: 'spawnEntity', entityType: 'eyes', room: this.currentRoomNum });

                const group = new THREE.Group();
                const creature = createCreature('eyes');
                creature.play('descend', { next: 'hang' });
                const glow = new RoomLight(0xb070ff, 2.4, 16);
                glow.priority = 4;
                glow.position.set(0, 0.3, 1.7);
                group.add(creature.mesh, glow);
                const free = roomObj.plan?.eyes ?? { x: 0, z: -roomObj.length * (roomObj.roomType === 'courtyard' ? 0.3 : 0.55) }; // on the path there, not inside the fountain
                group.position.set(free.x, 2.05, roomObj.origin.z + free.z);
                this.scene.add(group);

                this.eyesEntity = { id: this.nextEntityId('eyes'), mesh: group, creature, baseY: 2.05, age: 0 };
                this.showBanner('👁️ Eyes appeared! Look down at the carpet while passing!');
                this.updateHUD();
            },
            /** `patrol` is a loop of room-local { x, z } points. A room without one gets a simple round. */
            spawnFigure(originVec, length, patrol = null) {
                const kind = castOf('figure', this.sessionSeed);
                const creature = createCreature(kind);
                creature.play('prowl');
                const group = creature.mesh;
                const figLight = new RoomLight(kind === 'stoker' ? 0xff7a2a : 0xff5a3a, 1.7, 11);
                figLight.priority = 3;
                figLight.position.set(0, kind === 'stoker' ? 1.55 : 2.9, 1.5); // the Stoker carries his fire in his chest
                group.add(figLight);

                group.position.set(0, 0, originVec.z - length * 0.5);
                this.scene.add(group);
                this.figureEntity = { id: this.nextEntityId('figure'), kind, mesh: group, creature, listenIn: 5, pause: 0, stagger: 0, patrol: patrol?.map(({ x, z }) => ({ x: originVec.x + x, z: originVec.z + z })) ?? null, next: 0 };
                this.updateHUD();
            },
            /** Walks the Figure toward a point, round the furniture. Returns whether it has got there. */
            walkFigure(f, target, speed, dt) {
                const room = this.currentRoomData;
                f.grid ??= createWalkGrid(room);
                f.replanIn = Math.max(0, (f.replanIn ?? 0) - dt);
                const moved = !f.goal || Math.hypot(target.x - f.goal.x, target.z - f.goal.z) > 0.1;
                if (lineClear(room.colliders, f.mesh.position, target, f.grid.clearance)) {
                    f.path = [{ x: target.x, z: target.z }]; // nothing in the way
                    f.goal = null;
                } else if (moved && f.replanIn <= 0) {
                    f.path = findPath(f.grid, f.mesh.position, target);
                    f.goal = { x: target.x, z: target.z };
                    f.replanIn = FIGURE_REPLAN_SECONDS;
                } else if (moved) {
                    walkPath(f.mesh.position, f.path ?? [], speed * dt);
                    return false;
                }
                return walkPath(f.mesh.position, f.path, speed * dt);
            },
            /** Where somebody is walking in this room just now: this player, and teammates who are not crouching or hiding. */
            stepsInRoom() {
                const { forward, backward, left, right } = this.moveState;
                const mine = feetHeard({ moving: forward || backward || left || right, crouching: this.isCrouching, hiding: this.isHiding || Boolean(this.lockView), down: Boolean(this.down) });
                const mates = this.multiplayer?.remotePlayers;
                return [...(mine ? [this.playerPos] : []), ...(mates ? mateSteps(mates.values(), this.currentRoomNum, this.multiplayer.botId) : [])];
            },
            /** A loud noise, such as the main lever: the Figure goes there. */
            hunterHears(place) {
                if (this.figureEntity) Object.assign(this.figureEntity, { heard: hearAt(place, 'noise'), pause: 0 });
            },
            /** The room the player really stands in, which may be one behind the newest door. */
            roomOfPlayer() {
                const open = this.openRooms?.() ?? [];
                return (open.length && this.hotelRooms.get(roomAt(open, this.playerPos.z).roomNum)) || this.currentRoomData;
            },
            /** After a resumed save puts the player down: the Figure at the far end of its round, and Seek behind. */
            keepClearOfMonsters() {
                const { x, z } = this.playerPos;
                const f = this.figureEntity;
                if (f) f.heard = null; // it has forgotten where you were
                if (f?.patrol) {
                    const away = (point) => Math.hypot(point.x - x, point.z - z);
                    f.next = f.patrol.reduce((far, point, index) => (away(point) > away(f.patrol[far]) ? index : far), 0);
                    f.mesh.position.set(f.patrol[f.next].x, 0, f.patrol[f.next].z);
                }
                if (this.seekEntity) this.playerPos.z = Math.min(z, this.currentRoomData.origin.z - 3);
            },
            spawnSeekChase(roomObj, fromNetwork = false) {
                if (this.seekEntity) return;
                if (!fromNetwork) this.multiplayer.broadcast({ type: 'spawnEntity', entityType: 'seek', room: this.currentRoomNum });
                this.showBanner('🏃 RUN! SEEK IS CHASING YOU! Sprint toward the glowing blue door!');
                // It claws itself up out of the floor behind you, and only then gives chase.
                const creature = createCreature('seek');
                creature.play('rise', { next: 'run' });
                const group = creature.mesh;
                const glow = new RoomLight(0xa9c4ff, 2.6, 15);
                glow.priority = 4;
                glow.position.set(0, 2.3, 1.4);
                group.add(glow);

                group.position.set(0, 0, roomObj.origin.z - 0.9);
                this.scene.add(group);
                this.seekEntity = { id: this.nextEntityId('seek'), mesh: group, creature, speed: 9.0, chaseTime: 0, delay: SEEK_RISE_SECONDS, arms: this.buildSeekHazards(roomObj), along: 0, preyAlong: null };
                const { route } = roomObj.plan ?? {};
                if (route) this.seekEntity.route = measureRoute(route.map(({ x, z }) => ({ x: roomObj.origin.x + x, z: roomObj.origin.z + z })));
                this.playerPos.z = Math.min(this.playerPos.z, roomObj.origin.z - 3); // it rises behind you, not around you
                this.maybeShowGuidingHint?.('seek');
                this.updateHUD();
            },
            tryCrucifixBanish(entityName) {
                const equipped = this.inventory[this.selectedSlot];
                if (equipped && equipped.id === 'crucifix') {
                    this.consumeItem('crucifix', 1);
                    this.sound.playCrucifixBanish();
                    const vig = document.getElementById('vignette-layer');
                    vig.classList.add('crucifix-glow');
                    setTimeout(() => vig.classList.remove('crucifix-glow'), 1200);
                    this.showBanner(`✝️ CRUCIFIX ACTIVATED! Banished ${entityName}!`);
                    return true;
                }
                return false;
            },
            /** The creature lunges at the camera. Drawn as part of the scene, so it is lit and graded like everything else. */
            triggerJumpscareVisual(type) {
                this.endJumpscare();
                const creature = createCreature(type);
                creature.play(JUMPSCARES[type].clip, { next: '' });
                creature.mesh.position.y = -JUMPSCARES[type].face;
                const holder = new THREE.Group();
                const light = new RoomLight(type === 'ambush' ? 0xc8ffe0 : 0xffd2a8, 3.4, 6);
                light.position.set(0.5, 0.9, JUMPSCARES[type].near * 0.8);
                holder.add(creature.mesh, light);
                holder.scale.setScalar(JUMPSCARE_SCALE);
                holder.traverse((part) => { part.frustumCulled = false; });
                this.viewmodel.root.visible = false; // nothing between you and it
                this.camera.add(holder);
                this.lights?.snap();
                this.hurtPulse = 1;
                this.jumpscare = { type, holder, creature, time: 0 };
            },
            updateJumpscare(dt) {
                const scare = this.jumpscare;
                if (!scare) return;
                scare.time += dt;
                if (scare.time > JUMPSCARE_SECONDS) { this.endJumpscare(); return; }
                const arrive = 1 - (1 - Math.min(1, scare.time / 0.2)) ** 3;
                const jolt = 0.05 * (1 - scare.time / JUMPSCARE_SECONDS);
                const distance = JUMPSCARES[scare.type].near * (3.2 - 2.2 * arrive);
                scare.holder.position.set((Math.random() - 0.5) * jolt, (Math.random() - 0.5) * jolt, -distance * JUMPSCARE_SCALE);
                scare.holder.rotation.z = (Math.random() - 0.5) * 0.12;
                scare.creature.update(dt);
            },
            endJumpscare() {
                if (!this.jumpscare) return;
                this.disposeEntityMesh(this.jumpscare.holder);
                this.viewmodel.root.visible = true;
                this.jumpscare = null;
            },
            updateEntities(dt, elapsed, lookDir) {
                this.updateRoomLightDim(dt);
                this.updateGloam(dt);
                this.updateGuests?.(dt, lookDir);
                this.updateSmallOnes?.(dt);
                this.updateConcierge?.(dt);
                this.updateSeekHazards(dt);
                this.updateLeavingEntities(dt);
                if (this.rushEntity) {
                    const r = this.rushEntity;
                    if (r.auraPts) r.auraPts.rotation.z += dt * 4.5;
                    r.creature?.update(dt);
                    const farOff = r.far && Math.max(0, Math.min(1, (r.mesh.position.distanceTo(this.playerPos) - 7) / 12));
                    r.far?.forEach((light, i) => { light.material.opacity = farOff * (r.delayTimer > 0 ? 0.25 : 1) * (i ? 1 : 0.62 + Math.sin(elapsed * 21) * 0.1); });
                    const turn = (Math.PI / AMBUSH_TURN_SECONDS) * dt;
                    r.face.rotation.y += THREE.MathUtils.clamp((r.dir === -1 ? Math.PI : 0) - r.face.rotation.y, -turn, turn);
                    if (r.delayTimer > 0) {
                        r.delayTimer -= dt;
                    } else {
                        const before = r.mesh.position.z;
                        r.mesh.position.z += r.dir * r.speed * dt;
                        this.breakLamps?.(before, r.mesh.position.z);
                        const distToPlayer = r.mesh.position.distanceTo(this.playerPos);
                        if (distToPlayer < 16) this.screenShake = Math.max(this.screenShake, (1 - distToPlayer / 16) * 0.14);

                        // It fills the hall from wall to wall: only a wardrobe saves you, not standing to one side.
                        if (Math.abs(r.mesh.position.z - this.playerPos.z) < 2.6 && !this.isHiding && !this.godmode && !this.atPeace()) {
                            const name = r.isAmbush ? 'Ambush' : r.kind === 'clatter' ? 'Clatter' : 'Rush';
                            if (this.tryCrucifixBanish(name)) { this.sendOff('rushEntity', r.kind ?? 'rush'); return; }
                            this.sound.playScare(r.kind ?? 'rush');
                            this.triggerJumpscareVisual(r.kind ?? 'rush');
                            this.disposeEntityMesh(r.mesh);
                            this.rushEntity = null;
                            this.damagePlayer(100, name, r.isAmbush
                                ? 'Ambush rebounds multiple times! Hop in and out of wardrobes to avoid Hide.'
                                : r.kind === 'clatter' ? 'When iron rattles far away and the lamps flicker, climb into a Wardrobe [E] at once!'
                                : 'Whenever chandeliers flicker and rumble, hide inside a Wardrobe [E] right away!');
                            return;
                        }

                        if ((r.dir === -1 && r.mesh.position.z <= r.endZ) || (r.dir === 1 && r.mesh.position.z >= r.startZ)) {
                            if (r.reboundsLeft > 0) {
                                r.reboundsLeft--; r.dir *= -1;
                                this.showBanner(`🟢 Ambush is rebounding! (${r.reboundsLeft + 1} pass remaining)`);
                            } else {
                                this.disposeEntityMesh(r.mesh);
                                this.rushEntity = null;
                                this.showBanner('The entity has passed. It is safe to come out.');
                            }
                        }
                    }
                }

                if (this.screechEntity) {
                    const s = this.screechEntity;
                    if (!this.isHiding) s.timer -= dt; // it cannot get at you in a wardrobe
                    if (s.offset) { // it keeps hanging behind you while you walk on
                        const spot = screechSpot(this.playerPos, s.offset, this.roomOfPlayer());
                        const follow = share(dt, 8);
                        s.mesh.position.x += (spot.x - s.mesh.position.x) * follow;
                        s.mesh.position.z += (spot.z - s.mesh.position.z) * follow;
                    }
                    s.mesh.lookAt(this.camera.position);
                    s.creature?.update(dt);
                    const dot = lookDir.dot(s.mesh.position.clone().sub(this.camera.position).normalize());
                    if (dot > 0.84) {
                        s.stareProgress += dt;
                        if (s.stareProgress > 0.24) {
                            this.sound.playDoorOpen();
                            this.sendOff('screechEntity', 'screech');
                            document.getElementById('screech-indicator').classList.add('hidden');
                            this.showBanner('🔦 You stared down Screech and scared it away!');
                        }
                    } else if (s.timer <= 0) {
                        if (this.godmode || this.tryCrucifixBanish('Screech')) this.sendOff('screechEntity', 'screech');
                        else {
                            this.sound.playScare('screech');
                            this.triggerJumpscareVisual('screech');
                            this.screenShake = 0.25;
                            this.damagePlayer(38, 'Screech', 'When you hear "Psst!" in dark rooms, spin around immediately and stare at Screech.');
                            this.disposeEntityMesh(s.mesh); this.screechEntity = null;
                        }
                        document.getElementById('screech-indicator').classList.add('hidden');
                    }
                }

                if (this.eyesEntity) {
                    const eMesh = this.eyesEntity.mesh;
                    this.eyesEntity.age = (this.eyesEntity.age ?? 0) + dt;
                    eMesh.position.y = this.eyesEntity.baseY + Math.sin(elapsed * 1.7) * 0.12;
                    // The whole chandelier creaks round toward you; the eyes get there first.
                    const turn = Math.atan2(this.playerPos.x - eMesh.position.x, this.playerPos.z - eMesh.position.z) - eMesh.rotation.y;
                    eMesh.rotation.y += Math.atan2(Math.sin(turn), Math.cos(turn)) * share(dt, 1.2);
                    this.eyesEntity.creature?.update(dt);
                    this.eyesEntity.creature?.stareAt(this.camera.position, elapsed);
                    const dot = lookDir.dot(eMesh.position.clone().sub(this.camera.position).normalize());
                    if (this.eyesEntity.age >= EYES_HARMLESS_SECONDS && !this.godmode && dot > 0.65 && eMesh.position.distanceTo(this.playerPos) < 16 && lineClear(innerWalls(this.currentRoomData), eMesh.position, this.playerPos) && this.playerPos.z <= (this.currentRoomData?.origin?.z ?? Infinity) && !this.isHiding) {
                        if (this.tryCrucifixBanish('Eyes')) {
                            this.sendOff('eyesEntity', 'eyes');
                            document.getElementById('vignette-layer').classList.remove('eyes-aura');
                            return;
                        }
                        document.getElementById('vignette-layer').classList.add('eyes-aura');
                        this.damagePlayer(22 * dt, 'Eyes', 'Never look directly into Eyes! Look down at the floor while passing.');
                    } else {
                        document.getElementById('vignette-layer').classList.remove('eyes-aura');
                    }
                }

                if (this.figureEntity?.stagger > 0) { // the crucifix leaves it reeling: it cannot move, hear or grab
                    this.figureEntity.stagger -= dt;
                    this.figureEntity.creature?.update(dt);
                } else if (this.figureEntity) {
                    const f = this.figureEntity;
                    f.patrol ??= defaultPatrol(this.currentRoomData).map(({ x, z }) => ({ x: (this.currentRoomData.origin.x ?? 0) + x, z: this.currentRoomData.origin.z + z }));
                    // It remembers the last place it heard somebody, and every new sound takes the place of the old one.
                    const steps = this.stepsInRoom();
                    if (steps.length) f.heard = hearAt(loudest(f.mesh.position, steps));

                    const prevPos = f.mesh.position.clone();
                    if (f.creature && !f.heard) { // now and then it stops dead and listens
                        f.listenIn -= dt;
                        if (f.listenIn <= 0) {
                            f.listenIn = 8 + Math.random() * 5;
                            f.pause = 2.4;
                            f.creature.play('listen', { next: 'prowl' });
                        }
                    }
                    f.pause = f.heard ? 0 : Math.max(0, (f.pause || 0) - dt);
                    if (f.heard) {
                        f.hunting = true;
                        if (!f.heard.there) f.heard.there = this.walkFigure(f, f.heard, HUNTER_SPEED[f.heard.kind], dt);
                        else f.heard = listenOn(f.heard, dt); // it stands where the sound was
                    } else if (f.pause > 0) {
                        // Standing still.
                    } else {
                        if (f.hunting) { // it lost the sound: pick its round up again at the nearest point
                            const away = (point) => Math.hypot(point.x - f.mesh.position.x, point.z - f.mesh.position.z);
                            f.next = f.patrol.reduce((near, point, index) => (away(point) < away(f.patrol[near]) ? index : near), 0);
                            f.hunting = false;
                        }
                        if (this.walkFigure(f, f.patrol[f.next], HUNTER_SPEED.round, dt)) f.next = (f.next + 1) % f.patrol.length;
                    }
                    const moveDelta = f.mesh.position.clone().sub(prevPos);
                    if (moveDelta.lengthSq() > 0.00001) {
                        const turn = Math.atan2(moveDelta.x, moveDelta.z) - f.mesh.rotation.y;
                        f.mesh.rotation.y += Math.atan2(Math.sin(turn), Math.cos(turn)) * share(dt, 10);
                    }
                    if (f.creature) {
                        if (f.heard?.there) f.creature.play('listen', { fade: 0.25 });
                        else if (!f.pause) f.creature.play(f.heard ? 'charge' : 'prowl', { fade: 0.3 });
                        f.creature.update(dt, moveDelta.length() / Math.max(dt, 0.001));
                    }
                    // Every footfall is heavy: close by, each one shakes your view and thuds through the floor.
                    const walked = Math.hypot(moveDelta.x, moveDelta.z);
                    const footfall = stepOn(f.stepClock ?? 0, walked, walked / Math.max(dt, 0.001));
                    f.stepClock = footfall.clock;
                    if (footfall.landed) {
                        const jolt = stepJolt(Math.hypot(f.mesh.position.x - this.playerPos.x, f.mesh.position.z - this.playerPos.z));
                        if (jolt > 0) {
                            this.screenShake = Math.max(this.screenShake, jolt);
                            this.sound.playHunterStep?.(jolt / STEP_SHAKE.strongest);
                        }
                    }

                    const dist = f.mesh.position.distanceTo(this.playerPos);
                    const heart = heartOf(dist);
                    if (heart) this.sound.playHeartbeat(heart);
                    // Horizontal reach: the entity stands at floor level while playerPos is at eye level.
                    if (Math.hypot(f.mesh.position.x - this.playerPos.x, f.mesh.position.z - this.playerPos.z) < 1.3 && !this.isHiding && !this.godmode && !(this.mercy > 0)
                        && lineClear(this.currentRoomData.colliders, f.mesh.position, this.playerPos)) { // not through a shelf
                        const stoker = f.kind === 'stoker';
                        if (this.tryCrucifixBanish(stoker ? 'the Stoker' : 'Figure')) {
                            f.creature?.play(SEND_OFF.figure.clip, { fade: 0.08, next: 'prowl' });
                            f.stagger = SEND_OFF.figure.seconds;
                            f.pause = 0;
                            return;
                        }
                        this.sound.playScare(f.kind ?? 'figure');
                        this.triggerJumpscareVisual(f.kind ?? 'figure');
                        this.damagePlayer(100, stoker ? 'The Stoker' : 'Figure', `${stoker ? 'The Stoker' : 'The Figure'} is blind but hears every step. Crouch [C], keep your distance, and hide in a wardrobe when he comes.`);
                    }
                }

                if (this.seekEntity) {
                    const sk = this.seekEntity;
                    if (sk.delay > 0) { sk.delay -= dt; sk.creature?.update(dt); return; } // still rising
                    // It gives you the time it takes to rise, then follows the hall and gains on anyone who does not keep running.
                    sk.chaseTime = (sk.chaseTime || 0) + dt;
                    const from = sk.mesh.position.clone();
                    let gap = Math.hypot(from.x - this.playerPos.x, from.z - this.playerPos.z);
                    if (sk.route) {
                        sk.preyAlong = distanceAlong(sk.route, this.playerPos, sk.preyAlong);
                        sk.along = distanceAlong(sk.route, from, sk.along);
                        gap = Math.max(gap, sk.preyAlong - sk.along);
                    }
                    sk.speed = chaseSpeed(gap);
                    // Close behind you it comes straight at you; further back it keeps to the way round the furniture.
                    const straight = !sk.route || (gap < 5 && lineClear(this.currentRoomData.colliders, from, this.playerPos, 0.3));
                    const goal = straight ? this.playerPos : placeAlong(sk.route, sk.along + Math.min(1.6, Math.max(0.6, gap)));
                    const dir = new THREE.Vector3(goal.x - from.x, 0, goal.z - from.z).normalize();
                    sk.mesh.position.add(dir.multiplyScalar(sk.speed * dt));
                    const turn = Math.atan2(dir.x, dir.z) - sk.mesh.rotation.y;
                    sk.mesh.rotation.y += Math.atan2(Math.sin(turn), Math.cos(turn)) * share(dt, 9);
                    const reachFrom = sk.reaching ? 5.3 : 4.5; // a little slack, so it does not flicker between the two
                    sk.reaching = Math.hypot(sk.mesh.position.x - this.playerPos.x, sk.mesh.position.z - this.playerPos.z) < reachFrom;
                    sk.creature?.play(sk.reaching ? 'reach' : 'run');
                    sk.creature?.update(dt, sk.speed);

                    if (Math.hypot(sk.mesh.position.x - this.playerPos.x, sk.mesh.position.z - this.playerPos.z) < 1.55 && !this.godmode && !(this.mercy > 0)) {
                        if (this.tryCrucifixBanish('Seek')) { this.settleSeekHazards(); this.sendOff('seekEntity', 'seek'); return; }
                        this.sound.playScare('seek');
                        this.triggerJumpscareVisual('seek');
                        this.damagePlayer(100, 'Seek', 'Never stop sprinting: follow the pale blue lamps to the door, and use Vitamins [Q] for extra speed!');
                    }
                }
            },
};

export function installLegacyEntityMethods(GameClass) {
  Object.assign(GameClass.prototype, lampMethods, guestMethods, conciergeMethods, smallOneMethods, frightMethods, dripMethods, steamMethods, legacyEntityMethods);
}
