// Cross-platform dev launcher: runs the API/WebSocket backend (8080) and the Vite frontend (5173) together.
//
// The old script was `node server/index.js & vite ...`. On Windows npm runs scripts through cmd.exe, where `&`
// means "run the first command, wait for it to finish, then run the second". A healthy backend never finishes, so
// Vite never started and nothing loaded. Spawning both processes from Node works the same on every platform,
// and the game still starts if the backend cannot (for example when the owner credentials are not configured).
import { spawn } from 'node:child_process';
import { createRequire } from 'node:module';
import { connect } from 'node:net';
import { existsSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = join(dirname(fileURLToPath(import.meta.url)), '..');
const require = createRequire(import.meta.url);
const children = new Set();

function run(label, args, { critical }) {
  const child = spawn(process.execPath, args, { cwd: root, stdio: ['ignore', 'pipe', 'pipe'], env: process.env });
  children.add(child);
  const prefix = (line) => `[${label}] ${line}`;
  const pipe = (stream, out) => {
    let buffer = '';
    stream.on('data', (chunk) => {
      buffer += chunk.toString();
      const lines = buffer.split(/\r?\n/);
      buffer = lines.pop() ?? '';
      lines.filter(Boolean).forEach((line) => out.write(`${prefix(line)}\n`));
    });
  };
  pipe(child.stdout, process.stdout);
  pipe(child.stderr, process.stderr);
  child.on('exit', (code, signal) => {
    children.delete(child);
    if (signal === 'SIGTERM' || shuttingDown) return;
    if (critical) {
      console.error(prefix(`exited with code ${code}. Shutting down.`));
      shutdown(code || 1);
    } else {
      console.warn(prefix(`exited with code ${code}. The game still runs; multiplayer, accounts and the Admin terminal need this backend.`));
      if (label === 'backend' && missingOwner()) console.warn(prefix('Hint: set OWNER_USERNAME and OWNER_PASSWORD (for example in a .env.owner file) to start it.'));
    }
  });
  return child;
}

const missingOwner = () => !existsSync(join(root, '.env.owner')) && !(process.env.OWNER_USERNAME && process.env.OWNER_PASSWORD);

let shuttingDown = false;
function shutdown(code = 0) {
  shuttingDown = true;
  for (const child of children) child.kill('SIGTERM');
  setTimeout(() => process.exit(code), 150);
}
process.on('SIGINT', () => shutdown(0));
process.on('SIGTERM', () => shutdown(0));

// Vite's `exports` map does not expose bin/vite.js, so locate the package folder through its package.json.
let viteBin;
try {
  viteBin = join(dirname(require.resolve('vite/package.json')), 'bin', 'vite.js');
} catch {
  viteBin = '';
}
if (!viteBin || !existsSync(viteBin)) {
  console.error('Vite is not installed. Run `npm install` first.');
  process.exit(1);
}

// Something may already be using the ports: usually another copy of the game, which is fine to just use.
async function portStatus(port, path, isOurs) {
  const busy = await new Promise((resolve) => {
    const probe = connect({ port, host: '127.0.0.1' });
    const done = (value) => { probe.destroy(); resolve(value); };
    probe.once('connect', () => done(true));
    probe.once('error', () => done(false));
    probe.setTimeout(1000, () => done(false));
  });
  if (!busy) return 'free';
  try {
    const response = await fetch(`http://127.0.0.1:${port}${path}`, { signal: AbortSignal.timeout(3000) });
    return isOurs(response, await response.text()) ? 'ours' : 'other';
  } catch {
    return 'other';
  }
}

const [page, api] = await Promise.all([
  portStatus(5173, '/', (response, body) => response.ok && body.includes('Unknown Halls')),
  portStatus(8080, '/api/health', (response) => response.ok),
]);

if (page === 'ours') {
  console.log('Unknown Halls is already running. Nothing else to start: open http://localhost:5173 in your browser.');
  if (api !== 'ours') console.warn('Its backend on port 8080 is not answering, so multiplayer and accounts will not work. Stop the other copy and run this again.');
  process.exit(0);
}
if (page === 'other') {
  console.error('Port 5173 is being used by another program. Close it, then run `npm run dev` again.');
  process.exit(1);
}

// Backend is optional for solo play, so its failure must never stop the frontend.
if (api === 'free') run('backend', ['--env-file-if-exists=.env.owner', 'server/index.js'], { critical: false });
else if (api === 'ours') console.log('[backend] Already running on port 8080, using that one.');
else console.warn('[backend] Port 8080 is being used by another program, so multiplayer and accounts are off. Solo play still works.');
// Frontend is the browser-facing app; if it dies the whole launcher stops.
run('frontend', [viteBin, '--host', '0.0.0.0', '--port', '5173', '--strictPort'], { critical: true });
console.log('Starting Unknown Halls: open http://localhost:5173 (the backend runs on port 8080 behind the Vite proxy).');
