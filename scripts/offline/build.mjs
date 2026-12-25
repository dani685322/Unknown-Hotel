// Packs the whole game into one HTML file that runs without a server. Playing alone needs no internet either; accounts
// and parties are online through Firebase (src/net/firebaseConfig.js).
// npm run build:chromebook   (or: node scripts/offline/build.mjs <project> <styles.css> <out.html>)
import fs from 'node:fs';
import path from 'node:path';
import zlib from 'node:zlib';
import { createRequire } from 'node:module';
import { pathToFileURL } from 'node:url';
import { packModel, unpackerSource } from './pack-model.mjs';

const [root, styles, out] = process.argv.slice(2).map((part) => path.resolve(part));
const vitePackage = createRequire(path.join(root, 'package.json')).resolve('vite/package.json');
const { build } = await import(pathToFileURL(path.join(path.dirname(vitePackage), 'dist/node/index.js')));
const once = (text, from, to, what) => {
  const count = text.split(from).length - 1;
  if (count !== 1) throw new Error(`${what}: expected once, found ${count} times`);
  return text.replace(from, () => to);
};

const models = new Map(); // name -> file
const seen = new Set();
const packer = {
  name: 'pack-offline',
  enforce: 'pre',
  resolveId: (id) => (id === 'offline-start' ? '\0offline-start' : null),
  load: (id) => (id === '\0offline-start' ? "import '/src/main.js';" : null),
  transform(code, id) {
    const file = id.split('?')[0].replaceAll('\\', '/');
    if (!file.includes('/src/') || file.includes('/node_modules/')) return null;
    const short = file.slice(file.lastIndexOf('/src/') + 5);
    let text = code.replace(/new URL\('([^']+\.glb)', import\.meta\.url\)\.href/g, (all, link) => {
      const full = path.resolve(path.dirname(file), link);
      const name = path.basename(full);
      if (!fs.existsSync(full)) throw new Error(`missing ${full}`);
      if (models.has(name) && models.get(name) !== full) throw new Error(`two models are called ${name}`);
      models.set(name, full);
      return JSON.stringify(name);
    });
    if (short === 'main.js') {
      text = once(text, "new URLSearchParams(location.search).get('play') === '1'", 'true', 'main.js play');
      text = once(text, "new URLSearchParams(location.search).get('game') || 'unknown-halls'", "'unknown-halls'", 'main.js game');
      seen.add(short);
    }
    if (short === 'entities/monsterModels.js' || short === 'props/hotelModels.js') {
      text = once(text, 'new GLTFLoader().loadAsync(url)', 'globalThis.openPacked(url, (bytes) => new Promise((done, failed) => { new GLTFLoader().parse(bytes, "", done, failed); }))', short);
      seen.add(short);
    }
    return text === code ? null : { code: text, map: null };
  },
};

const result = await build({
  root, configFile: false, logLevel: 'warn', envDir: false, plugins: [packer],
  build: {
    write: false, assetsInlineLimit: 50e6, cssCodeSplit: false, modulePreload: false, chunkSizeWarningLimit: 9000, reportCompressedSize: false,
    rollupOptions: { input: 'offline-start', output: { format: 'es', inlineDynamicImports: true } },
  },
});
const parts = (Array.isArray(result) ? result[0] : result).output;
const chunks = parts.filter((part) => part.type === 'chunk');
const sheets = parts.filter((part) => part.type === 'asset' && part.fileName.endsWith('.css'));
const others = parts.filter((part) => part.type === 'asset' && !part.fileName.endsWith('.css'));
if (chunks.length !== 1 || sheets.length !== 1 || others.length) throw new Error(`unexpected parts: ${parts.map((part) => part.fileName).join(', ')}`);
if (seen.size !== 3) throw new Error(`only changed ${[...seen].join(', ')}`);
if (/\bimport\s*[({"']|\bfrom\s*["']/.test(chunks[0].code.replace(/import\.meta/g, '').slice(0, 2000))) throw new Error('the script still asks for other files');

// title.css comes first on the page, so it stays apart from the game's own styles.
const picture = (file) => `data:image/webp;base64,${fs.readFileSync(file).toString('base64')}`;
const title = fs.readFileSync(path.join(root, 'src/ui/title.css'), 'utf8').replace(/url\('([^']+)'\)/g, (all, link) => `url('${picture(path.resolve(root, 'src/ui', link))}')`);
const style = (id, css) => `<style id="${id}">\n${css.replaceAll('</style', '<\\/style')}\n</style>`;

const opener = `
// Every model lies in this page as compressed text, its numbers rounded and laid out to compress well. It is unpacked
// when the game asks for it, and then thrown away.
${unpackerSource()}
globalThis.openPacked = async (name, use) => {
  const holder = document.getElementById('pack-' + name);
  if (!holder) throw new Error(name + ' is not in this file');
  let bytes;
  if (Uint8Array.fromBase64) bytes = Uint8Array.fromBase64(holder.textContent); // much faster, where the browser has it
  else {
    const text = atob(holder.textContent);
    bytes = new Uint8Array(text.length);
    for (let i = 0; i < text.length; i++) bytes[i] = text.charCodeAt(i);
  }
  const plain = await new Response(new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
  const made = await use(unpackModel(new Uint8Array(plain)));
  holder.remove();
  return made;
};`;

let html = fs.readFileSync(path.join(root, 'index.html'), 'utf8');
const forward = /^[ \t]*<script id="opened-from-a-folder">.*<\/script>\r?\n/m; // it leads to this very file, so it must not be inside
if (!forward.test(html)) throw new Error('index.html no longer leads to the packed game');
html = html.replace(forward, '');
html = once(html, '<link rel="stylesheet" href="/src/ui/title.css">', style('title-styles', title), 'title.css');
html = once(html, '<script src="https://cdn.tailwindcss.com"></script>', '', 'Tailwind');
html = html.replace(/<link href="(https:\/\/fonts\.googleapis\.com[^"]+)" rel="stylesheet">/, (all, link) => `<link href="${link}" rel="stylesheet" media="print" onload="this.media='all'">`);
// Without online parties (no Firebase set up) there is nothing to sign in to, so those buttons go.
const { FIREBASE_CONFIG } = await import(pathToFileURL(path.join(root, 'src/net/firebaseConfig.js')));
const alone = FIREBASE_CONFIG?.apiKey ? '' : '#old-menu-account, #old-menu-login, #btn-open-coop-start { display: none !important; }\n.title-key.only-alone { display: block; }\n';
html = once(html, '</head>', `${style('tailwind-styles', fs.readFileSync(styles, 'utf8'))}\n${style('game-styles', String(sheets[0].source))}
${style('solo-styles', `/* The one-file copy. */\n${alone}.title-desk h1 { width: max-content; padding-right: 0.08em; }`)}\n</head>`, 'head');
let raw = 0;
let zipped = 0;
const packed = [...models].sort(([a], [b]) => (a < b ? -1 : 1)).map(([name, file]) => {
  const bytes = fs.readFileSync(file);
  raw += bytes.length;
  if (/[A-Z]:[\\/]+Users[\\/]/.test(bytes.toString('latin1'))) throw new Error(`${name} has a folder name of this PC inside`);
  const gzip = zlib.gzipSync(packModel(bytes, name).data, { level: 9, memLevel: 9 }); // throws unless it unpacks to the same shapes
  zipped += gzip.length;
  return `<script type="text/plain" id="pack-${name}">${gzip.toString('base64')}</script>`;
});
const code = chunks[0].code.replace(/<\/script/gi, '<\\/script').replaceAll('<!--', '<\\!--');
html = once(html, '<script type="module" src="/src/main.js"></script>', `${packed.join('\n')}\n<script>${opener}\n</script>\n<script type="module">\n${code}\n</script>`, 'main.js');

const links = [...html.matchAll(/<(?:script|link|img)[^>]*\s(?:src|href)="(?!data:)([^"]+)"/g)].map((found) => found[1]);
const secrets = ['.env.owner', '.env.playtest'].flatMap((env) => (fs.existsSync(path.join(root, env)) ? fs.readFileSync(path.join(root, env), 'utf8').split(/\r?\n/) : []))
  .map((line) => /^\s*[A-Z_]*(?:PASS|SECRET|TOKEN|KEY)[A-Z_]*\s*=\s*(.+?)\s*$/i.exec(line)?.[1]?.replace(/^["']|["']$/g, '')).filter((value) => value && value.length > 3);
if (secrets.some((value) => html.includes(value)) || /[A-Z]:[\\/]+Users[\\/]/.test(html)) throw new Error('something private would be in the file');
fs.mkdirSync(path.dirname(out), { recursive: true });
fs.writeFileSync(out, html);
console.log(`${models.size} models, ${(raw / 1e6).toFixed(1)} MB (${(zipped / 1e6).toFixed(1)} MB packed) -> file of ${(Buffer.byteLength(html) / 1e6).toFixed(1)} MB; script ${(code.length / 1e6).toFixed(2)} MB, styles ${(String(sheets[0].source).length / 1e3).toFixed(0)} KB`);
console.log(`still asks for: ${links.join(', ') || 'nothing'}; ${secrets.length} secrets looked for, none inside`);
