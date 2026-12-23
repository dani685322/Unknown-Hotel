// Hats and coats for your guest, bought in the Cloakroom and seen by your friends. Kept in this browser next to the bank.
import { loadWallet, spendGold } from './shop.js';

const SAVE_KEY = 'unknown-hotel.save-data';

/** `piece` is the model in hats.glb; the cap belongs to the figure itself and costs nothing. */
export const HATS = [
  { id: 'cap', name: 'Your own cap', price: 0, text: 'You came with it.' },
  { id: 'fez', name: 'Fez', price: 60, text: 'With a tassel that never hangs still.' },
  { id: 'boater', name: 'Straw boater', price: 60, text: 'Somebody left it behind in a warmer summer.' },
  { id: 'nightcap', name: 'Nightcap', price: 75, text: 'For guests who mean to sleep here.' },
  { id: 'chef', name: 'Chef\'s hat', price: 75, text: 'The kitchen has not asked for it back.' },
  { id: 'bellhop', name: 'Bellhop\'s cap', price: 90, text: 'You will be asked to carry things.' },
  { id: 'teacup', name: 'Teacup', price: 90, text: 'Please return the saucer.' },
  { id: 'tophat', name: 'Top hat', price: 120, text: 'A little dented, like its owner.' },
  { id: 'lampshade', name: 'Lampshade', price: 120, text: 'Stand still and nobody will notice you.' },
  { id: 'candles', name: 'Candle ring', price: 160, text: 'Three candles, and no lighter needed.' },
  { id: 'keycrown', name: 'Crown of keys', price: 200, text: 'None of them fits any door.' },
  { id: 'spider', name: 'Thimble', price: 240, text: 'He has decided to come along.' },
  { id: 'rosette', name: 'Plaster rose', price: 300, text: 'It used to hang above the grand stair.' },
];
export const COATS = [
  { id: 'own', name: 'As you came', price: 0, color: null },
  { id: 'claret', name: 'Claret', price: 25, color: 0xa2263a },
  { id: 'mustard', name: 'Mustard', price: 25, color: 0xd29a2e },
  { id: 'moss', name: 'Moss', price: 25, color: 0x5f8a3c },
  { id: 'petrol', name: 'Petrol', price: 25, color: 0x1f7a86 },
  { id: 'plum', name: 'Plum', price: 25, color: 0x7d3f8f },
  { id: 'snow', name: 'Snow', price: 40, color: 0xe9e6dc },
  { id: 'soot', name: 'Soot', price: 40, color: 0x2c2b30 },
];
const KINDS = { hat: HATS, coat: COATS };
const known = (kind, id) => KINDS[kind].some((one) => one.id === id);
export const coatColor = (id) => COATS.find((coat) => coat.id === id)?.color ?? null;

/** What somebody wears, as it comes over the network: only things that exist, everything else counts as the plain outfit. */
export function readOutfit(value) {
  return { hat: known('hat', value?.hat) ? value.hat : 'cap', coat: known('coat', value?.coat) ? value.coat : 'own' };
}

function readSave() {
  try {
    const value = JSON.parse(localStorage.getItem(SAVE_KEY) ?? '{}');
    return value && typeof value === 'object' ? value : {};
  } catch {
    return {};
  }
}

/** { hat, coat, owned: [ids] }. Nobody wears what they do not own. */
export function loadOutfit() {
  const saved = readSave().outfit;
  const free = [...HATS, ...COATS].filter(({ price }) => !price).map(({ id }) => id);
  const bought = (Array.isArray(saved?.owned) ? saved.owned : []).filter((id) => known('hat', id) || known('coat', id));
  const owned = [...new Set([...free, ...bought])];
  const { hat, coat } = readOutfit(saved);
  return { hat: owned.includes(hat) ? hat : 'cap', coat: owned.includes(coat) ? coat : 'own', owned };
}

function save(outfit) {
  try {
    localStorage.setItem(SAVE_KEY, JSON.stringify({ ...readSave(), outfit }));
    return true;
  } catch {
    return false;
  }
}

/** Puts something on, and buys it first if need be. Returns { ok, bought, reason, outfit }. */
export function takeOutfit(kind, id) {
  const thing = Object.hasOwn(KINDS, kind) && KINDS[kind].find((one) => one.id === id);
  const outfit = loadOutfit();
  if (!thing) return { ok: false, reason: 'There is no such thing on the hooks.', outfit };
  const bought = !outfit.owned.includes(id);
  if (bought) {
    const { bank } = loadWallet();
    if (bank < thing.price) return { ok: false, reason: `You need ${thing.price - bank} more gold.`, outfit };
    const next = { ...outfit, [kind]: id, owned: [...outfit.owned, id] };
    return spendGold(thing.price, { outfit: next }) ? { ok: true, bought, outfit: next } : { ok: false, reason: 'Browser storage is unavailable.', outfit };
  }
  const next = { ...outfit, [kind]: id };
  return save(next) ? { ok: true, bought, outfit: next } : { ok: false, reason: 'Browser storage is unavailable.', outfit };
}
