// Writes into the guest register while you play: whom you meet, and the badges. Added to the game's class.
import { badgesForEscape, countDrawer, earnBadge, meetResident } from './data/register.js';
import { portraitOf } from './ui/GuestRegister.js';
import { isHard, isKind } from './data/houseRules.js';
import { placeOf } from './world/floors.js';

const SLOTS = [['screechEntity', 'screech'], ['eyesEntity', 'eyes'], ['gloamEntity', 'gloam'], ['porterEntity', 'porter'], ['linenEntity', 'linen'], ['sitterEntity', 'sitter'], ['conciergeEntity', 'concierge'], ['seekEntity', 'seek'], ['figureEntity', 'figure'], ['liveryEntity', 'livery'], ['drizzleEntity', 'drizzle'], ['wakeupEntity', 'wakeup']];
/** The names that stand in "Eliminated by …", and whose portrait belongs to them. */
const KILLERS = { 'The Rosace': 'rush', 'The Girandole': 'ambush', 'The Latchling': 'screech', 'The Gazelier': 'eyes', 'The Butler': 'figure', 'The Hush': 'hush', 'The Latchkey': 'seek', 'The Turnkey': 'turnkey', Gloam: 'gloam', 'The Porter': 'porter', Linen: 'linen', 'The Sitter': 'sitter', 'The Concierge': 'concierge', Thimble: 'timothy', 'The Miscount': 'dupe', 'The Lodger': 'hide', Clatter: 'clatter', 'The Stoker': 'stoker', 'The Drip': 'drip', 'The Livery': 'livery', 'The Drizzle': 'drizzle', 'The Night Auditor': 'auditor', 'The Runner': 'runner' };
export const killerPortrait = (name) => (Object.hasOwn(KILLERS, name) ? portraitOf(KILLERS[name]) : null);

const SLEEPWALK_DOORS = 20;
const TIDY_DRAWERS = 200;
const TIP = 250;

export const registerMethods = {
  /** A new run, or one that goes on: `kept` is what is known about it from before. */
  openRegister(kept = null) {
    // Set by teleports, solved rooms and helping commands, and by what is still switched on from the last run: such a run earns no badges.
    this.assisted = kept?.assisted === true || isKind(this.difficulty?.rules) || Boolean(this.godmode || this.noclip || (this.timeScale ?? 1) !== 1);
    this.fell = kept?.fell === true;
    this.unhurtDoors = 0;
    this.noted = new WeakSet();
  },

  /** Looks who is about, once a frame. Every monster is written down once for each time it comes. */
  noteResidents() {
    this.noted ??= new WeakSet();
    const note = (entity, id) => { if (!entity || this.noted.has(entity)) return; this.noted.add(entity); this.meet(id); };
    note(this.rushEntity, this.rushEntity?.kind ?? (this.rushEntity?.isAmbush ? 'ambush' : 'rush'));
    for (const [slot, id] of SLOTS) note(this[slot], slot === 'figureEntity' || slot === 'seekEntity' ? this[slot]?.kind ?? id : id);
  },
  meet(id) {
    const { first, everybody, below } = meetResident(id);
    if (first) this.showSeal(null, 'A new page in the guest register');
    if (everybody) this.award('sociable');
    if (below) this.award('night_shift');
  },

  award(id) {
    if (this.assisted || this.godmode) return;
    const badge = earnBadge(id);
    if (badge) this.showSeal(badge.name, badge.text);
  },
  /** A wax seal drops into the corner of the screen. `name` null means a page, not a badge. */
  showSeal(name, text) {
    const toast = document.createElement('div');
    toast.className = 'seal-toast';
    const seal = document.createElement('i');
    seal.textContent = name ? name[0] : '✎';
    const words = document.createElement('div');
    const title = document.createElement('b');
    title.textContent = name ? `Badge: ${name}` : 'Guest register';
    const line = document.createElement('span');
    line.textContent = text;
    words.append(title, line);
    toast.append(seal, words);
    document.querySelectorAll('.seal-toast').forEach((old, i) => { old.style.setProperty('--row', String(i + 1)); });
    document.body.append(toast);
    if (name) this.sound.playSeal();
    setTimeout(() => toast.remove(), 5200);
  },

  noteDoor(room) {
    if (!this.isAlive && !this.down) return; // somebody else opened it while you look at the end screen
    this.unhurtDoors = (this.unhurtDoors ?? 0) + 1;
    if (this.floorNow === 1 && room === 10) this.award('first_night');
    if (this.floorNow === 2 && room === placeOf('lostproperty', this.sessionSeed)) this.award('below_stairs'); // the Barrow, door C17
    if (this.floorNow === 1 && room === 50) this.award('half_board'); // midnight, half way
    if (this.unhurtDoors >= SLEEPWALK_DOORS) this.award('sleepwalker');
  },
  noteDrawer() { if (countDrawer() >= TIDY_DRAWERS) this.award('housekeeping'); },
  noteGold() { if (this.gold >= TIP) this.award('good_tip'); },
  noteEscape() {
    for (const id of badgesForEscape({ escaped: true, falls: this.fell ? 1 : 0, difficulty: this.difficulty?.label, hardRules: isHard(this.difficulty?.rules), floor: this.floorNow, late: (this.race?.pairs ?? 0) > 1 })) this.award(id);
  },
};

export function installRegister(GameClass) {
  Object.assign(GameClass.prototype, registerMethods);
}
