import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import test from 'node:test';
import { fileURLToPath } from 'node:url';
import { monsterSoundMethods, voicesOf } from '../src/audio/monsterSounds.js';

const at = (x, z) => ({ mesh: { position: { x, z } } });
const voice = (game, kind) => voicesOf({ playerPos: { x: 0, z: 0 }, ...game }).find((one) => one.kind === kind);

test('every monster is louder the closer it comes', () => {
  for (const [slot, kind] of [['rushEntity', 'rush'], ['seekEntity', 'seek'], ['eyesEntity', 'eyes']]) {
    const levels = [16, 9, 3].map((z) => voice({ [slot]: { delayTimer: 0, ...at(0, z) } }, kind)?.level ?? 0);
    assert.ok(levels[0] < levels[1] && levels[1] < levels[2] && levels[2] <= 1, `${kind}: ${levels}`);
  }
  assert.ok(voice({ rushEntity: { delayTimer: 2, ...at(0, 60) } }, 'rush').level > 0.05, 'Rush is announced before he can be seen');
  assert.equal(voice({ rushEntity: { delayTimer: 0, isAmbush: true, ...at(0, 5) } }, 'ambush').kind, 'ambush');
  assert.ok(voice({ rushEntity: { delayTimer: 0, kind: 'clatter', ...at(0, 5) } }, 'clatter').level > 0.5);
  assert.ok(voice({ seekEntity: { mode: 'rattles', ...at(0, 5) } }, 'tries').level > 0.5, 'at a bolted door you hear the keys and not the rolling');
  assert.equal(voice({ seekEntity: { mode: 'rattles', ...at(0, 5) } }, 'seek'), undefined);
  assert.deepEqual(voicesOf({ playerPos: { x: 0, z: 0 } }), []);
});

test('every sound the game asks for exists', () => {
  const root = fileURLToPath(new URL('../src', import.meta.url));
  const files = [];
  const walk = (dir) => fs.readdirSync(dir, { withFileTypes: true }).forEach((entry) => { const full = path.join(dir, entry.name); if (entry.isDirectory()) walk(full); else if (entry.name.endsWith('.js')) files.push(fs.readFileSync(full, 'utf8')); });
  walk(root);
  const all = files.join('\n');
  const asked = new Set([...all.matchAll(/sound\??\.(play\w+)/g)].map(([, name]) => name));
  assert.ok(asked.size > 20);
  asked.forEach((name) => assert.ok(new RegExp(`^\\s+${name}\\(`, 'm').test(all), `${name} does not exist`));
  assert.ok(monsterSoundMethods.playScare);
});
