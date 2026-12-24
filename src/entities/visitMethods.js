// The Hotel's visitors by their clocks (visitClock.js). The leader's game, or a lone player's, decides who comes and tells the
// others, as it does for the visitors behind the doors. Added to the game's class.
import { NEVER_TOGETHER, REGULARS, UNVISITED, VISITS, createClocks, tickClocks, visitChance } from './visitClock.js';
import { runnerFits, runnerRooms } from './runnerRules.js';
import { keyRunRoom } from './keyRun.js';
import { visitorFits } from '../world/legacyRoomGeneration.js';
import { floorOfRun } from '../world/floors.js';
import { suitsShape } from '../world/hallShapes.js';
import { NEWCOMERS, newcomerWeight } from '../world/newcomers.js';
import { SPECIAL_ROOMS } from '../world/specialRooms.js';

/** The shop, the lobby's desk and the set pieces: nobody is sent there, and nobody straight after them. */
const passedBy = (room, door, floor) => UNVISITED.includes(room.roomType) || Boolean(SPECIAL_ROOMS[room.roomType]?.quiet) || (floor === 1 && Boolean(keyRunRoom(door))); // nor on the Key Run
const RUSHES = new Set(['rush', 'ambush']);
/** A fallen leader's game goes on leading these two, so it calls them itself. */
const LED = new Set(['auditor', 'wakeup']);
/** Where each of them stands while it is about. */
const SLOTS = { rush: 'rushEntity', ambush: 'rushEntity', eyes: 'eyesEntity', screech: 'screechEntity', gloam: 'gloamEntity', porter: 'porterEntity', linen: 'linenEntity', sitter: 'sitterEntity', drizzle: 'drizzleEntity', auditor: 'auditorEntity', wakeup: 'wakeupEntity' };
const slotOf = (kind) => SLOTS[kind];
/** As long as this without a word from the leader, their page is hidden or gone (the same as for the Concierge's round). */
const SILENT = 6000;

export const visitMethods = {
  /** Once a frame, also while the leader of a party lies on the floor or looks at a menu. */
  stepVisits(dt) {
    const room = this.currentRoomData;
    const { multiplayer } = this;
    if (!room || floorOfRun(this.sessionSeed) !== 1 || !(multiplayer.decidesMonsters?.(this.currentRoomNum) ?? true)) return;
    // While a silent leader's clocks stand, nobody starts private ones that the others would not see.
    const leader = multiplayer.mode === 'client' && multiplayer.remotePlayers?.get(multiplayer.party?.leader);
    if (leader && performance.now() - leader.lastSeen > SILENT) return;
    this.visits ??= createClocks();
    tickClocks(this.visits, dt, visitChance(this.difficulty?.chance ?? 1, this.lampChance?.() ?? 0));
    this.visitRest = passedBy(room, this.currentRoomNum, 1) || this.seekEntity || this.leftAlone(dt) ? VISITS.rest : Math.max(0, (this.visitRest ?? 0) - dt);
    this.rusherRest = this.rushEntity ? VISITS.rest : Math.max(0, (this.rusherRest ?? 0) - dt);
    this.arrivalRest = Math.max(0, (this.arrivalRest ?? 0) - dt);
    if (this.visitRest > 0 || this.arrivalRest > 0 || this.mercy > 0) return;
    for (const [kind, clock] of Object.entries(this.visits)) {
      if (!clock.due || clock.noPlace === this.currentRoomNum || !this.canVisit(kind, room)) continue;
      if (this.sendVisitor(kind, room)) { clock.due = false; this.arrivalRest = VISITS.apart; return; }
      clock.noPlace = this.currentRoomNum; // there was no place for them in this room: the next may have one
    }
  },

  /** Whether a lone player has not stirred for a while, say with the mouse let go: nobody is sent to somebody who is away. */
  leftAlone(dt) {
    if (this.multiplayer.mode !== 'solo') return false;
    const at = `${Math.round(this.playerPos?.x * 4)} ${Math.round(this.playerPos?.z * 4)} ${Math.round(this.yaw * 20)} ${Math.round(this.pitch * 20)}`;
    this.stillFor = at === this.stillAt ? (this.stillFor ?? 0) + dt : 0;
    this.stillAt = at;
    return this.stillFor > VISITS.idle;
  },

  /** Whether one of them can come now. A creature that cannot waits until it can. */
  canVisit(kind, room) {
    const floor = floorOfRun(this.sessionSeed);
    const door = this.currentRoomNum;
    if (door < REGULARS[kind].from || passedBy(room, door, floor) || !suitsShape(kind, room.variation, floor)) return false;
    if (runnerFits(room) && runnerRooms(this.sessionSeed).has(door)) return false; // the Runner lies here: no visitor comes into its hall
    if (this.lockView || this.miscount || this.rolled) return false; // nobody can get away from these in a hurry
    if (this.rushEntity?.kind === 'rush') return false; // the Rosace's one warning is not talked over
    if (NEVER_TOGETHER.some((pair) => pair.includes(kind) && pair.some((other) => other !== kind && this[slotOf(other)]))) return false;
    if (NEWCOMERS[kind] && !newcomerWeight(kind, door, floor)) return false; // each of them keeps its hours
    if (RUSHES.has(kind)) return !this.rushEntity && !(this.rusherRest > 0) && visitorFits(kind, room, floor);
    if (kind === 'screech') return room.roomType === 'dark' && !this.screechEntity && !this.hideView;
    if (this[slotOf(kind)] && kind !== 'wakeup') return false; // an alarm clock left behind makes way for a new one (wakeup.js)
    return visitorFits(kind, room, floor);
  },

  /** Sends one, and says whether it has come (or, from a fallen leader's game, been called). */
  sendVisitor(kind, room) {
    if (this.multiplayer.party && !this.isAlive && !LED.has(kind)) { // a fallen leader's game stands still, but the others still get their monster
      this.multiplayer.broadcast({ type: 'spawnEntity', entityType: kind, room: this.currentRoomNum });
      if (RUSHES.has(kind)) this.rusherRest = VISITS.rest * 2; // this game does not see it pass
      return true;
    }
    const before = this[slotOf(kind)];
    if (kind === 'screech') this.spawnScreech();
    else if (kind === 'eyes') this.spawnEyes(room);
    else if (RUSHES.has(kind)) this.spawnRushOrAmbush(kind === 'ambush');
    else if (kind === 'gloam') this.spawnGloam(room);
    else if (kind === 'drizzle') this.spawnDrizzle(room);
    else if (kind === 'auditor') this.spawnAuditor(room);
    else if (kind === 'wakeup') this.spawnWakeup(room);
    else this.spawnGuest(kind);
    const came = Boolean(this[slotOf(kind)]) && this[slotOf(kind)] !== before;
    if (came && RUSHES.has(kind)) this.rusherRest = VISITS.rest;
    return came;
  },
};
