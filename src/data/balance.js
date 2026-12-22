// src/data/balance.js — single source of truth for tuning
export const SPEED = {
  walk: 3.2,
  sprint: 6.5,
  crouch: 1.6,
};

export const STAMINA = {
  max: 100,
  drain: -18,   // per second while sprinting
  regen: 11,    // per second while not sprinting
};

// 0 = silent, 1 = full sprint
export const NOISE = {
  idle: 0,
  crouch: 0,
  walk: 0.5,
  sprint: 1.0,
};

export const HEALTH = {
  max: 100,
  screechZap: 15,
};

// probability table, rolled once per door opening
export const ENTITY_SPAWN = {
  Rush:   { minDoor: 5,  maxDoor: 99, p: 0.18, cooldown: 14 },
  Ambush: { minDoor: 20, maxDoor: 99, p: 0.09, cooldown: 20 },
  Screech:{ minDoor: 3,  maxDoor: 100, p: 0.25, cooldown: 8 },
  Figure: { minDoor: 50, maxDoor: 50, p: 1.00, cooldown: 0 },
};

// difficulty ramp applied after minDoor
export const DIFFICULTY = {
  perDoor: 0.015,
  cap: 1.6,
};

// What the party's difficulty changes in the hotel: how likely a monster is, how much a hit hurts, and how long
// the warning lasts. Everyone in a run plays the same row. (spawnMultiplier belongs to the older engine, game/Run.js.)
export const DIFFICULTY_TIERS = {
  Easy: { spawnMultiplier: 0.55, label: 'Easy', chance: 0.7, damage: 0.7, warning: 1.25 },
  Normal: { spawnMultiplier: 1.00, label: 'Normal', chance: 1, damage: 1, warning: 1 },
  Hard: { spawnMultiplier: 1.45, label: 'Hard', chance: 1.2, damage: 1.2, warning: 0.9 },
  Extreme: { spawnMultiplier: 2.00, label: 'Extreme', chance: 1.45, damage: 1.45, warning: 0.8 },
  Hell: { spawnMultiplier: 3.00, label: 'Hell', chance: 1.75, damage: 1.75, warning: 0.7 },
};

export const difficultyTier = (name) => (Object.hasOwn(DIFFICULTY_TIERS, name ?? '') ? DIFFICULTY_TIERS[name] : DIFFICULTY_TIERS.Normal);
