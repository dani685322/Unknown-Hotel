// The hotel was rebuilt: a run that was saved in an older building goes on behind the same door (core/oldRuns.js).
// Only a run that cannot be read any more is over, and its gold is not lost. Nothing else in the save is touched.
import { carriedWords, carryRun } from '../core/oldRuns.js';
import { floorOfRun } from '../world/floors.js';
import { goldFactor } from './houseRules.js';
import { clearRunData, loadSavedRun, recordRunResult, saveRunData } from './savedata.js';
import { bankRun, isSettled } from './shop.js';

/** Goes up whenever saved runs would find another building behind their door. */
export const BUILDING = 4;

/** Closes a run from an older building and takes its gold to the Cloakroom. Returns how much that was, or null if there was no such run. */
export function closeOldRun() {
  const run = loadSavedRun();
  if (!run || run.building === BUILDING) return null;
  const whole = (value) => Math.max(0, Math.floor(Number(value) || 0));
  const { amount } = bankRun({ id: String(run.runId ?? 'old'), gold: whole(run.gold) + whole(run.bankedSpent), banked: whole(run.goldBanked) + whole(run.bankedSpent), known: false, bonus: 0, factor: 1 });
  clearRunData();
  return amount;
}

/** "New run" on the title screen ends the saved run: as at the end of every run, its gold goes to the bank first. Returns how much that was. */
export function discardSavedRun() {
  const run = loadSavedRun();
  if (!run) return 0;
  const whole = (value) => Math.max(0, Math.floor(Number(value) || 0));
  const id = String(run.runId ?? 'old');
  recordRunResult({ door: whole(run.currentRoomNum), floor: floorOfRun(run.sessionSeed), gold: whole(run.gold), abandoned: true, again: isSettled(id) });
  const spent = whole(run.bankedSpent); // banked at an earlier death and then paid away: found all the same
  const { amount } = bankRun({ id, gold: whole(run.gold) + spent, banked: whole(run.goldBanked) + spent, factor: goldFactor(run.difficulty, run.rules) });
  clearRunData();
  return amount;
}

/**
 * Brings the saved run of an older building into this one, once. Returns what the title screen tells about it, or null if there was nothing to do:
 * { carried: true, door, words } for a run that goes on, { carried: false, gold, words } for one that could not be read and is over.
 */
export function carryOldRun() {
  const run = loadSavedRun();
  if (!run || run.building === BUILDING) return null;
  // Building 4 rebuilt Doors 040 to 049 of the Hotel and moved the library to 050, which deals other Hotel doors anew. The Cellars
  // did not change: a Cellars run of building 3 goes on as it is, without a word.
  if (run.building === 3 && floorOfRun(run.sessionSeed) === 2) { saveRunData({ ...run, building: BUILDING }); return null; }
  const carried = carryRun(run, BUILDING);
  if (carried) return saveRunData(carried.run) ? { carried: true, door: carried.door, words: carriedWords(carried) } : null; // without storage it waits for the next visit
  const gold = closeOldRun();
  return { carried: false, gold, words: `The hotel has been rebuilt, so the run you had saved is over.${gold ? ` Its ${gold} gold is in your bank.` : ''}` };
}
