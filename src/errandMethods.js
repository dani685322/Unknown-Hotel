// The rooms with an errand: the Library, Dinner Is Served with the Butler, the Boiler House with the Stoker, and the Winding House.
// Here things are taken, carried, put down and brought, chairs are sat on, and all of it is told to the party. The rules are in core/errandRooms.js
// and core/errands.js, what is drawn in props/errandPieces.js. Added to the game's class.
// `room.errands` of a room: { kind, room (the rules), roomNum, origin, things, places, chairs, fires, ... }. What you see is always worked out from the
// rules (layErrands), so a message, a save and your own hand all end in the same picture.
import * as THREE from 'three';
import {
  BOILER, BUTLER, DINNER, EYES, LIBRARY, REACH, STOKER, WINDING,
  bringThing, clatterAt, createErrandRoom, dropThing, hearRoom, isOpen, leaveRoom, mergeRoom, openFire, restoreRoom, rise, roomNews, roomState, sit, stepErrandRoom, takeOver, takeThing,
} from './core/errandRooms.js';
import { heartOf } from './audio/monsterSounds.js';
import { carriedBy, countDone, fits, isDone, roomLeft, whereIs } from './core/errands.js';
import { SYMBOLS } from './core/puzzles.js';
import { turnBetween } from './core/closeUp.js';
import { createCreature } from './entities/monsterModels.js';
import { RoomLight } from './graphics/LightPool.js';
import { FIRE_DOOR, IN_PAN, SHOVEL, bookGlow, carriedThing, chairLinen, coalPan, errandMark, errandThing, fireDoor, freeHook, gapArrow, signPlate } from './props/errandPieces.js';
import { copyPiece } from './props/hotelModels.js';

const byId = (id) => document.getElementById(id);
const smooth = (t) => { const p = Math.max(0, Math.min(1, t)); return p * p * (3 - 2 * p); };
const KINDS = { library: 'library', dining: 'dinner', boilerhouse: 'boilerhouse', winder: 'winding' };
/**
 * Which errand waits in a scene of setRooms.js, or null. The Winding House is the Cellars' last room, which has the fuse box and its levers
 * now (puzzleMethods.js): the game does not set up its sacks of coal any more, but they are kept here, and tested, for another room.
 */
export const errandIn = (setting) => (Object.hasOwn(KINDS, setting) ? KINDS[setting] : null);

const RULES = { library: LIBRARY, dinner: DINNER, boilerhouse: BOILER, winding: WINDING };
const STAFF = {
  dinner: { kind: 'figure', name: 'The Butler', light: 0xffcf98, high: 2.7, rules: BUTLER },
  boilerhouse: { kind: 'stoker', name: 'The Stoker', light: 0xff7a2a, high: 1.55, rules: STOKER }, // he carries his fire in his chest
};
/** How often the leader tells how the room stands, in seconds: often where somebody walks about. */
const TELLS = { library: 4, dinner: 0.2, boilerhouse: 0.2, winding: 4 };
const SILENCE = 2000; // so many milliseconds after the next word from the leader was due, everybody lets the Butler walk for himself
const SITS_IN = 0.45;
const BOWS = 2.4;
const GRABS = 0.9;
const CAGE_DEPTH = 9; // how far below the cage hangs
const ARROW_HIGH = 2.25; // where the point of the library's arrow hangs, above the brass plate and the keyhole
const TRAIN_WAY = Math.PI; // toward the cage
const GONE = new THREE.Matrix4().makeScale(0, 0, 0);

/** Words on the prompt for each kind of thing and place. */
const NAMES = {
  book: ({ sign }) => [`An overdue book with ${a(sign)}`, 'Take it where the arrow points'],
  dish: ({ sign }) => [`The ${sign}`, 'Take it to the table that has ordered it'],
  shovel: () => ['A coal shovel', 'Take it back to its hook'],
  sack: () => ['A sack of coal', 'Carry it to the pan beside the cage'],
};
const PLACES = {
  library: ({ sign }, carries) => [`A gap with ${a(sign)} on its plate`, carries ? 'Put the book in' : 'Nothing stands here'],
  dinner: ({ sign }, carries) => [`The card says ${sign}`, carries ? 'Serve this table' : 'This table is waiting for its dish'],
  boilerhouse: (_, carries) => ['A free hook', carries ? 'Hang the shovel up' : 'A shovel is missing here'],
  winding: (_, carries, left) => ['The pan of the counterweight', carries ? 'Throw the sack in' : `It needs ${left} more ${left === 1 ? 'sack' : 'sacks'} of coal`],
};
const PANEL = {
  library: ['Overdue books', (done, all) => `${done} of ${all} are back`],
  dinner: ['Dinner', (done, all) => `${done} of ${all} tables are served`],
  boilerhouse: ['Missing shovels', (done, all) => `${done} of ${all} hang on their hooks`],
  winding: ['Coal for the pan', (done, all) => `${done} of ${all} sacks are in`],
};
const CARRIES = { book: () => 'You carry a book: follow the arrow.', dish: ({ sign }) => `You carry the ${sign}.`, shovel: () => 'You carry a shovel.', sack: () => 'You carry a sack.' };
const SHUT = {
  library: (left) => `🔒 ${left} ${left === 1 ? 'bolt is' : 'bolts are'} still shut. Put the overdue books back.`,
  dinner: (left) => `🔒 Nobody leaves before dinner is served. ${left} ${left === 1 ? 'table is' : 'tables are'} still waiting.`,
  boilerhouse: (left) => `🔒 Locked. ${left} ${left === 1 ? 'shovel is' : 'shovels are'} still missing from the boards.`,
  winding: (left) => (left ? `🔒 The cage hangs far below. ${left} more ${left === 1 ? 'sack' : 'sacks'} in the pan will pull it up.` : '🔒 The cage is on its way up. A moment more!'),
};

/** 'a bell', 'an hourglass'. */
const a = (sign) => `${sign === 'hourglass' ? 'an' : 'a'} ${sign}`;
const guests = []; // the players in the room as the rules want to see them
const known = []; // and the objects for them, which are used again in every frame

export const errandMethods = {
  // ---------------------------------------------------------------- building
  /** Fits an errand into a room that has just been built. The exit is locked until it is done. */
  setupErrands(room) {
    const kind = errandIn(room.setting);
    const { group, origin, roomNum, interactables, plan } = room;
    const rules = createErrandRoom(kind, this.sessionSeed + roomNum * 7919, plan);
    const { layout } = rules;
    const er = room.errands = {
      kind, room: rules, roomNum, origin, texts: RULES[kind].texts, open: false, heardAt: 0, tellIn: 0, checkIn: 0, steps: false, lastSeen: {},
      exit: interactables.find((item) => item.type === 'door'), lift: room.lift, train: { rolls: false, sent: false, at: { mode: 'quiet', left: 0, x: 0, z: 0, way: TRAIN_WAY } }, moves: false,
    };
    const at = (x, y, z) => new THREE.Vector3(x, y, z).add(origin);
    const add = (item) => { interactables.push(item); return item; };

    er.things = layout.things.map((thing, i) => {
      const mesh = errandThing(thing);
      group.add(mesh);
      const glow = kind === 'library' ? bookGlow() : null; // an overdue book shines until it is home
      if (glow) { glow.visible = false; group.add(glow); }
      const [title, desc] = NAMES[thing.kind](thing);
      return { mesh, glow, item: add({ type: 'errand', near: true, reach: REACH, worldPos: at(thing.x, 0, thing.z), title, desc, onInteract: () => this.takeErrand(er, i) }) };
    });
    er.places = layout.places.map((place, i) => {
      const mark = errandMark(kind === 'winding' ? 1.2 : 0.7);
      const y = { library: 1.34, dinner: 1, boilerhouse: 1.75, winding: 1.5 }[kind];
      const out = kind === 'dinner' ? 0 : 0.06;
      mark.position.set(place.x + Math.sin(place.rotY) * out, y, place.z + Math.cos(place.rotY) * out);
      group.add(mark);
      if (kind === 'library') {
        const plate = signPlate(place.sign);
        plate.position.set(place.x - Math.sin(place.rotY) * 0.093, 1.62, place.z - Math.cos(place.rotY) * 0.093); // on the red panel, above the book that will stand there
        plate.rotation.y = place.rotY;
        group.add(plate);
      }
      if (kind === 'boilerhouse') {
        const hook = freeHook();
        hook.position.set(place.x, place.y, place.z);
        hook.rotation.y = place.rotY;
        group.add(hook);
      }
      const arrow = kind === 'library' ? gapArrow() : null;
      if (arrow) { arrow.position.set(place.x + Math.sin(place.rotY) * 0.1, ARROW_HIGH, place.z + Math.cos(place.rotY) * 0.1); group.add(arrow); }
      return { mark, arrow, item: add({ type: 'errand', near: true, reach: REACH, worldPos: at(place.x, y, place.z), title: '', desc: '', onInteract: () => this.bringErrand(er, i) }) };
    });

    if (kind === 'library') { // nobody reaches a book or a gap through the bookcase from behind
      [er.things, er.places].forEach((list, k) => list.forEach((one, i) => { const { rotY } = (k ? layout.places : layout.things)[i]; one.front = one.item.front = { x: Math.sin(rotY), z: Math.cos(rotY) }; }));
    }
    if (kind === 'dinner') this.setTheChairs(er, group, layout, add, at);
    if (kind === 'boilerhouse') {
      er.fires = layout.doors.map((spot, i) => {
        const door = fireDoor();
        door.group.position.set(spot.x - Math.sin(spot.rotY) * FIRE_DOOR.back, FIRE_DOOR.y, spot.z - Math.cos(spot.rotY) * FIRE_DOOR.back);
        door.group.rotation.y = spot.rotY;
        group.add(door.group);
        return { ...door, item: add({ type: 'errand', near: true, reach: REACH, worldPos: at(spot.x, FIRE_DOOR.y, spot.z), title: 'Fire door', desc: '', onInteract: () => this.openErrandFire(er, i) }) };
      });
    }
    if (kind === 'winding') {
      const { x, y, z, half } = WINDING.pan;
      er.pan = coalPan(half);
      er.pan.position.set(x, y - 0.06, z);
      group.add(er.pan);
      er.sinks = 0;
      layout.solid.forEach((box) => room.colliders.push({ minX: box.minX + origin.x, maxX: box.maxX + origin.x, minZ: box.minZ + origin.z, maxZ: box.maxZ + origin.z }));
      if (er.lift?.frame) er.lift.frame.position.y = -CAGE_DEPTH;
    }
    if (er.exit) {
      er.exit.title = `${kind === 'winding' ? 'The cage · ' : ''}Door ${this.doorNo(roomNum + 1)}`;
      er.exit.desc = kind === 'winding' ? 'It has not come up yet' : 'It is locked';
    }
    this.layErrands(er);
  },

  /** Twelve chairs are free: a white cloth hangs over the back of each. */
  setTheChairs(er, group, layout, add, at) {
    er.linen = chairLinen(layout.chairs);
    group.add(er.linen);
    layout.places.forEach(({ card, sign, rotY }, i) => {
      const menu = copyPiece(`errands:card_${sign}`);
      if (!menu) return; // the prompt says it as well
      menu.position.set(card.x, card.y, card.z);
      menu.rotation.y = rotY;
      menu.scale.setScalar(1.5); // so that it can be read from the next table
      group.add(menu);
      er.places[i].menu = menu;
    });
    er.chairs = layout.chairs.map(({ x, z }, i) => ({ item: add({ type: 'errand', near: true, reach: REACH, worldPos: at(x, 0.8, z), title: '', desc: '', onInteract: () => this.sitDown(er, i) }) }));
  },

  /** Shows everything as the rules have it: called whenever something has changed, never in every frame. */
  layErrands(er) {
    const { room, kind, origin } = er;
    const { errand, layout } = room;
    const mine = carriedBy(errand, this.errandName());
    const all = errand.things.length;
    const done = countDone(errand);
    let inPan = 0;
    er.things.forEach(({ mesh, item, front = null, glow }, i) => {
      const { is } = errand.now[i];
      const at = whereIs(errand, i);
      const thing = errand.things[i];
      item.done = is === 'held' || is === 'put' || mine >= 0;
      item.front = is === 'home' ? front : null; // on the floor it can be taken from every side
      mesh.visible = Boolean(at);
      if (glow) {
        const lies = is === 'home' || is === 'down';
        glow.visible = Boolean(er.here && at && lies);
        if (glow.visible) {
          const out = is === 'home' ? 0.16 : 0; // in front of the shelf, so that the bookcase does not swallow it
          glow.position.set(at.x + Math.sin(at.rotY) * out, is === 'down' ? 0.25 : at.y + 0.17, at.z + Math.cos(at.rotY) * out);
        }
      }
      if (mesh.userData.light) mesh.userData.light.intensity = is === 'home' || is === 'down' ? 0.75 : 0;
      if (!at) return;
      mesh.position.set(at.x, at.y, at.z);
      mesh.rotation.set(0, at.rotY, 0);
      if (thing.kind === 'book' && is === 'down') { mesh.rotation.x = -Math.PI / 2; mesh.position.y = 0.13; } // on its edge, the spine upward
      if (thing.kind === 'book' && is === 'put') { mesh.position.x += Math.sin(at.rotY) * 0.03; mesh.position.z += Math.cos(at.rotY) * 0.03; } // or its back would stand in the wall
      if (thing.kind === 'shovel') {
        if (is === 'home') mesh.rotation.x = -0.15; // it leans
        else if (is === 'down') { mesh.rotation.x = -Math.PI / 2; mesh.position.y = 0.04; } else mesh.position.y = at.y - SHOVEL.hangs; // by its handle on the hook
      }
      if (thing.kind === 'sack' && is === 'put') {
        const [x, y, z, turn] = IN_PAN[inPan++ % IN_PAN.length];
        mesh.position.set(x, y, z);
        mesh.rotation.y = turn;
        if (mesh.parent !== er.pan) er.pan.add(mesh);
      } else if (mesh.parent === er.pan) er.pan.parent.add(mesh); // two have thrown in the same sack, and one of them falls out again
      item.worldPos.set(at.x, is === 'down' ? 0.2 : at.y + (thing.kind === 'shovel' ? 0.6 : 0.2), at.z).add(origin);
    });
    er.places.forEach(({ item, mark, menu, arrow }, i) => {
      const left = roomLeft(errand, i);
      const [title, desc] = PLACES[kind](layout.places[i], mine >= 0, all - done);
      item.title = title;
      item.desc = desc;
      item.done = left <= 0;
      // In the library only the gap with the same sign lights up, and the arrow hangs over it.
      mark.visible = mine >= 0 && left > 0 && (kind !== 'library' || fits(errand, mine, i));
      if (arrow) arrow.visible = mark.visible;
      if (menu) menu.visible = left > 0; // the dish stands behind it
    });
    er.chairs?.forEach(({ item }, i) => {
      const { n } = room.chairs[i];
      item.done = n === 1;
      item.title = n === 0 ? 'A free chair' : 'A used chair';
      item.desc = n === 0 ? 'Sit down: he never touches a guest' : 'Somebody has sat here already';
      if (n > 0 && !er.chairs[i].used) {
        er.chairs[i].used = true;
        er.linen.setMatrixAt(i, GONE);
        er.linen.instanceMatrix.needsUpdate = true;
      }
    });
    er.fires?.forEach((door, i) => {
      const open = isOpen(room, i);
      door.fire.visible = door.halo.visible = open;
      door.light.intensity = open ? 2.4 : 0;
      door.item.title = open ? 'An open fire door' : 'Fire door';
      door.item.desc = open ? 'He will come and shut it' : 'Open it: he cannot bear that';
      door.item.done = open || room.staff.mode === 'done';
      if (door.open !== (open ? 1 : 0)) er.moves = true;
    });
    if (kind === 'winding' && Math.abs(er.sinks - done * WINDING.pan.sinks) > 0.001) er.moves = true;
    if (kind === 'winding' ? room.cage === 0 && room.cageTold : room.over || isDone(errand)) this.openErrandExit(er);
    this.showCarried(er, mine);
    if (this.currentRoomData?.errands === er) this.updateErrandHUD(er, mine);
  },

  /** The way out is free. */
  openErrandExit(er) {
    if (er.open) return;
    er.open = true;
    if (er.exit) {
      er.exit.locked = false;
      er.exit.desc = er.kind === 'winding' ? 'Step in' : 'Open to enter the next room';
    }
    if (er.kind === 'winding' && er.lift?.frame) er.lift.frame.position.y = 0;
  },
  /** Whether the exit of this room can be opened. Says why not. */
  errandExit(er) {
    if (er.open) return true;
    this.sound.playLockClick(0.8);
    this.showBanner(SHUT[er.kind](er.room.errand.things.length - countDone(er.room.errand)));
    return false;
  },

  updateErrandHUD(er, mine = carriedBy(er.room.errand, this.errandName())) {
    const row = byId('library-code-display');
    if (!row) return;
    const { errand } = er.room;
    const [title, count] = PANEL[er.kind];
    const done = countDone(errand);
    byId('puzzle-title').textContent = title;
    row.replaceChildren(...errand.things.map(({ kind, sign }, i) => {
      const { is } = errand.now[i];
      const state = is === 'put' ? ' is-in' : is === 'held' ? ' is-held' : '';
      if (kind !== 'book') { const mark = document.createElement('i'); mark.className = `hud-step${state}`; return mark; }
      const cell = document.createElement('span');
      cell.className = `hud-sign${state}`;
      const picture = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
      picture.setAttribute('viewBox', '0 0 24 24');
      const path = document.createElementNS('http://www.w3.org/2000/svg', 'path');
      path.setAttribute('d', SYMBOLS[sign]);
      path.setAttribute('fill', 'currentColor');
      path.setAttribute('fill-rule', 'evenodd');
      picture.append(path);
      cell.append(picture);
      return cell;
    }));
    const cage = er.kind === 'winding' && er.room.cage !== null ? (er.open ? 'The cage is here.' : 'The cage is coming!') : '';
    byId('library-books-found').textContent = mine >= 0 ? `${CARRIES[errand.things[mine].kind](errand.things[mine])} E puts it down.` : cage || (er.open ? 'The door is open.' : `${count(done, errand.things.length)}.`);
  },

  // ---------------------------------------------------------------- coming and going
  /** The run has reached such a room. */
  enterErrands(room) {
    const er = room.errands;
    er.heardAt = performance.now();
    er.here = true;
    this.spawnFigure(room);
    if (er.kind === 'library') this.spawnHunter?.(room); // nobody carries there: the Butler walks his round and listens
    this.layErrands(er);
    if (!this.keyRunBreath?.()) this.showBanner(er.open ? 'The door on the other side is open.' : er.texts.enter, 6000); // not in the middle of the Run Chase
  },
  /** Whatever somebody still holds stays in the room it belongs to. */
  leaveErrands(next = null) {
    const left = this.currentRoomData?.errands;
    if (left && left !== next) { // nothing of it is to be seen through the walls from the next room
      left.here = false;
      left.things.forEach(({ glow }) => { if (glow) glow.visible = false; });
      left.places.forEach(({ arrow }) => { if (arrow) arrow.visible = false; });
    }
    if (this.carried && this.carried.er !== next) this.dropErrand();
  },
  /** Forgets everything about the last run. */
  resetErrands() {
    this.seat = null;
    this.hideCarried();
  },

  /** Our name in the rules: the account in a party, so that everybody means the same person. */
  errandName() { return this.multiplayer.myId; },
  errandLeader() {
    const { party, connections } = this.multiplayer;
    return party ? party.leader : connections?.keys().next().value;
  },
  /** Whether this game lets the Butler and the Stoker walk: alone, as the leader, or when nothing has been heard from the leader for a while. */
  stepsErrands(er) { return this.multiplayer.mode !== 'client' || performance.now() - er.heardAt > SILENCE + TELLS[er.kind] * 2000; },

  // ---------------------------------------------------------------- what you do
  /** Tells the others what has just happened, and shows it here. */
  doErrand(er, events) {
    this.tellErrands(er, events);
    this.showErrands(er, events);
    return events.length > 0;
  },
  tellErrands(er, events) {
    if (this.multiplayer.mode === 'solo') return;
    for (const event of events) {
      const news = roomNews(er.room, event);
      if (news) this.tellPuzzle('errand', { room: er.roomNum, id: this.errandName(), news });
    }
  },

  takeErrand(er, thing) {
    const at = er.things[thing].item.worldPos;
    const events = takeThing(er.room, this.errandName(), thing);
    if (!events.length) return;
    this.reachFor(at, 'take');
    this.doErrand(er, events);
  },
  bringErrand(er, place) {
    const me = this.errandName();
    const thing = carriedBy(er.room.errand, me);
    if (thing < 0) {
      const { sign } = er.room.layout.places[place];
      this.showBanner({ library: `A book with ${a(sign)} belongs here.`, dinner: `This table has ordered the ${sign}. The dishes stand on the sideboard.`, boilerhouse: 'A free hook. A shovel must be leaning somewhere.', winding: 'The sacks lie about in this room, on both sides of the rails.' }[er.kind], 2600);
      return;
    }
    this.reachFor(er.places[place].item.worldPos, 'pull');
    this.doErrand(er, bringThing(er.room, me, place));
  },
  /** Puts down what you carry, where you stand. Returns whether there was anything. */
  dropErrand() {
    const { carried } = this;
    if (!carried) return false;
    const { er } = carried;
    const at = { x: this.playerPos.x - er.origin.x, z: this.playerPos.z - er.origin.z };
    return this.doErrand(er, dropThing(er.room, this.errandName(), at));
  },
  /** On a screen without keys: what a tap does while you look at nothing else. */
  putDownPrompt() {
    if (!this.carried || !this.touchUIVisible) return null;
    return this.putsDown ??= { type: 'errand', title: 'Your hands are full', desc: 'Put it down here', worldPos: null, onInteract: () => this.dropErrand() };
  },
  openErrandFire(er, fire) {
    const events = openFire(er.room, fire);
    if (!events.length) { this.showBanner(er.texts.hot, 2200); this.sound.playLockClick(0.7); return; }
    this.reachFor(er.fires[fire].item.worldPos, 'pull');
    this.doErrand(er, events);
  },

  // ---------------------------------------------------------------- chairs
  sitDown(er, chair) {
    if (this.seat) return;
    const events = sit(er.room, this.errandName(), chair);
    if (!events.length) { this.showBanner(er.texts.usedChair, 2400); return; }
    const { x, z, rotY } = er.room.layout.chairs[chair];
    const { camera } = this;
    this.seat = {
      er, chair, leaving: false, time: 0, faces: rotY + Math.PI, yaw: this.yaw, from: camera.position.clone(), to: new THREE.Vector3(x + Math.sin(rotY) * 0.06, EYES.seated, z + Math.cos(rotY) * 0.06).add(er.origin),
      item: { type: 'errand', title: 'You are sitting', desc: 'Get up. This chair is used then', worldPos: null, onInteract: () => this.getUpFromChair() },
    };
    this.playerPos.set(er.origin.x + x, this.playerPos.y, er.origin.z + z);
    if (this.isCrouching) this.toggleCrouch();
    this.sound.playChair?.(true);
    this.doErrand(er, events);
    this.showBanner(`✨ ${er.texts.seated}`, 2600);
  },
  getUpFromChair() {
    const { seat } = this;
    if (seat && !seat.leaving && seat.time > SITS_IN * 0.6) this.doErrand(seat.er, rise(seat.er.room, this.errandName()));
  },
  /** You stand beside the chair again. */
  standUp(er, { x, z }) {
    this.playerPos.set(er.origin.x + x, this.playerPos.y, er.origin.z + z);
    this.lastZ = undefined;
    if (this.seat) Object.assign(this.seat, { leaving: true, time: 0, from: this.camera.position.clone() });
    this.sound.playChair?.(false);
  },
  /** Off the chair at once, without any movement: for teleports, new runs and doors that slam. */
  leaveSeat() {
    const { seat } = this;
    if (!seat) return;
    this.seat = null;
    this.tellErrands(seat.er, rise(seat.er.room, this.errandName()));
    this.layErrands(seat.er);
  },
  /** Holds the eyes over the chair. Returns whether the camera is taken care of. */
  updateSeat(dt) {
    const { seat } = this;
    if (!seat) return false;
    seat.time += dt;
    const share = smooth(seat.time / SITS_IN);
    if (seat.leaving) {
      const { x, y, z } = seat.from;
      this.camera.position.set(x + (this.playerPos.x - x) * share, y + (this.camHeight - y) * share, z + (this.playerPos.z - z) * share);
      if (share >= 1) this.seat = null;
      return true;
    }
    this.camera.position.lerpVectors(seat.from, seat.to, share);
    if (share < 1) this.yaw = turnBetween(seat.yaw, seat.faces, share);
    return true;
  },

  // ---------------------------------------------------------------- what you carry
  showCarried(er, thing) {
    if (this.carried && this.carried.er !== er && thing < 0) return; // somebody has moved something in a room we have left
    if (thing < 0) { this.hideCarried(); return; }
    if (this.carried?.er === er && this.carried.thing === thing) return;
    this.hideCarried();
    const model = carriedThing(er.room.errand.things[thing]);
    this.camera.add(model);
    this.carried = { er, thing, model, time: 0 };
    this.updateCarried(0);
  },
  hideCarried() {
    if (!this.carried) return;
    this.camera.remove(this.carried.model); // kept for the next time
    this.carried = null;
  },
  /** It comes up in front of you, and sways with your steps like everything else you hold. */
  updateCarried(dt) {
    const { carried, feel } = this;
    if (!carried) return;
    carried.time += dt;
    const { model } = carried;
    model.visible = this.viewmodel.root.visible && !this.hideView;
    const down = 1 - smooth(carried.time / 0.32);
    const x = feel?.handX ?? 0;
    model.position.set(x * 0.8, (feel?.handY ?? 0) * 0.8 - down * 0.45, 0);
    model.rotation.set(0, x * 0.7, x * -0.5);
  },
  /** What the others carry is shown in front of them. */
  carryForOthers(er) {
    const { errand } = er.room;
    for (let i = 0; i < errand.now.length; i++) {
      const { is, by } = errand.now[i];
      if (is !== 'held') continue;
      const { mesh } = er.things[i];
      const avatar = this.multiplayer.remotePlayers.get(by);
      mesh.visible = Boolean(avatar?.group.visible);
      if (!mesh.visible) continue;
      const turn = avatar.group.rotation.y;
      const { x, z } = avatar.group.position;
      mesh.position.set(x + Math.sin(turn) * 0.42 - er.origin.x, errand.things[i].kind === 'shovel' ? 0.35 : 0.92, z + Math.cos(turn) * 0.42 - er.origin.z);
      mesh.rotation.set(0, turn, 0);
    }
  },

  // ---------------------------------------------------------------- what has happened
  /** Shows and sounds what the rules have told, whoever has done it. */
  showErrands(er, events) {
    const me = this.errandName();
    const { texts } = er;
    let again = -1;
    for (const event of events) {
      const own = event.who === me;
      switch (event.type) {
        case 'taken':
          if (!own) break;
          this.soundOfThing(er, event.thing, false);
          this.showBanner(`✨ ${typeof texts.taken === 'function' ? texts.taken(er.room.errand.things[event.thing].sign) : texts.taken}`, 4200);
          break;
        case 'right': {
          this.soundOfThing(er, event.thing, true);
          const left = er.room.errand.things.length - countDone(er.room.errand);
          if (left) this.showBanner(`✨ ${texts.right(left)}`, 4200);
          break;
        }
        case 'wrong':
          this.sound.playRustle();
          if (er.kind === 'dinner') { if (own) this.showBanner(`⚡ ${texts.wrong}`, 4200); break; }
          this.sound.playLockClick(0.6);
          if (event.first && this.multiplayer.decidesMonsters(er.roomNum)) this.spawnEyes(this.hotelRooms.get(er.roomNum));
          if (own) { // after the monster's own warning, because this says why; a guest hears of the monster a moment later
            const why = () => this.showBanner(event.first ? `⚡ ${texts.firstWrong}` : texts.wrong, 5000);
            if (event.first && this.multiplayer.mode === 'client') setTimeout(why, 700); else why();
          }
          break;
        case 'lost': this.showBanner('Somebody else was quicker.', 2400); break;
        case 'down': case 'home':
          if (own && performance.now() < (er.keepsUntil ?? 0)) { again = event.thing; break; } // the sign has saved it
          this.sound.playRustle(0.8);
          if (own && event.type === 'home' && er.kind === 'dinner') this.showBanner(performance.now() < (er.escortedUntil ?? 0) ? `${texts.escorts} ${texts.dishHome}` : texts.dishHome, 4200);
          break;
        case 'rises': if (own) this.standUp(er, event); break;
        case 'stands': this.standUp(er, event); this.showBanner('Somebody else was quicker. This chair is taken.', 2600); break;
        case 'opened':
          this.sound.playDoorOpen();
          this.showBanner(texts.opened, 4200);
          break;
        case 'shuts': this.sound.playDoorSlam(); break;
        case 'notices':
          if (!own) break;
          if (er.kind === 'dinner') this.sound.playDeskBell(); else this.sound.playLockClick(1.4);
          this.showBanner(`⚡ ${texts.notices}`, 3600);
          break;
        case 'hit': this.errandHit(er, event, own); break;
        case 'cage':
          this.sound.playLiftBell();
          this.openErrandExit(er);
          this.showBanner(`✨ ${texts.here}`, 5000);
          break;
        case 'done':
          this.sound.playUnlock();
          this.showBanner(`✨ ${texts.done}`, 6000);
          this.figureActs(er, er.kind === 'dinner' ? 'banish' : 'listen', BOWS); // the Butler bows, the Stoker counts
          break;
        default: break;
      }
    }
    this.layErrands(er);
    if (again >= 0 && this.isAlive) this.doErrand(er, takeThing(er.room, me, again));
  },
  soundOfThing(er, thing, arrives) {
    const { kind } = er.room.errand.things[thing];
    if (kind === 'book') { this.sound.playRustle(); if (arrives) this.sound.playLockClick(1.6); }
    else if (kind === 'dish') this.sound.playSilver();
    else if (kind === 'shovel') this.sound.playShovel();
    else this.sound.playSack();
  },

  /** Somebody has been caught. */
  errandHit(er, { damage, by, to }, own) {
    if (by === 'clatter') { // its own rules for hits stand with the others who come through the halls
      if (own && this.coverCatches('clatter', 'Clatter', damage, er.texts.tip)) er.train.sent = true; // it does not come any further
      return;
    }
    const { kind, name } = STAFF[er.kind];
    if (!own) { this.figureActs(er, 'grab', GRABS); return; }
    if (this.godmode || this.mercy > 0) return;
    if (this.tryCrucifixBanish(name.replace('The', 'the'))) {
      er.keepsUntil = performance.now() + 1500;
      this.figureActs(er, 'banish', BOWS);
      return;
    }
    this.figureActs(er, 'grab', GRABS);
    this.sound.playScare(kind);
    this.triggerJumpscareVisual(kind);
    this.damagePlayer(damage, name, er.texts.tip);
    if (this.isAlive) this.showBanner(er.texts.escorts ?? er.texts.takes, 4200);
    er.escortedUntil = performance.now() + 1500; // the dish may go home a moment later
    if (!to) return;
    this.playerPos.set(er.origin.x + to.x, this.playerPos.y, er.origin.z + to.z);
    this.lastZ = undefined;
    this.yaw = 0;
    this.pitch = 0;
  },

  // ---------------------------------------------------------------- the Butler and the Stoker
  /** Puts the one who works in this room into it. Nobody else has work for them. */
  spawnFigure(room = this.currentRoomData) {
    const er = room?.errands;
    if (!er?.room.staff || this.figureEntity) return;
    const { kind, light, high } = STAFF[er.kind];
    const creature = createCreature(kind);
    creature.play(er.room.staff.mode === 'done' ? 'listen' : 'prowl');
    const lamp = new RoomLight(light, 1.7, 11);
    lamp.priority = 3;
    lamp.position.set(0, high, 1.5);
    creature.mesh.add(lamp);
    creature.mesh.position.set(er.origin.x + er.room.staff.x, 0, er.origin.z + er.room.staff.z);
    this.scene.add(creature.mesh);
    this.figureEntity = { id: this.nextEntityId('figure'), kind, mesh: creature.mesh, creature, errands: er, acts: 0, pace: 0, hunting: false, told: { x: er.room.staff.x, z: er.room.staff.z, at: 0, vx: 0, vz: 0 } };
    this.updateHUD();
  },
  figureActs(er, clip, seconds) {
    const f = this.figureEntity;
    if (f?.errands !== er) return;
    f.acts = seconds;
    f.creature.play(clip, { fade: 0.12, next: 'listen' });
  },
  /** Whoever gets up again is left alone for a moment. */
  spareFromStaff() {
    const er = this.currentRoomData?.errands;
    if (er?.room.staff) er.room.staff.spared[this.errandName()] = STAFF[er.kind].rules.mercy;
  },
  /** The leader has said where he is: how fast he has come from where he was before. */
  paceFigure(er) {
    const f = this.figureEntity;
    if (f?.errands !== er) return;
    const { told } = f;
    const { x, z } = er.room.staff;
    const now = performance.now();
    const seconds = Math.max(0.05, (now - told.at) / 1000);
    const walks = Math.hypot(x - told.x, z - told.z) < seconds * 9 && seconds < 1; // the first word, or one after a long silence, says nothing about his way
    told.vx = walks ? (x - told.x) / seconds : 0;
    told.vz = walks ? (z - told.z) / seconds : 0;
    told.x = x;
    told.z = z;
    told.at = now;
  },
  moveFigure(er, dt) {
    const f = this.figureEntity;
    if (f?.errands !== er) return;
    const { staff } = er.room;
    const { position, rotation } = f.mesh;
    const fromX = position.x;
    const fromZ = position.z;
    let x = er.origin.x + staff.x;
    let z = er.origin.z + staff.z;
    if (!er.steps) { // between two words of the leader he walks on the way he was going
      const ahead = Math.min(0.3, (performance.now() - f.told.at) / 1000);
      x += f.told.vx * ahead;
      z += f.told.vz * ahead;
      const near = Math.hypot(x - fromX, z - fromZ) < 4 ? Math.min(1, dt * 10) : 1;
      x = fromX + (x - fromX) * near;
      z = fromZ + (z - fromZ) * near;
    }
    position.set(x, 0, z);
    const dx = x - fromX;
    const dz = z - fromZ;
    this.hunterFootfall?.(f, Math.hypot(dx, dz), dt); // close by, every heavy step shakes your view (entities/hunter.js)
    const speed = Math.min(9, Math.hypot(dx, dz) / Math.max(dt, 0.001));
    f.pace += (speed - f.pace) * Math.min(1, dt * 9);
    let turnTo = null;
    if (speed > 0.3) turnTo = Math.atan2(dx, dz);
    else if (staff.mode === 'stops' && staff.after) { // he looks at whoever he has seen
      const seen = staff.after === this.errandName() ? this.playerPos : this.multiplayer.remotePlayers.get(staff.after)?.group.position;
      if (seen) turnTo = Math.atan2(seen.x - x, seen.z - z);
    }
    if (turnTo !== null) { const turn = turnTo - rotation.y; rotation.y += Math.atan2(Math.sin(turn), Math.cos(turn)) * Math.min(1, dt * 9); }
    f.hunting = staff.mode === 'stops' || staff.mode === 'comes';
    if (f.acts > 0) f.acts -= dt;
    else f.creature.play(staff.mode === 'comes' ? 'charge' : f.pace > 0.6 && staff.mode !== 'stops' ? 'prowl' : 'listen', { fade: 0.25 });
    f.creature.update(dt, f.pace);
    // Your heart tells how near he is. When it is you he comes for, you feel him from further off.
    const away = Math.hypot(position.x - this.playerPos.x, position.z - this.playerPos.z);
    const heart = this.isAlive && heartOf(staff.mode === 'comes' && staff.after === this.errandName() ? Math.min(away, 7) : away);
    if (heart) this.sound.playHeartbeat(heart);
  },

  // ---------------------------------------------------------------- every frame
  updateErrands(dt) {
    const er = this.currentRoomData?.errands;
    if (!er) return;
    const { kind, room } = er;
    const { multiplayer } = this;
    const alone = multiplayer.mode === 'solo';
    const steps = this.stepsErrands(er);
    if (steps && !er.steps && !alone && er.heardAt) takeOver(room); // somebody else has let him walk until now
    er.steps = steps;
    guests.length = 0;
    if (this.isAlive && !this.godmode) this.addGuest(er, this.errandName(), this.playerPos, this.isHiding);
    if (steps && multiplayer.mode === 'host' && room.staff) for (const avatar of multiplayer.remotePlayers.values()) {
      if (avatar.id !== multiplayer.botId && avatar.hp > 0 && avatar.roomNum === er.roomNum) this.addGuest(er, avatar.id, avatar.targetPos, avatar.hiding);
    }
    if (kind === 'winding' || (steps && room.staff && this.figureEntity)) { // in the Winding House everybody has a clock of their own
      const events = stepErrandRoom(room, dt, guests);
      if (events.length) this.doErrand(er, events);
    }
    if (kind === 'winding') this.updateWindingHouse(er, dt);
    if (kind === 'library') this.shineLibrary(er, dt);
    this.moveFigure(er, dt);
    if (er.moves) this.moveErrandDoors(er, dt);
    if (alone) return;
    this.carryForOthers(er);
    if (steps && (er.checkIn -= dt) <= 0) { er.checkIn = 0.5; this.missGuests(er); }
    if (multiplayer.mode === 'host' && (er.tellIn -= dt) <= 0) { er.tellIn = TELLS[kind]; this.tellPuzzle('errands', { room: er.roomNum, id: this.errandName(), state: roomState(room) }); }
  },
  /** The books breathe slowly and the arrow bobs, so that the eye finds them. Nothing flashes. */
  shineLibrary(er, dt) {
    er.shine = (er.shine ?? 0) + dt;
    const breathe = 1 + Math.sin(er.shine * 2.6) * 0.09;
    er.things.forEach(({ glow }) => glow?.scale.setScalar(breathe));
    er.places.forEach(({ arrow }) => { if (arrow?.visible) arrow.position.y = ARROW_HIGH + Math.sin(er.shine * 3.2) * 0.07; });
  },
  /** Where the leader has the hunter of the library or of a last room, and what he is at. Kept for hunter.js, which walks him there;
   *  nobody is believed but the leader. */
  hearHunter(msg, from) {
    const room = this.currentRoomData;
    const f = this.figureEntity;
    if (!f || f.errands || !this.huntsIn?.(room) || this.multiplayer.mode !== 'client') return;
    if ((this.multiplayer.party ? from : String(msg.id ?? from)) !== this.errandLeader()) return;
    const x = Number(msg.x) + (room.origin.x ?? 0);
    const z = Number(msg.z) + room.origin.z;
    const turn = Number(msg.turn);
    if (Number.isFinite(x) && Number.isFinite(z)) f.told = { x, z, turn: Number.isFinite(turn) ? turn : null, mode: ['prowl', 'listen', 'charge'].includes(msg.mode) ? msg.mode : 'prowl', next: Math.trunc(Number(msg.next)) || 0, at: performance.now() };
  },
  addGuest(er, id, { x, z }, hidden) {
    const guest = known[guests.length] ??= { id: '', x: 0, z: 0, hidden: false };
    guest.id = id;
    guest.x = x - er.origin.x;
    guest.z = z - er.origin.z;
    guest.hidden = Boolean(hidden);
    if (guest.z <= 0 && guest.z >= er.room.layout.ground.bounds.minZ) guests.push(guest);
  },
  /** The leader, or everybody if there is none in this room, looks who has gone: they let go of what they held. */
  missGuests(er) {
    const present = [this.errandName()];
    for (const avatar of this.multiplayer.remotePlayers.values()) {
      if (avatar.hp <= 0 || avatar.roomNum !== er.roomNum) continue;
      present.push(avatar.id);
      er.lastSeen[avatar.id] = { x: avatar.targetPos.x - er.origin.x, z: avatar.targetPos.z - er.origin.z };
    }
    const used = er.room.chairs?.filter(({ n }) => n === 1).length;
    const events = leaveRoom(er.room, present, er.lastSeen);
    if (!events.length && used === er.room.chairs?.filter(({ n }) => n === 1).length) return;
    this.showErrands(er, events);
    er.tellIn = 0;
  },

  /** Clatter on its rails, the pan and the cage. */
  updateWindingHouse(er, dt) {
    const { room, train } = er;
    const { mode, z } = clatterAt(room.time);
    if (mode === 'quiet') train.rolls = train.sent = false;
    else if (room.cage === null) train.rolls = true;
    else if (mode === 'hums') train.rolls = false; // once the pan is full no other train sets out, but the last one may roll out
    train.at.mode = mode;
    train.at.left = WINDING.every - (room.time % WINDING.every) - WINDING.runs;
    train.at.z = z ?? 0;
    this.driveTrain(this.currentRoomData, train.rolls && !train.sent ? train.at : null, dt);
    if (room.cage !== null && er.lift?.frame && !er.open) er.lift.frame.position.y = -CAGE_DEPTH * smooth(room.cage / WINDING.cageIn);
  },
  /** Fire doors swing, and the pan sinks. */
  moveErrandDoors(er, dt) {
    let moving = false;
    const toward = (now, wish, pace) => { const next = now + (wish - now) * Math.min(1, dt * pace); if (Math.abs(next - wish) < 0.002) return wish; moving = true; return next; };
    er.fires?.forEach((door, i) => {
      const { hot } = er.room.fires[i];
      door.open = toward(door.open, isOpen(er.room, i) ? 1 : 0, 9);
      door.hinge.rotation.y = -1.9 * door.open;
      door.iron.emissiveIntensity = isOpen(er.room, i) ? 0.35 : 0.55 * (hot / BOILER.hot);
      moving ||= hot > 0; // it cools down slowly
    });
    if (er.pan) {
      er.sinks = toward(er.sinks, countDone(er.room.errand) * WINDING.pan.sinks, 3);
      er.pan.position.y = WINDING.pan.y - 0.06 - er.sinks;
    }
    er.moves = moving;
  },

  // ---------------------------------------------------------------- the party, late joiners and saves
  /** What somebody else has told about the room we are in. */
  hearErrand(msg, from) {
    const er = this.currentRoomData?.errands;
    if (!er) return;
    const who = this.multiplayer.party ? from : String(msg.id ?? from); // without a server the host passes on what the others say
    const fromLeader = this.multiplayer.mode === 'client' && who === this.errandLeader();
    const me = this.errandName();
    if (msg.what === 'errand') { this.showErrands(er, hearRoom(er.room, msg.news, who, me, { fromLeader })); return; }
    if (!fromLeader) return;
    er.heardAt = performance.now();
    const events = mergeRoom(er.room, msg.state, { me, fromLeader });
    this.paceFigure(er);
    if (events.length) this.showErrands(er, events);
    if (er.fires) er.moves = true; // only the leader knows how hot they are
  },
  /** For late joiners, for the save, and for whoever comes back. */
  errandState() { const er = this.currentRoomData?.errands; return er ? roomState(er.room) : null; },
  /** `saved`: it comes out of our own save, and whoever carried something then is not here. `from`: the teammate who has told it. */
  restoreErrands(state, { saved = false, from = null } = {}) {
    const er = this.currentRoomData?.errands;
    if (!er || !state || typeof state !== 'object') return;
    if (saved) restoreRoom(er.room, state);
    else mergeRoom(er.room, state, { me: this.errandName(), fromLeader: from !== null && this.multiplayer.mode === 'client' && from === this.errandLeader() });
    if (er.room.over && er.room.staff && this.figureEntity?.errands === er) this.figureEntity.creature.play('listen');
    if (er.fires) er.moves = true;
    this.layErrands(er);
  },

  /** For Admin commands: everything is where it belongs, and the way out is free. */
  solveErrands(er) {
    const me = this.errandName();
    this.leaveSeat();
    this.dropErrand();
    const { errand } = er.room;
    const events = errand.things.flatMap((_, thing) => {
      const taken = takeThing(er.room, me, thing); // nothing if a friend has it in his hands
      return taken.length ? [...taken, ...bringThing(er.room, me, errand.places.findIndex((__, place) => fits(errand, thing, place) && roomLeft(errand, place) > 0))] : [];
    });
    this.tellErrands(er, events);
    if (er.kind === 'winding') Object.assign(er.room, { cage: 0, cageTold: true });
    this.openErrandExit(er);
    this.layErrands(er);
  },
};

export function installErrands(GameClass) {
  Object.assign(GameClass.prototype, errandMethods);
}
