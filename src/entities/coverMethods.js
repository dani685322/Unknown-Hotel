// Those who come through the halls: the Rosace, Clatter, the Girandole and the Gazelier. Here they are called, moved, heard and told to the party.
// Their rules are in coverRules.js, what they leave on floors and ceilings in coverDrawing.js. Added to the game's class.
// The first three share the place `rushEntity`: whoever stands there is about, from the first warning until it is gone.
import * as THREE from 'three';
import { innerWalls } from './LegacyEntitySystem.js';
import { createCreature } from './monsterModels.js';
import { measureRoute, placeAlong } from './chase.js';
import {
  CLATTER, COVER_WORDS, GAZELIER, GIRANDOLE, ROSACE, archesOf, clatterAt, createClatter, createGazelier, createGirandole, createRosace, framesOf, gazelierAt, gazelierBurns, gazelierSpot, hasRails,
  mergeMirrors, mirrorHits, mirrorSpots, mirrorState, mirrorStep, railsOf, railsThrough, readSeconds, stepClatter, stepGazelier, stepRosace, turnMirror, underCover,
} from './coverRules.js';
import { Crumbs, RAIL_TOP, candleWay, createBeams, createMirror, growCracks, hangCracks, hasPage, layTrack, lightBeams } from './coverDrawing.js';
import { RoomLight } from '../graphics/LightPool.js';
import { createHalo } from '../graphics/Glow.js';
import { visitorFits } from '../world/legacyRoomGeneration.js';
import { castOf, floorOfRun } from '../world/floors.js';
import { GUESTS } from './guests.js';

const HALLS_BACK = 3; // it starts this many halls behind the newest door, so that you see it coming
const UNDER_CEILING = 0.8; // how far the middle of the Rosace hangs below it
const BESIDE_LAMP = 1.6; // metres it keeps away from what hangs in the middle
const FLIES_AT = 1.9; // height of the Girandole's middle
const IN_GLASS = 0.27; // how small it is while it waits in a mirror
const HANGS_AT = 2.9; // height of the Gazelier's middle: nobody bumps into its glass
const CANDLE = 0xffb866;
const GAS = 0xffd27a;
const FLOODED = 0.06; // rails and light lie above the water of the Drowned Cellars
const TURNS_IN = 0.5; // seconds a mirror takes to turn round
const ASKED = 5000; // milliseconds in which an answer about this room counts

const flat = (a, b) => Math.hypot(a.x - b.x, a.z - b.z);
const smooth = (t) => { const p = Math.max(0, Math.min(1, t)); return p * p * (3 - 2 * p); };
const capital = (name) => name[0].toUpperCase() + name.slice(1);
const NOBODY = [];
/** The player whose game this is, as the rules want to see them. One of each, so that no frame has to make new ones. Whoever lies on the floor counts as hidden: nobody looks for them. */
const me = { x: 0, z: 0, hiding: false, since: 0 };
const sight = { z: 0, cover: null };
const look = { players: NOBODY, walls: NOBODY };

/** How high the ceiling hangs, measured once in every room: many rooms have beams, vaults or pipes under it. */
export function ceilingOf(room, camera) {
  if (room.ceilingAt) return room.ceilingAt;
  const plain = room.height ?? 4.8;
  room.ceilingAt = plain;
  if (!hasPage() || !room.group) return plain;
  const solid = [];
  room.group.updateMatrixWorld(true);
  room.group.traverse((part) => { if (part.isMesh && !part.userData.isGlow) solid.push(part); });
  const ray = new THREE.Raycaster(new THREE.Vector3(), new THREE.Vector3(0, 1, 0), 0, 16);
  ray.camera = camera;
  const found = [];
  for (const share of [0.15, 0.27, 0.39, 0.5, 0.61, 0.73, 0.85]) for (const x of [-1.7, 1.7]) {
    ray.ray.origin.set(x, 3.3, room.origin.z - room.length * share);
    const [hit] = ray.intersectObjects(solid, false);
    if (hit) found.push(hit.point.y);
  }
  found.sort((a, b) => a - b);
  if (found.length) room.ceilingAt = Math.max(3.6, Math.min(plain, found[Math.floor(found.length * 0.35)])); // the lowest places are beams, the highest lie between them
  return room.ceilingAt;
}

/** The train as it stands on its rails, with its lamp in front. */
function buildTrain() {
  const mesh = new THREE.Group();
  const creature = createCreature('clatter');
  const lamp = new RoomLight(0xffc37a, 3, 17);
  lamp.priority = 6;
  lamp.position.set(0, 1.7, 1.9);
  mesh.add(creature.mesh, lamp);
  if (hasPage()) {
    const halo = createHalo(0xffcf8c, 2.2, 0.8);
    halo.userData.isGlow = false; // the lamp of a train is seen from afar, also when lamp glow is turned off
    halo.position.set(0, 1.7, 1.35);
    mesh.add(halo);
  }
  creature.play('fly');
  return { mesh, creature };
}

/**
 * The line of the rails you see in the Old Railway. They follow the way through, but take its bends more gently (rail_u in blender/railway_room.py):
 * every place is the middle of nine on the way, 1.8 m back and forth. That lies within a hand or two of the modelled rails.
 */
export function gentleLine(route) {
  const line = measureRoute(route);
  const points = [];
  for (let along = 0; along < line.total; along += 0.7) {
    let [x, z] = [0, 0];
    for (let k = -4; k <= 4; k++) { const at = placeAlong(line, along + k * 0.45); x += at.x / 9; z += at.z / 9; }
    points.push({ x, z });
  }
  return [...points, route.at(-1)];
}

export const coverMethods = {
  // ---------------------------------------------------------------- who is called
  /** The Rosace, or Clatter on its rails in the Cellars, or with `isAmbush` the Girandole. Nobody comes where the room does not suit them. */
  spawnRushOrAmbush(isAmbush = false, fromNetwork = false) {
    const room = this.currentRoomData;
    if (!room) return;
    if (!visitorFits(isAmbush ? 'ambush' : 'rush', room, floorOfRun(this.sessionSeed))) return;
    if (this.rushEntity?.timetable) this.hideTrain(); // whoever is called goes before the timetable
    if (this.rushEntity) return;
    if (!fromNetwork) this.multiplayer.broadcast({ type: 'spawnEntity', entityType: isAmbush ? 'ambush' : 'rush', room: this.currentRoomNum });
    this.clearTraces();
    const kind = isAmbush ? 'ambush' : castOf('rush', this.sessionSeed);
    if (kind === 'ambush') this.callGirandole(room);
    else if (kind === 'clatter') this.callClatter();
    else this.callRosace(room);
    this.maybeShowHint?.(kind);
    this.updateHUD();
  },

  /** The halls standing open, from the first one it can come through to the newest, at most HALLS_BACK: { plan, room }. */
  hallsFor(suits) {
    const halls = [];
    const open = this.openRooms();
    for (let i = open.length - 1; i >= 0 && halls.length < HALLS_BACK; i--) {
      const room = this.createRoom(open[i].roomNum);
      if (!suits(room)) break;
      halls.unshift({ plan: open[i], room });
    }
    return halls;
  },

  // ---------------------------------------------------------------- the Rosace
  callRosace(room) {
    const halls = this.hallsFor((one) => visitorFits('rush', one, floorOfRun(this.sessionSeed)));
    const { plan } = halls.at(-1);
    // Behind you if a hall stands open there, else right behind the door you came in by.
    const startZ = halls.length > 1 ? halls[0].plan.originZ - 1.5 : plan.originZ + 1.5;
    const state = createRosace({ startZ, endZ: plan.endZ - 4, length: plan.originZ - plan.endZ, factor: this.difficulty?.warning });
    const cover = { frames: halls.flatMap((hall) => framesOf(hall.plan)), arches: halls.flatMap((hall) => archesOf(innerWalls(hall.room))) };
    const mesh = new THREE.Group();
    const creature = createCreature('rush');
    creature.play('fly');
    creature.mesh.rotation.y = Math.PI; // models look toward +z, and it goes the other way
    const glow = new RoomLight(0xffdcae, 1.5, 9); // pale plaster shows in the light it throws back
    glow.priority = 5;
    glow.position.set(0, -1.1, -1.2);
    mesh.add(creature.mesh, glow);
    mesh.visible = false; // until it breaks out
    this.scene.add(mesh);
    const way = this.ceilingWay(halls, startZ);
    mesh.position.set(way[0].x, way[0].y, startZ);
    this.rushEntity = { id: this.nextEntityId('rush'), kind: 'rush', isAmbush: false, mesh, creature, state, cover, way, leg: 1, room, delayTimer: state.warning, warning: state.warning };
    this.traces = { owner: this.rushEntity, sheets: this.crackCeilings(halls), left: 2.4 };
    this.sound.playPlaster?.(state.warning);
    this.showBanner(`⚡ ${COVER_WORDS.rosace.warning}`, 5000);
  },
  /** Its way along the ceilings, as marks from the start to the end: through the middle of every wall and round what hangs between them. */
  ceilingWay(halls, startZ) {
    const marks = [];
    halls.forEach(({ plan, room }) => {
      const y = ceilingOf(room, this.camera) - UNDER_CEILING;
      const side = plan.roomNum % 2 ? 1 : -1;
      const before = marks.at(-1);
      marks.push({ x: plan.entranceX, y: Math.min(y, before?.y ?? y), z: Math.max(plan.originZ, before ? -Infinity : startZ) });
      (room.roomLights ?? []).map((lamp) => ({ x: lamp.group?.position.x ?? 0, z: plan.originZ + (lamp.group?.position.z ?? 0) })).filter(({ x }) => Math.abs(x) < BESIDE_LAMP).sort((a, b) => b.z - a.z)
        .forEach(({ x, z }) => marks.push({ x: x + side * BESIDE_LAMP, y, z }));
      marks.push({ x: plan.exitX && plan !== halls.at(-1).plan ? plan.exitX : 0, y, z: plan.endZ });
    });
    return marks;
  },
  crackCeilings(halls) {
    if (!hasPage()) return NOBODY;
    growCracks(0);
    return halls.map(({ plan, room }) => {
      const cracks = hangCracks({ x: 0, y: ceilingOf(room, this.camera) - 0.015, z: (plan.originZ + plan.endZ) / 2, width: plan.width, length: plan.originZ - plan.endZ });
      this.scene.add(cracks);
      return cracks;
    });
  },

  updateRosace(dt) {
    const r = this.rushEntity;
    const { state, mesh } = r;
    sight.z = me.z;
    sight.cover = underCover(me, r.cover);
    const events = stepRosace(state, dt, sight);
    r.delayTimer = state.mode === 'cracks' ? Math.max(0.001, state.warning - state.time) : 0;
    r.creature.update(dt);
    // Along the ceiling, from mark to mark.
    while (r.leg < r.way.length - 1 && r.way[r.leg].z > state.at) r.leg += 1;
    const a = r.way[r.leg - 1];
    const b = r.way[r.leg];
    const share = a.z > b.z ? smooth((a.z - state.at) / (a.z - b.z)) : 1;
    mesh.position.set(a.x + (b.x - a.x) * share, a.y + (b.y - a.y) * share, state.at);
    if (state.mode === 'flies') this.screenShake = Math.max(this.screenShake, (1 - Math.min(1, Math.abs(state.at - me.z) / 16)) * 0.14);
    if (events.includes('comes')) { mesh.visible = true; this.sound.playPlasterBreak?.(); this.screenShake = Math.max(this.screenShake, 0.08); }
    if (events.includes('hits') && this.coverCatches('rush', 'the Rosace', ROSACE.damage, COVER_WORDS.rosace.tip)) return;
    if (!events.includes('gone')) return;
    this.putAway();
    this.showBanner(COVER_WORDS.rosace.gone);
  },

  /** One of the three has reached you. Returns true when the sign has sent it away. */
  coverCatches(kind, name, damage, tip) {
    if (this.godmode || this.mercy > 0 || this.atPeace?.()) return false;
    if (this.tryCrucifixBanish(name)) {
      if (kind === 'clatter') this.trainParts = null; // it falls apart; the next one is a new one
      this.sendOff('rushEntity', kind);
      this.updateHUD();
      return true;
    }
    this.sound.playScare(kind);
    this.triggerJumpscareVisual(kind);
    this.screenShake = Math.max(this.screenShake, 0.3);
    this.damagePlayer(damage, capital(name), tip);
    return false;
  },
  /** Whoever stands in the hall is gone, without any words. */
  putAway() {
    const gone = this.rushEntity;
    if (!gone) return;
    this.disposeEntityMesh(gone.mesh);
    this.rushEntity = null;
    this.updateHUD();
  },

  // ---------------------------------------------------------------- cracks, crumbs and swinging lamps
  /** What is left behind goes on for a moment after its owner has gone, whoever has sent it away. */
  updateTraces(dt) {
    const { traces, rushEntity: rush } = this;
    const rosace = rush?.kind === 'rush' ? rush : null;
    if (traces) {
      if (traces.owner !== rush) traces.left -= dt;
      if (traces.left <= 0) this.clearTraces();
      else if (hasPage()) growCracks(rosace ? Math.min(1, rosace.state.time / rosace.warning) ** 0.8 : 1, Math.min(1, traces.left / 1.6));
    }
    if (!hasPage()) return;
    if (rosace) {
      const crumbs = this.crumbs ??= new Crumbs();
      if (!crumbs.points.parent) this.scene.add(crumbs.points);
      const { from } = crumbs;
      const flying = rosace.state.mode === 'flies';
      const here = this.roomAround(me.z) ?? rosace.room;
      from.y = ceilingOf(here, this.camera) - 0.06;
      from.x = flying ? rosace.mesh.position.x : 0;
      from.z = flying ? rosace.mesh.position.z + 0.6 : Math.max(here.origin.z - here.length + 4, Math.min(here.origin.z - 4, me.z - 2));
      from.wide = flying ? 2.6 : here.width - 1.6;
      from.deep = flying ? 1.8 : 11;
      from.perSecond = flying ? 190 : 14 + 60 * Math.min(1, rosace.state.time / rosace.warning);
    } else if (this.crumbs) this.crumbs.from.perSecond = 0;
    if (this.crumbs?.points.parent && !this.crumbs.step(dt)) this.scene.remove(this.crumbs.points);
  },
  clearTraces() {
    this.traces?.sheets.forEach((sheet) => this.scene.remove(sheet));
    this.traces = null;
  },

  /** What hangs from a ceiling swings when the plaster moves, and wildly when the Rosace goes by. Nothing flickers. */
  swingLamps(dt, elapsed) {
    const rush = this.rushEntity?.kind === 'rush' ? this.rushEntity : null;
    if (!rush && !this.lampsSwing) return;
    let moves = false;
    for (const room of this.activeRooms ?? NOBODY) {
      const lamps = room.roomLights ?? NOBODY;
      for (let i = 0; i < lamps.length; i++) {
        const lamp = lamps[i];
        const { group, light } = lamp;
        if (!group || !light || group.position.y < 2) continue; // some are modelled where they hang and stand at 0: those would swing out of the ceiling
        let wish = 0;
        if (rush) {
          const away = Math.abs(room.origin.z + group.position.z - rush.mesh.position.z);
          wish = rush.delayTimer > 0 ? 0.03 + 0.09 * (1 - rush.delayTimer / rush.warning) : away < 5 ? 0.62 : 0.13;
        }
        const swing = lamp.swing ??= 0;
        lamp.swing += (wish - swing) * Math.min(1, dt * (wish > swing ? 7 : 0.9));
        lamp.restX ??= light.position.x;
        if (lamp.swing < 0.004 && !wish) lamp.swing = 0; else moves = true;
        const angle = Math.sin(elapsed * 4.1 + i * 1.9) * lamp.swing;
        const aside = Math.sin(angle) * 0.9;
        group.rotation.z = angle;
        light.position.x = lamp.restX + aside;
        if (lamp.halo) lamp.halo.position.x = lamp.restX + aside;
        if (lamp.shaft) { lamp.shaft.position.x = lamp.restX + aside; lamp.shaft.rotation.z = angle; }
      }
    }
    this.lampsSwing = moves;
  },

  // ---------------------------------------------------------------- Clatter and its rails
  /** The rails of a cellar hall, laid when it is built. Before two doors they end between them, until the right one stands open. */
  layRails(room, open = false) {
    if (floorOfRun(this.sessionSeed) !== 2 || !hasRails(room)) return;
    if (room.rails) { room.rails.traverse((part) => { if (part.isInstancedMesh) part.dispose(); }); room.group.remove(room.rails); room.instanced = undefined; }
    const line = railsOf(this.hotel[room.roomNum], open);
    room.rails = layTrack({ marks: line.marks.map(({ x, z, along }) => ({ x: x - room.origin.x, z: z - room.origin.z, along })) }, room.flooded ? FLOODED : 0);
    room.group.add(room.rails);
  },
  /** The door between two others has been found: the points are thrown. */
  throwPoints() {
    if (this.pointsAt === this.currentRoomNum) return;
    this.pointsAt = this.currentRoomNum;
    const behind = this.hotelRooms?.get(this.currentRoomNum - 1);
    if (behind?.roomType !== 'dupe' || !behind.rails || !behind.mainDoorPivot?.userData.opened) return;
    this.layRails(behind, true);
    this.sound.playLockClick?.(0.8);
  },

  callClatter() {
    const halls = this.hallsFor(hasRails);
    const line = railsThrough(halls.map(({ plan }) => plan));
    const state = createClatter(line, { factor: this.difficulty?.warning });
    const train = this.takeTrain(this.currentRoomData, false);
    Object.assign(train, { state, halls, delayTimer: state.hum });
  },
  updateClatter(dt) {
    const r = this.rushEntity;
    const { state } = r;
    r.creature.update(dt);
    if (r.rolledOut !== undefined) { // through the last door and away
      r.rolledOut += dt;
      this.rollTrain(r, state.line, state.line.total + r.rolledOut * CLATTER.speed, 1);
      if (r.rolledOut < 0.2) return;
      this.hideTrain();
      this.showBanner(COVER_WORDS.clatter.gone);
      return;
    }
    me.since = CLATTER.mercy; // no timetable here: everybody has heard it hum
    const events = stepClatter(state, dt, me);
    const now = clatterAt(state, state.time);
    r.delayTimer = now.mode === 'hums' ? Math.max(0.001, state.hum - state.time) : 0;
    if (events.includes('hums')) this.warnOfTrain(state.hum - state.time);
    if (now.mode === 'runs') this.rollTrain(r, state.line, now.gone, 1);
    if (events.includes('hits') && this.coverCatches('clatter', 'Clatter', CLATTER.damage, COVER_WORDS.clatter.tip)) return;
    if (events.includes('gone')) r.rolledOut = 0;
  },
  warnOfTrain(seconds) {
    this.sound.playRails?.(Math.max(0.4, seconds));
    this.showBanner(`⚡ ${COVER_WORDS.clatter.warning}`, 3000);
  },

  /** Clatter takes its place, still out of sight. Returns null if somebody else is about. */
  takeTrain(room, timetable) {
    const now = this.rushEntity;
    if (now) return now.kind === 'clatter' && now.timetable === timetable && now.room === room ? now : null;
    const { mesh, creature } = this.trainParts ??= buildTrain();
    mesh.visible = false;
    this.scene.add(mesh);
    this.rushEntity = { id: this.nextEntityId('rush'), kind: 'clatter', isAmbush: false, mesh, creature, room, timetable, delayTimer: 1 };
    this.updateHUD();
    return this.rushEntity;
  },
  /** Puts it on its line. `along`: how far its front has come, `way` 1 from the entrance to the exit, -1 the other way. */
  rollTrain(train, line, along, way) {
    const middle = along - way * 1.1; // half of its length
    const at = placeAlong(line, middle);
    const within = Math.max(0.5, Math.min(line.total - 0.5, middle));
    const from = placeAlong(line, within - 0.5);
    const to = placeAlong(line, within + 0.5);
    const heading = Math.atan2((to.x - from.x) * way, (to.z - from.z) * way);
    const over = middle > line.total ? middle - line.total : middle < 0 ? middle : 0; // it comes and goes through shut doors
    this.placeTrain(train, at.x + Math.sin(heading) * over * way, this.railsAt(at.z), at.z + Math.cos(heading) * over * way, heading);
  },
  placeTrain({ mesh }, x, y, z, heading) {
    mesh.position.set(x, y + RAIL_TOP, z);
    mesh.rotation.y = heading;
    mesh.visible = true;
    const away = flat(mesh.position, me);
    if (away < 16) this.screenShake = Math.max(this.screenShake, (1 - away / 16) * 0.13);
  },
  /** The room in sight that a place lies in. Asked in every frame, so it makes no list. */
  roomAround(z) {
    for (const room of this.activeRooms ?? NOBODY) if (z <= room.origin.z && z > room.origin.z - room.length) return room;
    return null;
  },
  /** Height of the ground the rails lie on. */
  railsAt(z) { const room = this.roomAround(z); return room?.flooded && room.rails ? FLOODED : 0; },
  hideTrain() {
    if (this.rushEntity?.kind !== 'clatter') return;
    this.rushEntity.mesh.parent?.remove(this.rushEntity.mesh); // kept for the next time
    this.rushEntity = null;
    this.updateHUD();
  },

  /**
   * Clatter by the clock: from now on a train runs along these points every 14 seconds, from the last one to the first, for as long as the room stands open.
   * `points` are { x, z } in the room's own coordinates, from the entrance to the exit. The hum, the hits and the party's common clock are all taken care of.
   * The Old Railway calls it by itself. Calling it twice changes nothing.
   */
  startTimetable(room, points) {
    room.timetable ??= {
      state: createClatter(measureRoute(points.map(({ x, z }) => ({ x: room.origin.x + x, z: room.origin.z + z }))), { factor: this.difficulty?.warning, timetable: true }),
      since: 0, warned: null, shown: null, sent: null, // the last three count trains
    };
    return room.timetable;
  },
  updateTimetables(dt) {
    for (const room of this.activeRooms ?? NOBODY) {
      if (room.roomType === 'railway' && !room.timetable && room.plan?.route) this.startTimetable(room, gentleLine(room.plan.route));
      if (room.timetable) this.stepTimetable(room, dt);
    }
  },
  stepTimetable(room, dt) {
    const clock = room.timetable;
    const { state } = clock;
    const inside = me.z <= room.origin.z && me.z > room.origin.z - room.length;
    clock.since = me.since = inside ? clock.since + dt : 0;
    const before = clatterAt(state, state.time);
    const events = stepClatter(state, dt, me);
    const now = clatterAt(state, state.time);
    if (now.mode === 'hums' && before.mode !== 'hums' && this.leadsHere(room.roomNum)) this.tellCover('train', room, { time: state.time }); // so that the clocks of a party stay together
    const mine = this.rushEntity?.timetable && this.rushEntity.room === room;
    if (now.mode === 'quiet' || clock.sent === now.round || !(inside || room === this.currentRoomData)) { if (mine) this.hideTrain(); clock.shown = null; return; }
    if (clock.shown === now.round && !mine) { clock.sent = state.hitIn = now.round; return; } // somebody has sent it away
    const train = this.takeTrain(room, true);
    if (!train) return;
    clock.shown = now.round;
    train.creature.update(dt);
    const left = state.hum - ((state.time % state.every) - (state.every - state.hum - state.runs));
    train.delayTimer = now.mode === 'hums' ? Math.max(0.001, left) : 0;
    if (now.mode === 'hums' && inside && clock.warned !== now.round) { clock.warned = now.round; this.warnOfTrain(left); }
    if (now.mode === 'runs') this.rollTrain(train, state.line, state.line.total - now.gone, -1);
    if (inside && events.includes('hits') && this.coverCatches('clatter', 'Clatter', CLATTER.damage, COVER_WORDS.clatter.tip)) clock.sent = now.round; // this train does not come any further
  },

  /**
   * Shows a train whose rules stand somewhere else, as in the Winding House: call it every frame. `at` is null while it is quiet, { mode: 'hums', left } with the
   * seconds that are left, or { mode: 'runs', x, z, way }: its front in the room's own coordinates, and where it drives to as an angle like rotation.y.
   * It warns, hums and shows the train. Who is hit stays with those rules.
   */
  driveTrain(room, at, dt) {
    const mine = this.rushEntity?.timetable && this.rushEntity.room === room;
    if (!at) { if (mine) this.hideTrain(); return; }
    const train = this.takeTrain(room, true);
    if (!train) return;
    if (at.mode === 'hums' && !mine) this.warnOfTrain(at.left ?? CLATTER.hum);
    train.delayTimer = at.mode === 'hums' ? 1 : 0;
    train.creature.update(dt);
    if (at.mode === 'runs') this.placeTrain(train, room.origin.x + at.x - Math.sin(at.way) * 1.1, 0, room.origin.z + at.z - Math.cos(at.way) * 1.1, at.way);
  },

  // ---------------------------------------------------------------- the Girandole
  callGirandole(room) {
    const plan = this.hotel[room.roomNum];
    const mirrors = this.standMirrors(room, plan);
    const state = createGirandole({ mirrors: mirrors.map(({ spot }) => spot), originZ: plan.originZ, endZ: plan.endZ, seed: this.sessionSeed, roomNum: room.roomNum, factor: this.difficulty?.warning, variation: room.variation });
    const mesh = new THREE.Group();
    const figure = new THREE.Group(); // only this shrinks into the glass, not the light before it
    const creature = createCreature('ambush');
    creature.play('fly');
    figure.add(creature.mesh);
    const glow = new RoomLight(CANDLE, 1.6, 12);
    glow.priority = 6;
    glow.position.set(0, 0.2, 0.9);
    mesh.add(figure, glow);
    if (hasPage()) {
      const halo = createHalo(CANDLE, 2.1, 0.5);
      halo.userData.isGlow = false; // it tells in which mirror it waits, so it stays when lamp glow is turned off
      halo.position.z = 0.3;
      mesh.add(halo);
    }
    const candles = Array.from({ length: GIRANDOLE.candles }, (_, i) => creature.mesh.getObjectByName(`candle_${i + 1}`) ?? null);
    this.scene.add(mesh);
    if (hasPage() && !candleWay().mesh.parent) this.scene.add(candleWay().mesh);
    this.rushEntity = { id: this.nextEntityId('ambush'), kind: 'ambush', isAmbush: true, mesh, figure, creature, state, mirrors, room, glow, candles, out: 0, told: false, lit: 0, delayTimer: state.waits };
    this.sound.playGlassRing?.(state.waits);
    this.showBanner(`⚡ ${COVER_WORDS.girandole.warning}`, 5000);
  },
  /** The two mirrors of a hall. They stay standing when it is over, and serve again if it ever comes back here. */
  standMirrors(room, plan) {
    if (!room.mirrors) {
      room.mirrors = mirrorSpots(plan, room.colliders).map((spot, index) => {
        const { mirror, glass } = createMirror();
        mirror.position.set(spot.x - room.origin.x, 0, spot.z - room.origin.z);
        mirror.rotation.y = spot.rotY;
        room.group.add(mirror);
        const item = {
          type: 'mirror', worldPos: new THREE.Vector3(spot.x, 1.35, spot.z), title: 'Tall mirror', desc: 'Turn it to the wall', done: true,
          onInteract: () => this.turnTheMirror(room, index),
        };
        room.interactables.push(item);
        return { spot, glass, item, turned: 0 };
      });
      const { wide, deep } = GIRANDOLE.mirror;
      room.mirrors.forEach(({ spot: { x, z } }) => room.colliders.push({ minX: x - wide, maxX: x + wide, minZ: z - deep, maxZ: z + deep }));
      this.updateHotelView?.(true);
    }
    if (this.turningMirrors) this.turningMirrors.length = 0;
    room.mirrors.forEach((mirror) => { mirror.turned = 0; mirror.glass.rotation.y = 0; mirror.item.done = false; });
    return room.mirrors;
  },
  turnTheMirror(room, index) {
    const g = this.rushEntity;
    if (!g?.mirrors || g.room !== room) return;
    const what = turnMirror(g.state, index);
    if (what === 'hot') { this.sound.playSinge?.(); this.showBanner(COVER_WORDS.girandole.hot, 2600); return; }
    if (!what) return;
    this.reachFor?.(g.mirrors[index].item.worldPos, 'pull');
    this.tellCover('mirrors', room, { state: mirrorState(g.state), turns: true });
    if (what === 'gone') this.girandoleGoes(g);
  },
  /** Everybody it could see, for whoever leads the party. */
  guestsInSight() {
    const seen = [{ x: me.x, z: me.z, hiding: me.hiding }];
    this.multiplayer.remotePlayers?.forEach((av) => { if (av.hp > 0 && !this.multiplayer.isApart?.(av)) seen.push({ x: av.targetPos.x, z: av.targetPos.z, hiding: av.hiding }); });
    return seen;
  },

  updateGirandole(dt, elapsed) {
    const g = this.rushEntity;
    const { state, room } = g;
    // It looks round once for each flight. Only the leader looks; the others hear from the leader where it will go.
    const looks = state.mode === 'waits' && !state.path && state.time + dt >= state.waits - (state.aims ?? GIRANDOLE.aims) && this.leadsHere(room.roomNum);
    look.players = looks ? this.guestsInSight() : NOBODY;
    look.walls = innerWalls(room);
    const events = mirrorStep(state, dt, look);
    const hit = mirrorHits(state, me);
    this.drawGirandole(g, dt, elapsed);
    if (hit && this.coverCatches('ambush', 'the Girandole', GIRANDOLE.damage, COVER_WORDS.girandole.tip)) { this.closeMirrors(g); return; }
    for (const event of events) {
      if (event === 'aims') { if (!g.told) this.showBanner(`⚡ ${COVER_WORDS.girandole.aims}`, 2600); }
      else if (event === 'comes') this.sound.playCandleOut?.();
      else if (event === 'arrives') {
        this.sound.playGlassRing?.(state.waits);
        if (!g.told) this.showBanner(`⚡ ${COVER_WORDS.girandole.warning}`, 4000); // once more, now that there is time for it
        g.told = true;
      } else if (event === 'gone') { this.girandoleGoes(g); return; }
      if ((event === 'aims' || event === 'comes') && this.leadsHere(room.roomNum)) this.tellCover('mirrors', room, { state: mirrorState(state) });
    }
  },
  drawGirandole(g, dt, elapsed) {
    const { state, mesh } = g;
    const flies = state.mode === 'flies';
    g.delayTimer = flies ? 0 : Math.max(0.001, state.waits - state.time);
    g.creature.update(dt);
    const last = state.path && state.far - state.along; // it shrinks into the glass it flies to
    const wish = !flies ? 0 : !state.back && !state.turned[1 - state.at] ? Math.min(1, last / 2.2) : state.back ? Math.min(1, state.along / 2.2) : 1;
    g.out += (wish - g.out) * Math.min(1, dt * 11);
    const size = IN_GLASS + (1 - IN_GLASS) * g.out;
    g.figure.scale.set(size, size, 0.02 + 0.98 * g.out); // as flat as a picture while it is one
    const { spot } = g.mirrors[state.at];
    if (flies) {
      const at = placeAlong(state.path, state.along);
      const to = placeAlong(state.path, state.along + (state.back ? -0.6 : 0.6));
      if (flat(at, to) > 0.05) g.heading = Math.atan2(to.x - at.x, to.z - at.z);
      mesh.position.set(at.x, 1.06 + (FLIES_AT - 1.06) * g.out, at.z);
      mesh.rotation.y = g.heading ?? spot.rotY;
      const away = flat(mesh.position, me);
      if (away < 14) this.screenShake = Math.max(this.screenShake, (1 - away / 14) * 0.1);
    } else {
      mesh.position.set(spot.x + Math.sin(spot.rotY) * 0.03, 1.06 + Math.sin(elapsed * 2.3) * 0.02, spot.z + Math.cos(spot.rotY) * 0.03);
      mesh.rotation.y = spot.rotY;
      g.heading = spot.rotY;
    }
    g.glow.intensity = (flies ? 3 : 1.3 + Math.min(1, state.time / state.waits)) * (0.4 + 0.15 * state.candles);
    for (let i = 0; i < g.candles.length; i++) if (g.candles[i]) g.candles[i].visible = i < state.candles;
    for (let i = 0; i < g.mirrors.length; i++) this.drawMirror(g.mirrors[i], state.turned[i], dt);
    if (!hasPage()) return;
    // The light on the floor. With the other mirror turned away it only comes a part of the way.
    const { mesh: sheet, uniforms } = candleWay();
    if (state.path && g.laid !== state.path) { g.laid = state.path; candleWay().lay(state.path, g.room.flooded ? FLOODED + 0.05 : 0.05); } // also when the leader's word has changed it
    g.lit += ((state.path && state.mode !== 'gone' ? 1 : 0) - g.lit) * Math.min(1, dt * 9);
    sheet.visible = g.lit > 0.02;
    uniforms.uOpacity.value = g.lit * 0.75;
    uniforms.uTime.value = elapsed;
    if (state.path) uniforms.uFar.value = flies ? state.far : state.turned[1 - state.at] ? Math.min(GIRANDOLE.out, state.path.total) : state.path.total;
  },
  drawMirror(mirror, turned, dt) {
    if (turned && !mirror.item.done) { mirror.item.done = true; this.sound.playMirrorTurn?.(); } // whoever has turned it
    if (!turned || mirror.turned >= 1) return;
    mirror.turned = Math.min(1, mirror.turned + dt / TURNS_IN);
    mirror.glass.rotation.y = smooth(mirror.turned) * Math.PI;
  },
  girandoleGoes(g) {
    if (this.rushEntity !== g) return;
    this.showBanner(`✨ ${COVER_WORDS.girandole[g.state.why === 'burnt' ? 'burnt' : 'turned']}`, 4000);
    this.sendOff('rushEntity', 'ambush');
    this.closeMirrors(g);
    this.updateHUD();
  },
  /** The mirrors are only mirrors again. A last turn is still carried out. */
  closeMirrors(g) {
    if (g.closed) return;
    g.closed = true;
    (this.turningMirrors ??= []).push(...g.mirrors.filter((_, i) => g.state.turned[i]));
    g.mirrors.forEach(({ item }, i) => { if (g.state.turned[i] && !item.done) this.sound.playMirrorTurn?.(); item.done = true; });
    if (hasPage()) candleWay().mesh.visible = false;
  },
  finishMirrors(dt) {
    if (!this.turningMirrors?.length) return;
    this.turningMirrors.forEach((mirror) => this.drawMirror(mirror, true, dt));
    if (this.turningMirrors.every(({ turned }) => turned >= 1)) this.turningMirrors.length = 0;
  },

  // ---------------------------------------------------------------- the Gazelier
  /** Hangs the Gazelier into a room. A room can say where: room.gazelierAt = { x, z } in its own coordinates. */
  spawnEyes(room, fromNetwork = false) {
    if (this.eyesEntity || !room || !visitorFits('eyes', room, floorOfRun(this.sessionSeed))) return;
    if (!fromNetwork) this.multiplayer.broadcast({ type: 'spawnEntity', entityType: 'eyes', room: this.currentRoomNum });
    const own = room.gazelierAt ?? (room.roomType === 'kitchen' ? null : room.plan?.eyes); // in the kitchen something stands too close to that place
    const spot = own ? { x: room.origin.x + own.x, z: room.origin.z + own.z } : gazelierSpot(this.hotel[room.roomNum], room.colliders);
    const height = Math.min(HANGS_AT, ceilingOf(room, this.camera) - 1.45);
    const state = createGazelier({ seed: this.sessionSeed, roomNum: room.roomNum });
    const mesh = new THREE.Group();
    const creature = createCreature('eyes');
    creature.play('descend', { next: 'hang' });
    const glow = new RoomLight(GAS, 2.2, 13);
    glow.priority = 4;
    glow.position.set(0, -0.5, 0);
    mesh.add(creature.mesh, glow);
    const beams = hasPage() ? createBeams(height, room.flooded ? FLOODED + 0.05 : 0.045) : null;
    if (beams) { mesh.add(beams); lightBeams(0); }
    mesh.position.set(spot.x, height, spot.z);
    mesh.rotation.y = gazelierAt(state).angle;
    this.scene.add(mesh);
    this.eyesEntity = { id: this.nextEntityId('eyes'), mesh, creature, state, spot, beams, room, glow, singed: 0 };
    this.sound.playGasDown?.();
    this.showBanner(`⚡ ${COVER_WORDS.gazelier.warning}`, 4000); // it hangs behind these words
    this.maybeShowHint?.('eyes');
    this.updateHUD();
  },
  updateGazelier(dt) {
    const e = this.eyesEntity;
    if (!e?.state) return;
    const { state, spot, room } = e;
    const events = stepGazelier(state, dt);
    const now = gazelierAt(state);
    e.mesh.rotation.y = now.angle;
    e.creature.update(dt);
    if (e.beams) lightBeams(now.lit ? (now.hissing ? 0.62 : 0.8) : 0.24 * smooth(state.age / GAZELIER.lights)); // faint before they burn
    e.glow.intensity = 0.7 + 1.5 * smooth(state.age / GAZELIER.lights);
    if (events.includes('hisses')) {
      e.creature.play('turn', { fade: 0.08, next: 'hang' });
      this.sound.playGasHiss?.(GAZELIER.hiss, Math.max(0.15, 1 - flat(spot, me) / 18));
      if (this.leadsHere(room.roomNum)) this.tellCover('beams', room, { age: state.age });
    }
    e.singed = Math.max(0, e.singed - dt);
    if (this.godmode || this.mercy > 0 || !gazelierBurns(state, me, spot, innerWalls(room))) return;
    if (this.tryCrucifixBanish('the Gazelier')) {
      if (e.beams) e.beams.visible = false;
      this.sendOff('eyesEntity', 'eyes');
      this.updateHUD();
      return;
    }
    if (!e.singed) { e.singed = 0.4; this.sound.playSinge?.(0.9); }
    this.screenShake = Math.max(this.screenShake, 0.02);
    this.damagePlayer(GAZELIER.damage * dt, 'The Gazelier', COVER_WORDS.gazelier.tip);
  },

  // ---------------------------------------------------------------- every frame
  updateCover(dt, elapsed) {
    me.x = this.playerPos.x; me.z = this.playerPos.z; me.hiding = Boolean(this.isHiding) || this.isAlive === false;
    this.throwPoints();
    this.updateTimetables(dt);
    const rush = this.rushEntity;
    if (this.mirrorsOf && this.mirrorsOf !== rush) { this.closeMirrors(this.mirrorsOf); this.mirrorsOf = null; } // somebody else has sent it away
    if (rush?.mirrors) { this.mirrorsOf = rush; this.updateGirandole(dt, elapsed); }
    else if (rush?.kind === 'rush' && rush.state) this.updateRosace(dt);
    else if (rush?.kind === 'clatter' && !rush.timetable && rush.state) this.updateClatter(dt);
    this.updateGazelier(dt);
    this.finishMirrors(dt);
    this.updateTraces(dt);
    this.swingLamps(dt, elapsed);
    // The newcomers go on for whoever is down as well, so they are called from here.
    this.updateDrizzle?.(dt);
    this.updateWakeup?.(dt);
    this.updateAuditor?.(dt);
    this.updateRunner?.(dt);
    this.updateWet?.(dt);
  },
  /** Nobody is about any more: for a new run, a teleport and the Night Lamp. */
  clearCover() {
    this.clearTraces();
    this.crumbs?.clear();
    if (this.mirrorsOf) { this.closeMirrors(this.mirrorsOf); this.mirrorsOf = null; }
    this.activeRooms?.forEach(({ timetable }) => { if (timetable) timetable.since = 0; });
    this.coverAsked = 0;
    this.pointsAt = undefined;
  },

  // ---------------------------------------------------------------- the party
  /** Whether this game says what they do in a room. The leader does for everybody in it. */
  leadsHere(roomNum) { return this.multiplayer.decidesMonsters?.(roomNum) ?? true; },
  tellCover(what, room, more) { if (this.multiplayer.mode && this.multiplayer.mode !== 'solo') this.tellPuzzle(what, { room: room.roomNum, ...more }); },
  /** What another game has told about them. Returns whether the message was meant for here. */
  hearCover(msg, from) {
    if (!['mirrors', 'beams', 'train', 'drizzle', 'wakeup', 'audit', 'runner'].includes(msg?.what)) return false;
    const { party, mode } = this.multiplayer;
    const fromLeader = party ? from === party.leader : mode === 'client';
    if (msg.what === 'drizzle') { this.hearDrizzle?.(msg, fromLeader); return true; } // anybody's light counts
    if (msg.what === 'wakeup') { this.hearWakeup?.(msg, fromLeader); return true; } // and anybody's stop, even a hall behind
    if (msg.what === 'audit') { this.hearAudit?.(msg, fromLeader, from); return true; } // anybody may close an account
    if (msg.what === 'runner') { this.hearRunner?.(msg, fromLeader, from); return true; } // and a friend may unroll the carpet
    if (msg.what === 'mirrors') {
      const g = this.rushEntity;
      if (g?.mirrors && g.room.roomNum === msg.room) mergeMirrors(g.state, msg.state, fromLeader && msg.turns !== true); // whoever has only turned a mirror does not set the clock
      return true;
    }
    if (!fromLeader) return true;
    if (msg.what === 'beams') {
      const age = readSeconds(msg.age);
      const e = this.eyesEntity;
      if (age !== null && e?.state && e.room.roomNum === msg.room && Math.abs(age - e.state.age) > 0.1) e.state.age = age;
      return true;
    }
    const time = readSeconds(msg.time);
    const clock = this.hotelRooms.get(msg.room)?.timetable;
    if (time !== null && clock && Math.abs(time - clock.state.time) > 0.1) clock.state.time = time;
    return true;
  },

  /** What somebody has to know who comes into this room later. */
  coverState() {
    const { rushEntity: rush, eyesEntity: eyes } = this;
    const called = rush?.state && !rush.timetable && rush.rolledOut === undefined ? rush : null;
    return {
      called: called ? { kind: called.kind, time: called.state.time, room: called.room.roomNum, ...(called.mirrors ? { mirrors: mirrorState(called.state) } : {}) } : null,
      beams: eyes?.state ? eyes.state.age : null,
      train: this.currentRoomData?.timetable ? this.currentRoomData.timetable.state.time : null,
      drizzle: this.drizzleNews?.() ?? null,
      wakeup: this.wakeupNews?.() ?? null,
      auditor: this.auditorNews?.() ?? null,
      runner: this.runnerNews?.() ?? null,
      about: [...(this.gloamEntity?.room === this.currentRoomData ? ['gloam'] : []), ...Object.keys(GUESTS).filter((kind) => this[GUESTS[kind].slot]?.room === this.currentRoomData)], // no seed tells a late comer of these
    };
  },
  /**
   * Somebody walks into a room where the leader is already: their own game has called the same visitor, and now asks how far it has got.
   * `always`: in the Hotel nothing says who is out, so it asks all the same.
   */
  askAfterCover(always = false) {
    if (!this.multiplayer.party || !(always || this.rushEntity || this.eyesEntity || this.drizzleEntity || this.wakeupEntity || this.auditorEntity)) return;
    this.coverAsked = performance.now() + ASKED;
    this.tellPuzzle('ask');
  },
  /** `from`: the teammate who says so, or null for what this player remembers from before a fall. */
  restoreCover(cover, from = null) {
    const room = this.currentRoomData;
    if (!cover || typeof cover !== 'object' || !room) return;
    me.x = this.playerPos.x; me.z = this.playerPos.z; me.hiding = Boolean(this.isHiding) || this.isAlive === false;
    const asked = performance.now() < (this.coverAsked ?? 0);
    this.coverAsked = 0;
    const train = readSeconds(cover.train);
    if (train !== null && room.roomType === 'railway' && room.plan?.route) this.startTimetable(room, gentleLine(room.plan.route)).state.time = train;
    const age = readSeconds(cover.beams);
    if (age !== null) {
      if (!this.eyesEntity) this.spawnEyes(room, true);
      if (this.eyesEntity?.state) this.eyesEntity.state.age = age;
    } else if (asked && this.eyesEntity) { this.disposeEntityMesh(this.eyesEntity.mesh); this.eyesEntity = null; } // it has gone before you came
    if (cover.drizzle) this.restoreDrizzle?.(cover.drizzle, room);
    else if (asked && this.drizzleEntity) this.clearDrizzle();
    if (cover.wakeup) this.restoreWakeup?.(cover.wakeup, room);
    else if (asked && this.wakeupEntity?.room === room) this.clearWakeup();
    if (cover.auditor) this.restoreAuditor?.(cover.auditor, from);
    else if (asked && this.auditorEntity?.room === room) this.clearAuditor();
    if (cover.runner) this.restoreRunner?.(cover.runner, room);
    if (from === null) return; // whoever was called has moved on meanwhile
    for (const kind of Array.isArray(cover.about) ? cover.about : []) {
      if (kind === 'gloam') this.spawnGloam(room, true);
      else if (Object.hasOwn(GUESTS, kind)) this.spawnGuest(kind, true);
    }
    const { called } = cover;
    if (called === null && asked && this.rushEntity && !this.rushEntity.timetable) {
      this.clearTraces();
      if (this.rushEntity.kind === 'clatter') this.hideTrain(); else this.putAway();
    }
    if (!called || typeof called !== 'object' || called.room !== room.roomNum) return;
    if (!this.rushEntity) this.spawnRushOrAmbush(called.kind === 'ambush', true);
    const mine = this.rushEntity;
    const time = readSeconds(called.time);
    if (!mine?.state || mine.kind !== called.kind || time === null) return;
    // The clocks are put forward. Whoever has only just come in is not hit by what they could not hear.
    if (mine.mirrors) {
      mergeMirrors(mine.state, called.mirrors, true);
      if (mine.state.mode === 'flies') mine.state.hit = mine.state.candles + 1; // as if this flight had touched them already
      return;
    }
    if (mine.kind === 'clatter') { mine.state.time = time; if (time >= mine.state.hum) mine.state.hitIn = mine.state.heardIn = 0; return; }
    stepRosace(mine.state, Math.max(0, time - mine.state.time), { z: Infinity, cover: 'late' });
    mine.state.hit ||= mine.state.mode !== 'cracks';
    mine.mesh.visible = mine.state.mode !== 'cracks';
    if (mine.state.mode === 'gone') this.putAway();
  },
};
