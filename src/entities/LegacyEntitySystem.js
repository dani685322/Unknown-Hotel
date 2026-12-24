import { lampsOut } from '../data/houseRules.js';
import * as THREE from 'three';
import { createCreature, SEND_OFF } from './monsterModels.js';
import { createWalkGrid, findPath, lineClear, walkPath } from './pathing.js';
import { keyRingMethods } from './seekEntrance.js';
import { SCARE_SECONDS, comesTo, joltOf } from './scareTiming.js';
import { coverMethods } from './coverMethods.js';
import { hunterMethods } from './hunter.js';
import { roomAt } from '../world/hotelLayout.js';
import { lampMethods } from './lamps.js';
import { GUESTS, guestMethods } from './guests.js';
import { conciergeMethods } from './concierge.js';
import { liveryMethods } from './livery.js';
import { RACE } from '../core/raceClock.js';
import { smallOneMethods } from './smallOnes.js';
import { frightMethods } from './frights.js';
import { dripMethods } from './drips.js';
import { steamMethods } from './steam.js';
import { chooseEntityEncounter } from '../world/legacyRoomGeneration.js';
import { RoomLight } from '../graphics/LightPool.js';
import { wakeupDanger } from './wakeupRules.js';
import { drizzleDanger, lampsAt } from './drizzleRules.js';
import { runnerDanger, runnerHolds } from './runnerRules.js';
import { auditDanger, auditKeepsDoor } from './auditorRules.js';
import { drizzleMethods } from './drizzle.js';
import { wakeupMethods } from './wakeup.js';
import { auditorMethods } from './auditor.js';
import { runnerMethods } from './runner.js';
import { visitMethods } from './visitMethods.js';
import { keyRunMethods } from './keyRunMethods.js';
import { libraryMethods } from './libraryScene.js';
import { UNVISITED } from './visitClock.js';
import { floorOfRun } from '../world/floors.js';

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

// How each creature fills the screen when it gets you: the height of its face, and how close it comes (both in metres).
const JUMPSCARES = {
  rush: { clip: 'scream', face: 0, near: 2.3 }, ambush: { clip: 'scream', face: 0, near: 2.5 },
  figure: { clip: 'grab', face: 2.45, near: 2.0 }, hush: { clip: 'grab', face: 2.5, near: 1.9 }, turnkey: { clip: 'grab', face: 2.4, near: 2.0 }, seek: { clip: 'grab', face: 1.7, near: 1.6 },
  porter: { clip: 'grab', face: 1.96, near: 2.05 }, linen: { clip: 'grab', face: 1.8, near: 1.3 }, sitter: { clip: 'grab', face: 1.98, near: 1.6 },
  concierge: { clip: 'grab', face: 2.2, near: 0.52 },
  clatter: { clip: 'scream', face: 1.45, near: 2.8 }, stoker: { clip: 'grab', face: 2.3, near: 2.1 },
  livery: { clip: 'grab', face: 1.95, near: 1.7 },
  auditor: { clip: 'charge', face: 0.5, near: 0.95 }, // its lamp, its keys, and its drawer full of coins in your face
};

/** The walls that divide a room from side to side. Nobody can look or be looked at through them; furniture is lower than that. */
export function innerWalls(room) {
  if (!room || (room.roomType !== 'bedrooms' && !['arches', 'screens'].includes(room.variation))) return [];
  room.innerWalls ??= (room.colliders ?? []).filter(({ minX, maxX, minZ, maxZ }) => maxX - minX > 2.5 && maxZ - minZ > 0.45 && maxZ - minZ < 0.8);
  return room.innerWalls;
}
const REPLAN_SECONDS = 0.3;
const JUMPSCARE_SCALE = 0.3; // small and close looks the same as big and far, without poking through walls

export const legacyEntityMethods = {
            ...hunterMethods, // the Butler and the Stoker in the last rooms (hunter.js)
            disposeEntityMesh(mesh) {
                if (!mesh) return;
                mesh.parent?.remove(mesh);
                mesh.traverse((object) => {
                    if (!object.geometry?.userData.shared) object.geometry?.dispose();
                    const materials = Array.isArray(object.material) ? object.material : [object.material];
                    materials.forEach((material) => { if (!material?.userData.shared) material?.dispose(); });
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
                return Boolean(this.rushEntity || this.eyesEntity || this.gloamEntity || this.seekEntity || this.porterEntity || this.linenEntity || this.sitterEntity
                    || this.drizzleEntity || this.newcomerAbout('wakeup') || this.newcomerAbout('runner')
                    || (this.auditorEntity?.state && (auditKeepsDoor(this.auditorEntity.state) || this.auditorEntity.state.mode === 'charges')));
            },
            /** Whether one of the four newcomers asks something of you now. */
            newcomerAbout(kind) {
                if (kind === 'wakeup') return Boolean(this.wakeupEntity && wakeupDanger(this.wakeupEntity.state)); // it comes or rings
                if (kind === 'runner') return Boolean(this.runnerEntity && (runnerDanger(this.runnerEntity.state) || runnerHolds(this.runnerEntity.state)));
                if (kind === 'drizzle') return Boolean(this.drizzleEntity && drizzleDanger(this.drizzleEntity.state)); // from the first tremble until the rain stops
                if (kind === 'auditor') return Boolean(this.auditorEntity?.state && auditDanger(this.auditorEntity.state)); // it counts or charges
                return false;
            },
            /** Whether something other than `kind` is about: the `danger` handed to that newcomer's step, so that nobody has to do two things at once. */
            somethingElseAbout(kind) {
                return Boolean(this.rushEntity || this.eyesEntity || this.gloamEntity || this.seekEntity || this.porterEntity || this.linenEntity || this.sitterEntity)
                    || ['wakeup', 'runner', 'drizzle', 'auditor'].some((other) => other !== kind && this.newcomerAbout(other));
            },
            /** Whether nobody may touch you where you stand: the shop, and the Concierge's corridor, where there is nowhere to hide. */
            atPeace() { return ['lostproperty', 'longhall'].includes(this.roomOfPlayer?.()?.roomType); },
            /** `ringGoesOn`: the Latchkey is after the rest of the party as well, so one of them alone cannot end that. */
            clearAllEntities(ringGoesOn = false) {
                this.clearFrights?.();
                this.clearCover?.();
                if (!ringGoesOn) this.forgetKeyRing?.();
                this.clearLeavingEntities();
                [this.rushEntity, this.screechEntity, this.eyesEntity, this.figureEntity, this.gloamEntity].forEach(ent => {
                    if (ent && ent.mesh) this.disposeEntityMesh(ent.mesh);
                });
                this.currentRoomData?.roomLights?.forEach((entry) => { if (!entry.dead) entry.dim = lampsOut(this.difficulty?.rules, this.currentRoomData.roomType) ? 0 : 1; });
                this.rushEntity = null; this.screechEntity = null; this.eyesEntity = null; this.figureEntity = null; this.gloamEntity = null;
                this.clearLivery?.(); // its clock brings it back if there is still no time
                this.clearGuests?.();
                this.clearConcierge?.();
                this.clearSmallOnes?.();
                this.clearDrizzle?.();
                this.clearWakeup?.();
                this.dryOff?.();
                this.clearAuditor?.();
                this.stopRunners?.(); // whoever is rolled up is out
                document.getElementById('screech-indicator').classList.add('hidden');
            },
            /**
             * Eyes, Figure and Screech belong to one room. Every player runs this when a room is built (clients too),
             * before the new room spawns anything, so nothing follows the run through the next door.
             * The Latchkey stays in its hall by itself: somebody of the party may still be running from it when Door 061 opens.
             * Thimble, the Lodger and the Miscount stay as well: you may still be with them when a teammate opens the door.
             */
            clearRoomBoundEntities() {
                this.clearLeavingEntities();
                this.clearGuests?.();
                this.clearConcierge?.();
                this.clearDrizzle?.(true); // it flies away behind you
                this.clearAuditor?.(true); // it takes its leave behind you
                for (const slot of ['eyesEntity', 'figureEntity', 'screechEntity']) {
                    if (this[slot]) this.disposeEntityMesh(this[slot].mesh);
                    this[slot] = null;
                }
                document.getElementById('screech-indicator').classList.add('hidden');
            },
            evaluateRoomEntitySpawns(roomObj, quiet = false) { // `quiet`: only here, because the others have theirs already
                // In the Hotel nobody comes with the doors: its visitors go by their own clocks (visitMethods.js). A player who joins there asks what is out.
                if (floorOfRun(this.sessionSeed) === 1) { if (quiet) this.askAfterCover?.(true); return; }
                if (UNVISITED.includes(roomObj.roomType)) return; // there is enough to do in these, and the shop is safe; the Latchkey wakes by itself

                if (this.race?.pairs >= RACE.crowd) return; // the Livery is enough
                const encounter = chooseEntityEncounter({
                    roomType: roomObj.roomType,
                    variation: roomObj.variation,
                    roomNum: this.currentRoomNum,
                    sessionSeed: this.sessionSeed,
                    lastEntityRoom: this.lastEntityRoom,
                    chance: (this.difficulty?.chance ?? 1) + (this.lampChance?.() ?? 0),
                    pause: this.difficulty?.pause,
                });
                if (!encounter) return;

                if (encounter !== 'screech') this.lastEntityRoom = this.currentRoomNum; // it keeps to its dark rooms and gives no quiet afterwards
                // The Night Auditor and the Wake-Up Call wait for the leader's word, so a fallen leader's game calls them as well and goes on leading them.
                if (this.multiplayer.party && !this.isAlive && !['auditor', 'wakeup'].includes(encounter)) { // a fallen leader's game stands still, but the others still get their monster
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
                } else if (encounter === 'drizzle') {
                    this.spawnDrizzle(roomObj, quiet);
                } else if (encounter === 'wakeup') {
                    this.spawnWakeup(roomObj, quiet);
                } else if (encounter === 'auditor') {
                    this.spawnAuditor(roomObj, quiet);
                } else if (Object.hasOwn(GUESTS, encounter)) {
                    this.spawnGuest(encounter, quiet);
                }
                if (quiet) this.askAfterCover?.();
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
                const startZ = roomObj.origin.z - roomObj.length + 0.5;
                group.position.set(0, 0, startZ);
                this.scene.add(group);
                this.sound.playLightFlicker();
                this.showBanner('🕯️ The lamps are dying, one by one. Keep a flame lit or hide in a wardrobe!', 5000);
                this.maybeShowHint?.('gloam');
                this.gloamEntity = { id: this.nextEntityId('gloam'), mesh: group, creature, blobs, material, room: roomObj, front: startZ, speed: 4.4, delay: 2.4 * (this.difficulty?.warning ?? 1), age: 0 };
                this.updateHUD();
            },
            /** Smoothly dims the lamps: a little for those who bring their own light, and all behind the front of Gloam. */
            updateRoomLightDim(dt) {
                const room = this.currentRoomData;
                if (!room?.roomLights) return;
                const light = this.eyesEntity || this.rushEntity?.isAmbush; // the Gazelier and the Girandole
                const gloam = this.gloamEntity?.room === room ? this.gloamEntity : null;
                const rain = this.drizzleEntity?.room === room ? lampsAt(this.drizzleEntity.state) : 1; // they sink while it rains, never flicker
                const smooth = 1 - Math.exp(-dt * 7);
                this.activeRooms?.forEach((other) => {
                    if (other !== room) other.roomLights?.forEach((entry) => { entry.dim = (entry.dim ?? 1) + ((entry.dead || lampsOut(this.difficulty?.rules, other.roomType) ? 0 : 1) - (entry.dim ?? 1)) * smooth; });
                });
                room.roomLights.forEach((entry) => {
                    let target = lampsOut(this.difficulty?.rules, room.roomType) ? 0 : room.dimTo ?? 1; // the power house has hardly any light until the main lever is pulled
                    if (entry.dead) target = 0;
                    else {
                        if (light) target = Math.min(target, 0.5); // so that their light on the floor is easy to see
                        if (this.liveryEntity) target = Math.min(target, Math.abs(room.origin.z + (entry.group?.position.z ?? 0) - this.liveryEntity.mesh.position.z) < 9 ? 0.05 : 1); // the lamps go out where they pass
                        if (gloam) {
                            const lightZ = room.origin.z + (entry.group?.position.z ?? 0);
                            if (lightZ < gloam.front - 1.5) target = Math.min(target, 0.04);
                            else if (lightZ < gloam.front + 4) target = Math.min(target, 0.5);
                        }
                        target = Math.min(target, rain);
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
                    const lit = item && ['lighter', 'flashlight'].includes(item.id) && this.itemLightOn && item.charges > 0 && !(item.id === 'lighter' && this.lighterWet > 0);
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
            /** Walks somebody toward a point, round the furniture. Returns whether they have got there. */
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
                    f.replanIn = REPLAN_SECONDS;
                } else if (moved) {
                    walkPath(f.mesh.position, f.path ?? [], speed * dt);
                    return false;
                }
                return walkPath(f.mesh.position, f.path, speed * dt);
            },
            /** The room the player really stands in, which may be one behind the newest door. */
            roomOfPlayer() {
                const open = this.openRooms?.() ?? [];
                return (open.length && this.hotelRooms.get(roomAt(open, this.playerPos.z).roomNum)) || this.currentRoomData;
            },
            /** Whoever gets up again, or comes back to a saved run, is left alone for a moment, and the hunter of the last room forgets where they were. */
            keepClearOfMonsters() { this.spareFromStaff?.(); this.keepHunterClear(); },
            tryCrucifixBanish(entityName) {
                const equipped = this.inventory[this.selectedSlot];
                if (equipped && equipped.id === 'crucifix' && this.signUp > 0) { // only while you hold it up
                    this.consumeItem('crucifix', 1);
                    this.sound.playDoorSign();
                    const vig = document.getElementById('vignette-layer');
                    vig.classList.add('crucifix-glow');
                    setTimeout(() => vig.classList.remove('crucifix-glow'), 1200);
                    this.showBanner(`🔕 “Do not disturb.” ${entityName[0].toUpperCase() + entityName.slice(1)} has to respect that.`);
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
                const light = new RoomLight(0xffd2a8, 3.4, 6);
                light.position.set(0.5, 0.9, JUMPSCARES[type].near * 0.8);
                holder.add(creature.mesh, light);
                holder.scale.setScalar(JUMPSCARE_SCALE);
                holder.traverse((part) => { part.frustumCulled = false; });
                this.viewmodel.root.visible = false; // nothing between you and it
                this.camera.add(holder);
                this.lights?.snap();
                this.hurtPulse = 1;
                this.jumpscare = { type, holder, creature, light, seconds: SCARE_SECONDS, time: 0 };
            },
            updateJumpscare(dt) {
                const scare = this.jumpscare;
                if (!scare) return;
                scare.time += dt;
                if (scare.time > scare.seconds) { this.endJumpscare(); return; }
                const jolt = joltOf(scare.time);
                const distance = JUMPSCARES[scare.type].near * comesTo(scare.time);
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
                this.updateKeyRing?.(dt);
                this.updateKeyRun?.(dt);
                this.updateLeavingEntities(dt);
                this.updateCover?.(dt, elapsed);
                this.updateHunter(dt);
                this.stepVisits?.(dt);
            },
};

export function installLegacyEntityMethods(GameClass) {
  Object.assign(GameClass.prototype, keyRingMethods, keyRunMethods, libraryMethods, coverMethods, lampMethods,guestMethods, conciergeMethods, liveryMethods, smallOneMethods, frightMethods, dripMethods, steamMethods, drizzleMethods, wakeupMethods, auditorMethods, runnerMethods, visitMethods, legacyEntityMethods);
}
