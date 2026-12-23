// What lies on Mister Lost's counter. Everything belonged to somebody once. He swaps and does not sell: what a thing costs is in core/lostThings.js.
import { MOST_OF_A_KIND } from '../core/runRules.js';

/** In the order of the places on the counter. `piece` is the model shown, `max` how many of it you can carry. */
export const WARES = [
  { id: 'bandage', name: 'A nurse\'s bandage', piece: 'bandage', heals: 35, words: 'Thirty-five health back' },
  { id: 'battery', name: 'Fuel and batteries', piece: 'battery', fuel: 100, words: 'Fills every light you carry' },
  { id: 'lockpick', name: 'A housekeeper\'s pass key', piece: 'lockpicks', max: MOST_OF_A_KIND, words: 'Opens one locked door' },
  { id: 'flashlight', name: 'A night watchman\'s torch', piece: 'torch', max: 1, words: 'A steady beam that reaches far' },
  { id: 'vitamins', name: 'A night porter\'s coffee', piece: 'vitamins', max: MOST_OF_A_KIND, words: 'Eight seconds without losing your breath' },
  { id: 'crucifix', name: 'A light sleeper\'s door sign', piece: 'crucifix', max: MOST_OF_A_KIND, words: 'One guest has to leave you in peace' },
];

/**
 * Whether a ware is of any use to a customer: { hp, inventory }. Returns { ok: true } or { ok: false, why }.
 * Nobody swaps for what they cannot use.
 */
export function canUse(ware, { hp, inventory }) {
  const held = inventory.find((item) => item.id === ware.id);
  if (ware.heals && hp >= 100) return { ok: false, why: 'You are not hurt. Take something else.' };
  if (ware.fuel) {
    const lamps = inventory.filter((item) => ['lighter', 'flashlight'].includes(item.id));
    if (!lamps.length) return { ok: false, why: 'You carry no light that it would fit.' };
    if (lamps.every((lamp) => lamp.charges > lamp.maxCharges - 3)) return { ok: false, why: 'Your light is full already.' };
  }
  if (ware.max && held && held.charges >= (ware.id === 'flashlight' ? 1 : ware.max)) return { ok: false, why: 'You cannot carry another one.' };
  if (ware.max && !held && inventory.length >= 6) return { ok: false, why: 'Your bag is full.' };
  return { ok: true };
}
