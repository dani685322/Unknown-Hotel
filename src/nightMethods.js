// The night goes on: the clock strikes on the first door of every hour (eight or nine doors apart), the Night Lamp wakes you at the last full hour, and a hairpin in a lock rings the servants' bells.
// The hours are worked out in core/nightHours.js. Added to the game's class.
import { hourWords, lampWords, NIGHT_LAMP, strikeBetween, wakeByLamp } from './core/nightHours.js';
import { createLostBag, readLostBag } from './core/lostThings.js';
import { RACE, holdBack, sendAway } from './core/raceClock.js';
import { WARES } from './data/lostProperty.js';
import { createLodger } from './entities/smallRules.js';
import { floorRecord } from './world/floors.js';
import { hurryClocks } from './entities/visitClock.js';

/** So many doors earlier the next visitor comes when the servants' bells have rung. */
export const BELLS_BRING = 12;
/** More lamps than this do not make the house any livelier. */
const MOST_LAMPS = 3;
const WAKES_FRESH = 2; // seconds in which nothing can hurt you after waking
const readLamps = (value) => (Number.isInteger(value) ? Math.max(0, Math.min(MOST_LAMPS, value)) : 0);

export const nightMethods = {
  /** A run begins or goes on. `saved`: what was written down about it, `kept`: the same building as before, in a party. */
  openNight(saved, kept, room) {
    if (!kept || !this.lostBag) this.lostBag = saved ? readLostBag(saved.lost, this.sessionSeed, { room, wares: WARES.map(({ id }) => id) }) : createLostBag();
    if (!kept || !this.lodger) this.lodger = createLodger();
    this.lampsLit = saved ? readLamps(saved.lampsLit) : kept ? this.lampsLit ?? 0 : 0;
    this.struckAt = room;
    this.bellsRangAt = -1;
    this.airElsewhere = false;
  },

  // ---------------------------------------------------------------- the clock
  /** The run has reached a door. Whoever comes past a full hour hears it strike. */
  strikeClock(room) {
    const strike = strikeBetween(this.struckAt ?? room, room, floorRecord(this.sessionSeed));
    this.struckAt = room;
    if (!strike) return;
    this.sound.playClockStrike(strike.strokes, strike.gap);
    this.strikesUntil = performance.now() + strike.strokes * strike.gap * 1000; // nobody else should ring a bell meanwhile
    const heard = this.wakeupHearsClock?.() ?? ''; // a Wake-Up Call that is about hears that it is not seven
    this.showBanner(`🕰️ ${strike.words}${heard}`, heard ? 5200 : 3600);
  },
  /** ', at 2 am' for the end page, or nothing on a floor without a clock. */
  atHour(room = this.currentRoomNum) {
    const hour = hourWords(room, floorRecord(this.sessionSeed));
    return hour && `, at ${hour}`;
  },

  // ---------------------------------------------------------------- the servants' bells
  /** A hairpin works a lock that was not made for guests. Told to the party, because its leader decides who comes next. Once for every door. */
  ringServants(own = true) {
    if (this.bellsRangAt === this.currentRoomNum) return;
    this.bellsRangAt = this.currentRoomNum;
    this.lastEntityRoom -= BELLS_BRING;
    hurryClocks(this.visits); // the Hotel's visitors go by the clock, not by the doors
    this.sound.playShiftBells(0.4);
    if (own) this.tellPuzzle('bells');
  },

  // ---------------------------------------------------------------- the Night Lamp
  /** How much likelier visitors have become since somebody lit it. */
  lampChance() { return (this.lampsLit ?? 0) * NIGHT_LAMP.chance; },
  /** Somebody of the party has lit theirs. Everybody has to know, because everybody may have to lead. */
  hearLamp() { this.lampsLit = readLamps((this.lampsLit ?? 0) + 1); },
  takeLamps(count) { this.lampsLit = Math.max(this.lampsLit ?? 0, readLamps(count)); },

  /** Alone you wake at the last full hour, and every room on the way back stays as you have left it. In a party you get up where you lie. */
  revivePlayer() {
    if (this.revivesLeft <= 0 || this.currentRoomNum > this.lastRoom) return false;
    const record = floorRecord(this.sessionSeed);
    const party = this.multiplayer.mode !== 'solo';
    const woken = wakeByLamp(this.currentRoomNum, { floor: record, alone: !party });
    this.revivesLeft -= 1;
    this.revivedTimes = (this.revivedTimes ?? 0) + 1;
    this.hearLamp();
    if (party) this.tellPuzzle('lamp');
    this.hp = woken.health;
    this.stamina = 100;
    this.exhausted = false;
    this.hurtPulse = 0;
    this.isAlive = true;
    this.isPaused = false;
    this.mercy = Math.max(this.mercy ?? 0, WAKES_FRESH);
    this.clearDown();
    this.forgetCloset();
    const staffed = Boolean(this.figureEntity); // not if somebody has sent him away
    const called = Boolean(this.conciergeEntity);
    this.clearAllEntities(party);
    if (!party) this.resetKeyRun?.(this.keyRunDone); // alone, a chase that caught you happens again
    if (this.race) { // they lose sight of you
      sendAway(this.race, `r-${this.multiplayer.myId ?? 'me'}-${this.revivedTimes}`, Math.min(RACE.revive, this.race.pairs));
      holdBack(this.race, this.playerPos.z + RACE.room);
      this.tellRace(true, this.playerPos.z + RACE.room);
    }
    if (staffed) { this.spawnFigure(); this.spawnHunter?.(); this.keepClearOfMonsters(); } // he goes on with his round, and leaves you alone for a moment
    if (called) this.meetConcierge(this.currentRoomData); // he goes on calling
    if (woken.moved) {
      this.dropErrand?.(); // a dish or a book stays where you fell
      this.wakeAt(woken.room);
    } else this.calmBoard?.(); // nobody rings in the first moment
    this.updateHUD();
    this.saveRunSnapshot();
    this.sound?.playWake?.();
    const open = woken.moved ? `Every door up to ${this.doorNo(this.currentRoomNum)} is still open. ` : '';
    const left = open + (this.revivesLeft === 0 ? 'That was the last of the oil.' : `Oil for ${this.revivesLeft} more.`);
    this.showBanner(`✨ ${lampWords(woken, { floor: record, name: this.doorNo(woken.room) })} ${left}`, 6500);
    return true;
  },
  /** Puts you into an earlier room. The building stays as it is, so nothing has to be done twice, and nobody new comes before the next shut door. */
  wakeAt(roomNum) {
    this.firstOpenRoom = Math.min(this.firstOpenRoom, roomNum);
    for (let n = roomNum; n < this.currentRoomNum; n++) this.leaveOpen(this.createRoom(n));
    const { entranceX, originZ } = this.hotel[roomNum];
    this.playerPos.set(entranceX, 1.7, originZ - 2.2);
    this.lastZ = undefined;
    this.yaw = 0;
    this.pitch = 0;
    this.updateHotelView(true);
    this.setAir(this.hotelRooms.get(roomNum));
    this.airElsewhere = true; // until you stand in the newest room again
    this.lights.snap();
  },
  /** A room you had been through before. After loading a saved run it has been built anew, so its way out is opened once more. */
  leaveOpen(room) {
    const { mainDoorPivot: pivot, errands, keyRing } = room;
    if (pivot?.userData.opened) return;
    if (pivot) { pivot.userData.opened = true; this.setDoorOpen(pivot, 1); }
    if (errands) {
      this.openErrandExit(errands);
      room.interactables.forEach((item) => { if (item.type === 'errand') item.done = true; }); // nobody has to do that again
    }
    if (keyRing && keyRing.ring.time === null) { keyRing.takeDown(); keyRing.over = true; } // the chase was over
    this.raiseGate(room);
  },
};

export function installNight(GameClass) {
  Object.assign(GameClass.prototype, nightMethods);
}
