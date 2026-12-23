import assert from 'node:assert/strict';
import { once } from 'node:events';
import { randomBytes } from 'node:crypto';
import { mkdtemp, rm } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { spawn } from 'node:child_process';
import { DatabaseSync } from 'node:sqlite';
import { createConnection, createServer } from 'node:net';
import test, { after, before } from 'node:test';
import WebSocket from 'ws';
import { BUILD } from '../src/world/floors.js';

const ownerPassword = randomBytes(32).toString('base64url');
const alicePassword = randomBytes(24).toString('base64url');
const bobPassword = randomBytes(24).toString('base64url');
const charliePassword = randomBytes(24).toString('base64url');
let baseUrl;
let websocketUrl;
let tempDirectory;
let serverProcess;
let serverEnv;
let serverStderr = '';

async function unusedPort() {
  const probe = createServer();
  probe.listen(0, '127.0.0.1');
  await once(probe, 'listening');
  const { port } = probe.address();
  await new Promise((resolve, reject) => probe.close((error) => error ? reject(error) : resolve()));
  return port;
}

async function startServer() {
  const port = await unusedPort();
  baseUrl = `http://127.0.0.1:${port}`;
  websocketUrl = `ws://127.0.0.1:${port}/ws`;
  serverEnv = {
    ...process.env,
    SERVER_HOST: '127.0.0.1',
    SERVER_PORT: String(port),
    DATABASE_PATH: join(tempDirectory, 'platform.sqlite'),
    OWNER_USERNAME: 'HuNao',
    OWNER_PASSWORD: ownerPassword,
  };
  serverProcess = spawn(process.execPath, ['server/index.js'], { cwd: process.cwd(), env: serverEnv, stdio: ['ignore', 'ignore', 'pipe'] });
  serverStderr = '';
  serverProcess.stderr.on('data', (chunk) => { serverStderr += chunk.toString(); });
  for (let attempt = 0; attempt < 80; attempt += 1) {
    if (serverProcess.exitCode !== null) throw new Error(`API server exited during startup: ${serverStderr}`);
    try {
      const response = await fetch(`${baseUrl}/api/health`);
      if (response.ok) return;
    } catch { /* Wait for the listener to become ready. */ }
    await new Promise((resolve) => setTimeout(resolve, 100));
  }
  throw new Error(`API server did not start: ${serverStderr}`);
}

async function stopServer() {
  if (!serverProcess || serverProcess.exitCode !== null) return;
  const processToStop = serverProcess;
  processToStop.kill('SIGTERM');
  await once(processToStop, 'exit');
  serverProcess = null;
}

async function api(path, { token, method = 'GET', body } = {}) {
  try {
    const response = await fetch(`${baseUrl}${path}`, {
      method,
      headers: {
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
        ...(body === undefined ? {} : { 'Content-Type': 'application/json' }),
      },
      ...(body === undefined ? {} : { body: JSON.stringify(body) }),
    });
    return { status: response.status, data: await response.json() };
  } catch (error) {
    throw new Error(`${method} ${path} failed: ${error.message}\n${serverStderr}`, { cause: error });
  }
}

function connectPlayer(token, gameSlug, more = {}) {
  const socket = new WebSocket(websocketUrl);
  const messages = [];
  const waiters = [];
  socket.on('message', (raw) => {
    const message = JSON.parse(raw.toString());
    messages.push(message);
    for (const waiter of [...waiters]) {
      if (waiter.predicate(message)) {
        waiters.splice(waiters.indexOf(waiter), 1);
        clearTimeout(waiter.timer);
        waiter.resolve(message);
      }
    }
  });
  const waitFor = (predicate, timeout = 3000) => {
    const existing = messages.find(predicate);
    if (existing) return Promise.resolve(existing);
    return new Promise((resolve, reject) => {
      const waiter = {
        predicate,
        resolve,
        timer: setTimeout(() => {
          waiters.splice(waiters.indexOf(waiter), 1);
          reject(new Error('Timed out waiting for a WebSocket message.'));
        }, timeout),
      };
      waiters.push(waiter);
    });
  };
  const connected = new Promise((resolve, reject) => {
    socket.once('open', () => {
      socket.send(JSON.stringify({ type: 'join', token, gameSlug, build: BUILD, ...more }));
      waitFor((message) => message.type === 'joined').then(resolve, reject);
    });
    socket.once('error', reject);
  });
  return { socket, waitFor, connected };
}

/** The server has to get on with the database of an earlier version, so all these tests begin with two rows of one. */
function writeOldDatabase() {
  const old = new DatabaseSync(join(tempDirectory, 'platform.sqlite'));
  old.exec(`
    CREATE TABLE games (id INTEGER PRIMARY KEY AUTOINCREMENT, slug TEXT NOT NULL UNIQUE, title TEXT NOT NULL, description TEXT NOT NULL DEFAULT '', creator_username TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'draft',
      scene_json TEXT NOT NULL DEFAULT '{}', thumbnail TEXT NOT NULL DEFAULT 'hotel', version TEXT NOT NULL DEFAULT '1.0.0', visits INTEGER NOT NULL DEFAULT 0, created_at INTEGER NOT NULL, updated_at INTEGER NOT NULL, approved_at INTEGER, rejection_reason TEXT);
    CREATE TABLE cosmetics (id INTEGER PRIMARY KEY AUTOINCREMENT, slug TEXT NOT NULL UNIQUE, name TEXT NOT NULL, kind TEXT NOT NULL, price INTEGER NOT NULL, description TEXT NOT NULL DEFAULT '');
    INSERT INTO games (slug, title, description, creator_username, status, scene_json, version, visits, created_at, updated_at) VALUES ('unknown-halls', 'Unknown Halls', 'One hundred doors.', 'HuNao', 'published', '{"doors":100}', '1.0.2.4', 12, 1, 1);
    INSERT INTO cosmetics (slug, name, kind, price, description) VALUES ('guiding-star', 'Old name', 'badge', 500, 'Old words.');
  `);
  old.close();
}

before(async () => {
  tempDirectory = await mkdtemp(join(tmpdir(), 'unknown-halls-test-'));
  writeOldDatabase();
  await startServer();
});

after(async () => {
  await stopServer();
  if (tempDirectory) await rm(tempDirectory, { recursive: true, force: true });
});

test('auth, ownership, approval, visits, friends, scene safety, chat, and moderation work end to end', async () => {
  const ownerLogin = await api('/api/auth/login', { method: 'POST', body: { username: 'HuNao', password: ownerPassword } });
  assert.equal(ownerLogin.status, 200);
  assert.equal(ownerLogin.data.role, 'owner');
  const ownerToken = ownerLogin.data.token;

  const aliceRegister = await api('/api/auth/register', { method: 'POST', body: { username: 'Alice', password: alicePassword } });
  const bobRegister = await api('/api/auth/register', { method: 'POST', body: { username: 'Bob', password: bobPassword } });
  const charlieRegister = await api('/api/auth/register', { method: 'POST', body: { username: 'Charlie', password: charliePassword } });
  assert.equal(aliceRegister.status, 201);
  assert.equal(bobRegister.status, 201);
  assert.equal(charlieRegister.status, 201);
  const alice = aliceRegister.data.token;
  const bob = bobRegister.data.token;
  const charlie = charlieRegister.data.token;

  assert.equal((await api('/api/games', { method: 'POST', body: { title: 'No auth' } })).status, 401);
  const invalidScene = await api('/api/games', {
    token: alice,
    method: 'POST',
    body: { title: 'Invalid scene', slug: 'invalid-scene', scene: { template: 'corridor', scripts: ['run()'] } },
  });
  assert.equal(invalidScene.status, 400);
  const invalidMaterial = await api('/api/games', {
    token: alice,
    method: 'POST',
    body: { title: 'Invalid material', slug: 'invalid-material', scene: { template: 'corridor', meshes: [{ material: 'external-url' }] } },
  });
  assert.equal(invalidMaterial.status, 400);
  const invalidBlueprint = await api('/api/games', {
    token: alice,
    method: 'POST',
    body: {
      title: 'Invalid blueprint',
      slug: 'invalid-blueprint',
      scene: { template: 'corridor', blueprint: { version: 1, nodes: [{ id: 'bad', type: 'run-script' }], edges: [] } },
    },
  });
  assert.equal(invalidBlueprint.status, 400);
  const validBlueprint = await api('/api/games', {
    token: alice,
    method: 'POST',
    body: {
      title: 'Event Graph',
      slug: 'event-graph',
      scene: {
        template: 'corridor',
        doors: [{ id: 'door-main', locked: true }],
        blueprint: {
          version: 1,
          nodes: [
            { id: 'start', type: 'event-interact' },
            { id: 'locked', type: 'condition-door-locked', properties: { targetId: 'door-main' } },
            { id: 'branch', type: 'branch' },
            { id: 'message', type: 'action-show-message', properties: { value: 'Locked!' } },
          ],
          edges: [
            { from: { nodeId: 'start', pin: 'exec' }, to: { nodeId: 'branch', pin: 'exec' } },
            { from: { nodeId: 'locked', pin: 'value' }, to: { nodeId: 'branch', pin: 'condition' } },
            { from: { nodeId: 'branch', pin: 'true' }, to: { nodeId: 'message', pin: 'exec' } },
          ],
        },
      },
    },
  });
  assert.equal(validBlueprint.status, 201);
  const savedBlueprint = await api('/api/me/games/event-graph', { token: alice });
  assert.equal(savedBlueprint.data.game.scene.blueprint.nodes.length, 4);
  assert.equal(savedBlueprint.data.game.scene.doors[0].id, 'door-main');

  const created = await api('/api/games', {
    token: alice,
    method: 'POST',
    body: {
      title: 'Brass Passage',
      slug: 'brass-passage',
      description: 'An original corridor exploration.',
      scene: {
        template: 'corridor',
        rooms: [{ x: 0, y: 0, z: 0, width: 14, height: 4, depth: 20, material: 'wood' }],
        meshes: [{ x: 1, y: 0, z: 2, width: 1, height: 2, depth: 1, material: 'brass' }],
        lights: [{ x: 0, y: 3, z: 0, color: '#ffc76b', intensity: 1, distance: 18 }],
        spawns: [{ x: 0, y: 0, z: 6 }],
        doors: [],
        triggers: [],
        rules: [],
        multiplayer: true,
        maxPlayers: 4,
      },
    },
  });
  assert.equal(created.status, 201);
  assert.equal(created.data.game.status, 'draft');
  assert.equal((await api('/api/games?sort=newest')).data.games.some((game) => game.slug === 'brass-passage'), false);
  assert.equal((await api('/api/me/games/brass-passage', { token: bob })).status, 404);
  assert.equal((await api('/api/games/brass-passage', { token: bob, method: 'PATCH', body: { title: 'Hijack' } })).status, 404);
  assert.equal((await api('/api/admin/games/pending', { token: alice })).status, 403);

  const submit = await api('/api/games/brass-passage/submit', { token: alice, method: 'POST' });
  assert.equal(submit.status, 200);
  const preview = await api('/api/admin/games/brass-passage/preview', { token: ownerToken });
  assert.equal(preview.status, 200);
  assert.equal(preview.data.game.scene.meshes.length, 1);
  const approval = await api('/api/admin/games/brass-passage/approve', { token: ownerToken, method: 'POST', body: { note: 'Original scene approved.' } });
  assert.equal(approval.status, 200);
  assert.equal(approval.data.status, 'published');
  assert.equal((await api('/api/games/brass-passage/versions')).data.versions.length, 1);
  assert.equal((await api('/api/admin/games/brass-passage/approve', { token: ownerToken, method: 'POST' })).status, 409);

  const firstVisit = await api('/api/games/brass-passage/visit', { token: alice, method: 'POST' });
  const secondVisit = await api('/api/games/brass-passage/visit', { token: alice, method: 'POST' });
  assert.equal(firstVisit.data.counted, true);
  assert.equal(secondVisit.data.counted, false);
  assert.equal(secondVisit.data.visits, 1);
  assert.equal(secondVisit.data.coins, 255);

  assert.equal((await api('/api/friends/request', { token: alice, method: 'POST', body: { username: 'bOB' } })).status, 201);
  assert.equal((await api('/api/friends/request', { token: bob, method: 'POST', body: { username: 'Alice' } })).data.status, 'accepted');
  assert.equal((await api('/api/friends', { token: alice })).data.friends[0].username, 'Bob');
  assert.equal((await api('/api/friends/request', { token: alice, method: 'POST', body: { username: 'Bob' } })).status, 409);
  const malformedFriendRequest = await fetch(`${baseUrl}/api/friends/request`, {
    method: 'POST',
    headers: { Authorization: `Bearer ${alice}`, 'Content-Type': 'application/json' },
    body: '{invalid',
  });
  assert.equal(malformedFriendRequest.status, 400);
  assert.equal((await api('/api/friends/request', { token: charlie, method: 'POST', body: { username: 'Alice' } })).status, 201);
  assert.equal((await api('/api/friends/Charlie/decline', { token: alice, method: 'POST' })).data.status, 'declined');
  assert.equal((await api('/api/friends/request', { token: charlie, method: 'POST', body: { username: 'Alice' } })).status, 201);
  assert.equal((await api('/api/friends/Charlie/accept', { token: alice, method: 'POST' })).data.status, 'accepted');

  const aliceSocket = connectPlayer(alice, 'brass-passage');
  const bobSocket = connectPlayer(bob, 'brass-passage');
  try {
    await Promise.all([aliceSocket.connected, bobSocket.connected]);
    const onlineFriends = await api('/api/friends', { token: alice });
    assert.equal(onlineFriends.data.friends[0].online, true);
    assert.equal(onlineFriends.data.friends[0].gameSlug, 'brass-passage');

    bobSocket.socket.send(JSON.stringify({ type: 'game_typing', isTyping: true, username: 'Alice' }));
    const typingStarted = await aliceSocket.waitFor((message) => message.type === 'game_typing' && message.isTyping);
    assert.equal(typingStarted.username, 'Bob');
    assert.equal(typingStarted.gameSlug, 'brass-passage');
    bobSocket.socket.send(JSON.stringify({ type: 'game_typing', isTyping: false }));
    await aliceSocket.waitFor((message) => message.type === 'game_typing' && !message.isTyping);

    bobSocket.socket.send(JSON.stringify({ type: 'game_chat', text: 'You are a whore https://example.com' }));
    const filteredMessage = await aliceSocket.waitFor((message) => message.type === 'game_chat');
    assert.match(filteredMessage.text, /\*{5}/);
    assert.doesNotMatch(filteredMessage.text, /https?:/);
    assert.equal((await api('/api/chat/history?game=brass-passage', { token: alice })).data.messages.length, 1);
    assert.equal((await api('/api/chat/report', { token: alice, method: 'POST', body: { messageId: filteredMessage.messageId, reason: 'Inappropriate chat.' } })).status, 201);
    assert.equal((await api('/api/chat/report', { token: alice, method: 'POST', body: { messageId: filteredMessage.messageId, reason: 'Duplicate report.' } })).status, 409);
    assert.equal((await api('/api/admin/chat/reports', { token: ownerToken })).data.reports[0].messageAuthor, 'Bob');
    assert.equal((await api(`/api/admin/chat/reports/${(await api('/api/admin/chat/reports', { token: ownerToken })).data.reports[0].id}/review`, { token: ownerToken, method: 'POST', body: { decision: 'warn', note: 'Keep chat respectful.' } })).status, 200);
    assert.equal((await api('/api/admin/moderation/actions', { token: ownerToken })).data.actions[0].action, 'chat_warn');

    bobSocket.socket.send(JSON.stringify({ type: 'scene_player_state', x: 2, y: 0, z: -4, yaw: 1 }));
    const presence = await aliceSocket.waitFor((message) => message.type === 'game_players' && message.players.some((player) => player.username === 'Bob' && player.x === 2));
    assert.equal(presence.players.length, 2);

    assert.equal((await api('/api/chat/block', { token: alice, method: 'POST', body: { username: 'Bob' } })).status, 201);
    assert.equal((await api('/api/chat/history?game=brass-passage', { token: alice })).data.messages.length, 0);

    assert.equal((await api('/api/shop/purchase', { token: alice, method: 'POST', body: { slug: 'brass-lantern' } })).status, 201);
    assert.equal((await api('/api/shop/purchase', { token: alice, method: 'POST', body: { slug: 'brass-lantern' } })).status, 409);
    assert.equal((await api('/api/shop/equip', { token: alice, method: 'POST', body: { slug: 'brass-lantern' } })).status, 200);
    assert.equal((await api('/api/inventory', { token: alice })).data.items[0].equipped, 1);
  } finally {
    aliceSocket.socket.close();
    bobSocket.socket.close();
  }

  await stopServer();
  await startServer();
  assert.equal((await api('/api/games/brass-passage')).status, 200);
  const restoredOwner = await api('/api/auth/login', { method: 'POST', body: { username: 'HuNao', password: ownerPassword } });
  assert.equal(restoredOwner.status, 200);
  assert.equal((await api('/api/admin/check', { token: restoredOwner.data.token })).status, 200);
});

test('signing out ends that login and leaves the others alone', async () => {
  const credentials = { username: 'Leaver', password: randomBytes(16).toString('hex') };
  const first = (await api('/api/auth/register', { method: 'POST', body: credentials })).data.token;
  const second = (await api('/api/auth/login', { method: 'POST', body: credentials })).data.token;
  assert.equal((await api('/api/chat/blocks', { token: first })).status, 200);
  assert.equal((await api('/api/auth/logout', { token: first, method: 'POST' })).status, 200);
  assert.equal((await api('/api/chat/blocks', { token: first })).status, 401);
  assert.equal((await api('/api/chat/blocks', { token: second })).status, 200);
});

test('a party can start, share a run, and hand over the lead without trusting its members', async () => {
  const join = async (username) => {
    const { data, status } = await api('/api/auth/register', { method: 'POST', body: { username, password: randomBytes(16).toString('hex') } });
    assert.equal(status, 201);
    const player = connectPlayer(data.token, 'unknown-halls');
    await player.connected;
    player.send = (message) => player.socket.send(JSON.stringify(message));
    player.coop = (type) => player.waitFor((message) => message.type === 'coop' && message.data.type === type);
    return player;
  };
  const leader = await join('Lead');
  const mate = await join('Mate');
  const late = await join('Late');

  leader.send({ type: 'create_party', name: 'Night shift', visibility: 'private' });
  const { code } = await leader.waitFor((message) => message.type === 'party');
  mate.send({ type: 'join_party', code });
  await leader.waitFor((message) => message.type === 'party' && message.members.length === 2);

  leader.send({ type: 'start_party' });
  const [a, b] = await Promise.all([leader, mate].map((player) => player.waitFor((message) => message.type === 'party_started')));
  assert.equal(a.runSeed, b.runSeed, 'everyone gets the same hotel');

  // A member cannot spawn monsters or move the party, and cannot pretend to be someone else.
  mate.send({ type: 'coop', data: { type: 'spawnEntity', entityType: 'rush' } });
  mate.send({ type: 'coop', data: { type: 'warp', room: 84 } });
  mate.send({ type: 'coop', data: { type: 'state', id: 'Lead', name: 'Lead', x: 1, y: 1.7, z: -4 } });
  const state = await leader.coop('state');
  assert.deepEqual([state.from, state.data.id, state.data.name, state.data.x], ['Mate', 'Mate', 'Mate', 1]);
  await assert.rejects(leader.waitFor((message) => message.type === 'coop' && ['spawnEntity', 'warp'].includes(message.data.type), 200));

  leader.send({ type: 'coop', data: { type: 'spawnEntity', entityType: 'rush' } });
  assert.equal((await mate.coop('spawnEntity')).data.entityType, 'rush');

  // Joining late: the greeting reaches the leader, and the answer goes to the newcomer alone.
  late.send({ type: 'join_party', code });
  assert.equal((await late.waitFor((message) => message.type === 'party')).started, true);
  late.send({ type: 'coop', data: { type: 'hello' } });
  assert.equal((await leader.coop('hello')).from, 'Late');
  leader.send({ type: 'coop', to: 'Late', data: { type: 'welcome', currentRoomNum: 7 } });
  assert.equal((await late.coop('welcome')).data.currentRoomNum, 7);
  await assert.rejects(mate.waitFor((message) => message.type === 'coop' && message.data.type === 'welcome', 200));

  // A whisper reaches one teammate only. The server says that it is one, not the message.
  const said = (text) => (message) => message.type === 'coop' && message.data.type === 'chat' && message.data.text === text;
  mate.send({ type: 'coop', to: 'Lead', data: { type: 'chat', text: 'between us' } });
  assert.equal((await leader.waitFor(said('between us'))).data.whisper, true);
  await assert.rejects(late.waitFor(said('between us'), 200));
  leader.send({ type: 'coop', data: { type: 'chat', text: 'for everybody', whisper: true } });
  assert.equal((await late.waitFor(said('for everybody'))).data.whisper, false);

  // Pressing Back sends `leave`; the party must not be left with an absent leader.
  leader.send({ type: 'leave', username: 'Lead' });
  leader.socket.close();
  const handover = await mate.waitFor((message) => message.type === 'party' && message.leader !== 'Lead');
  assert.equal(handover.leader, 'Mate');
  assert.deepEqual(handover.members.sort(), ['Late', 'Mate']);

  mate.socket.close();
  late.socket.close();
});

test('the Owner role is given by the main owner only, and the server decides what an Owner may do in a party', async () => {
  const join = async (username, token) => {
    const player = connectPlayer(token, 'unknown-halls');
    await player.connected;
    player.send = (message) => player.socket.send(JSON.stringify(message));
    player.admin = (command, args = []) => player.send({ type: 'coop', data: { type: 'admin', command, args } });
    player.role = (role) => player.waitFor((message) => message.type === 'role_updated' && message.username === username && message.role === role);
    player.refused = (text) => player.waitFor((message) => message.type === 'error' && message.message.includes(text));
    return player;
  };
  const register = async (username) => (await api('/api/auth/register', { method: 'POST', body: { username, password: randomBytes(16).toString('hex') } })).data.token;
  const owner = await join('HuNao', (await api('/api/auth/login', { method: 'POST', body: { username: 'HuNao', password: ownerPassword } })).data.token);
  const guestToken = await register('Guest');
  const guest = await join('Guest', guestToken);
  const rival = await join('Rival', await register('Rival'));

  owner.send({ type: 'create_party', name: 'Roles', visibility: 'private' });
  const { code } = await owner.waitFor((message) => message.type === 'party');
  for (const player of [guest, rival]) player.send({ type: 'join_party', code });
  await owner.waitFor((message) => message.type === 'party' && message.members.length === 3);
  owner.send({ type: 'start_party', seed: 4242 });
  assert.equal((await guest.waitFor((message) => message.type === 'party_started')).runSeed, 4242);

  // An ordinary player gets nowhere, whatever they claim to be.
  guest.admin('damage', ['50']);
  guest.send({ type: 'coop', data: { type: 'warp', room: 83, role: 'Owner', name: 'HuNao' } });
  guest.send({ type: 'promote_user', username: 'Guest', role: 'Owner' });
  await guest.refused('not allowed');
  await assert.rejects(owner.waitFor((message) => message.type === 'coop', 200));

  // The roles of earlier versions cannot be given any more.
  for (const role of ['Admin', 'Super Admin', 'Princess']) owner.send({ type: 'promote_user', username: 'Guest', role });
  await owner.refused('Choose a player and a role');
  guest.admin('heal', ['25']);
  await assert.rejects(owner.waitFor((message) => message.type === 'coop', 200));

  // An Owner may teleport and heal, but not send unknown commands.
  owner.send({ type: 'promote_user', username: 'guest', role: 'owner' });
  await guest.role('Owner');
  guest.admin('constructor');
  guest.admin('heal', ['x'.repeat(500)]);
  guest.send({ type: 'coop', data: { type: 'warp', room: 12 } });
  assert.equal((await owner.waitFor((message) => message.type === 'coop')).data.room, 12);
  guest.admin('heal', ['25']);
  const healed = await owner.waitFor((message) => message.type === 'coop' && message.data.type === 'admin');
  assert.deepEqual([healed.from, healed.data.command, healed.data.args], ['Guest', 'heal', ['25']]);
  assert.equal((await api('/api/me', { token: guestToken })).data.role, 'owner');

  // A new Owner cannot touch the main owner, or make and unmake other Owners.
  guest.send({ type: 'promote_user', username: 'HuNao', role: 'Player' });
  await guest.refused('main owner');
  guest.send({ type: 'promote_user', username: 'Rival', role: 'Owner' });
  await guest.refused('Only HuNao');

  owner.send({ type: 'promote_user', username: 'Guest', role: 'Player' });
  await guest.role('Player');
  assert.equal((await api('/api/me', { token: guestToken })).data.role, 'user');
  assert.equal((await api('/api/admin/games/pending', { token: guestToken })).status, 403);

  for (const player of [owner, guest, rival]) player.socket.close();
});
test('a leader who comes back before the old connection is noticed joins as a member, and a party has one bot', async () => {
  const token = async (username) => (await api('/api/auth/register', { method: 'POST', body: { username, password: randomBytes(16).toString('hex') } })).data.token;
  const join = async (login) => {
    const player = connectPlayer(login, 'unknown-halls');
    await player.connected;
    player.send = (message) => player.socket.send(JSON.stringify(message));
    return player;
  };
  const leaderToken = await token('Dropped');
  const old = await join(leaderToken);
  const mate = await join(await token('Stayed'));
  old.send({ type: 'create_party', name: 'Wi-Fi', visibility: 'private' });
  const { code } = await old.waitFor((message) => message.type === 'party');
  mate.send({ type: 'join_party', code });
  await old.waitFor((message) => message.type === 'party' && message.members.length === 2);
  old.send({ type: 'add_bot' });
  await old.waitFor((message) => message.type === 'party' && message.bots.length === 1);
  old.send({ type: 'add_bot' });
  await old.waitFor((message) => message.type === 'error' && message.message.includes('one bot'));
  old.send({ type: 'start_party' });
  await mate.waitFor((message) => message.type === 'party_started');

  const closed = new Promise((resolve) => old.socket.once('close', resolve));
  const back = await join(leaderToken);
  back.send({ type: 'join_party', code });
  await back.waitFor((message) => message.type === 'party_joined');
  const party = await back.waitFor((message) => message.type === 'party' && message.leader === 'Stayed' && message.members.length === 2);
  assert.deepEqual([...party.members].sort(), ['Dropped', 'Stayed']);
  await closed;
  mate.socket.close();
  back.socket.close();
});

test('names with Owner powers cannot be taken by whoever comes first, nor by look-alikes', async () => {
  const register = (username) => api('/api/auth/register', { method: 'POST', body: { username, password: alicePassword } });
  assert.equal((await register('hanako')).status, 403, 'kept for a friend');
  assert.equal((await register('  Zyro ')).status, 403);
  assert.equal((await register('hana\u212Ao')).status, 400, 'a sign that becomes a k when it is made small');
  assert.equal((await register('D\u0435s')).status, 400, 'a Cyrillic e');
  const owner = (await api('/api/auth/login', { method: 'POST', body: { username: 'HuNao', password: ownerPassword } })).data.token;
  const guest = (await register('Inviter')).data.token;
  const boss = connectPlayer(owner);
  const other = connectPlayer(guest);
  await Promise.all([boss.connected, other.connected]);
  other.socket.send(JSON.stringify({ type: 'invite_user', username: 'hanako' }));
  await other.waitFor((message) => message.type === 'error' && /Only HuNao/.test(message.message));
  assert.equal((await register('hanako')).status, 403, 'only the owner can invite');
  boss.socket.send(JSON.stringify({ type: 'invite_user', username: 'Hanako' }));
  await boss.waitFor((message) => message.type === 'error' && /can sign up/.test(message.message));
  assert.equal((await register('hanako')).status, 201);
  assert.equal((await register('zyro')).status, 403, 'an invitation is for one name');
  boss.socket.close();
  other.socket.close();
});

test('nothing that one player sends can stop the server for the others', async () => {
  const raw = () => new Promise((resolve, reject) => { const socket = new WebSocket(websocketUrl); socket.once('open', () => resolve(socket)); socket.once('error', reject); });
  const big = await raw();
  big.on('error', () => {});
  big.send('x'.repeat(40_000)); // more than a frame may hold
  await once(big, 'close');
  const { data } = await api('/api/auth/register', { method: 'POST', body: { username: 'Mallory', password: bobPassword } });
  const mallory = connectPlayer(data.token);
  await mallory.connected;
  const trap = { toString: 1, valueOf: 1 };
  for (const type of ['join_party', 'create_party', 'kick_member', 'ban_member', 'make_leader', 'promote_user', 'invite_user', 'chat', 'coop', 'set_difficulty', 'start_party', 'remove_bot']) {
    mallory.socket.send(JSON.stringify({ type, code: trap, name: trap, username: trap, role: trap, text: trap, data: trap, difficulty: trap, visibility: trap, seed: trap }));
  }
  for (const path of ['/api/games/%', '//', '/api/games/%E0%A4%A', '/api/users/%/avatar']) {
    const port = Number(new URL(baseUrl).port);
    await new Promise((resolve) => { const line = createConnection(port, '127.0.0.1', () => line.write(`GET ${path} HTTP/1.1\r\nHost: x\r\nConnection: close\r\n\r\n`)); line.on('data', () => {}); line.on('close', resolve); line.on('error', resolve); });
  }
  await new Promise((resolve) => setTimeout(resolve, 200));
  assert.equal(serverProcess.exitCode, null, `the server stopped: ${serverStderr}`);
  assert.equal((await api('/api/health')).status, 200);
  mallory.socket.close();
});

test('the leader hangs up the house rules, before the hotel is built, and only rules that exist', async () => {
  const join = async (username) => { const { data } = await api('/api/auth/register', { method: 'POST', body: { username, password: charliePassword } }); const player = connectPlayer(data.token); await player.connected; return player; };
  const [leader, guest] = [await join('Rita'), await join('Gus')];
  leader.socket.send(JSON.stringify({ type: 'create_party', name: 'Rules', visibility: 'private', difficulty: 'Hard' }));
  const party = await leader.waitFor((message) => message.type === 'party');
  assert.deepEqual(party.rules, []);
  guest.socket.send(JSON.stringify({ type: 'join_party', code: party.code }));
  await leader.waitFor((message) => message.type === 'party' && message.members.length === 2);
  guest.socket.send(JSON.stringify({ type: 'set_rules', rules: ['feather_bed'] }));
  leader.socket.send(JSON.stringify({ type: 'set_rules', rules: ['lights_out', 'bogus', 'thin_skin', { a: 1 }] }));
  const seen = await guest.waitFor((message) => message.type === 'party' && message.rules.length > 0);
  assert.deepEqual(seen.rules, ['lights_out', 'thin_skin']);
  leader.socket.send(JSON.stringify({ type: 'start_party' }));
  const started = await guest.waitFor((message) => message.type === 'party_started');
  assert.deepEqual(started.run, { difficulty: 'Hard', rules: ['lights_out', 'thin_skin'], floor: 1 });
  leader.socket.send(JSON.stringify({ type: 'set_rules', rules: [] }));
  leader.socket.send(JSON.stringify({ type: 'set_difficulty', difficulty: 'Easy' }));
  const after = await guest.waitFor((message) => message.type === 'party' && message.difficulty === 'Easy');
  assert.deepEqual(after.rules, [], 'that is for the next run');
  assert.deepEqual(after.run, { difficulty: 'Hard', rules: ['lights_out', 'thin_skin'], floor: 1 }, 'nobody changes a run that is going on');
  leader.socket.close();
  guest.socket.close();
});

test('the leader takes the party down to the Cellars, and nobody else does', async () => {
  const join = async (username) => { const { data } = await api('/api/auth/register', { method: 'POST', body: { username, password: charliePassword } }); const player = connectPlayer(data.token); await player.connected; return player; };
  const [leader, guest] = [await join('Dora'), await join('Emil')];
  leader.socket.send(JSON.stringify({ type: 'create_party', name: 'Down', visibility: 'private', difficulty: 'Normal' }));
  const party = await leader.waitFor((message) => message.type === 'party');
  assert.equal(party.floor, 1);
  guest.socket.send(JSON.stringify({ type: 'join_party', code: party.code }));
  await leader.waitFor((message) => message.type === 'party' && message.members.length === 2);
  guest.socket.send(JSON.stringify({ type: 'set_floor', floor: 2 }));
  leader.socket.send(JSON.stringify({ type: 'set_difficulty', difficulty: 'Easy' }));
  assert.equal((await guest.waitFor((message) => message.type === 'party' && message.difficulty === 'Easy')).floor, 1, 'only the leader chooses');
  leader.socket.send(JSON.stringify({ type: 'set_floor', floor: 2 }));
  await guest.waitFor((message) => message.type === 'party' && message.floor === 2);
  leader.socket.send(JSON.stringify({ type: 'start_party' }));
  const started = await guest.waitFor((message) => message.type === 'party_started');
  assert.equal(started.run.floor, 2);
  assert.ok(started.runSeed > 2 ** 32 && started.runSeed < 2 ** 33, 'the seed says which floor it is');
  leader.socket.close();
  guest.socket.close();
});

test('the Back Stairs have thirty-six doors, and a party waits until everybody has reloaded the page', async () => {
  const token = async (username) => (await api('/api/auth/register', { method: 'POST', body: { username, password: charliePassword } })).data.token;
  const join = async (login, more) => { const player = connectPlayer(login, undefined, more); await player.connected; return player; };
  const [first, second] = [await token('Stella'), await token('Otto')];
  const leader = await join(first);
  const old = await join(second, { build: 1 }); // this page is still open from before the update
  leader.socket.send(JSON.stringify({ type: 'create_party', name: 'Stairs', visibility: 'private', difficulty: 'Normal' }));
  const party = await leader.waitFor((message) => message.type === 'party');
  old.socket.send(JSON.stringify({ type: 'join_party', code: party.code }));
  assert.match((await old.waitFor((message) => message.type === 'error')).message, /Reload the page/);
  old.socket.close();
  leader.socket.send(JSON.stringify({ type: 'set_floor', floor: 3 }));
  await leader.waitFor((message) => message.type === 'party' && message.floor === 3);
  const guest = await join(second);
  guest.socket.send(JSON.stringify({ type: 'join_party', code: party.code }));
  await guest.waitFor((message) => message.type === 'party' && message.members.length === 2);
  leader.socket.send(JSON.stringify({ type: 'start_party' }));
  const started = await guest.waitFor((message) => message.type === 'party_started');
  assert.ok(started.runSeed > 2 ** 33 && started.runSeed < 3 * 2 ** 32, 'the seed says which floor it is');

  const opened = [];
  leader.socket.on('message', (raw) => { const message = JSON.parse(raw.toString()); if (message.type === 'coop' && message.data.type === 'doorOpened') opened.push(message.data.newRoomNum); });
  const say = (player, data) => player.socket.send(JSON.stringify({ type: 'coop', data }));
  say(guest, { type: 'doorOpened', newRoomNum: 38 });
  say(guest, { type: 'doorOpened', newRoomNum: 37 });
  await new Promise((resolve) => setTimeout(resolve, 200));
  assert.deepEqual(opened, [37], 'OUT is the last one');
  for (const [player, roomNum] of [[leader, 36], [guest, 37]]) say(player, { type: 'state', roomNum });
  await new Promise((resolve) => setTimeout(resolve, 150));
  say(leader, { type: 'state', roomNum: 37 });
  await new Promise((resolve) => setTimeout(resolve, 150));
  leader.socket.send(JSON.stringify({ type: 'set_difficulty', difficulty: 'Hard' }));
  assert.equal((await guest.waitFor((message) => message.type === 'party' && message.difficulty === 'Hard')).finished, true, 'everybody is out');
  leader.socket.close();
  guest.socket.close();
});

test('a database from before the hotel was rebuilt speaks of the new one, and nothing else in it changes', async () => {
  const { data } = await api('/api/games/unknown-halls');
  assert.match(JSON.stringify(data), /One night, one hundred doors, and you are not the only guest\./);
  assert.doesNotMatch(JSON.stringify(data), /eighty/i);
  const kept = new DatabaseSync(join(tempDirectory, 'platform.sqlite'), { readOnly: true });
  const game = kept.prepare("SELECT title, visits, created_at, scene_json, description FROM games WHERE slug = 'unknown-halls'").get();
  assert.deepEqual([game.title, game.visits >= 12, game.created_at, JSON.parse(game.scene_json).doors], ['Unknown Halls', true, 1, 100]);
  assert.equal(kept.prepare("SELECT description FROM game_versions WHERE game_id = (SELECT id FROM games WHERE slug = 'unknown-halls') AND version = '1.0.2.4'").get().description, game.description);
  assert.deepEqual({ ...kept.prepare("SELECT name, price, description FROM cosmetics WHERE slug = 'guiding-star'").get() }, { name: 'Lamplighter', price: 500, description: 'For whoever keeps a light burning for the others.' });
  kept.close();
});

test('doors open for a party one by one, however fast somebody cheats', async () => {
  const join = async (username) => { const { data } = await api('/api/auth/register', { method: 'POST', body: { username, password: charliePassword } }); const player = connectPlayer(data.token); await player.connected; return player; };
  const [leader, cheater] = [await join('Lea'), await join('Chris')];
  leader.socket.send(JSON.stringify({ type: 'create_party', name: 'Doors', visibility: 'private', difficulty: 'Normal' }));
  const party = await leader.waitFor((message) => message.type === 'party');
  cheater.socket.send(JSON.stringify({ type: 'join_party', code: party.code }));
  await leader.waitFor((message) => message.type === 'party' && message.members.length === 2);
  leader.socket.send(JSON.stringify({ type: 'start_party' }));
  await cheater.waitFor((message) => message.type === 'party_started');
  const opened = [];
  leader.socket.on('message', (raw) => { const message = JSON.parse(raw.toString()); if (message.type === 'coop' && message.data.type === 'doorOpened') opened.push(message.data.newRoomNum); });
  for (let door = 1; door <= 30; door++) cheater.socket.send(JSON.stringify({ type: 'coop', data: { type: 'doorOpened', newRoomNum: door } }));
  await new Promise((resolve) => setTimeout(resolve, 400));
  assert.deepEqual(opened, [1]);
  await new Promise((resolve) => setTimeout(resolve, 500));
  for (const wrong of ['3', 2.5, -1, 0, 102, null, { a: 1 }]) cheater.socket.send(JSON.stringify({ type: 'coop', data: { type: 'doorOpened', newRoomNum: wrong } })); // none of these is a door
  cheater.socket.send(JSON.stringify({ type: 'coop', data: { type: 'doorOpened', newRoomNum: 2 } }));
  await new Promise((resolve) => setTimeout(resolve, 200));
  assert.deepEqual(opened, [1, 2], 'an ordinary door later is no problem');
  leader.socket.close();
  cheater.socket.close();
});

test('a party in two places, somebody who is blocked, the speed for latecomers, and a party that is out already', async () => {
  const join = async (username, password = charliePassword, path = '/api/auth/register') => {
    const { data } = await api(path, { method: 'POST', body: { username, password } });
    const player = connectPlayer(data.token);
    await player.connected;
    player.token = data.token;
    player.send = (message) => player.socket.send(JSON.stringify(message));
    player.coop = (data) => player.send({ type: 'coop', data });
    player.party = (check) => player.waitFor((message) => message.type === 'party' && check(message));
    return player;
  };
  const owner = await join('HuNao', ownerPassword, '/api/auth/login');
  const [ann, ben] = [await join('Annika'), await join('Benno')];
  ann.send({ type: 'create_party', name: 'Apart', visibility: 'private' });
  const { code } = await ann.party(() => true);
  ben.send({ type: 'join_party', code });
  owner.send({ type: 'join_party', code });
  await ann.party((party) => party.members.length === 3);
  ann.send({ type: 'start_party' });
  await Promise.all([ann, ben, owner].map((player) => player.waitFor((message) => message.type === 'party_started')));

  // Two players open different doors in the same moment, each where they stand.
  ann.coop({ type: 'doorOpened', newRoomNum: 41 });
  ben.coop({ type: 'doorOpened', newRoomNum: 13 });
  await owner.waitFor((message) => message.type === 'coop' && message.data.newRoomNum === 41);
  await owner.waitFor((message) => message.type === 'coop' && message.data.newRoomNum === 13);

  // Whoever is blocked is not heard in the hotel either, by the one who blocked them.
  assert.equal((await api('/api/chat/block', { token: ann.token, method: 'POST', body: { username: 'Benno' } })).status < 300, true);
  ben.coop({ type: 'chat', text: 'good evening' });
  await owner.waitFor((message) => message.type === 'coop' && message.data.type === 'chat');
  await assert.rejects(ann.waitFor((message) => message.type === 'coop' && message.data.type === 'chat', 200));

  // Only somebody whose role allows it sets the speed; whoever comes later is told, and it goes with them.
  ben.coop({ type: 'admin', command: 'speed', args: ['3'] });
  owner.coop({ type: 'admin', command: 'speed', args: ['0.5'] });
  await ben.waitFor((message) => message.type === 'coop' && message.data.command === 'speed');
  const late = await join('Carlos');
  late.send({ type: 'join_party', code });
  const joined = await late.party(() => true);
  assert.deepEqual(joined.speed, { value: 0.5, from: 'HuNao' });
  assert.equal(joined.finished, false);
  owner.send({ type: 'leave_party' });
  assert.equal((await late.party((party) => party.members.length === 3)).speed, null);

  // The leader has got out: whoever joins now is told so, until the next run begins.
  ann.coop({ type: 'state', x: 0, y: 1.7, z: 0, yaw: 0, hp: 100, roomNum: 101 });
  await late.waitFor((message) => message.type === 'coop' && message.data.roomNum === 101);
  late.send({ type: 'leave_party' });
  await ann.party((party) => party.members.length === 2 && party.speed === null);
  late.send({ type: 'join_party', code });
  assert.equal((await late.party((party) => party.finished)).started, true);
  await new Promise((resolve) => setTimeout(resolve, 2600)); // two runs never start that close together
  ann.send({ type: 'start_party' });
  assert.equal((await late.party((party) => !party.finished && party.members.length === 3)).started, true);
  for (const player of [owner, ann, ben, late]) player.socket.close();
});

test('the speed of a party survives a short break of the connection, but not the loss of the role; and the new leader decides whether the run is over', async () => {
  const join = async (username, password = charliePassword, path = '/api/auth/register') => {
    const { data } = await api(path, { method: 'POST', body: { username, password } });
    const player = connectPlayer(data.token);
    await player.connected;
    player.token = data.token;
    player.send = (message) => player.socket.send(JSON.stringify(message));
    player.coop = (data) => player.send({ type: 'coop', data });
    player.party = (check) => player.waitFor((message) => message.type === 'party' && check(message));
    return player;
  };
  const owner = await join('HuNao', ownerPassword, '/api/auth/login');
  const [lena, milo] = [await join('Lena'), await join('Milo')];
  owner.send({ type: 'promote_user', username: 'Milo', role: 'Owner' });
  await owner.waitFor((message) => message.type === 'role_updated' && message.username === 'Milo');
  lena.send({ type: 'create_party', name: 'Breaks', visibility: 'private' });
  const { code } = await lena.party(() => true);
  milo.send({ type: 'join_party', code });
  await lena.party((party) => party.members.length === 2);
  lena.send({ type: 'start_party' });
  await milo.waitFor((message) => message.type === 'party_started');
  milo.coop({ type: 'admin', command: 'speed', args: ['2'] });
  await lena.waitFor((message) => message.type === 'coop' && message.data.command === 'speed');
  milo.coop({ type: 'doorOpened', newRoomNum: 1 });
  await lena.waitFor((message) => message.type === 'coop' && message.data.newRoomNum === 1);

  // Back with a new connection before the old one was given up: nothing has changed for anybody.
  const again = await join('Milo', charliePassword, '/api/auth/login');
  again.send({ type: 'join_party', code });
  assert.deepEqual((await again.party((party) => party.members.length === 2)).speed, { value: 2, from: 'Milo' });

  owner.send({ type: 'promote_user', username: 'Milo', role: 'Player' });
  assert.equal((await again.party((party) => party.speed === null)).members.length, 2); // his new connection has only heard of the changed speed so far

  // Lena is out, Milo is not. When she goes, he leads, and the run is still going on.
  lena.coop({ type: 'state', x: 0, y: 1.7, z: 0, yaw: 0, hp: 100, roomNum: 101 }); // Door 101 is the way out
  again.coop({ type: 'state', x: 0, y: 1.7, z: 0, yaw: 0, hp: 100, roomNum: 40 });
  await lena.waitFor((message) => message.type === 'coop' && message.data.roomNum === 40);
  const third = await join('Nora');
  third.send({ type: 'join_party', code });
  assert.equal((await third.party(() => true)).finished, true);
  lena.send({ type: 'leave_party' });
  assert.equal((await third.party((party) => party.leader === 'Milo')).finished, false);
  for (const player of [owner, lena, again, third]) player.socket.close();
});
