// House rules: what you choose before a run to make it harder or kinder, for more or less gold to take home.
// Shared with the server, which only passes on rules that stand in this list.
import { FLOORS, readFloor } from '../world/floors.js';

const KEY = 'unknown-hotel.house-rules';

/** `gold` is what a rule adds to the gold you take home, in per cent. Rules that make it kinder take some away. `against` cannot be chosen together with it. */
export const HOUSE_RULES = [
  { id: 'lights_out', name: 'Lights Out', text: 'No lamp burns in the halls and rooms. You have only your own.', gold: 40 },
  { id: 'full_house', name: 'Full House', text: 'All guests are in: monsters come almost half as often again.', gold: 40 },
  { id: 'thin_skin', name: 'Thin Skin', text: 'Everything hurts half as much again.', gold: 30, against: 'feather_bed' },
  { id: 'short_notice', name: 'Short Notice', text: 'A third less time between the warning and the monster.', gold: 30 },
  { id: 'single_occupancy', name: 'Single Occupancy', text: 'Every second wardrobe has been carried away.', gold: 25 },
  { id: 'empty_drawers', name: 'Empty Drawers', text: 'Somebody was here before you: half of the finds are gone.', gold: 20 },
  { id: 'feather_bed', name: 'Feather Bed', text: 'Everything hurts half as much.', gold: -30, against: 'thin_skin' },
  { id: 'running_shoes', name: 'Running Shoes', text: 'You never get out of breath.', gold: -20 },
  { id: 'night_light', name: 'Night Light', text: 'Your lighter and your torch never run out.', gold: -15 },
];
/** How the difficulty itself changes the gold you take home. */
export const DIFFICULTIES = ['Easy', 'Normal', 'Hard', 'Extreme', 'Hell'];
const TIER_GOLD = { Easy: 0.75, Normal: 1, Hard: 1.25, Extreme: 1.5, Hell: 2 };
/** Lamps that a room cannot do without: the way through the Seek hall is lit, the books are read, and the shop is a shop. */
const KEEPS_LIGHT = new Set(['seek', 'library', 'finale', 'courtyard', 'lostproperty', 'longhall', 'backhall', 'timeoffice', 'dining', 'keyrun', 'keyoffice']);

/** Only rules that exist, each once, in the order of the list, and never two that exclude each other. */
export function readRules(value) {
  const wanted = new Set(Array.isArray(value) ? value.slice(0, 32).map(String) : []);
  const kept = [];
  for (const { id, against } of HOUSE_RULES) if (wanted.has(id) && !kept.includes(against)) kept.push(id);
  return kept;
}

/** The rules after a click on one of them. Choosing one puts away whatever excludes it. */
export function toggleRule(rules, id) {
  const now = readRules(rules);
  if (now.includes(id)) return now.filter((one) => one !== id);
  const { against } = HOUSE_RULES.find((rule) => rule.id === id) ?? {};
  return readRules([...now.filter((one) => one !== against), id]);
}

/** How much of the gold you found you take home: 1 is all of it. */
export function goldFactor(difficulty, rules) {
  const sum = HOUSE_RULES.filter(({ id }) => readRules(rules).includes(id)).reduce((total, { gold }) => total + gold, 0);
  return Math.max(0.25, Math.round(((TIER_GOLD[difficulty] ?? 1) + sum / 100) * 100) / 100);
}

export const isKind = (rules) => HOUSE_RULES.some(({ id, gold }) => gold < 0 && readRules(rules).includes(id));
export const isHard = (rules) => HOUSE_RULES.filter(({ id, gold }) => gold > 0 && readRules(rules).includes(id)).length;

/** A row of the difficulty table with the house rules worked in. */
export function withRules(tier, value) {
  const rules = readRules(value);
  const has = (id) => rules.includes(id);
  return {
    ...tier, rules,
    chance: tier.chance * (has('full_house') ? 1.35 : 1),
    pause: has('full_house') ? 2 : 3, // doors of quiet after a monster
    damage: tier.damage * (has('thin_skin') ? 1.5 : has('feather_bed') ? 0.5 : 1),
    warning: tier.warning * (has('short_notice') ? 0.67 : 1),
  };
}
export const lampsOut = (rules, roomType) => Boolean(rules?.includes('lights_out')) && !KEEPS_LIGHT.has(roomType);
/** What is left in a dresser when somebody was here before you. The key to the next door is never gone. */
export const thinOut = (drawers, roomNum, dresser) => drawers.map((drawer, i) => (drawer.find && drawer.find.kind !== 'roomkey' && (roomNum * 5 + dresser * 3 + i) % 2 ? { ...drawer, find: null } : drawer));

/** In a few words, for the key on the title screen and the party desk. */
export function rulesInWords(difficulty, rules, floor = 1) {
  const count = readRules(rules).length;
  const below = readFloor(floor) > 1;
  return [below ? FLOORS[readFloor(floor)].short : '', difficulty === 'Normal' && (count || below) ? '' : difficulty, count ? `${count} ${count === 1 ? 'rule' : 'rules'}` : ''].filter(Boolean).join(', ');
}

/** The last choice, for as long as the page is open, when it could not be written down. */
let unwritten = null;

/** What was chosen last for runs on your own. */
export function loadHouseRules() {
  let saved = unwritten;
  if (!saved) try { saved = JSON.parse(localStorage.getItem(KEY)); } catch { /* unreadable counts as none */ }
  return { difficulty: DIFFICULTIES.includes(saved?.difficulty) ? saved.difficulty : 'Normal', rules: readRules(saved?.rules), floor: readFloor(saved?.floor) };
}
export function saveHouseRules({ difficulty, rules, floor }) {
  const chosen = { difficulty, rules: readRules(rules), floor: readFloor(floor) };
  try { localStorage.setItem(KEY, JSON.stringify(chosen)); unwritten = null; } catch { unwritten = chosen; /* then it holds for this visit only */ }
}
