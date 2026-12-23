// The Hotel's visitors by their clocks (visitClock.js). The leader's game, or a lone player's, decides who comes and tells the
// others, as it does for the visitors behind the doors. Added to the game's class.
import { REGULARS, UNVISITED, VISITS, createClocks, tickClocks, visitChance } from './visitClock.js';
import { visitorFits } from '../world/legacyRoomGeneration.js';
import { floorOfRun } from '../world/floors.js';
import { suitsShape } from '../world/hallShapes.js';
import { SPECIAL_ROOMS } from '../world/specialRooms.js';

/** The shop, the lobby's desk and the set pieces: nobody is sent there, and nobody straight after them. */
const passedBy = (room) => UNVISITED.includes(room.roomType) || Boolean(SPECIAL_ROOMS[room.roomType]?.quiet);

export const visitMethods = {
  /** Once a frame, also while the leader of a party lies on the floor or looks at a menu. */
  stepVisits(dt) {
    const room = this.currentRoomData;
    if (!room || floorOfRun(this.sessionSeed) !== 1 || !(this.multiplayer.decidesMonsters?.(this.currentRoomNum) ?? true)) return;
    this.visits ??= createClocks();
    tickClocks(this.visits, dt, visitChance(this.difficulty?.chance ?? 1, this.lampChance?.() ?? 0));
    this.visitRest = passedBy(room) || this.seekEntity ? VISITS.rest : Math.max(0, (this.visitRest ?? 0) - dt);
    this.rusherRest = this.rushEntity ? VISITS.rest : Math.max(0, (this.rusherRest ?? 0) - dt);
    if (this.visitRest > 0 || this.mercy > 0) return;
    for (const [kind, clock] of Object.entries(this.visits)) {
      if (!clock.due || !this.canVisit(kind, room)) continue;
      clock.due = false;
      this.sendVisitor(kind, room);
    }
  },

  /** Whether one of them can come now. A creature that cannot waits until it can. */
  canVisit(kind, room) {
    const floor = floorOfRun(this.sessionSeed);
    if (this.currentRoomNum < REGULARS[kind].from || passedBy(room) || !suitsShape(kind, room.variation, floor)) return false;
    if (this.lockView || this.miscount || this.rolled) return false; // nobody can get away from these in a hurry
    if (kind === 'screech') return room.roomType === 'dark' && !this.screechEntity && !this.hideView;
    if (kind === 'eyes') return !this.eyesEntity && visitorFits('eyes', room, floor);
    return !this.rushEntity && !(this.rusherRest > 0) && visitorFits(kind, room, floor);
  },

  sendVisitor(kind, room) {
    const rushes = kind === 'rush' || kind === 'ambush';
    if (rushes) this.rusherRest = VISITS.rest;
    if (this.multiplayer.party && !this.isAlive) { // a fallen leader's game stands still, but the others still get their monster
      this.multiplayer.broadcast({ type: 'spawnEntity', entityType: kind, room: this.currentRoomNum });
      if (rushes) this.rusherRest = VISITS.rest * 2; // this game does not see it pass
      return;
    }
    if (kind === 'screech') this.spawnScreech();
    else if (kind === 'eyes') this.spawnEyes(room);
    else this.spawnRushOrAmbush(kind === 'ambush');
  },
};
