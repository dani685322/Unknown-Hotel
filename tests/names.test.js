// Finds names that are used but never declared or imported, and imports that nobody uses, in every file of src and server.
// A forgotten import only shows itself when that very line runs, which may be behind Door 80; this finds it at once.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import test from 'node:test';
import { fileURLToPath } from 'node:url';
import { parseAst } from 'rollup/parseAst';

const root = fileURLToPath(new URL('..', import.meta.url));
const known = new Set([...Object.getOwnPropertyNames(globalThis), 'window', 'document', 'localStorage', 'sessionStorage', 'location', 'navigator', 'requestAnimationFrame', 'cancelAnimationFrame', 'AudioContext', 'webkitAudioContext', 'HTMLElement', 'HTMLCanvasElement', 'Element', 'Node', 'Image', 'Audio', 'Peer', 'alert', 'confirm', 'prompt', 'KeyboardEvent', 'MouseEvent', 'CustomEvent', 'PointerEvent', 'getComputedStyle', 'matchMedia', 'history', 'innerWidth', 'innerHeight', 'devicePixelRatio', 'Path2D', 'ResizeObserver', 'MutationObserver', 'IntersectionObserver', 'FileReader', 'screen', 'OfflineAudioContext', 'DOMParser', 'arguments', 'undefined', 'WebGLRenderingContext', 'WebGL2RenderingContext', 'tailwind', 'require', 'module', 'File', 'Response', 'Request', 'Headers', 'Option', 'CSS', 'visualViewport', 'process', 'Buffer', 'DOMMatrix', 'addEventListener', 'getSelection']);
const files = [];
const walk = (dir) => fs.readdirSync(dir, { withFileTypes: true }).forEach((entry) => { const full = path.join(dir, entry.name); if (entry.isDirectory()) { if (entry.name !== 'node_modules') walk(full); } else if (/\.m?js$/.test(entry.name)) files.push(full); });
['src', 'server'].forEach((dir) => walk(path.join(root, dir)));
const found = [];
for (const file of files) {
  const code = fs.readFileSync(file, 'utf8');
  let tree;
  try { tree = parseAst(code, { allowReturnOutsideFunction: true }); } catch (error) { found.push(`${path.relative(root, file)} does not parse: ${error.message}`); continue; }
  const lineOf = (at) => code.slice(0, at).split('\n').length;
  const scopes = [];
  const uses = [];
  const declare = (scope, node) => {
    if (!node) return;
    if (node.type === 'Identifier') scope.names.add(node.name);
    else if (node.type === 'ObjectPattern') node.properties.forEach((p) => declare(scope, p.type === 'RestElement' ? p.argument : p.value));
    else if (node.type === 'ArrayPattern') node.elements.forEach((p) => declare(scope, p));
    else if (node.type === 'AssignmentPattern') declare(scope, node.left);
    else if (node.type === 'RestElement') declare(scope, node.argument);
  };
  const imports = new Map();
  const visit = (node, scope, parent, key) => {
    if (!node || typeof node.type !== 'string' || node.type === 'MetaProperty') return;
    let here = scope;
    const open = () => { here = { up: scope, names: new Set() }; scopes.push(here); };
    if (/Function/.test(node.type)) { if (node.type === 'FunctionDeclaration' && node.id) scope.names.add(node.id.name); open(); if (node.type === 'FunctionExpression' && node.id) here.names.add(node.id.name); node.params.forEach((p) => declare(here, p)); }
    else if (['BlockStatement', 'ForStatement', 'ForInStatement', 'ForOfStatement', 'SwitchStatement', 'CatchClause', 'Program', 'StaticBlock'].includes(node.type)) { open(); if (node.type === 'CatchClause') declare(here, node.param); }
    else if (node.type === 'ClassDeclaration') scope.names.add(node.id.name);
    else if (node.type === 'VariableDeclaration') node.declarations.forEach((d) => { let target = scope; declare(target, d.id); });
    else if (/^Import.*Specifier$/.test(node.type)) { scope.names.add(node.local.name); imports.set(node.local.name, node.start); return; }
    else if (node.type === 'Identifier') {
      const property = (parent.type === 'MemberExpression' && key === 'property' && !parent.computed) || (/^(Property|PropertyDefinition|MethodDefinition)$/.test(parent.type) && key === 'key' && !parent.computed && !parent.shorthand) || (['LabeledStatement', 'BreakStatement', 'ContinueStatement'].includes(parent.type)) || /^Export.*Specifier$/.test(parent.type) && key === 'exported';
      if (!property) uses.push({ name: node.name, scope, at: node.start });
    }
    for (const [name, value] of Object.entries(node)) {
      if (name === 'type' || value === null || typeof value !== 'object') continue;
      if (Array.isArray(value)) value.forEach((child) => visit(child, here, node, name)); else visit(value, here, node, name);
    }
  };
  const top = { up: null, names: new Set() };
  visit(tree, top, { type: '' }, '');
  const used = new Set();
  for (const { name, scope, at } of uses) {
    let s = scope;
    while (s && !s.names.has(name)) s = s.up;
    if (s) { used.add(name); continue; }
    if (known.has(name)) continue;
    const before = code.slice(Math.max(0, at - 12), at);
    if (/typeof\s*\(?$/.test(before)) continue;
    found.push(`${path.relative(root, file)}:${lineOf(at)} unknown name ${name}`);
  }
  imports.forEach((at, name) => { if (!used.has(name)) { found.push(`${path.relative(root, file)}:${lineOf(at)} unused import ${name}`); } });
}

test('every name used in the code exists, and every import is used', () => {
  assert.ok(files.length > 50);
  assert.deepEqual(found, []);
});
