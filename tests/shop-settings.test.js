import test from 'node:test';
import assert from 'node:assert/strict';

const store = new Map();
globalThis.localStorage = {
  getItem: (key) => store.get(key) ?? null,
  setItem: (key, value) => store.set(key, String(value)),
  removeItem: (key) => store.delete(key),
};
const { SHOP_ITEMS, buyItem, depositGold, loadWallet, takeLoadout } = await import('../src/data/shop.js');
const { GRAPHICS_PRESETS, defaultSettings, sanitizeSettings, lighterSettings, suggestPreset } = await import('../src/data/settings.js');

test('the Cloakroom never sells more than one run can use', () => {
  store.clear();
  depositGold(20000);
  for (const item of SHOP_ITEMS) {
    for (let i = 0; i < item.max; i++) assert.equal(buyItem(item.id).ok, true, item.id);
    const before = loadWallet().bank;
    assert.equal(buyItem(item.id).ok, false, `${item.id} is capped`);
    assert.equal(loadWallet().bank, before, 'a refused purchase costs nothing');
  }
  const loadout = takeLoadout();
  assert.deepEqual(loadout, Object.fromEntries(SHOP_ITEMS.map((item) => [item.id, item.max])));
  assert.deepEqual(takeLoadout(), {}, 'gear is handed over once');
});

test('changing one option on a low preset keeps its resolution cap', () => {
  assert.equal(sanitizeSettings({ preset: 'low' }).pixelRatioCap, 1);
  assert.equal(sanitizeSettings({ preset: 'medium' }).pixelRatioCap, 1.25);
  assert.equal(sanitizeSettings({ preset: 'custom', pixelRatioCap: 1 }).pixelRatioCap, 1);
  assert.equal(sanitizeSettings({}).pixelRatioCap, 1.75);
  assert.equal(sanitizeSettings({ pixelRatioCap: 'huge' }).pixelRatioCap, 1.75);
});

test('modest machines start with lighter graphics', () => {
  const cros = 'Mozilla/5.0 (X11; CrOS x86_64 14541.0.0) AppleWebKit/537.36 Chrome/131.0.0.0 Safari/537.36';
  assert.equal(suggestPreset({ userAgent: cros, cores: 4, memory: 4, gpu: 'ANGLE (Intel, Mesa Intel(R) UHD Graphics 600)' }), 'low');
  assert.equal(suggestPreset({ userAgent: cros, cores: 8, memory: 8, gpu: 'Mali-G57' }), 'low');
  assert.equal(suggestPreset({ userAgent: cros, cores: 12, memory: 8, gpu: 'Mesa Intel(R) Iris(R) Xe Graphics' }), 'medium');
  assert.equal(suggestPreset({ userAgent: 'Windows NT 10.0', cores: 8, memory: 8, gpu: 'Intel(R) UHD Graphics 620' }), 'medium');
  assert.equal(suggestPreset({ userAgent: 'Windows NT 10.0', cores: 8, memory: 8, gpu: 'NVIDIA GeForce RTX 3060' }), 'high');
  assert.equal(suggestPreset({}), 'high');
  assert.equal(suggestPreset({ userAgent: cros, cores: 2, memory: 4, gpu: 'ANGLE (Intel, Mesa Intel(R) UHD Graphics 600)' }), 'lowest');
  assert.equal(suggestPreset({ userAgent: 'Windows NT 10.0', cores: 8, memory: 8, gpu: 'Google SwiftShader' }), 'lowest');
  // each kind of surface has a number of lights of its own: that is how the renderer notices the change
  const lights = Object.values(GRAPHICS_PRESETS).map((preset) => preset.lights);
  assert.equal(new Set(lights).size, lights.length);
});

test('graphics step down until nothing is left to turn off', () => {
  let settings = sanitizeSettings({});
  const seen = [];
  for (let lighter = lighterSettings(settings); lighter; lighter = lighterSettings(settings)) {
    settings = sanitizeSettings({ ...settings, ...lighter });
    seen.push(`${settings.preset} ${settings.renderScale}`);
    assert.ok(seen.length < 8, 'it must come to an end');
  }
  assert.deepEqual(seen, ['medium 1', 'low 0.75', 'low 0.6', 'lowest 0.6', 'lowest 0.5']);
  assert.equal(settings.plain, true);
});

test('automatic quality never turns anything back up', () => {
  const own = sanitizeSettings({ preset: 'custom', shadows: true, bloom: false, grain: false, dust: false, haloes: false, renderScale: 0.5 });
  const lighter = lighterSettings(own);
  assert.deepEqual([lighter.shadows, lighter.bloom, lighter.grain, lighter.dust, lighter.haloes, lighter.renderScale], [false, false, false, false, false, 0.5]);
});

test('resetting the settings suits the machine again', () => {
  assert.equal(defaultSettings({ cores: 2, memory: 4 }).preset, 'low');
  assert.equal(defaultSettings({ cores: 2, memory: 4 }).shadows, false);
  assert.equal(defaultSettings(null).preset, 'high');
});
