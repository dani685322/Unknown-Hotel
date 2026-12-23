// APEX, the chat beside the game, asked of a real server: who gets in, who may read and remove what, and the limits.
import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { randomBytes } from 'node:crypto';
import { mkdtemp, readFile, rm } from 'node:fs/promises';
import { createServer } from 'node:net';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { DatabaseSync } from 'node:sqlite';
import test, { after, before } from 'node:test';
import { fileURLToPath } from 'node:url';
import WebSocket from 'ws';

const root = fileURLToPath(new URL('..', import.meta.url));
const ownerPassword = randomBytes(24).toString('base64url');
const password = randomBytes(18).toString('base64url'); // one for all the throwaway accounts of this run
let server; let folder; let base; let databaseFile; let owner;
const open = [];

before(async () => {
  folder = await mkdtemp(path.join(tmpdir(), 'hotel-apex-'));
  databaseFile = path.join(folder, 'test.sqlite');
  const port = await new Promise((done) => { const probe = createServer(); probe.listen(0, '127.0.0.1', () => { const { port: free } = probe.address(); probe.close(() => done(free)); }); });
  base = `http://127.0.0.1:${port}`;
  server = spawn(process.execPath, ['server/index.js'], { cwd: root, env: { ...process.env, SERVER_HOST: '127.0.0.1', SERVER_PORT: String(port), DATABASE_PATH: databaseFile, OWNER_USERNAME: 'HuNao', OWNER_PASSWORD: ownerPassword }, stdio: 'ignore' });
  for (let i = 0; i < 80; i++) { try { if ((await fetch(`${base}/api/health`)).ok) break; } catch { /* not up yet */ } await pause(100); }
  owner = (await call('/api/auth/login', { body: { username: 'HuNao', password: ownerPassword } })).data.token;
  assert.ok(owner, 'the server did not start');
});
after(async () => {
  for (const socket of open) socket.terminate();
  const gone = new Promise((done) => server.once('exit', done));
  server.kill();
  await gone;
  await rm(folder, { recursive: true, force: true, maxRetries: 5, retryDelay: 200 }).catch(() => {});
});

const pause = (ms) => new Promise((done) => setTimeout(done, ms));
async function call(url, { token, body, method = body ? 'POST' : 'GET' } = {}) {
  const response = await fetch(base + url, { method, headers: { 'Content-Type': 'application/json', ...(token ? { Authorization: `Bearer ${token}` } : {}) }, body: typeof body === 'string' ? body : body && JSON.stringify(body) });
  return { status: response.status, data: await response.json() };
}
/** Signs up and opens APEX once, which is what puts an account on it. */
async function account(username) {
  const made = await call('/api/auth/register', { body: { username, password } });
  assert.equal(made.status, 201, `${username}: ${made.data.error}`);
  assert.equal((await call('/api/apex/state', { token: made.data.token })).status, 200);
  return made.data.token;
}
const state = async (token) => (await call('/api/apex/state', { token })).data;
const house = async (token) => (await state(token)).spaces.find((space) => space.builtIn);
const say = (token, where, text) => call('/api/apex/messages', { token, body: { ...where, text } });
async function said(token, where, text) {
  const answer = await say(token, where, text);
  assert.equal(answer.status, 201, answer.data.error);
  return answer.data.message;
}
const history = (token, where) => call(`/api/apex/messages?${new URLSearchParams(where)}`, { token });
async function spaceOfOwn(token, name, ...guests) {
  const made = await call('/api/apex/spaces', { token, body: { name } });
  assert.equal(made.status, 201, made.data.error);
  const space = (await state(token)).spaces.find((one) => one.id === made.data.space);
  for (const guest of guests) assert.equal((await call('/api/apex/spaces/join', { token: guest, body: { code: space.code } })).status, 200);
  return { ...space, lobby: { channel: space.channels[0].id } };
}

function connect(token, url = '/ws/apex', hello = { type: 'auth', token }) {
  const socket = new WebSocket(`${base.replace('http', 'ws')}${url}`);
  open.push(socket);
  const seen = []; const waiting = [];
  socket.on('message', (raw) => { seen.push(JSON.parse(raw)); waiting.slice().forEach((check) => check()); });
  socket.on('open', () => socket.send(JSON.stringify(hello)));
  const closed = new Promise((done) => socket.once('close', (code) => done(code)));
  const waitFor = (fits, ms = 4000) => new Promise((done, fail) => {
    const check = () => { const found = seen.find(fits); if (!found) return; clearTimeout(timer); waiting.splice(waiting.indexOf(check), 1); done(found); };
    const timer = setTimeout(() => { waiting.splice(waiting.indexOf(check), 1); fail(new Error('nothing came')); }, ms);
    waiting.push(check); check();
  });
  return { socket, seen, closed, waitFor, send: (message) => socket.send(JSON.stringify(message)), ready: () => waitFor((message) => message.type === 'ready') };
}
/** Everything a connection has been told about messages and typing, as one text to look through. */
const heard = (connection) => JSON.stringify(connection.seen.filter((message) => ['message', 'edited', 'deleted', 'typing'].includes(message.type)));

test('only an account gets in: no stranger, no guest', async () => {
  const guest = (await call('/api/auth/guest', { body: { name: 'Passerby' } })).data.token;
  for (const [token, status] of [[undefined, 401], ['made-up', 401], [guest, 403]]) {
    assert.equal((await call('/api/apex/state', { token })).status, status);
    assert.equal((await call('/api/apex/messages?channel=1', { token })).status, status);
    assert.equal((await say(token, { channel: 1 }, 'hello')).status, status);
    assert.equal((await call('/api/apex/spaces', { token, body: { name: 'Mine' } })).status, status);
  }
  assert.equal(await connect(guest).closed, 4003);
  assert.equal(await connect('made-up').closed, 4001);

  const amy = await account('Amy');
  const first = await state(amy);
  assert.deepEqual(first.me, { username: 'Amy', owner: false });
  assert.deepEqual(first.spaces.map((space) => space.name), ['Unknown Halls']);
  assert.deepEqual(first.spaces[0].channels.map((channel) => channel.name), ['front-desk', 'find-a-party', 'lost-and-found']);
  assert.equal((await state(owner)).me.owner, true);

  // Somebody on APEX is not a player in the game, and the game's players hear nothing of APEX.
  const player = connect(amy, '/ws', { type: 'join', token: owner, gameSlug: 'unknown-halls' });
  await player.waitFor((message) => message.type === 'joined');
  const chat = connect(amy);
  await chat.ready();
  const front = { channel: first.spaces[0].channels[0].id };
  await said(amy, front, 'only for APEX');
  await chat.waitFor((message) => message.type === 'message');
  await pause(100);
  assert.ok(!heard(player).includes('only for APEX'));
  assert.ok(player.seen.filter((message) => message.type === 'players').every((message) => !message.players.includes('Amy')));
  const members = (await call(`/api/apex/members?space=${first.spaces[0].id}`, { token: owner })).data.members;
  assert.deepEqual(members.filter((member) => member.username === 'Amy' || member.username === 'HuNao').map((member) => [member.username, member.online, member.runs]), [['Amy', true, false], ['HuNao', false, true]]);
  chat.socket.close(); player.socket.close();
});

test('an invite code lets people into a space, and only its members read, write or hear it', async () => {
  const [ada, ben, cleo] = [await account('Ada'), await account('Ben'), await account('Cleo')];
  const space = await spaceOfOwn(ada, 'Night Shift');
  assert.equal(space.yours, true);
  assert.match(space.code, /^[A-HJ-NP-Z2-9]{8}$/);
  assert.deepEqual(space.channels.map((channel) => channel.name), ['lobby', 'plans', 'anything-else']);

  for (const token of [ben, cleo]) {
    assert.equal((await history(token, space.lobby)).status, 404);
    assert.equal((await say(token, space.lobby, 'let me in')).status, 404);
    assert.equal((await call(`/api/apex/members?space=${space.id}`, { token })).status, 404);
    assert.equal((await call('/api/apex/read', { token, body: { ...space.lobby, lastId: 1 } })).status, 404);
    assert.ok(!(await state(token)).spaces.some((one) => one.id === space.id));
  }
  assert.equal((await call('/api/apex/spaces/join', { token: ben, body: { code: 'AAAAAAAA' } })).status, 404);
  assert.equal((await call('/api/apex/spaces/join', { token: ben, body: { code: "' OR 1=1 --" } })).status, 404);
  assert.equal((await call('/api/apex/spaces/join', { token: ben, body: { code: ` ${space.code.toLowerCase()} ` } })).status, 200);

  const [inside, outside] = [connect(ben), connect(cleo)];
  await inside.ready(); await outside.ready();
  const writer = connect(ada);
  await writer.ready();
  writer.send({ type: 'typing', ...space.lobby });
  await inside.waitFor((message) => message.type === 'typing' && message.username === 'Ada');
  outside.send({ type: 'typing', ...space.lobby }); // not theirs: nothing happens
  await said(ada, space.lobby, 'the night shift starts');
  await inside.waitFor((message) => message.type === 'message' && message.message.text === 'the night shift starts');
  await pause(150);
  assert.equal(heard(outside), '[]', 'an outsider hears nothing');
  assert.ok(!inside.seen.some((message) => message.type === 'typing' && message.username === 'Cleo'));
  assert.equal((await history(ben, space.lobby)).data.messages.length, 1);
  for (const one of [inside, outside, writer]) one.socket.close();
});

test('channels are the maker\'s to add and remove, spaces to leave and remove, and nobody makes more than five', async () => {
  const [may, noa] = [await account('May'), await account('Noa')];
  const space = await spaceOfOwn(may, 'Library', noa);
  const add = (token, name, id = space.id) => call('/api/apex/channels', { token, body: { space: id, name } });
  const drop = (token, channel) => call('/api/apex/channels/delete', { token, body: { channel } });

  assert.equal((await add(noa, 'mine')).status, 403);
  const added = await add(may, '  Raid Plans!  ');
  assert.equal(added.status, 201);
  assert.equal((await state(noa)).spaces.find((one) => one.id === space.id).channels.at(-1).name, 'raid-plans');
  assert.equal((await add(may, 'raid plans')).status, 409);
  assert.equal((await add(may, '!!!')).status, 400);
  assert.equal((await drop(noa, added.data.channel)).status, 403);
  for (const channel of [added.data.channel, ...space.channels.slice(1).map((one) => one.id)]) assert.equal((await drop(may, channel)).status, 200);
  assert.equal((await drop(may, space.channels[0].id)).status, 409, 'one channel stays');

  const halls = await house(noa);
  assert.equal((await add(noa, 'mine', halls.id)).status, 403);
  assert.equal((await drop(noa, halls.channels[0].id)).status, 403);
  const extra = await add(owner, 'news', halls.id);
  assert.equal(extra.status, 201, 'the Owner looks after Unknown Halls');
  assert.equal((await drop(owner, extra.data.channel)).status, 200);

  const act = (token, what, id) => call(`/api/apex/spaces/${what}`, { token, body: { space: id } });
  assert.equal((await act(noa, 'delete', space.id)).status, 403);
  assert.equal((await act(may, 'leave', space.id)).status, 400);
  assert.equal((await act(noa, 'leave', halls.id)).status, 400);
  assert.equal((await act(owner, 'delete', halls.id)).status, 400);
  assert.equal((await act(noa, 'leave', space.id)).status, 200);
  assert.equal((await history(noa, space.lobby)).status, 404, 'gone is gone');
  assert.equal((await act(may, 'delete', space.id)).status, 200);
  assert.equal((await history(may, space.lobby)).status, 404);

  // Not the house's name in wide letters or with dots, and no name that cannot be seen.
  for (const name of ['Unknown Halls', 'unknown-halls', 'Ｕｎｋｎｏｗｎ Ｈａｌｌｓ', 'A.P.E.X', '\u3164\u3164', 'a\u200D']) {
    assert.equal((await call('/api/apex/spaces', { token: noa, body: { name } })).status, 400, name);
  }
  for (const name of ['\u3164', '\u115F\u1160']) assert.equal((await add(owner, name, halls.id)).status, 400);
  for (let i = 1; i <= 5; i++) assert.equal((await call('/api/apex/spaces', { token: noa, body: { name: `Room ${i}` } })).status, 201);
  assert.equal((await call('/api/apex/spaces', { token: noa, body: { name: 'Room 6' } })).status, 409);
});

test('a message has at most 500 letters, nobody floods, and codes cannot be tried one after another', async () => {
  const otto = await account('Otto');
  const front = { channel: (await house(otto)).channels[0].id };
  for (const text of ['', '   \n  ', '\u200B\u202E', 'a'.repeat(501), 7, null]) assert.equal((await say(otto, front, text)).status, 400, String(text).slice(0, 20));
  // Nothing that only looks empty, and no tower of lines that pushes everybody else away.
  for (const text of ['\u3164', '\u200D\u200D', '\uFE0F', '\u2800', 'a\n \n'.repeat(12)]) assert.equal((await say(otto, front, text)).status, 400, JSON.stringify(text).slice(0, 20));
  assert.equal((await call('/api/apex/messages', { token: otto, body: 'not json' })).status, 400);
  assert.equal((await call('/api/apex/messages', { token: otto, body: { ...front, text: 'x'.repeat(20_000) } })).status, 413);
  assert.equal((await say(otto, { channel: '1' }, 'hello')).status, 404);
  assert.equal((await say(otto, { ...front, with: 'HuNao' }, 'hello')).status, 400);

  assert.equal((await said(otto, front, 'a'.repeat(500))).text.length, 500);
  assert.equal((await said(otto, front, 'look at http://example.test/x')).text, 'look at [link removed]');
  const markup = '<img src=x onerror=alert(1)>';
  assert.equal((await said(otto, front, markup)).text, markup, 'kept as the words they are; the page never reads them as HTML');
  assert.equal((await said(otto, front, 'turn\u202Eed round')).text, 'turned round');
  await said(otto, front, 'five');
  assert.equal((await say(otto, front, 'six')).status, 429);
  assert.equal((await history(otto, front)).data.messages.filter((message) => message.username === 'Otto').length, 5);

  const tries = [];
  for (let i = 0; i < 10; i++) tries.push((await call('/api/apex/spaces/join', { token: otto, body: { code: 'ZZZZZZZZ' } })).status);
  assert.deepEqual(tries, [404, 404, 404, 404, 404, 404, 404, 404, 429, 429]);
});

test('a direct message is only ever seen by its two people, the Owner included', async () => {
  const [pia, quin, rex] = [await account('Pia'), await account('Quin'), await account('Rex')];
  const [to, third, boss] = [connect(quin), connect(rex), connect(owner)];
  await to.ready(); await third.ready(); await boss.ready();
  const secret = 'the key is under the mat';
  const message = await said(pia, { with: 'quin' }, secret);
  const arrived = await to.waitFor((one) => one.type === 'message');
  assert.equal(arrived.with, 'Pia');
  await pause(150);
  assert.equal(heard(third), '[]');
  assert.equal(heard(boss), '[]');

  for (const token of [rex, owner]) {
    for (const name of ['Pia', 'Quin']) assert.deepEqual((await history(token, { with: name })).data.messages, [], 'that is their own talk with them, not the others\'');
    assert.ok(!JSON.stringify(await state(token)).includes(secret));
    assert.equal((await call('/api/apex/messages/delete', { token, body: { id: message.id } })).status, 404);
    assert.equal((await call('/api/apex/messages/edit', { token, body: { id: message.id, text: 'mine now' } })).status, 404);
    assert.equal((await call('/api/apex/messages/report', { token, body: { id: message.id, reason: 'curious' } })).status, 404);
  }
  assert.equal((await say(pia, { with: 'Pia' }, 'to myself')).status, 404);
  assert.equal((await say(pia, { with: 'Nobody' }, 'hello?')).status, 404);
  assert.equal((await state(quin)).talks.find((talk) => talk.with === 'Pia').unread, 1);
  assert.equal((await call('/api/apex/read', { token: quin, body: { with: 'Pia', lastId: message.id } })).status, 200);
  assert.equal((await state(quin)).talks[0].unread, 0);
  assert.equal((await call('/api/apex/messages/delete', { token: quin, body: { id: message.id } })).status, 403, 'only its writer');

  // Reported, the Owner learns who and why, and still not the words.
  const report = (token) => call('/api/apex/messages/report', { token, body: { id: message.id, reason: 'not nice' } });
  assert.equal((await report(pia)).status, 400);
  assert.equal((await report(quin)).status, 201);
  assert.equal((await report(quin)).status, 409);
  const book = (await call('/api/admin/chat/reports', { token: owner })).data.reports;
  assert.equal(book.filter((one) => one.messageAuthor === 'Pia' && one.reporter === 'Quin' && one.scope === 'apex').length, 1);
  assert.ok(!JSON.stringify(book).includes(secret));
  assert.ok(!JSON.stringify((await call('/api/chat/history?game=unknown-halls', { token: owner })).data).includes(secret));
  for (const one of [to, third, boss]) one.socket.close();
});

test('you edit and delete your own; the maker and the site\'s Owner remove any message of a space; a name gives no rights', async () => {
  const [sam, tess, uma] = [await account('Sam'), await account('Tess'), await account('Owner')];
  const space = await spaceOfOwn(sam, 'Attic', tess, uma);
  const listener = connect(uma);
  await listener.ready();
  const edit = (token, id, text = 'changed') => call('/api/apex/messages/edit', { token, body: { id, text } });
  const remove = (token, id) => call('/api/apex/messages/delete', { token, body: { id } });

  const first = await said(tess, space.lobby, 'one');
  assert.equal((await edit(uma, first.id)).status, 403);
  assert.equal((await remove(uma, first.id)).status, 403, 'calling yourself Owner makes nobody one');
  assert.equal((await edit(sam, first.id)).status, 403, 'not even the maker changes your words');
  assert.equal((await edit(tess, first.id, '')).status, 400);
  assert.equal((await edit(tess, first.id, 'a'.repeat(501))).status, 400);
  const changed = await edit(tess, first.id, 'one, better');
  assert.equal(changed.status, 200);
  assert.ok(changed.data.message.editedAt);
  await listener.waitFor((message) => message.type === 'edited' && message.message.text === 'one, better');
  assert.equal((await remove(sam, first.id)).status, 200, 'the maker');
  await listener.waitFor((message) => message.type === 'deleted' && message.id === first.id);

  const second = await said(tess, space.lobby, 'two');
  assert.equal((await remove(owner, second.id)).status, 200, 'the Owner of the site, also from outside');
  const third = await said(tess, space.lobby, 'three');
  assert.equal((await remove(tess, third.id)).status, 200, 'your own');
  assert.equal((await remove(tess, third.id)).status, 404);
  assert.deepEqual((await history(sam, space.lobby)).data.messages, []);

  const stranger = await account('Vic');
  const fourth = await said(tess, space.lobby, 'four');
  assert.equal((await remove(stranger, fourth.id)).status, 404);
  assert.equal((await call('/api/apex/messages/report', { token: stranger, body: { id: fourth.id, reason: 'x' } })).status, 404);
  assert.equal((await call('/api/apex/messages/report', { token: uma, body: { id: fourth.id, reason: 'rude' } })).status, 201);
  assert.equal((await remove(tess, fourth.id)).status, 200);
  const book = (await call('/api/admin/chat/reports', { token: owner })).data.reports;
  assert.ok(book.some((one) => one.messageText === 'four' && one.messageAuthor === 'Tess'), 'the report keeps what was said');
  listener.socket.close();
});

test('blocking hides somebody, live and afterwards, and closes direct messages both ways', async () => {
  const [wen, xan] = [await account('Wen'), await account('Xan')];
  const front = { channel: (await house(wen)).channels[1].id };
  await said(xan, front, 'before the quarrel');
  const whisper = await said(xan, { with: 'Wen' }, 'friends for ever');
  assert.equal((await call('/api/chat/block', { token: wen, body: { username: 'Xan' } })).status, 201);
  // Nothing new gets through by rewriting something old, from either side.
  assert.equal((await call('/api/apex/messages/edit', { token: xan, body: { id: whisper.id, text: 'something nasty' } })).status, 403);
  const [mine, theirs] = [connect(wen), connect(xan)];
  await mine.ready(); await theirs.ready();
  theirs.send({ type: 'typing', ...front });
  const message = await said(xan, front, 'after the quarrel');
  await theirs.waitFor((one) => one.type === 'message');
  await pause(150);
  assert.equal(heard(mine), '[]');
  assert.ok(!(await history(wen, front)).data.messages.some((one) => one.username === 'Xan'));
  assert.equal((await say(xan, { with: 'Wen' }, 'psst')).status, 403);
  assert.equal((await say(wen, { with: 'Xan' }, 'psst')).status, 403);
  assert.deepEqual((await state(wen)).blocked, ['Xan']);
  assert.equal((await call('/api/chat/unblock', { token: wen, body: { username: 'Xan' } })).status, 200);
  assert.ok((await history(wen, front)).data.messages.some((one) => one.id === message.id));
  assert.deepEqual((await history(wen, { with: 'Xan' })).data.messages.map((one) => one.text), ['friends for ever']);
  mine.socket.close(); theirs.socket.close();
});

test('one account cannot come and go without end, because everybody is told each time', async () => {
  const hal = await account('Hal');
  const codes = [];
  for (let i = 0; i < 32; i++) {
    const one = connect(hal);
    await Promise.race([one.ready(), one.closed]);
    one.socket.close();
    codes.push(await one.closed);
  }
  assert.equal(codes.filter((code) => code === 1013).length, 2, 'thirty in a minute, then wait');
});

test('unread marks count what is new to you, and older messages come page by page', async () => {
  const [yan, zed] = [await account('Yan'), await account('Zed')];
  const space = await spaceOfOwn(yan, 'Cellar');
  await said(yan, space.lobby, 'written before Zed came');
  assert.equal((await call('/api/apex/spaces/join', { token: zed, body: { code: space.code } })).status, 200);
  const unread = async (token) => (await state(token)).spaces.find((one) => one.id === space.id).channels[0].unread;
  assert.equal(await unread(zed), 0);
  await said(yan, space.lobby, 'new');
  const last = await said(yan, space.lobby, 'newer');
  assert.equal(await unread(zed), 2);
  assert.equal(await unread(yan), 0);
  await call('/api/apex/read', { token: zed, body: { ...space.lobby, lastId: last.id + 1000 } });
  assert.equal(await unread(zed), 0);
  await said(yan, space.lobby, 'after reading'); // a mark far ahead must not swallow what comes later
  assert.equal(await unread(zed), 1);

  const database = new DatabaseSync(databaseFile);
  const insert = database.prepare('INSERT INTO apex_messages (channel_id, username, text, created_at) VALUES (?, ?, ?, ?)');
  for (let i = 0; i < 45; i++) insert.run(space.lobby.channel, 'Yan', `line ${i}`, Date.now());
  database.close();
  const newest = (await history(zed, space.lobby)).data;
  assert.equal(newest.messages.length, 40);
  assert.equal(newest.more, true);
  assert.equal(newest.messages.at(-1).text, 'line 44');
  const older = (await history(zed, { ...space.lobby, before: newest.messages[0].id })).data;
  assert.equal(older.messages.length, 9);
  assert.equal(older.more, false);
  assert.equal(older.messages[0].text, 'written before Zed came');
});

test('signing out ends the live connection before anything more is told on it', async () => {
  const [kai, lou] = [await account('Kai'), await account('Lou')];
  const listening = connect(kai);
  await listening.ready();
  assert.equal((await call('/api/auth/logout', { token: kai, method: 'POST' })).status, 200);
  await said(lou, { with: 'Kai' }, 'are you still there');
  assert.equal(await listening.closed, 4001);
  assert.ok(!heard(listening).includes('are you still there'));
  assert.equal((await call('/api/apex/state', { token: kai })).status, 401);
});

test('the page puts what people wrote into it as text only, and keeps nothing but the session token', async () => {
  const script = await readFile(path.join(root, 'public', 'apex.js'), 'utf8');
  assert.doesNotMatch(script, /innerHTML|outerHTML|insertAdjacentHTML|document\.write|\beval\(|new Function/);
  assert.deepEqual([...script.matchAll(/\b(tab|device)\.set\((\w+), ([^)]*\)?)\);/g)].map((found) => found.slice(1, 3).join(' ')), ['device SETTINGS_KEY', 'tab TOKEN_KEY']);
});
