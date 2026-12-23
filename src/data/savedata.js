import { FLOORS } from '../world/floors.js';

const SAVE_KEY = 'unknown-hotel.save-data';
const SAVE_VERSION = 2;

export function loadSaveData() {
  try {
    const value = JSON.parse(localStorage.getItem(SAVE_KEY) ?? '{}');
    return value && typeof value === 'object' ? value : {};
  } catch {
    return {};
  }
}

export function saveAccountData(account) {
  if (!account) return;
  const current = loadSaveData();
  try {
    localStorage.setItem(SAVE_KEY, JSON.stringify({
      ...current,
      account: String(account).trim(),
      savedAt: Date.now(),
    }));
  } catch {
    // Storage may be unavailable or full; keep the current session usable.
  }
}

export function saveRunData(runData) {
  const current = loadSaveData();
  try {
    localStorage.setItem(SAVE_KEY, JSON.stringify({
      ...current,
      // `current` is read fresh each time, so the wallet written by the Cloakroom is preserved here.
      run: runData && typeof runData === 'object' ? runData : null,
      saveVersion: SAVE_VERSION,
      savedAt: Date.now(),
    }));
    return true;
  } catch {
    return false;
  }
}

export function loadSavedRun() {
  const run = loadSaveData().run;
  return run && typeof run === 'object' ? run : null;
}

/** The furthest room in the hotel, in the Cellars and on the Back Stairs, and the seconds of the fastest way through those. */
const EMPTY_STATS = { bestDoor: 0, bestBelow: 0, bestStairs: 0, fastStairs: 0,
  runs: 0, deaths: 0, escapes: 0, bestGold: 0 };

export function loadRunStats() {
  const stats = loadSaveData().stats;
  const clean = { ...EMPTY_STATS };
  if (stats && typeof stats === 'object') {
    for (const key of Object.keys(EMPTY_STATS)) {
      const value = Number(stats[key]);
      const most = FLOORS[{ bestDoor: 1, bestBelow: 2, bestStairs: 3 }[key]]?.rooms ?? Infinity; // older buildings had more doors
      if (Number.isFinite(value) && value >= 0) clean[key] = Math.min(most, Math.floor(value));
    }
  }
  return clean;
}

const BEST = { 1: 'bestDoor', 2: 'bestBelow', 3: 'bestStairs' };

/** Records the end of a run and returns the updated stats plus whether a new best door was set. */
export function recordRunResult({ door = 0, gold = 0, escaped = false, below = false, floor = below ? 2 : 1, seconds = 0, again = false, abandoned = false } = {}) {
  const best = BEST[floor] ?? BEST[1];
  const stats = loadRunStats();
  const safeDoor = Math.max(0, Math.min(FLOORS[floor]?.rooms ?? 100, Math.floor(Number(door) || 0)));
  const isNewBest = safeDoor > stats[best];
  stats[best] = Math.max(stats[best], safeDoor);
  stats.bestGold = Math.max(stats.bestGold, Math.max(0, Math.floor(Number(gold) || 0)));
  if (floor === 3 && escaped && seconds > 0) stats.fastStairs = Math.min(stats.fastStairs || Infinity, Math.ceil(seconds));
  if (!again) stats.runs += 1; // one run, however often you got up again in it
  if (escaped) stats.escapes += 1; else if (!abandoned) stats.deaths += 1;
  try {
    localStorage.setItem(SAVE_KEY, JSON.stringify({ ...loadSaveData(), stats, savedAt: Date.now() }));
  } catch {
    // Stats are optional; ignore blocked or full storage.
  }
  return { stats, isNewBest };
}

export function clearRunData() {
  const current = loadSaveData();
  delete current.run;
  try {
    localStorage.setItem(SAVE_KEY, JSON.stringify(current));
    return true;
  } catch {
    return false;
  }
}
