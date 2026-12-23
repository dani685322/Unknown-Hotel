// Playing without an account: names, who may come in, and what a real server lets a guest do.
import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { randomBytes } from 'node:crypto';
import { mkdtemp, rm } from 'node:fs/promises';
import { createServer } from 'node:net';
import { tmpdir } from 'node:os';
import path from 'node:path';
import test, { after, before } from 'node:test';
import { fileURLToPath } from 'node:url';
import WebSocket from 'ws';
import { GUESTS, createGuestDoor, guestName, isGuestName } from '../server/guests.js';
import { BUILD } from '../src/world/floors.js';

const root = fileURLToPath(new URL('..', import.meta.url));
const ownerPassword = randomBytes(24).toString('base64url');
let server; let folder; let base;

test('a guest gets the name they typed when it is free, and never the name of somebody with an account or with Owner powers', () => {
  const nobody = () => false;
  assert.equal(guestName('Suki', nobody), 'Suki');
  assert.equal(guestName('  Santa Suki! ', nobody), 'SantaSuki');
  assert.equal(guestName('Suki', (name) => name === 'Suki'), 'Suki-2');
  assert.equal(guestName('<b>x</b>', nobody), 'bxb');
  for (const name of ['HuNao', 'hunao', 'DES', 'Boss', '', undefined, 7, '!!!', 'Ни']) assert.match(guestName(name, nobody, (one) => one === 'Boss'), /^Guest-\d+$/, String(name));
  assert.equal(guestName('', () => true), null);
  assert.ok(isGuestName('guest-12') && !isGuestName('Guesthouse') && !isGuestName(null));
});

test('not everybody at once: so many from one address, and so many in all', () => {
  const door = createGuestDoor();
  for (let i = 0; i < GUESTS.perAddress; i++) assert.ok(door.mayEnter('a', i, 1000));
  assert.ok(!door.mayEnter('a', 12, 1001));
  assert.ok(door.mayEnter('b', 12, 1001), 'others are not kept out by that');
  assert.ok(door.mayEnter('a', 12, 1001 + GUESTS.everyMs));
  assert.ok(!door.mayEnter('c', GUESTS.most, 1001));
});

const call = async (url, { token, body, method = body ? 'POST' : 'GET' } = {}) => {
  const response = await fetch(base + url, { method, headers: { 'Content-Type': 'application/json', ...(token ? { Authorization: `Bearer ${token}` } : {}) }, body: body && JSON.stringify(body) });
  return { status: response.status, data: await response.json() };
};
function player(token) {
  const socket = new WebSocket(`${base.replace('http', 'ws')}/ws`);
  const seen = []; const waiting = [];
  socket.on('message', (raw) => { const message = JSON.parse(raw); seen.push(message); waiting.slice().forEach((check) => check()); });
  socket.on('open', () => socket.send(JSON.stringify({ type: 'join', token, gameSlug: 'unknown-halls', build: BUILD })));
  const waitFor = (fits, ms = 4000) => new Promise((done, fail) => {
    const check = () => { const found = seen.find(fits); if (!found) return; clearTimeout(timer); waiting.splice(waiting.indexOf(check), 1); done(found); };
    const timer = setTimeout(() => { waiting.splice(waiting.indexOf(check), 1); fail(new Error('nothing came')); }, ms);
    waiting.push(check); check();
  });
  return { socket, seen, waitFor, send: (message) => socket.send(JSON.stringify(message)) };
}

before(async () => {
  folder = await mkdtemp(path.join(tmpdir(), 'hotel-guests-'));
  const port = await new Promise((done) => { const probe = createServer(); probe.listen(0, '127.0.0.1', () => { const { port: free } = probe.address(); probe.close(() => done(free)); }); });
  base = `http://127.0.0.1:${port}`;
  server = spawn(process.execPath, ['server/index.js'], { cwd: root, env: { ...process.env, SERVER_HOST: '127.0.0.1', SERVER_PORT: String(port), DATABASE_PATH: path.join(folder, 'test.sqlite'), OWNER_USERNAME: 'HuNao', OWNER_PASSWORD: ownerPassword }, stdio: 'ignore' });
  for (let i = 0; i < 80; i++) { try { if ((await fetch(`${base}/api/health`)).ok) return; } catch { /* not up yet */ } await new Promise((done) => setTimeout(done, 100)); }
  throw new Error('the server did not start');
});
after(async () => { const gone = new Promise((done) => server.once('exit', done)); server.kill(); await gone; await rm(folder, { recursive: true, force: true, maxRetries: 5, retryDelay: 200 }).catch(() => {}); });

test('a guest joins a party and plays along, the others see how everybody signed in, and nothing else opens', async () => {
  const owner = (await call('/api/auth/login', { body: { username: 'HuNao', password: ownerPassword } })).data;
  const suki = await call('/api/auth/guest', { body: { name: 'Suki' } });
  assert.equal(suki.status, 201);
  assert.deepEqual([suki.data.username, suki.data.role], ['Suki', 'guest']);
  assert.equal((await call('/api/auth/guest', { body: { name: 'hunao' } })).data.username.startsWith('Guest-'), true, 'nobody walks in as the owner');
  assert.equal((await call('/api/auth/guest', { body: { name: 'suki' } })).data.username, 'suki-2');
  assert.equal((await call('/api/auth/register', { body: { username: 'SUKI', password: 'long enough' } })).status, 409, 'while the guest is playing');
  assert.equal((await call('/api/auth/register', { body: { username: 'Guest-1', password: 'long enough' } })).status, 400);

  const { token } = suki.data;
  assert.deepEqual((await call('/api/me', { token })).data, { username: 'Suki', role: 'guest', coins: 0 });
  for (const url of ['/api/friends', '/api/inventory', '/api/me/games']) assert.equal((await call(url, { token })).status, 403, url);
  assert.equal((await call('/api/shop/purchase', { token, body: { slug: 'brass-lantern' } })).status, 403);
  assert.equal((await call('/api/admin/games/pending', { token })).status, 403);

  const host = player(owner.token);
  await host.waitFor((message) => message.type === 'joined');
  const guest = player(token);
  assert.equal((await guest.waitFor((message) => message.type === 'joined')).role, '');
  host.send({ type: 'create_party', name: 'Night', visibility: 'public' });
  const { code } = await host.waitFor((message) => message.type === 'party');
  guest.send({ type: 'join_party', code });
  const party = await host.waitFor((message) => message.type === 'party' && message.members.length === 2);
  assert.deepEqual(party.guests, ['Suki']);
  host.send({ type: 'start_party', seed: 4242 });
  await guest.waitFor((message) => message.type === 'party_started');

  guest.send({ type: 'coop', data: { type: 'state', x: 1, y: 1.7, z: -3, roomNum: 0 } });
  await host.waitFor((message) => message.type === 'coop' && message.from === 'Suki' && message.data.type === 'state');
  guest.send({ type: 'coop', data: { type: 'admin', command: 'god', args: ['on'] } });
  guest.send({ type: 'coop', data: { type: 'warp', room: 50 } });
  guest.send({ type: 'promote_user', username: 'Suki', role: 'Owner' });
  await guest.waitFor((message) => message.type === 'error' && message.message.includes('not allowed'));
  assert.ok(!host.seen.some((message) => message.type === 'coop' && ['admin', 'warp'].includes(message.data.type)), 'no commands for guests');
  host.send({ type: 'promote_user', username: 'Suki', role: 'Owner' });
  await host.waitFor((message) => message.type === 'error' && message.message.includes('no account'));

  guest.send({ type: 'chat', text: 'hello party' });
  await host.waitFor((message) => message.type === 'chat' && message.username === 'Suki' && message.text === 'hello party');
  guest.send({ type: 'game_chat', text: 'hello world' });
  await guest.waitFor((message) => message.type === 'error' && message.message.includes('Sign up'));

  await call('/api/auth/logout', { token, method: 'POST' });
  assert.equal((await call('/api/me', { token })).status, 401);
  host.socket.close(); guest.socket.close();
});
