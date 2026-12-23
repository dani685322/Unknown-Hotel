// How the live game (Unknown Hotel 1.0.2.3 to 1.1.9.5, before the big update) wrote a saved run, so that tests can make the saves that players really have.
// The code and the objects below are copied word for word from the live game's git history (the commits named). Ours are only the names they are kept under,
// `export`, these comments and the part marked "here" at the end.
// It is copied and not imported because after the big update those files are this building's own, and the tests must also run on other computers.

// ---- 1.1.9.5 (commit 00c4628), src/world/floors.js
export const CELLAR_SEED = 2 ** 32;
export const floorOfRun = (seed) => (Number(seed) >= CELLAR_SEED ? 2 : 1);
export const seedForFloor = (seed, floor) => (Math.trunc(seed) % CELLAR_SEED) + (Number(floor) === 2 ? CELLAR_SEED : 0);
/** Rooms are counted from 0 to 100 on either floor. This is the number on the door. */
export const doorNumber = (room, seed) => Number(room) + (floorOfRun(seed) - 1) * 100;
export const doorName = (room, seed) => String(doorNumber(room, seed)).padStart(3, '0');

// ---- 1.1.9.5, src/core/runRules.js
export const MOST_OF_A_KIND = 50;
const STACKS = new Set(['lockpick', 'vitamins', 'crucifix']);
export const isStacked = (id) => STACKS.has(id);
export const roomKey = (door, seed = 0) => ({ id: 'key', name: `Key ${doorName(door, seed)}`, icon: '🔑', charges: 1, maxCharges: 1, door });

// ---- 1.1.9.5, src/data/savedata.js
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

// ---- 1.1.9.5, what goes into the bag: src/data/shop.js (the Cloakroom), src/legacyGame.js (the starter lighter, the revive), src/closeUpMethods.js (drawer finds)
export const CLOAKROOM = {
  flashlight: { id: 'flashlight', name: 'Flashlight', icon: '🔦', charges: 100, maxCharges: 100 },
  lockpick: { id: 'lockpick', name: 'Lockpicks', icon: '🗝️', charges: 2, maxCharges: 3 },
  vitamins: { id: 'vitamins', name: 'Vitamins', icon: '💊', charges: 2, maxCharges: 3 },
  crucifix: { id: 'crucifix', name: 'Crucifix', icon: '✝️', charges: 1, maxCharges: 1 },
};
export const LIGHTER = { id: 'lighter', name: 'Lighter', icon: '🔥', charges: 100, maxCharges: 100 };
export const REVIVE_GIFT = { id: 'crucifix', name: 'Crucifix', icon: '✝️', charges: 1, maxCharges: 1 };
export const drawerFind = (id, name) => ({ id, name, icon: '', charges: 1, maxCharges: id === 'crucifix' ? 1 : 3 });

/** 1.1.9.5, src/legacyGame.js, addItem(). */
function addItem(newItem) {
  if (isStacked(newItem.id)) newItem = { ...newItem, maxCharges: MOST_OF_A_KIND };
  const existing = this.inventory.find(i => i.id === newItem.id);
  let added = true;
  if (existing?.id === 'key' && existing.door !== newItem.door) {
    Object.assign(existing, newItem); // one key at a time; the other is back on its dresser when that room is built again
  } else if (existing) {
    const before = existing.charges;
    existing.maxCharges = Math.max(existing.maxCharges, newItem.maxCharges);
    existing.charges = Math.min(existing.maxCharges, existing.charges + newItem.charges);
    added = existing.charges > before;
  } else if (this.inventory.length < 6) {
    this.inventory.push(newItem);
  } else added = false;
  this.updateInventoryUI();
  return added;
}

/** 1.1.9.5, src/legacyGame.js, saveRunSnapshot(): what it hands to saveRunData (lines 2014 to 2041). Call it with the game as `this`. */
export function snapshot() {
  return {
    mode: 'legacy',
    runId: this.runId,
    sessionSeed: this.sessionSeed,
    currentRoomNum: this.currentRoomNum,
    originZ: this.currentRoomData?.origin?.z ?? 0,
    hp: this.hp,
    gold: this.gold,
    inventory: this.inventory,
    revivesLeft: this.revivesLeft,
    goldBanked: this.goldBanked || 0,
    bankedSpent: this.bankedSpent || 0,
    lastEntityRoom: this.lastEntityRoom,
    difficulty: this.difficulty.label,
    rules: this.difficulty.rules ?? [],
    books: this.currentRoomData.roomType === 'library' ? [...this.booksTaken] : [],
    paper: this.currentRoomData.roomType === 'library' && this.paperFound,
    drawers: this.currentRoomData.interactables.filter((item) => item.type === 'drawer' && item.looted).map((item) => item.drawerIndex),
    gone: this.currentRoomData.interactables.filter((item) => item.once && item.gone).map((item) => item.once),
    selectedSlot: this.selectedSlot,
    itemLightOn: this.itemLightOn,
    playerPos: { x: this.playerPos.x, z: this.playerPos.z },
    yaw: this.yaw,
    pitch: this.pitch,
    assisted: this.assisted === true,
    fell: this.fell === true,
    unhurtDoors: this.unhurtDoors ?? 0,
  };
}

/** 1.0.2.3 to 1.0.2.5 (commits f865347 to 4fd3482), src/legacyGame.js, saveRunSnapshot(): the first saved runs, before revives, gold in the bank and run ids. */
export function oldestSnapshot() {
  return {
    mode: 'legacy',
    sessionSeed: this.sessionSeed,
    currentRoomNum: this.currentRoomNum,
    originZ: this.currentRoomData?.origin?.z ?? 0,
    hp: this.hp,
    gold: this.gold,
    inventory: this.inventory,
    selectedSlot: this.selectedSlot,
    itemLightOn: this.itemLightOn,
    playerPos: { x: this.playerPos.x, z: this.playerPos.z },
    yaw: this.yaw,
    pitch: this.pitch,
  };
}

// ---- here: a player of the live game in the middle of a run, with just what those two functions read.
/** `bag` is a list of things put into the bag one by one with the live addItem(), so stacks grow the way they did there. */
export function livePlayer({ seed, room, originZ = -room * 22, roomType = 'standard', bag = [], drawers = [], gone = [], books = [], paper = false, difficulty = 'Normal', rules = [], ...rest }) {
  const player = {
    runId: 'mj3k2a1-abcd1234', sessionSeed: seed, currentRoomNum: room, hp: 100, gold: 0, inventory: [], revivesLeft: 1, goldBanked: 0, bankedSpent: 0,
    lastEntityRoom: room - 4, difficulty: { label: difficulty, rules }, booksTaken: new Set(books), paperFound: paper, selectedSlot: 0, itemLightOn: true,
    playerPos: { x: 1.4, z: originZ - 9.5 }, yaw: 2.2, pitch: -0.1, assisted: false, fell: false, unhurtDoors: 0,
    currentRoomData: {
      origin: { z: originZ }, roomType,
      interactables: [...drawers.map((drawerIndex) => ({ type: 'drawer', drawerIndex, looted: true })), ...gone.map((once) => ({ once, gone: true }))],
    },
    updateInventoryUI() {},
    ...rest,
  };
  bag.forEach((item) => addItem.call(player, structuredClone(item)));
  return player;
}
