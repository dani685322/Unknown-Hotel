// The Long Way Round, behind Door 071: the master key on its board, three doors with a bolt across the hall, and the Latchkey that rolls after you.
// What it may do and when is decided in keyRing.js. Here it is built, moved, heard and told to the party. Added to the game's class.
import * as THREE from 'three';
import { copyPiece } from '../props/hotelModels.js';
import { createHalo } from '../graphics/Glow.js';
import { RoomLight } from '../graphics/LightPool.js';
import { placeOf } from '../world/floors.js';
import { distanceAlong } from './chase.js';
import { createCreature } from './monsterModels.js';
import { RING, RING_WORDS, boltProblem, createRing, isAwake, isShut, knock, measureHall, mergeRing, readRing, ringAt, ringPose, ringState, stepRing, throwBolt, wakeRing } from './keyRing.js';

const AMBER = 0xffb45a;
/** In so many halls before it the guest doors lock themselves: metres along the hall at which one does, and at which it may do so again. */
const LOCKS = { halls: 3, near: 2.5, again: 6 };
/** Seconds a leaf needs to fall shut and to fly open. */
const SWING = { shut: 0.28, open: 0.2 };
/** E a little too early counts as well: metres before a door, seconds until you are past it, and seconds until a friend is. */
const EARLY = { metres: 4, seconds: 1, friend: 2 };
const LEAP = 8; // metres in one frame: they were put down somewhere else
const CLOCK = { tells: 1.5, small: 0.4, pull: 0.15, late: 1.5 }; // seconds: how often the leader says the time, and from when on somebody has come too late to be chased. A small difference is made up for by going so much faster or slower
const SIGN_REACH = 12; // metres from the ring within which a teammate's door sign is believed

const smooth = (t) => t * t * (3 - 2 * t);
const plain = (w, h, d, color) => new THREE.Mesh(new THREE.BoxGeometry(w, h, d), new THREE.MeshStandardMaterial({ color, roughness: 0.7 }));

/** The same parts from simple blocks, for when the models have not arrived: a shut door must be seen. */
function plainDoor() {
  const door = new THREE.Group();
  [['leaf_left', -1], ['leaf_right', 1]].forEach(([name, side]) => {
    const leaf = new THREE.Group();
    leaf.name = name;
    leaf.position.set(side * 1.2, 0, 0.2);
    leaf.add(plain(1.15, 3.4, 0.1, 0x16402c).translateX(side * 0.58).translateY(1.7));
    door.add(leaf);
  });
  return door;
}
function plainBoard() {
  const board = plain(1.6, 1.1, 0.06, 0x3a2013);
  const key = plain(0.1, 0.5, 0.05, 0xd9b24c).translateZ(0.1);
  key.name = 'master';
  board.add(key);
  return board;
}

/** Somebody in the hall, as the rules want to know them. */
const guest = (id) => ({ id, along: 0, out: true, through: false, x: 0, z: 0, seen: false });
const spot = { x: 0, z: 0 };
/** Notes where somebody stands: in the hall and how far along it, past its last door, or out of it. `stands` is false for whoever is down. */
function follow(one, { x, z }, stands, { origin, length, keyRing: { hall } }) {
  const [start, end] = [origin.z, origin.z - length];
  one.through = z < end;
  one.out = !stands || z > start;
  if (z > start || z < end) { one.seen = false; return; }
  // Whoever has been put down somewhere else is looked for in the whole hall again.
  const known = one.seen && Math.hypot(x - one.x, z - one.z) < LEAP;
  spot.x = x - origin.x;
  spot.z = z - start;
  one.along = distanceAlong(hall.route, spot, known ? one.along : null);
  Object.assign(one, { x, z, seen: true });
}

/** Shows a clip at a place of our choice, so that the ring turns exactly as far as it has rolled. */
export function showAt(creature, clip, share) {
  creature.play(clip);
  const { current } = creature;
  if (!current) return; // a stand-in without clips
  current.timeScale = 0;
  current.time = Math.min(0.999, share) * current.getClip().duration;
}

export const keyRingMethods = {
  // ---------------------------------------------------------------- the halls before it
  /** In the last halls before Door 071 the guest doors lock themselves as you pass. Nothing else happens. */
  clickLocks(roomNum, hall, origin, tickers) {
    const to = placeOf('seek', this.sessionSeed);
    const before = to - roomNum;
    if (to < 0 || before < 1 || before > LOCKS.halls || !hall.numbers.length) return;
    const locks = hall.numbers.map(({ z }) => ({ z: origin.z + z, turned: false }));
    const watch = new THREE.Object3D();
    watch.userData.tick = () => {
      for (const lock of locks) {
        const away = Math.abs(this.playerPos.z - lock.z);
        if (lock.turned) { if (away > LOCKS.again) lock.turned = false; } else if (away < LOCKS.near) {
          lock.turned = true;
          this.sound.playKeyTurn(1.15 - before * 0.25);
        }
      }
    };
    tickers.push(watch);
  },

  // ---------------------------------------------------------------- the hall
  /** Hangs the board and the three doors while the hall is built, and locks Door 061. */
  hangKeyRing(room) {
    const { plan, group, origin, interactables } = room;
    const hall = measureHall(plan);
    const { board } = hall;
    const meet = room.keyRing = { hall, ring: createRing(), me: guest('me'), people: new Map(), list: [], doors: [], over: false, slams: false, tells: 0, clock: null, drift: 0, wish: null };
    meet.list = [meet.me];
    this.longWay = room;

    const hung = copyPiece('seek:keyboard') ?? plainBoard();
    hung.position.set(board.x, board.y, board.z);
    hung.rotation.y = board.rotY;
    const master = hung.getObjectByName('master');
    const [dx, dz] = [Math.sin(board.rotY), Math.cos(board.rotY)];
    const shine = createHalo(AMBER, 1.1, 0.55);
    shine.position.set(board.x + dx * 0.25, board.y + 0.05, board.z + dz * 0.25);
    shine.userData.isGlow = false; // it marks the key, so it stays on when lamp glow is turned off
    const light = new RoomLight(AMBER, 0.9, 5);
    light.position.set(board.x + dx * 0.9, board.y + 0.5, board.z + dz * 0.9);
    group.add(hung, shine, light);
    const key = meet.key = {
      type: 'masterkey', near: true, reach: 3.3, worldPos: new THREE.Vector3(board.x + dx * 0.12, board.y, board.z + dz * 0.12).add(origin),
      title: 'The master key', desc: 'Take it. It opens the last door', onInteract: () => this.takeMasterKey(room),
    };
    interactables.push(key);

    meet.doors = hall.doors.map((door, i) => {
      const { colliders = [], shut = { leaf_left: 2.845, leaf_right: -2.845, bolt: 0 } } = plan.crossdoors?.find(({ x, z }) => x === door.x && z === door.z) ?? {};
      const piece = copyPiece('seek:crossdoor') ?? plainDoor();
      piece.position.set(door.x, 0, door.z);
      piece.rotation.y = door.rotY;
      group.add(piece);
      const bolt = piece.getObjectByName('bolt') ?? null;
      const item = {
        type: 'crossdoor', reach: 4.6, done: true, worldPos: new THREE.Vector3(door.x, 1.4, door.z).add(origin),
        title: 'Double door', desc: RING_WORDS.bolt, onInteract: () => this.useCrossDoor(room, i),
      };
      interactables.push(item);
      return {
        item, shut, bolt, boltAt: bolt?.position.y ?? 0, left: piece.getObjectByName('leaf_left'), right: piece.getObjectByName('leaf_right'), isShut: false, swing: 0, told: false,
        boxes: colliders.map(({ minX, maxX, minZ, maxZ }) => ({ minX: origin.x + minX, maxX: origin.x + maxX, minZ: origin.z + minZ, maxZ: origin.z + maxZ })),
      };
    });

    // Door 061 has one key only, and taking it opens the door for the whole party.
    const exit = interactables.find((item) => item.type === 'door');
    if (exit) {
      const { title, desc, onInteract } = exit;
      Object.assign(exit, {
        locked: true, title: `Locked Door ${this.doorNo(room.roomNum + 1)} 🔒`, desc: 'It needs the master key',
        onInteract: (item) => {
          if (!item.locked) { onInteract(item); return; }
          this.sound.playLockClick(0.9);
          this.showBanner('🔒 Only the master key fits here. It hangs on a board near the entrance.');
        },
      });
      meet.unlock = () => Object.assign(exit, { locked: false, title, desc });
    }
    meet.takeDown = () => {
      if (master) master.visible = false;
      shine.visible = false;
      light.intensity = 0;
      key.done = true;
      meet.unlock?.();
    };
    meet.master = master;
  },

  /** The hall of this run, or null when it has not been built or has been taken down with its hotel. */
  longWayRound() {
    if (this.longWay && this.hotelRooms.get(this.longWay.roomNum) !== this.longWay) this.longWay = null;
    return this.longWay ?? null;
  },

  /** Somebody takes the key off the board, and that wakes the others. */
  takeMasterKey(room = this.longWayRound()) {
    if (!room || room !== this.currentRoomData || !wakeRing(room.keyRing.ring)) return;
    const { key, master } = room.keyRing;
    const inHand = master?.clone() ?? null;
    inHand?.scale.setScalar(0.5);
    this.reachFor(key.worldPos, 'take', inHand);
    this.sound.playLockClick(1.3);
    this.rouseRing(room);
    this.tellRing(room, true);
  },

  /** The ring wakes in this player's game. `late`: it has been rolling for a while, so it has nothing to do with whoever comes in now. */
  rouseRing(room, late = false) {
    const { ring, takeDown } = room.keyRing;
    takeDown();
    const creature = createCreature('seek');
    const { mesh } = creature;
    const glow = new RoomLight(0xffc478, 2.4, 13);
    glow.priority = 4;
    glow.position.set(0, 1.5, 1.6);
    mesh.add(glow);
    this.scene.add(mesh);
    this.seekEntity = { id: this.nextEntityId('seek'), mesh, creature, mode: 'gathers' };
    room.keyRing.clock = null;
    this.lastEntityRoom = Math.max(this.lastEntityRoom, room.roomNum); // the usual quiet halls afterwards
    this.drawRing(room, 0);
    if (late) ring.caught.me = true;
    else if (this.isAlive || this.down) { // not for whoever looks at the end page
      this.sound.playKeysGather(RING.gathers - ring.time);
      this.showBanner(`⚡ ${RING_WORDS.taken}`, 4500);
      this.maybeShowHint?.('seek');
    }
    this.updateHUD();
  },

  /** E at one of the three doors: bolt it, or knock when somebody has shut you out. */
  useCrossDoor(room, i) {
    const { hall, ring, me, list, doors } = room.keyRing;
    if (isShut(hall, ring, i)) {
      if (!knock(hall, ring, i, me)) return;
      this.sound.playKnocking();
      this.tellRing(room, true);
      return;
    }
    const problem = boltProblem(hall, ring, i, me, list);
    if (problem) {
      const early = problem === 'far' && me.along < hall.doors[i].along + RING.past;
      const before = room.keyRing.wish?.door === i ? room.keyRing.wish : null;
      if (RING_WORDS[problem] && !before?.told) this.showBanner(`⚡ ${RING_WORDS[problem]}`, 2600);
      // A step too early, or a friend is still coming: the hand stays on the bolt for a moment.
      if (early || problem === 'friend') room.keyRing.wish = before ?? { door: i, left: early ? EARLY.seconds : EARLY.friend, told: false };
      if (room.keyRing.wish) room.keyRing.wish.told = Boolean(RING_WORDS[problem]);
      return;
    }
    throwBolt(hall, ring, i, me, list);
    doors[i].told = true;
    this.reachFor(doors[i].item.worldPos, 'pull');
    this.showBanner(`🔒 ${RING_WORDS.bolted}`);
    this.tellRing(room, true);
  },

  // ---------------------------------------------------------------- every frame
  /** Also called while you lie on the floor in a party: it does not wait for you. */
  updateKeyRing(dt) {
    const room = this.longWayRound();
    const meet = room?.keyRing;
    if (!meet || meet.ring.time === null) return;
    this.swingCrossDoors(room, dt);
    if (meet.over) { if (meet.slams) this.shutLongWay(room); return; }
    this.followGuests(room);
    // In a party it goes by the clock on the wall. A slow or hidden page must not hold it back for everybody else.
    const now = performance.now();
    const passed = this.multiplayer.party ? Math.min(60, (now - (meet.clock ?? now)) / 1000) * (this.timeScale ?? 1) : dt;
    meet.clock = now;
    const pull = Math.max(-CLOCK.pull * passed, Math.min(CLOCK.pull * passed, meet.drift));
    meet.drift -= pull;
    for (const event of stepRing(meet.hall, meet.ring, passed + pull, meet.list)) this.hearOfRing(room, event);
    this.drawRing(room, dt);
    if (this.seekEntity?.mode === 'lies') this.endChase(room); // also when the leader's clock has set ours on past the end
    this.offerCrossDoors(room, dt);
    if (this.multiplayer.mode !== 'host' || meet.over) return;
    meet.tells -= passed;
    if (meet.tells <= 0) this.tellRing(room);
  },

  followGuests(room) {
    const { me, people } = room.keyRing;
    const { remotePlayers, botId } = this.multiplayer;
    follow(me, this.playerPos, this.isAlive, room);
    let count = 0;
    for (const av of remotePlayers.values()) {
      if (av.id === botId) continue; // nobody waits for the machine
      count += 1;
      let one = people.get(av.id);
      if (!one) {
        one = guest(`p:${av.id}`);
        people.set(av.id, one);
        room.keyRing.list = [me, ...people.values()];
      }
      follow(one, av.targetPos, av.hp > 0, room);
    }
    if (count === people.size) return;
    for (const id of people.keys()) if (!remotePlayers.has(id)) people.delete(id);
    room.keyRing.list = [me, ...people.values()];
  },

  hearOfRing(room, { type, door, id }) {
    const { me, ring, doors } = room.keyRing;
    const runs = !me.out && !me.through && !ring.caught.me; // whoever it has passed need not be hurried
    if (type === 'rolls' || (type === 'recovers' && runs)) { if (this.isAlive || this.down) this.sound.playHoopDrop(); }
    else if (type === 'crashes' && runs) { // only whoever it is after: not who is through already, nor who has not come in
      this.sound.playDoorSlam?.();
      this.screenShake = Math.max(this.screenShake, 0.12);
      this.showBanner(`✨ ${RING_WORDS.crashes}`, 2400);
    }
    else if (type === 'rattles' && runs && !doors[door].told) this.showBanner(`🔒 ${RING_WORDS.bolted}`);
    else if (type === 'opens' && runs) this.showBanner(`⚡ ${RING_WORDS.opens}`);
    else if (type === 'catches' && id === me.id) this.ringCatches(room);
    else if (type === 'ends') this.endChase(room);
    else if (type === 'shut') this.endChase(room, true);
  },

  /** It has rolled over you, or your door sign has sent it away. */
  ringCatches(room) {
    if (!this.isAlive || this.godmode || this.mercy > 0) return;
    if (this.tryCrucifixBanish('the Latchkey')) {
      this.endChase(room);
      this.tellRing(room, true, { sent: true });
      return;
    }
    this.sound.playScare('seek');
    this.triggerJumpscareVisual('seek');
    this.screenShake = Math.max(this.screenShake, 0.3);
    if (!this.multiplayer.party && this.seekEntity) this.seekEntity.mesh.visible = false; // it hangs over your head now
    this.damagePlayer(RING.damage, RING_WORDS.killer, RING_WORDS.tip);
  },

  /** The ring falls over and stays harmless. `away`: everybody who can stand has got out, so the last door shuts behind them. */
  endChase(room, away = false) {
    const { ring } = room.keyRing;
    if (room.keyRing.over) return;
    ring.shut ??= ring.time;
    room.keyRing.over = true;
    room.keyRing.slams = away;
    room.keyRing.doors.forEach(({ item }) => { item.done = true; });
    if (this.seekEntity) this.sendOff('seekEntity', 'seek');
    this.updateHUD();
  },

  /** Ends it without a word: for teleports, new runs, and administrators. */
  forgetKeyRing() {
    const room = this.longWayRound();
    if (room && isAwake(room.keyRing.ring)) { room.keyRing.ring.shut = room.keyRing.ring.time; room.keyRing.over = true; room.keyRing.doors.forEach(({ item }) => { item.done = true; }); }
    if (this.seekEntity) this.disposeEntityMesh(this.seekEntity.mesh);
    this.seekEntity = null;
  },

  /** Door 061 falls shut as soon as nobody is left behind it who could still walk or be helped up. */
  shutLongWay(room) {
    const { origin, length, roomNum, keyRing: meet } = room;
    const end = origin.z - length;
    if (this.firstOpenRoom > roomNum) { meet.slams = false; return; }
    if (!this.isAlive || this.playerPos.z > end - 0.6) return;
    for (const av of this.multiplayer.remotePlayers.values()) {
      const inside = av.targetPos.z > end && av.targetPos.z <= origin.z;
      if (inside && av.id !== this.multiplayer.botId && (av.hp > 0 || av.downed > 0)) return;
    }
    meet.slams = false;
    this.firstOpenRoom = roomNum + 1;
    this.updateHotelView(true);
    this.sound.playDoorSlam();
    this.showBanner(`🚪 ${RING_WORDS.away}`);
  },

  drawRing(room, dt) {
    const seek = this.seekEntity;
    if (!seek) return;
    const { hall, ring } = room.keyRing;
    const { mode, x, z, yaw, turned } = ringPose(hall, ring);
    seek.mode = mode;
    seek.mesh.position.set(room.origin.x + x, 0, room.origin.z + z);
    seek.mesh.rotation.y = yaw;
    if (mode === 'gathers') showAt(seek.creature, 'gather', ring.time / RING.gathers);
    else if (mode === 'rattles' || mode === 'dazed') seek.creature.play('rattle');
    else { const turns = turned / (Math.PI * 2); showAt(seek.creature, 'roll', turns - Math.floor(turns)); }
    seek.creature.update(dt);
  },

  /** The leaves follow the rules: they fall shut with the bolt, shake while the ring tries its keys, and fly open. A shut door can be walked against. */
  swingCrossDoors(room, dt) {
    const { hall, ring, doors, over } = room.keyRing;
    for (let i = 0; i < doors.length; i++) {
      const door = doors[i];
      const shut = !over && isShut(hall, ring, i);
      if (shut !== door.isShut) {
        door.isShut = shut;
        if (shut) room.colliders.push(...door.boxes);
        else for (const box of door.boxes) room.colliders.splice(room.colliders.indexOf(box), 1);
        const level = Math.max(0.12, 1 - Math.hypot(door.item.worldPos.x - this.playerPos.x, door.item.worldPos.z - this.playerPos.z) / 34);
        if (this.isAlive || this.down) { if (shut) this.sound.playBolt(level); else this.sound.playBoltGives(level); }
      }
      const rattles = shut && this.seekEntity?.mode === 'rattles' && ringAt(hall, ring).door === i;
      const goal = shut ? 1 : 0;
      if (door.swing === goal && !rattles && !door.shook) continue;
      door.shook = rattles;
      door.swing = shut ? Math.min(1, door.swing + dt / SWING.shut) : Math.max(0, door.swing - dt / SWING.open);
      const share = smooth(door.swing);
      const shake = rattles ? Math.sin(ring.time * 41) * 0.012 : 0;
      if (door.left) door.left.rotation.y = door.shut.leaf_left * share + shake;
      if (door.right) door.right.rotation.y = door.shut.leaf_right * share + shake;
      if (door.bolt) door.bolt.position.y = door.boltAt + door.shut.bolt * Math.max(0, share * 4 - 3); // last of all
    }
  },

  /** What E does at the door beside you, and the words for it. */
  offerCrossDoors(room, dt) {
    const { hall, ring, me, list, doors, wish } = room.keyRing;
    const runs = isAwake(ring) && !me.out && !me.through;
    for (let i = 0; i < doors.length; i++) {
      const { item, isShut: shut } = doors[i];
      const past = me.along - hall.doors[i].along;
      item.done = !runs || past < -EARLY.metres || past > RING.arm;
      if (item.done) continue;
      if (shut) {
        item.done = past >= 0 || past < -RING.arm;
        item.desc = RING_WORDS.knock;
        continue;
      }
      const problem = boltProblem(hall, ring, i, me, list);
      if (problem === 'late' && past < 0) item.done = true; // the ring is past it, and so are you
      item.desc = problem === 'far' ? 'Go through, then bolt it' : RING_WORDS[problem] ?? RING_WORDS.bolt;
    }
    if (!wish) return;
    wish.left -= dt;
    if (wish.left <= 0 || !runs || ring.bolts[wish.door] !== undefined) { room.keyRing.wish = null; return; }
    if (me.along >= hall.doors[wish.door].along + RING.past) this.useCrossDoor(room, wish.door);
  },

  /** The chase has its music only for whoever is still in there with it. */
  playRingMusic() {
    if (this.seekEntity?.kind === 'turnkey') return; // the Run Chase looks after its own music (keyRunMethods.js)
    const { roomType, depth } = this.currentRoomData;
    const { me } = this.longWayRound()?.keyRing ?? {};
    if (this.seekEntity && me && !me.through) this.sound.setMusic('chase');
    else if (roomType === 'seek') this.sound.setMusic('dark');
    else if (this.sound.musicName === 'chase') this.sound.setMusic(depth ? 'cellar' : roomType);
  },

  // ---------------------------------------------------------------- the party, and saved runs
  /** `used`: somebody has done something with their hands. Otherwise it is only the leader's clock. */
  tellRing(room, used = false, more = {}) {
    room.keyRing.tells = CLOCK.tells;
    this.tellPuzzle('ring', { room: room.roomNum, ring: ringState(room.keyRing.ring), used, ...more });
  },

  /** What a teammate says about it. The clock and the end are the leader's; a bolt or a knock is believed from everybody. */
  hearRing(msg, from) {
    const room = this.longWayRound();
    if (!room || msg.room !== room.roomNum || this.currentRoomNum < room.roomNum || this.currentRoomNum > room.roomNum + 1) return;
    const { hall, ring, people, over } = room.keyRing;
    const { party, mode, remotePlayers } = this.multiplayer;
    if (msg.sent === true && isAwake(ring)) { // they have held up a door sign: only the leader says that it is over, if there is one in here
      const leader = remotePlayers.get(party?.leader);
      const leaderIsHere = leader && Math.abs(leader.roomNum - room.roomNum - 0.5) < 1;
      const one = people.get(from);
      if (!over && (mode === 'host' || !leaderIsHere) && one && Math.abs(one.along - ringAt(hall, ring).along) < SIGN_REACH) {
        this.endChase(room);
        if (mode === 'host') this.tellRing(room);
        return;
      }
    }
    this.joinRing(room, msg.ring, !party || from === party.leader);
  },

  joinRing(room, state, leads) {
    const theirs = readRing(state);
    if (!theirs || theirs.time === null) return;
    const { ring, takeDown } = room.keyRing;
    const asleep = ring.time === null;
    if (leads && !asleep) { // it must not twitch with every message
      const drift = theirs.time - ring.time;
      room.keyRing.drift = Math.abs(drift) < CLOCK.small ? drift : 0;
      if (room.keyRing.drift) theirs.time = ring.time;
    }
    mergeRing(ring, theirs, leads);
    if (ring.shut === null) { if (asleep) this.rouseRing(room, theirs.time > CLOCK.late); return; }
    if (!asleep) { this.endChase(room); return; }
    takeDown(); // all of it was over before you came
    room.keyRing.over = true;
  },

  /** For a saved run and for those who come later: what has happened in this hall, or null. */
  ringNews() {
    const room = this.longWayRound();
    return room && room === this.currentRoomData && room.keyRing.ring.time !== null ? ringState(room.keyRing.ring) : null;
  },

  /** For whoever comes in later, or back again. `from`: who says so, or null for their own memory. */
  restoreRing(state, from) {
    const room = this.longWayRound();
    const { party } = this.multiplayer;
    if (room && room === this.currentRoomData) this.joinRing(room, state, from === null || !party || from === party.leader);
  },

  /** A run saved after the chase finds the hall as it was. One saved in the middle of it begins again at the entrance, with the key on its board. */
  restoreKeyRing(state) {
    const room = this.longWayRound();
    const theirs = room && room === this.currentRoomData ? readRing(state) : null;
    if (!theirs || theirs.time === null) return;
    if (theirs.shut !== null) { this.joinRing(room, theirs, true); return; }
    const { entranceX, originZ } = this.hotel[room.roomNum];
    this.playerPos.set(entranceX, 1.7, originZ - 2.5);
    this.lastZ = undefined;
    this.yaw = 0;
    this.pitch = 0;
  },
};
