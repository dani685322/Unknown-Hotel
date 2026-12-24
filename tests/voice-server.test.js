// Voice calls through this project's own server: private parties only, before a run too, to one member of the party,
// under the name of the login, rebuilt from the fields that count, at a limited rate, and never between a blocked pair.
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
import { VOICE_ON } from '../src/net/voiceRules.js';
import { BUILD } from '../src/world/floors.js';

/** The server goes by the switch, so with it off these check that nothing at all is passed on. */
const WHEN_ON = { skip: !VOICE_ON && 'voice is switched off' };
const WHEN_OFF = { skip: VOICE_ON && 'voice is switched on' };

const root = fileURLToPath(new URL('..', import.meta.url));
let server; let folder; let base;
const sockets = [];

const call = async (url, { token, body, method = body ? 'POST' : 'GET' } = {}) => {
  const response = await fetch(base + url, { method, headers: { 'Content-Type': 'application/json', ...(token ? { Authorization: `Bearer ${token}` } : {}) }, body: body && JSON.stringify(body) });
  return { status: response.status, data: await response.json() };
};

/** A signed-up player with an open game connection. */
async function player(name) {
  const account = await call('/api/auth/register', { body: { username: name, password: 'long enough' } });
  assert.equal(account.status, 201, JSON.stringify(account.data));
  const socket = new WebSocket(`${base.replace('http', 'ws')}/ws`);
  sockets.push(socket);
  const seen = []; const waiting = [];
  socket.on('message', (raw) => { seen.push(JSON.parse(raw)); waiting.slice().forEach((check) => check()); });
  socket.on('open', () => socket.send(JSON.stringify({ type: 'join', token: account.data.token, gameSlug: 'unknown-halls', build: BUILD })));
  const waitFor = (fits, ms = 4000) => new Promise((done, fail) => {
    const check = () => { const found = seen.find(fits); if (!found) return; clearTimeout(timer); waiting.splice(waiting.indexOf(check), 1); done(found); };
    const timer = setTimeout(() => { waiting.splice(waiting.indexOf(check), 1); fail(new Error('nothing came')); }, ms);
    waiting.push(check); check();
  });
  const send = (message) => socket.send(typeof message === 'string' ? message : JSON.stringify(message));
  await waitFor((message) => message.type === 'joined');
  return { name, token: account.data.token, seen, waitFor, send, voices: () => seen.filter((message) => message.type === 'voice') };
}

const sid = '0123456789abcdef';
const here = (marker) => ({ type: 'voice', kind: 'here', sid: marker, muted: false, mic: true });
const settle = () => new Promise((done) => setTimeout(done, 200));

/** A marker after other messages: the server answers one socket in order, so whatever came before it has been dealt with. */
async function until(from, to, marker = 'ffffffffffffffff') {
  from.send({ type: 'voice', to: to.name, data: here(marker) });
  await to.waitFor((message) => message.type === 'voice' && message.data.sid === marker);
}

async function together(visibility, names) {
  const players = [];
  for (const name of names) players.push(await player(name));
  const [leader, ...others] = players;
  leader.send({ type: 'create_party', name: 'Night', visibility });
  const { code } = await leader.waitFor((message) => message.type === 'party');
  for (const other of others) {
    other.send({ type: 'join_party', code });
    await other.waitFor((message) => message.type === 'party' && message.members.includes(other.name));
  }
  return players;
}

before(async () => {
  folder = await mkdtemp(path.join(tmpdir(), 'hotel-voice-'));
  const port = await new Promise((done) => { const probe = createServer(); probe.listen(0, '127.0.0.1', () => { const { port: free } = probe.address(); probe.close(() => done(free)); }); });
  base = `http://127.0.0.1:${port}`;
  server = spawn(process.execPath, ['server/index.js'], { cwd: root, env: { ...process.env, SERVER_HOST: '127.0.0.1', SERVER_PORT: String(port), DATABASE_PATH: path.join(folder, 'test.sqlite'), OWNER_USERNAME: 'HuNao', OWNER_PASSWORD: randomBytes(24).toString('base64url') }, stdio: 'ignore' });
  for (let i = 0; i < 80; i++) { try { if ((await fetch(`${base}/api/health`)).ok) return; } catch { /* not up yet */ } await new Promise((done) => setTimeout(done, 100)); }
  throw new Error('the server did not start');
});
after(async () => {
  for (const socket of sockets) socket.close();
  const gone = new Promise((done) => server.once('exit', done)); server.kill(); await gone;
  await rm(folder, { recursive: true, force: true, maxRetries: 5, retryDelay: 200 }).catch(() => {});
});

test('with the switch off the server passes nothing on', WHEN_OFF, async () => {
  const [ida, jon] = await together('private', ['Ida', 'Jon']);
  ida.send({ type: 'voice', to: 'Jon', data: here(sid) });
  ida.send({ type: 'chat', text: 'still here' });
  await jon.waitFor((message) => message.type === 'chat' && message.text === 'still here');
  assert.deepEqual(jon.voices(), []);
});

test('in a private party a message goes to the one named, under the name of the login, with only its fields', WHEN_ON, async () => {
  const [anna, ben, cleo] = await together('private', ['Anna', 'Ben', 'Cleo']);
  // before the run: calls work in the lobby
  anna.send({ type: 'voice', to: 'Ben', data: { ...here(sid), name: 'Cleo', from: 'Cleo', sdp: 'x' } });
  const got = await ben.waitFor((message) => message.type === 'voice');
  assert.deepEqual(got, { type: 'voice', from: 'Anna', data: { type: 'voice', kind: 'here', sid, muted: false, mic: true } });

  const offer = { type: 'voice', kind: 'offer', sid, id: sid, sdp: 'v=0\r\nm=audio 9 UDP/TLS/RTP/SAVPF 111\r\n' };
  for (const data of [
    { ...offer, sdp: `${offer.sdp}a=candidate:1 1 udp 1 10.0.0.1 9999 typ host\r\n` },
    { type: 'voice', kind: 'ice', sid, id: sid, candidate: 'candidate:1 1 udp 1 router.example.com 9999 typ host' },
    { type: 'voice', kind: 'ice', sid, id: sid, candidate: 'candidate:1 1 udp 1 192.168.1.1 53 typ host' },
    { type: 'voice', kind: 'run', sid }, 'voice', null,
  ]) anna.send({ type: 'voice', to: 'Ben', data });
  anna.send(JSON.stringify({ type: 'voice', to: 'Ben', data: here(sid), pad: 'x'.repeat(5000) })); // over 4096 bytes
  anna.send({ type: 'voice', to: 'Anna', data: here(sid) });
  anna.send({ type: 'voice', to: 'Nobody', data: here(sid) });
  anna.send({ type: 'voice', data: here(sid) });
  await until(anna, ben);
  assert.deepEqual(ben.voices().map((message) => message.data.sid), [sid, 'ffffffffffffffff'], 'only the good ones');
  assert.deepEqual(cleo.voices(), []);
  assert.deepEqual(anna.voices(), []);

  anna.send({ type: 'voice', to: 'Ben', data: offer });
  assert.deepEqual((await ben.waitFor((message) => message.type === 'voice' && message.data.kind === 'offer')).data, offer);

  // Cleo may not be heard by Ben, whoever blocked whom
  assert.equal((await call('/api/chat/block', { token: ben.token, body: { username: 'Cleo' } })).status, 201);
  cleo.send({ type: 'voice', to: 'Ben', data: here('1111111111111111') });
  ben.send({ type: 'voice', to: 'Cleo', data: here('2222222222222222') });
  await until(cleo, anna);
  await until(ben, anna, 'eeeeeeeeeeeeeeee');
  await settle();
  assert.ok(!ben.voices().some((message) => message.from === 'Cleo'));
  assert.deepEqual(cleo.voices(), []);

  // gone from the party: nothing more reaches them
  ben.send({ type: 'leave_party' });
  await ben.waitFor((message) => message.type === 'party_left');
  const before = ben.voices().length;
  anna.send({ type: 'voice', to: 'Ben', data: here('3333333333333333') });
  await until(anna, cleo);
  await settle();
  assert.equal(ben.voices().length, before);
});

test('blocked in the middle of a call: both pages are told to hang up, and nothing more is passed on', WHEN_ON, async () => {
  const [hal, ivy] = await together('private', ['Hal', 'Ivy']);
  const [fromHal, fromIvy] = ['aaaaaaaaaaaaaaaa', 'bbbbbbbbbbbbbbbb'];
  hal.send({ type: 'voice', to: 'Ivy', data: here(fromHal) });
  ivy.send({ type: 'voice', to: 'Hal', data: here(fromIvy) });
  await ivy.waitFor((message) => message.type === 'voice');
  await hal.waitFor((message) => message.type === 'voice');
  assert.equal((await call('/api/chat/block', { token: hal.token, body: { username: 'Ivy' } })).status, 201);
  ivy.send({ type: 'voice', to: 'Hal', data: here(fromIvy) }); // the next "here" of either of them
  const leave = (message) => message.type === 'voice' && message.data.kind === 'leave';
  assert.deepEqual(await ivy.waitFor(leave), { type: 'voice', from: 'Hal', data: { type: 'voice', kind: 'leave', sid: fromHal } });
  assert.deepEqual(await hal.waitFor(leave), { type: 'voice', from: 'Ivy', data: { type: 'voice', kind: 'leave', sid: fromIvy } });
  hal.send({ type: 'voice', to: 'Ivy', data: here(fromHal) });
  ivy.send({ type: 'voice', to: 'Hal', data: here(fromIvy) });
  ivy.send({ type: 'chat', text: 'done' });
  await ivy.waitFor((message) => message.type === 'chat' && message.text === 'done');
  await settle();
  assert.deepEqual([hal.voices().length, ivy.voices().length], [2, 2], 'one "here", one "leave", once');
});

test('a public party carries no voice', WHEN_ON, async () => {
  const [dana, emil] = await together('public', ['Dana', 'Emil']);
  dana.send({ type: 'voice', to: 'Emil', data: here(sid) });
  dana.send({ type: 'chat', text: 'still here' });
  await emil.waitFor((message) => message.type === 'chat' && message.text === 'still here');
  assert.deepEqual(emil.voices(), []);
});

test('a flood of voice messages is cut off', WHEN_ON, async () => {
  const [finn, gwen] = await together('private', ['Finn', 'Gwen']);
  for (let i = 0; i < 400; i++) finn.send({ type: 'voice', to: 'Gwen', data: here(sid) });
  finn.send({ type: 'chat', text: 'after the flood' });
  await gwen.waitFor((message) => message.type === 'chat' && message.text === 'after the flood');
  const passed = gwen.voices().length;
  assert.ok(passed >= 100 && passed <= 130, `100 at once, then 10 a second: ${passed}`);
});
