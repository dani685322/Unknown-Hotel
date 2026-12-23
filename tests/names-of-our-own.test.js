// This is our own game: nobody and nothing in it carries a name, a call or a line from another one.
// Reads every text of the files that the page and the server really load. Keys in the code (rush, seek, figure and so on) are historical; no player sees them.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import test from 'node:test';
import { fileURLToPath } from 'node:url';
import { parseAst } from 'rollup/parseAst';

const root = fileURLToPath(new URL('..', import.meta.url));
const BORROWED = [
  /\bRush\b|\bRUSH\b/, /\bAmbush\b|\bAMBUSH\b/, /\bScreech\b|\bSCREECH\b/, /\bEyes\b|\bEYES\b/, /\bHIDE\b|\bHide\b/, /\btimothy\b/i, /\bdupe\b/i, /\bSeek\b|\bSEEK\b/, /\bFigure\b|\bFIGURE\b/,
  /Psst/, /Guiding/, /[Cc]rucifix|CRUCIFIX/, /[Vv]itamins/, /[Ff]lashlight/, /[Ee]levator/, /You died/, /Eliminated by/, /rebound/i, /\bentity\b|\bentities\b/i, /Shadow (arms|hands)/, /Electrical Room/, /Doors-style/i,
];
/** Words that are keys here and are never shown. */
const isKey = (text) => /^[a-z0-9_:.#/@-]+$/i.test(text) && !/^[A-Z]/.test(text) && !/\s/.test(text);

function loaded(entry) {
  const seen = new Set();
  const visit = (file) => {
    if (seen.has(file) || !fs.existsSync(file) || !/\.m?js$/.test(file)) return;
    seen.add(file);
    for (const [, link] of fs.readFileSync(file, 'utf8').matchAll(/(?:from|import)\s*\(?\s*['"](\.[^'"]+)['"]/g)) visit(path.resolve(path.dirname(file), link));
  };
  visit(path.join(root, entry));
  return [...seen];
}

function textsOf(file) {
  const code = fs.readFileSync(file, 'utf8');
  const texts = [];
  const visit = (node, parent) => {
    if (!node || typeof node.type !== 'string') return;
    if (node.type === 'Literal' && typeof node.value === 'string' && !/^(Import|Export)/.test(parent?.type ?? '') && !(parent?.type === 'Property' && parent.key === node)) texts.push({ text: node.value, at: node.start });
    if (node.type === 'TemplateElement') texts.push({ text: node.value.cooked ?? node.value.raw, at: node.start });
    for (const value of Object.values(node)) { if (Array.isArray(value)) value.forEach((child) => visit(child, node)); else if (value && typeof value === 'object') visit(value, node); }
  };
  visit(parseAst(code, { allowReturnOutsideFunction: true }), null);
  return texts.filter(({ text }) => !isKey(text)).map(({ text, at }) => ({ text, where: `${path.relative(root, file).replaceAll('\\', '/')}:${code.slice(0, at).split('\n').length}` }));
}

test('no borrowed name, call or line is left in any text a player or an administrator can read', () => {
  const files = [...new Set([...loaded('src/main.js'), ...loaded('server/index.js')])];
  assert.ok(files.length > 60);
  const texts = files.flatMap(textsOf);
  fs.readFileSync(path.join(root, 'index.html'), 'utf8').split('\n').forEach((line, i) => { for (const [, text] of line.matchAll(/>([^<>{}]*[a-z][^<>{}]*)</gi)) texts.push({ text, where: `index.html:${i + 1}` }); for (const [, text] of line.matchAll(/(?:data-msg|title|aria-label|placeholder|alt|content|value)="([^"]+)"/g)) texts.push({ text, where: `index.html:${i + 1}` }); });
  const found = texts.filter(({ text }) => BORROWED.some((name) => name.test(text))).map(({ text, where }) => `${where} ${text.trim().slice(0, 150)}`);
  assert.deepEqual(found, []);
});

test('nothing shines in the pale blue of somebody else\'s guide', () => {
  const found = loaded('src/main.js').filter((file) => /0x4fd1ff|#4fd1ff/i.test(fs.readFileSync(file, 'utf8'))).map((file) => path.basename(file));
  assert.deepEqual(found, []);
});
