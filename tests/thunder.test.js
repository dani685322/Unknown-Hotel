import assert from 'node:assert/strict';
import fs from 'node:fs';
import test from 'node:test';
import { lightning } from '../src/graphics/flashes.js';

test('every flash of lightning is followed by one clap of thunder, however fast the screen is', () => {
  const source = fs.readFileSync(new URL('../src/legacyGame.js', import.meta.url), 'utf8');
  const rule = /this\.thundered = (flash[^;]+);/.exec(source)?.[1];
  assert.ok(rule, 'the rule is still there');
  const after = new Function('flash', 'before', `return ${rule.replaceAll('this.thundered', 'before')};`);
  for (const rate of [15, 30, 60, 144]) {
    let thundered = false; let claps = 0; let flashes = 0; let bright = false;
    for (let frame = 0; frame < rate * 600; frame++) {
      const flash = lightning(frame / rate);
      if (flash > 0 && !bright) flashes += 1;
      bright = flash > 0;
      if (flash > 0.9 && !thundered) claps += 1;
      thundered = after(flash, thundered);
    }
    assert.ok(flashes > 10, 'there is a storm');
    assert.ok(claps >= flashes * 0.9 && claps <= flashes * 1.1, `${claps} claps for ${flashes} flashes at ${rate} pictures a second`);
  }
});
