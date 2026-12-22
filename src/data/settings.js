// Player settings for the first-person hotel. Stored separately from run saves so a
// finished or deleted run never resets preferences. Every value is clamped on load.
const SETTINGS_KEY = 'unknown-hotel.settings';

export const SETTING_LIMITS = {
  brightness: { min: 0.6, max: 1.6, step: 0.05 },
  fov: { min: 60, max: 100, step: 1 },
  sensitivity: { min: 0.0008, max: 0.006, step: 0.0001 },
  volume: { min: 0, max: 1, step: 0.05 },
  music: { min: 0, max: 1, step: 0.05 },
  renderScale: { min: 0.5, max: 1, step: 0.05 },
};

/** `plain`: simple surfaces without shine. Every preset with them has a number of lights of its own, see graphics/plainSurfaces.js. */
export const GRAPHICS_PRESETS = {
  lowest: { label: 'Lowest', bloom: false, grain: false, dust: false, shadows: false, haloes: false, plain: true, renderScale: 0.65, pixelRatioCap: 1, lights: 3 },
  low: { label: 'Low', bloom: false, grain: false, dust: false, shadows: false, haloes: false, plain: false, renderScale: 0.75, pixelRatioCap: 1, lights: 4 },
  medium: { label: 'Medium', bloom: true, grain: true, dust: true, shadows: false, haloes: true, plain: false, renderScale: 1, pixelRatioCap: 1.25, lights: 5 },
  high: { label: 'High', bloom: true, grain: true, dust: true, shadows: true, haloes: true, plain: false, renderScale: 1, pixelRatioCap: 1.75, lights: 7 },
};

/** A sensible first preset for this machine. The game steps down by itself if the guess was too hopeful. */
export function suggestPreset({ userAgent = '', cores = 8, memory = 8, gpu = '' } = {}) {
  const software = /swiftshader|llvmpipe|software|basic render/i.test(gpu);
  const phoneChip = /mali|adreno|powervr|videocore|apple gpu/i.test(gpu);
  if (software || memory <= 2 || (cores <= 2 && memory <= 4 && /\bCrOS\b/.test(userAgent))) return 'lowest';
  if (memory <= 4 || cores <= 2) return 'low';
  if (/\bCrOS\b/.test(userAgent)) return cores >= 8 && memory >= 8 && !phoneChip ? 'medium' : 'low';
  if (phoneChip || cores <= 4 || /\b(u?hd) graphics\b/i.test(gpu)) return 'medium';
  return 'high';
}

/** The next lighter step from these settings, or null when there is nothing left to turn down. */
export function lighterSettings(settings) {
  const change = (name) => {
    const preset = GRAPHICS_PRESETS[name];
    const lighter = { preset: name };
    // Only ever down: whatever the player already switched off or lowered stays that way.
    for (const key of ['bloom', 'grain', 'dust', 'shadows', 'haloes']) lighter[key] = Boolean(settings[key] && preset[key]);
    lighter.plain = Boolean(settings.plain || preset.plain);
    for (const key of ['renderScale', 'pixelRatioCap']) lighter[key] = Math.min(settings[key], preset[key]);
    return lighter;
  };
  if (settings.shadows) return change('medium');
  if (settings.bloom || settings.grain) return change('low');
  if (settings.renderScale > 0.62 && !settings.plain) return { renderScale: 0.6 };
  if (!settings.plain) return change('lowest');
  if (settings.renderScale > 0.5) return { renderScale: 0.5 };
  return null;
}

export const DEFAULT_SETTINGS = {
  preset: 'high',
  bloom: true,
  grain: true,
  dust: true,
  shadows: true,
  haloes: true,
  plain: false,
  renderScale: 1,
  pixelRatioCap: 1.75,
  brightness: 1.0,
  fov: 72,
  sensitivity: 0.0023,
  volume: 0.55,
  music: 0.6,
  headBob: true,
  showFps: false,
  autoQuality: true, // turns graphics down when the game cannot keep up
  seenHints: [],
};

function clamp(value, { min, max }, fallback) {
  const number = Number(value);
  if (!Number.isFinite(number)) return fallback;
  return Math.max(min, Math.min(max, number));
}

export function sanitizeSettings(raw) {
  const source = raw && typeof raw === 'object' ? raw : {};
  const settings = { ...DEFAULT_SETTINGS };
  settings.preset = [...Object.keys(GRAPHICS_PRESETS), 'custom'].includes(source.preset) ? source.preset : DEFAULT_SETTINGS.preset;
  for (const key of ['bloom', 'grain', 'dust', 'shadows', 'haloes', 'plain', 'headBob', 'showFps', 'autoQuality']) {
    if (typeof source[key] === 'boolean') settings[key] = source[key];
  }
  for (const key of Object.keys(SETTING_LIMITS)) {
    settings[key] = clamp(source[key], SETTING_LIMITS[key], DEFAULT_SETTINGS[key]);
  }
  // The preset's resolution cap survives switching to "custom"; older saves fall back to their preset's cap.
  settings.pixelRatioCap = clamp(source.pixelRatioCap, { min: 1, max: 1.75 },
    GRAPHICS_PRESETS[settings.preset]?.pixelRatioCap ?? DEFAULT_SETTINGS.pixelRatioCap);
  settings.seenHints = Array.isArray(source.seenHints)
    ? source.seenHints.filter((id) => typeof id === 'string').slice(0, 64).map((id) => id.slice(0, 40))
    : [];
  return settings;
}

/** Fresh settings with a preset to suit this machine. */
export function defaultSettings(device) {
  const preset = suggestPreset(device ?? {});
  return sanitizeSettings({ ...GRAPHICS_PRESETS[preset], preset });
}

/** Saved settings, or a preset to suit `device` the first time the game runs in this browser. */
export function loadSettings(device = null) {
  let saved = null;
  try {
    saved = JSON.parse(localStorage.getItem(SETTINGS_KEY));
  } catch { /* unreadable settings count as none */ }
  if (saved || !device) return sanitizeSettings(saved);
  return defaultSettings(device);
}

export function saveSettings(settings) {
  try {
    localStorage.setItem(SETTINGS_KEY, JSON.stringify(sanitizeSettings(settings)));
    return true;
  } catch {
    return false;
  }
}
