// What Mister Lost sells behind Door 52, for the gold you have found on the way. Everything belonged to somebody once.
import { MOST_OF_A_KIND } from '../core/runRules.js';

export const LOST_PROPERTY_DOOR = 52;

/** In the order of the places on the counter. `piece` is the model shown, `max` how many of it you can carry. */
export const WARES = [
  { id: 'bandage', name: 'A nurse\'s bandage', price: 20, piece: 'bandage', heals: 35, words: 'Thirty-five health back' },
  { id: 'battery', name: 'Fuel and batteries', price: 15, piece: 'battery', fuel: 100, words: 'Fills every light you carry' },
  { id: 'lockpick', name: 'A burglar\'s lockpick', price: 30, piece: 'lockpicks', max: MOST_OF_A_KIND, words: 'Opens one locked door' },
  { id: 'flashlight', name: 'A night watchman\'s torch', price: 60, piece: 'torch', max: 1, words: 'A steady beam that reaches far' },
  { id: 'vitamins', name: 'A runner\'s vitamins', price: 35, piece: 'vitamins', max: MOST_OF_A_KIND, words: 'Faster for ten seconds' },
  { id: 'crucifix', name: 'A priest\'s crucifix', price: 120, piece: 'crucifix', max: MOST_OF_A_KIND, words: 'Banishes one monster that reaches you' },
];

/**
 * Whether a ware can be bought. `customer` is { gold, hp, inventory }. Returns { ok: true } or { ok: false, why, poor }.
 * Nobody is sold what they cannot use.
 */
export function canBuy(ware, { gold, hp, inventory }) {
  const held = inventory.find((item) => item.id === ware.id);
  if (ware.heals && hp >= 100) return { ok: false, why: 'You are not hurt. Keep your gold.' };
  if (ware.fuel) {
    const lamps = inventory.filter((item) => ['lighter', 'flashlight'].includes(item.id));
    if (!lamps.length) return { ok: false, why: 'You carry no light that it would fit.' };
    if (lamps.every((lamp) => lamp.charges > lamp.maxCharges - 3)) return { ok: false, why: 'Your light is full already.' };
  }
  if (ware.max && held && held.charges >= (ware.id === 'flashlight' ? 1 : ware.max)) return { ok: false, why: 'You cannot carry another one.' };
  if (ware.max && !held && inventory.length >= 6) return { ok: false, why: 'Your bag is full.' };
  if (gold < ware.price) return { ok: false, poor: true, why: `That is ${ware.price - gold} gold more than you have.` };
  return { ok: true };
}
