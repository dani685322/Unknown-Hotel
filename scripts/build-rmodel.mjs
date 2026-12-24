// Packs RModel, the viewer of the game's files, into one HTML file that runs from file:// with no server: chromebook/RModel.html.
// Every model lies in the page as compressed text and is unpacked only when it is chosen; pictures and code are inside too.
// npm run build:rmodel   (or: node scripts/build-rmodel.mjs [out.html])
import fs from 'node:fs';
import path from 'node:path';
import zlib from 'node:zlib';
import { fileURLToPath } from 'node:url';
import { build } from 'vite';
import { readGltfJson, summarise } from '../src/rmodel/glb.js';

const root = path.resolve(fileURLToPath(new URL('..', import.meta.url)));
const out = path.resolve(process.argv[2] ?? path.join(root, 'chromebook/RModel.html'));
const once = (text, from, to, what) => {
  const count = text.split(from).length - 1;
  if (count !== 1) throw new Error(`${what}: expected once, found ${count} times`);
  return text.replace(from, () => to);
};

const models = new Map(); // 'creatures/rosace.glb' → the file
function packName(file) {
  const full = path.resolve(file);
  const name = `${path.basename(path.dirname(full))}/${path.basename(full)}`;
  if (!fs.existsSync(full)) throw new Error(`missing ${name}`);
  if (models.has(name) && models.get(name) !== full) throw new Error(`two models are called ${name}`);
  models.set(name, full);
  return JSON.stringify(`pack:${name}`);
}

/** Where the game's code or a list asks for the address of a model, it gets the name it has in this page. */
const packer = {
  name: 'pack-rmodel',
  enforce: 'pre',
  resolveId: (id) => (id === 'rmodel-start' ? '\0rmodel-start' : null),
  load(id) {
    if (id === '\0rmodel-start') return "import '/src/rmodel/main.js';";
    const [file, query] = id.split('?');
    return query === 'url' && file.endsWith('.glb') ? `export default ${packName(file)};` : null;
  },
  transform(code, id) {
    const file = id.replaceAll('\\', '/');
    if (file.includes('?') || !file.includes('/src/') || file.includes('/node_modules/')) return null; // '?raw' text stays as it is
    const text = code.replace(/new URL\(\s*'([^']+\.glb)',\s*import\.meta\.url\s*\)\.href/g, (all, link) => packName(path.resolve(path.dirname(file), link)));
    return text === code ? null : { code: text, map: null };
  },
};

const result = await build({
  root, configFile: false, logLevel: 'warn', envDir: false, publicDir: false, plugins: [packer],
  build: {
    write: false, assetsInlineLimit: 50e6, cssCodeSplit: false, modulePreload: false, chunkSizeWarningLimit: 9000, reportCompressedSize: false,
    rollupOptions: { input: 'rmodel-start', output: { format: 'es', inlineDynamicImports: true } },
  },
});
const parts = (Array.isArray(result) ? result[0] : result).output;
if (parts.length !== 1 || parts[0].type !== 'chunk') throw new Error(`unexpected parts: ${parts.map((part) => part.fileName).join(', ')}`);
const code = parts[0].code.replace(/<\/script/gi, '<\\/script').replaceAll('<!--', '<\\!--');

let html = fs.readFileSync(path.join(root, 'rmodel.html'), 'utf8');
const links = [...html.matchAll(/<(?:script|link|img)[^>]*\s(?:src|href)="(?!data:)([^"]+)"/g)].map((found) => found[1]);
if (links.join() !== '/src/rmodel/main.js') throw new Error(`rmodel.html asks for more than its own script: ${links.join(', ')}`);

const index = {}; // what is in each model, so that the lists are filled without unpacking anything
let raw = 0;
const packed = [...models].sort(([a], [b]) => (a < b ? -1 : 1)).map(([name, file]) => {
  const bytes = fs.readFileSync(file);
  raw += bytes.length;
  if (/[A-Z]:[\\/]+Users[\\/]/.test(bytes.toString('latin1'))) throw new Error(`${name} has a folder name of this PC inside`);
  index[`pack:${name}`] = { ...summarise(readGltfJson(bytes)), bytes: bytes.length };
  return `<script type="text/plain" id="pack-${name}">${zlib.gzipSync(bytes, { level: 9 }).toString('base64')}</script>`;
});
const list = `<script type="application/json" id="pack-index">${JSON.stringify(index).replaceAll('<', '\\u003c')}</script>`;
html = once(html, '<script type="module" src="/src/rmodel/main.js"></script>', `${list}\n${packed.join('\n')}\n<script type="module">\n${code}\n</script>`, 'main.js');

const secrets = ['.env.owner', '.env.playtest'].flatMap((env) => (fs.existsSync(path.join(root, env)) ? fs.readFileSync(path.join(root, env), 'utf8').split(/\r?\n/) : []))
  .map((line) => /^\s*[A-Z_]*(?:PASS|SECRET|TOKEN|KEY)[A-Z_]*\s*=\s*(.+?)\s*$/i.exec(line)?.[1]?.replace(/^["']|["']$/g, '')).filter((value) => value && value.length > 3);
if (secrets.some((value) => html.includes(value)) || /[A-Z]:[\\/]+Users[\\/]/.test(html)) throw new Error('something private would be in the file');
fs.mkdirSync(path.dirname(out), { recursive: true });
fs.writeFileSync(out, html);
console.log(`${models.size} models, ${(raw / 1e6).toFixed(1)} MB -> ${path.relative(root, out)} of ${(Buffer.byteLength(html) / 1e6).toFixed(1)} MB; script ${(code.length / 1e6).toFixed(2)} MB`);
