// The Cloakroom: spend banked gold between runs on gear for the next run.
// Gold collected during a run is banked when the run ends (death or escape).
import { MOST_OF_A_KIND } from '../core/runRules.js';

const SAVE_KEY = 'unknown-hotel.save-data';

export const SHOP_ITEMS = [
  { id: 'flashlight', name: 'Torch', icon: '🔦', price: 90, max: 1, blurb: 'A steady beam that reaches the far end of a hall.', give: { id: 'flashlight', name: 'Torch', icon: '🔦', charges: 100, maxCharges: 100 } },
  { id: 'lockpick', name: 'Pass key ×2', icon: '🗝️', price: 45, max: MOST_OF_A_KIND / 2, blurb: 'Opens two locked doors. But the servants\' bells hear it.', give: { id: 'lockpick', name: 'Pass key', icon: '🗝️', charges: 2, maxCharges: 3 } },
  { id: 'vitamins', name: 'Night coffee', icon: '☕', price: 40, max: Math.floor(MOST_OF_A_KIND / 3), blurb: 'A flask with three sips. Eight seconds without losing your breath.', give: { id: 'vitamins', name: 'Night coffee', icon: '☕', charges: 3, maxCharges: 3 } }, // three sips a flask, so the slot is never fuller than fifty
  { id: 'crucifix', name: 'Do Not Disturb sign', icon: '🔕', price: 140, max: MOST_OF_A_KIND, blurb: 'Hold it up, and whoever reaches you has to leave you in peace. Once.', give: { id: 'crucifix', name: 'Do Not Disturb sign', icon: '🔕', charges: 1, maxCharges: 1 } },
  { id: 'revive', name: 'Oil for the Night Lamp', icon: '✨', price: 220, max: 2, blurb: 'Gets you on your feet once more in the next run.', give: null },
];

function readSave() {
  try {
    const value = JSON.parse(localStorage.getItem(SAVE_KEY) ?? '{}');
    return value && typeof value === 'object' ? value : {};
  } catch {
    return {};
  }
}

function writeSave(save) {
  try {
    localStorage.setItem(SAVE_KEY, JSON.stringify(save));
    return true;
  } catch {
    return false;
  }
}

export function loadWallet() {
  const wallet = readSave().wallet;
  const bank = Math.max(0, Math.floor(Number(wallet?.bank) || 0));
  const loadout = {};
  for (const item of SHOP_ITEMS) {
    const count = Math.max(0, Math.min(item.max, Math.floor(Number(wallet?.loadout?.[item.id]) || 0)));
    if (count) loadout[item.id] = count;
  }
  return { bank, loadout };
}

function saveWallet(wallet) {
  return writeSave({ ...readSave(), wallet });
}

export function depositGold(amount) {
  const wallet = loadWallet();
  wallet.bank += Math.max(0, Math.floor(Number(amount) || 0));
  saveWallet(wallet);
  return wallet;
}

/**
 * Takes gold out of the bank, and writes down what it was spent on (`alongside`, parts of the save) in the same moment,
 * so that nobody pays for something they do not get. Returns whether there was enough and it could be written down.
 */
export function spendGold(amount, alongside = {}) {
  const wallet = loadWallet();
  if (!(amount >= 0) || wallet.bank < amount) return false;
  wallet.bank -= amount;
  return writeSave({ ...readSave(), ...alongside, wallet });
}

/**
 * Pays out the gold of a run. Each run (`id`) is remembered, so that resuming an old copy of it in another tab pays nothing twice.
 * `banked` is what this page has paid out for the run already, and `known` whether this page has paid for it at all.
 */
export function bankRun({ id, gold, banked = 0, known = false, bonus = 0, factor = 1 }) {
  const save = readSave();
  const paid = (Array.isArray(save.paidRuns) ? save.paidRuns : []).filter((run) => typeof run?.id === 'string');
  const before = paid.find((run) => run.id === id);
  const from = known ? banked : Math.max(banked, Number(before?.gold) || 0);
  const amount = Math.max(0, Math.round((Math.max(0, gold - from) + (before?.bonus ? 0 : bonus)) * factor)) || 0;
  const wallet = loadWallet();
  wallet.bank += amount;
  const entry = { id, gold: Math.max(gold, Number(before?.gold) || 0), bonus: Boolean(before?.bonus || bonus) };
  writeSave({ ...save, wallet, paidRuns: [...paid.filter((run) => run.id !== id), entry].slice(-20) });
  return { amount, wallet };
}

/** Whether this run has come to an end before, with a revive or a second life after it. */
export const isSettled = (id) => Boolean(id) && [readSave().paidRuns].flat().some((run) => run?.id === id);

export function buyItem(itemId) {
  const item = SHOP_ITEMS.find((entry) => entry.id === itemId);
  if (!item) return { ok: false, reason: 'Unknown item.' };
  const wallet = loadWallet();
  if ((wallet.loadout[item.id] || 0) >= item.max) return { ok: false, reason: `You can only pack ${item.max} of these for one run.`, wallet };
  if (wallet.bank < item.price) return { ok: false, reason: `You need ${item.price - wallet.bank} more gold.`, wallet };
  wallet.bank -= item.price;
  wallet.loadout[item.id] = (wallet.loadout[item.id] || 0) + 1;
  return saveWallet(wallet) ? { ok: true, wallet, item } : { ok: false, reason: 'Browser storage is unavailable.', wallet };
}

/** Returns the purchased loadout and clears it so each purchase is used exactly once. */
export function takeLoadout() {
  const wallet = loadWallet();
  const loadout = wallet.loadout;
  if (!Object.keys(loadout).length) return {};
  wallet.loadout = {};
  saveWallet(wallet);
  return loadout;
}
