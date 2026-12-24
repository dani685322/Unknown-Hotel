// RModel as a page of the project: it is built, it is reached from the front desk, text goes in as text, and nothing in it carries a name from another game.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import test from 'node:test';
import { fileURLToPath } from 'node:url';
import { parseAst } from 'rollup/parseAst';

const root = fileURLToPath(new URL('..', import.meta.url));
const read = (file) => fs.readFileSync(path.join(root, file), 'utf8');
const modules = fs.readdirSync(path.join(root, 'src/rmodel')).filter((name) => name.endsWith('.js')).map((name) => `src/rmodel/${name}`);
// The same list as in names-of-our-own.test.js, which reads only what the game itself loads.
const BORROWED = [
  /\bRush\b|\bRUSH\b/, /\bAmbush\b|\bAMBUSH\b/, /\bScreech\b|\bSCREECH\b/, /\bEyes\b|\bEYES\b/, /\bHIDE\b|\bHide\b/, /\btimothy\b/i, /\bdupe\b/i, /\bSeek\b|\bSEEK\b/, /\bFigure\b|\bFIGURE\b/,
  /Psst/, /Guiding/, /[Cc]rucifix|CRUCIFIX/, /[Vv]itamins/, /[Ff]lashlight/, /[Ee]levator/, /You died/, /Eliminated by/, /rebound/i, /\bentity\b|\bentities\b/i, /Shadow (arms|hands)/, /Electrical Room/, /Doors-style/i,
];
const isKey = (text) => /^[a-z0-9_:.#/@-]+$/i.test(text) && !/^[A-Z]/.test(text) && !/\s/.test(text);

function textsOf(file) {
  const texts = [];
  const visit = (node, parent) => {
    if (!node || typeof node.type !== 'string') return;
    if (node.type === 'Literal' && typeof node.value === 'string' && !/^(Import|Export)/.test(parent?.type ?? '') && !(parent?.type === 'Property' && parent.key === node)) texts.push(node.value);
    if (node.type === 'TemplateElement') texts.push(node.value.cooked ?? node.value.raw);
    for (const value of Object.values(node)) { if (Array.isArray(value)) value.forEach((child) => visit(child, node)); else if (value && typeof value === 'object') visit(value, node); }
  };
  visit(parseAst(read(file), { allowReturnOutsideFunction: true }), null);
  return texts.filter((text) => !isKey(text));
}

test('the page is built with the game, has a script of its own and a card at the front desk', () => {
  assert.match(read('rmodel.html'), /<script type="module" src="\/src\/rmodel\/main\.js"><\/script>/);
  assert.match(read('vite.config.js'), /rmodel: 'rmodel\.html'/);
  assert.equal(JSON.parse(read('package.json')).scripts['build:rmodel'], 'node scripts/build-rmodel.mjs');
  assert.match(read('public/launcher.html'), /href="rmodel\.html"/);
});

test('every new asset appears by itself: the lists come from globs over the asset folders', () => {
  const assets = read('src/rmodel/assets.js');
  for (const pattern of ['../assets/creatures/*.glb', '../assets/rooms/*.glb', '../assets/rooms/*-layout.json', '../assets/**/*.{webp,png,jpg,jpeg,gif,svg}']) {
    assert.ok(assets.includes(`import.meta.glob('${pattern}'`), pattern);
  }
});

test('text goes into the page as text, never as HTML', () => {
  for (const file of modules) assert.doesNotMatch(read(file), /innerHTML|outerHTML|insertAdjacentHTML|document\.write/, file);
});

test('no borrowed name stands in a text of RModel', () => {
  const texts = modules.flatMap((file) => textsOf(file).map((text) => ({ file, text })));
  for (const [, text] of read('rmodel.html').replace(/<style>[\s\S]*?<\/style>/, '').matchAll(/>([^<>]*[a-z][^<>]*)</gi)) texts.push({ file: 'rmodel.html', text });
  assert.ok(texts.length > 200);
  const found = texts.filter(({ text }) => BORROWED.some((name) => name.test(text)));
  assert.deepEqual(found, []);
});

test('the one-file build packs every model into the page and keeps folder names of this computer out', () => {
  const build = read('scripts/build-rmodel.mjs');
  assert.match(build, /chromebook\/RModel\.html/);
  assert.match(build, /gzipSync/);
  assert.match(build, /something private would be in the file/);
});
