// Online parties and accounts of the one-file game, against a stand-in for the database (the database's own rules are
// checked by scripts/firebase/check-rules.mjs, and the two together by scripts/firebase/check-party.mjs).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { CloudClient, TIMES } from '../src/net/CloudClient.js';
import { VoiceCall } from '../src/net/VoiceCall.js';
import { ACCOUNT_DOMAIN, accountEmail, accountProblem, guestNameFor } from '../src/net/accountRules.js';
import { PLACES, filterChat, mayRelayCoop } from '../src/net/partyRules.js';
import { findBackend } from '../src/net/backend.js';
import { createFirebaseCloud } from '../src/net/firebaseCloud.js';
import { ADMIN_USERNAMES, commandsFor } from '../Secret Folder/UsernameAdmin.js';
import { BUILD } from '../src/world/floors.js';

const rulesText = fs.readFileSync(new URL('../firebase/database.rules.json', import.meta.url), 'utf8');

/** A Realtime Database small enough to read: values, listeners, push keys, server times and onDisconnect. */
function fakeDatabase() {
  let tree = {};
  let keys = 0;
  let stamp = 0;
  const listeners = new Set();
  const split = (path) => path.split('/').filter(Boolean);
  const get = (path) => split(path).reduce((node, key) => node?.[key], tree) ?? null;
  const clone = (value) => (value === null || value === undefined ? null : structuredClone(value));
  const stamped = (value) => {
    if (value && typeof value === 'object') {
      if (value['.sv']) { stamp = Math.max(Date.now(), stamp + 1); return stamp; }
      return Object.fromEntries(Object.entries(value).map(([key, inner]) => [key, stamped(inner)]).filter(([, inner]) => inner !== null));
    }
    return value ?? null;
  };
  const prune = (node) => { // Firebase keeps no empty objects
    for (const [key, value] of Object.entries(node)) if (value && typeof value === 'object') { prune(value); if (!Object.keys(value).length) delete node[key]; }
  };
  const tellOne = (listener) => queueMicrotask(() => {
    if (!listeners.has(listener)) return;
    const value = get(listener.path);
    if (listener.child) {
      for (const key of Object.keys(value ?? {}).sort()) {
        if (listener.seen.has(key) || key < listener.since) continue;
        listener.seen.add(key);
        listener.onValue(key, clone(value[key]));
      }
      for (const key of listener.seen) if (value?.[key] === undefined) listener.seen.delete(key);
      return;
    }
    const text = JSON.stringify(value);
    if (text === listener.last) return;
    listener.last = text;
    listener.onValue(clone(value));
  });
  const set = (path, value) => {
    const parts = split(path);
    const next = stamped(value);
    let node = tree;
    for (const key of parts.slice(0, -1)) node = node[key] ??= {};
    if (next === null) delete node[parts.at(-1)]; else node[parts.at(-1)] = next;
    prune(tree);
    for (const listener of listeners) tellOne(listener);
  };
  const listen = (listener) => { listeners.add(listener); tellOne(listener); return () => listeners.delete(listener); };
  return {
    get, set,
    /** One connection, the way one open page has one. `close()` is the page closing: it hears and says nothing more, and
     * its onDisconnect removals happen. `deafen()` is what the database does when a seat is gone: it stops the listening
     * that only members may do. */
    store(uid) {
      const atClose = new Set();
      const own = new Map(); // listener → its stop
      let closed = false;
      const mine = (listener) => {
        const stop = listen(listener);
        own.set(listener, stop);
        return () => { own.delete(listener); stop(); };
      };
      return {
        uid,
        now: () => Date.now(),
        stamp: () => ({ '.sv': 'timestamp' }),
        read: async (path) => clone(get(path)),
        write: async (path, value) => { if (!closed) set(path, value); },
        key: () => `-k${String(++keys).padStart(8, '0')}`,
        listen: (path, onValue) => mine({ path, onValue, last: undefined }),
        listenLatest: (path, child, count, onValue) => mine({ path, last: undefined, onValue: (value) => onValue(value && Object.fromEntries(Object.entries(value).sort(([, a], [, b]) => a[child] - b[child]).slice(-count))) }),
        listenNew: (path, since, onValue) => mine({ path, onValue, since, child: true, seen: new Set() }),
        removeOnDisconnect: async (path) => { atClose.add(path); },
        cancelOnDisconnect: async (path) => { for (const armed of atClose) if (armed === path || armed.startsWith(`${path}/`)) atClose.delete(armed); },
        onConnected: (onChange) => { let on = true; queueMicrotask(() => on && onChange(true)); return () => { on = false; }; },
        deafen: () => { for (const [listener, stop] of own) if (/\/(run|live|feed)(\/|$)/.test(listener.path)) { own.delete(listener); stop(); } },
        close: () => { closed = true; for (const stop of own.values()) stop(); own.clear(); const paths = [...atClose]; atClose.clear(); for (const path of paths) set(path, null); },
      };
    },
  };
}

const wait = (ms = 15) => new Promise((done) => setTimeout(done, ms));
const open = [];

async function player(db, username, { uid = `uid-${username}`, guest = true } = {}) {
  const store = db.store(uid);
  const seen = { parties: [], coop: [], errors: [], moderated: [], started: [], roles: [], public: [], left: 0 };
  const client = new CloudClient({
    openStore: async () => store, username, guest, times: { ...TIMES, live: 0 },
    onJoined: (message) => { seen.joined = message; },
    onParty: (party) => seen.parties.push(party),
    onPartyStarted: (party) => seen.started.push(party),
    onPublicParties: (parties) => { seen.public = parties; },
    onCoop: (from, data) => seen.coop.push({ from, data }),
    onError: (message) => seen.errors.push(message),
    onModeration: (message) => seen.moderated.push(message),
    onRoleUpdated: (message) => seen.roles.push(message),
    onPartyLeft: () => { seen.left += 1; },
  });
  client.connect();
  await wait();
  const it = { client, store, seen, uid, party: () => seen.parties.at(-1) };
  open.push(it);
  return it;
}

/** A party led by the first name, with the others in it. */
async function party(db, names, visibility = 'private', options = {}) {
  const players = [];
  for (const name of names) players.push(await player(db, name, options));
  await players[0].client.createParty('Test night', visibility, 'Normal');
  await wait();
  for (const other of players.slice(1)) { await other.client.joinParty(players[0].party().code); await wait(); }
  return players;
}

const closeAll = async () => { await Promise.all(open.splice(0).map((it) => { it.call?.end(); return it.client.disconnect(); })); await wait(); };

test('usernames and guest names', async () => {
  assert.match(accountProblem('ab', 'secret1'), /3 to 14/);
  assert.match(accountProblem('Hu Nao', 'secret1'), /3 to 14/);
  assert.match(accountProblem('HuNao', '12345'), /at least 6/);
  assert.equal(accountProblem('HuNao', '123456'), '');
  assert.equal(accountEmail(' HuNao '), `hunao@${ACCOUNT_DOMAIN}`);
  assert.equal(await guestNameFor('Bo_7!', async () => false), 'Bo_7');
  assert.match(await guestNameFor('HuNao', async () => false), /^Guest-\d{3,4}$/, 'an Owner name is not for guests');
  assert.match(await guestNameFor('Bo', async () => true), /^Guest-/, 'nor a name an account has');
});

test('the database rules name the same Owner names, domain and party size as the game', () => {
  const owners = rulesText.match(/matches\(\/\^\(([a-z|]+)\)\$\/\)/)[1].split('|');
  assert.deepEqual(owners.sort(), [...ADMIN_USERNAMES].sort());
  assert.equal(rulesText.split(`@${ACCOUNT_DOMAIN}`).length - 1, 2);
  assert.match(rulesText, new RegExp(`newData\\.val\\(\\) >= 1 && newData\\.val\\(\\) <= ${PLACES}"`));
});

test('an online account has Owner commands only when the database says so, never by its name', () => {
  assert.equal(commandsFor('hunao', '', { byName: false }).size, 0);
  assert.ok(commandsFor('hunao', 'Owner', { byName: false }).has('god'));
});

test('what may be passed on to the party', () => {
  const none = () => false;
  assert.ok(mayRelayCoop({ type: 'state' }, { leader: false, may: none }));
  assert.ok(!mayRelayCoop({ type: 'spawnEntity' }, { leader: false, may: none }));
  assert.ok(mayRelayCoop({ type: 'spawnEntity' }, { leader: true, may: none }));
  assert.ok(!mayRelayCoop({ type: 'welcome' }, { leader: false, may: () => true }));
  assert.ok(!mayRelayCoop({ type: 'admin', command: 'role', args: [] }, { leader: true, may: () => true }));
  assert.ok(mayRelayCoop({ type: 'admin', command: 'god', args: ['on'] }, { leader: false, may: (c) => c === 'god' }));
  assert.ok(!mayRelayCoop({ type: 'admin', command: 'god', args: [1] }, { leader: false, may: () => true }));
  assert.equal(filterChat('go to https://example.com/x now'), 'go to [link removed] now');
});

test('the one-file game plays online, the page from our own server plays through it', async () => {
  const at = (href) => ({ protocol: new URL(href).protocol, origin: new URL(href).origin });
  const answers = (service) => async () => ({ ok: true, json: async () => ({ service }) });
  assert.equal(await findBackend({ location: at('file:///x/Unknown-Halls.html') }), 'cloud');
  assert.equal(await findBackend({ location: at('http://localhost:5173/'), fetch: answers('Unknown Hotel multiplayer server') }), 'server');
  assert.equal(await findBackend({ location: at('https://example.github.io/'), fetch: async () => ({ ok: false }) }), 'cloud');
  assert.equal(await findBackend({ location: at('https://example.github.io/'), fetch: async () => { throw new Error('offline'); } }), 'cloud');
  assert.equal(await findBackend({ location: at('file:///x.html'), config: {} }), 'server');
});

test('open, find, join, start and talk', async () => {
  const db = fakeDatabase();
  const [ann, bo] = await party(db, ['Ann', 'Bo'], 'public');
  const code = ann.party().code;
  assert.deepEqual(bo.party().members, ['Ann', 'Bo']);
  assert.deepEqual(bo.party().guests, ['Ann', 'Bo']);
  assert.equal(bo.party().leader, 'Ann');
  assert.equal(bo.seen.public[0]?.code, code);
  assert.equal(bo.seen.public[0]?.members, 2);

  assert.equal(bo.client.startParty(), false);
  assert.match(bo.seen.errors.pop(), /leader/);
  assert.ok(ann.client.startParty());
  await wait();
  assert.equal(ann.seen.started.length, 1);
  assert.equal(bo.seen.started.length, 1);
  assert.equal(bo.party().runSeed, ann.party().runSeed);
  assert.equal(db.get(`parties/${code}/info/build`), BUILD);

  bo.client.sendCoop({ type: 'chat', text: 'look https://example.com' });
  await wait();
  const chat = ann.seen.coop.at(-1);
  assert.deepEqual([chat.from, chat.data.text, chat.data.role, chat.data.whisper], ['Bo', 'look [link removed]', '', false]);

  bo.client.sendCoop({ type: 'state', id: 'x', name: 'x', x: 1.239, y: 1.6, z: -3, roomNum: 1 });
  await wait();
  const state = ann.seen.coop.at(-1).data;
  assert.deepEqual([state.type, state.id, state.x, state.roomNum], ['state', 'Bo', 1.24, 1]);

  ann.client.sendCoop({ type: 'welcome', currentRoomNum: 1 }, 'Bo');
  await wait();
  assert.equal(bo.seen.coop.at(-1).data.type, 'welcome');
  assert.equal(db.get(`parties/${code}/inbox`), null, 'a read whisper is cleared');
  await closeAll();
});

test('every game checks what it receives, as there is no server to do it', async () => {
  const db = fakeDatabase();
  const [ann, bo] = await party(db, ['Ann', 'Bo'], 'private', { guest: false });
  const base = `parties/${ann.party().code}`;
  ann.client.startParty();
  await wait();
  assert.equal(bo.client.sendCoop({ type: 'spawnEntity', entityType: 'rush' }), false);
  // Somebody who edits their copy of the game writes into the database by hand.
  const forge = (data) => bo.store.write(`${base}/feed/${bo.uid}/${bo.store.key()}`, JSON.stringify(data));
  await forge({ type: 'spawnEntity', entityType: 'rush' });
  await forge({ type: 'warp', room: 90 });
  await forge({ type: 'admin', command: 'god', args: ['on'] });
  await forge({ type: 'doorOpened', newRoomNum: 100000 });
  await forge({ type: 'chat', text: 'x'.repeat(300), role: 'Owner', name: 'Ann' });
  await wait();
  assert.deepEqual(ann.seen.coop.map((m) => m.data.type), ['chat']);
  assert.deepEqual([ann.seen.coop[0].from, ann.seen.coop[0].data.name, ann.seen.coop[0].data.role, ann.seen.coop[0].data.text.length], ['Bo', 'Bo', '', 80]);
  // With the Owner mark in the database the same command goes through.
  db.set(`owners/${bo.uid}`, true);
  await wait();
  assert.equal(bo.seen.roles.at(-1)?.role, 'Owner');
  await forge({ type: 'admin', command: 'god', args: ['on'] });
  await wait();
  assert.equal(ann.seen.coop.at(-1).data.command, 'god');
  await closeAll();
});

test('a full party, a name twice, and the companion', async () => {
  const db = fakeDatabase();
  const [ann] = await party(db, ['Ann']);
  const code = ann.party().code;
  ann.client.addBot();
  await wait();
  assert.deepEqual(ann.party().bots, ['Bot 1']);
  for (const name of ['Bo', 'Cy']) { const other = await player(db, name); await other.client.joinParty(code); await wait(); }
  const extra = await player(db, 'Di');
  await extra.client.joinParty(code);
  assert.match(extra.seen.errors.at(-1), /full/);
  ann.client.removeBot();
  await wait();
  const twin = await player(db, 'Bo', { uid: 'uid-other-bo' });
  await twin.client.joinParty(code);
  await wait();
  assert.deepEqual(twin.party().members, ['Ann', 'Bo', 'Cy', 'Bo-2']);
  assert.equal(twin.client.memberName, 'Bo-2');
  await closeAll();
});

test('leading passes on when the leader leaves or their page closes, and an empty party disappears', async () => {
  const db = fakeDatabase();
  const [ann, bo, cy] = await party(db, ['Ann', 'Bo', 'Cy'], 'public');
  const code = ann.party().code;
  await ann.client.leaveParty();
  await wait();
  assert.equal(bo.party().leader, 'Bo');
  assert.deepEqual(cy.party().members, ['Bo', 'Cy']);
  bo.store.close(); // the page is closed or loses the internet
  await wait();
  assert.equal(cy.party().leader, 'Cy');
  assert.deepEqual(cy.party().members, ['Cy']);
  assert.deepEqual(Object.keys(db.get('public')), ['uid-Cy'], 'one entry, under the account of who leads now');
  assert.deepEqual([db.get('public/uid-Cy/code'), db.get('public/uid-Cy/leader')], [code, 'Cy']);
  await cy.client.leaveParty();
  assert.equal(db.get(`parties/${code}`), null);
  assert.equal(db.get('public'), null);
  await closeAll();
});

test('the only player closing the page takes the party along', async () => {
  const db = fakeDatabase();
  const [ann] = await party(db, ['Ann'], 'public');
  const code = ann.party().code;
  ann.store.close();
  await wait();
  assert.equal(db.get(`parties/${code}`), null);
  assert.equal(db.get('public'), null);
  await closeAll();
});

test('a page replaced by the same account elsewhere takes nothing along when it closes', async () => {
  const db = fakeDatabase();
  const first = await player(db, 'Ann', { uid: 'uid-ann', guest: false });
  await first.client.createParty('Test night', 'private', 'Normal');
  await wait();
  const code = first.party().code;
  const second = await player(db, 'Ann', { uid: 'uid-ann', guest: false });
  await second.client.joinParty(code);
  await wait();
  assert.match(first.seen.errors.at(-1), /another page/);
  first.store.close();
  await wait();
  assert.ok(db.get(`parties/${code}/info`), 'the party is still there');
  assert.ok(db.get(`parties/${code}/members/uid-ann`), 'and so is the newer page');
  await closeAll();
});

test('sent away may come back, banned may not', async () => {
  const db = fakeDatabase();
  const [ann, bo] = await party(db, ['Ann', 'Bo']);
  const code = ann.party().code;
  ann.client.kickMember('Bo');
  await wait();
  assert.deepEqual(bo.seen.moderated, ['You were kicked from this party.']);
  assert.ok(bo.seen.left >= 1);
  assert.deepEqual(ann.party().members, ['Ann']);
  await bo.client.joinParty(code);
  await wait();
  assert.deepEqual(ann.party().members, ['Ann', 'Bo']);
  ann.client.banMember('Bo');
  await wait();
  assert.deepEqual(bo.seen.moderated.at(-1), 'You were banned from this party.');
  await bo.client.joinParty(code);
  await wait();
  assert.deepEqual(ann.party().members, ['Ann']);
  await closeAll();
});

test('records written by hand cannot copy a name or take a fifth place', async () => {
  const db = fakeDatabase();
  const [ann, bo] = await party(db, ['Ann', 'Bo']);
  const base = `parties/${ann.party().code}`;
  ann.client.startParty();
  await wait();
  const record = (name) => ({ name, joinedAt: Date.now() + 1000, build: BUILD, guest: true, seat: name });
  const copy = db.store('uid-copy');
  await copy.write(`${base}/members/uid-copy`, record('ann'));
  await wait();
  assert.deepEqual(bo.party().members, ['Ann', 'Bo'], 'a second Ann is not there for anybody');
  await copy.write(`${base}/feed/uid-copy/${copy.key()}`, JSON.stringify({ type: 'chat', text: 'it is me' }));
  await wait();
  assert.equal(ann.seen.coop.length, 0);
  for (const name of ['X1', 'X2', 'X3', 'X4']) await copy.write(`${base}/members/uid-${name}`, record(name));
  await wait();
  assert.deepEqual(ann.party().members, ['Ann', 'Bo', 'X1', 'X2'], 'the first four count');
  await closeAll();
});

test('Owner powers belong to accounts, and only an Owner’s speed counts', async () => {
  const db = fakeDatabase();
  const [ann, bo] = await party(db, ['Ann', 'Bo']);
  const base = `parties/${ann.party().code}`;
  db.set(`owners/${bo.uid}`, true); // a mark under a guest, which nothing in the game writes
  ann.client.startParty();
  await wait();
  await bo.store.write(`${base}/feed/${bo.uid}/${bo.store.key()}`, JSON.stringify({ type: 'admin', command: 'god', args: ['on'] }));
  db.set(`${base}/info/speed`, { value: 0, from: 'Ann' }); // the leader, who is no Owner, freezing everybody
  await wait();
  assert.equal(ann.seen.coop.length, 0);
  assert.equal(bo.party().speed, null);
  await closeAll();

  const other = fakeDatabase();
  other.set('owners/uid-Cy', true);
  const [cy, di] = await party(other, ['Cy', 'Di'], 'private', { guest: false });
  cy.client.sendCoop({ type: 'welcome' }); // nothing runs yet, so nothing is sent
  cy.client.startParty();
  await wait();
  cy.client.sendCoop({ type: 'admin', command: 'speed', args: ['2'] });
  await wait();
  assert.deepEqual(di.party().speed, { value: 2, from: 'Cy' });
  await closeAll();
});

test('a seat lost for a moment is taken again, and the run is heard as before', async () => {
  const db = fakeDatabase();
  const [ann, bo] = await party(db, ['Ann', 'Bo']);
  const base = `parties/${ann.party().code}`;
  ann.client.startParty();
  await wait();
  ann.client.sendCoop({ type: 'doorOpened', newRoomNum: 2 });
  await wait();
  const doors = () => bo.seen.coop.filter((m) => m.data.type === 'doorOpened').map((m) => m.data.newRoomNum);
  assert.deepEqual(doors(), [2]);
  bo.store.deafen(); // the line drops: the database stops what only members may hear, and clears the seat
  db.set(`${base}/members/${bo.uid}`, null);
  await wait(40);
  assert.deepEqual(ann.party().members, ['Ann', 'Bo'], 'Bo is back');
  await wait(750); // no door can follow another sooner than that
  ann.client.sendCoop({ type: 'doorOpened', newRoomNum: 3 });
  await wait();
  assert.deepEqual(doors(), [2, 3], 'and hears the run again, without the old news twice');
  await closeAll();
});

test('closing the lobby while a party is being opened or joined leaves nothing behind', async () => {
  const db = fakeDatabase();
  const [ann] = await party(db, ['Ann']);
  const code = ann.party().code;
  const bo = await player(db, 'Bo');
  const joining = bo.client.joinParty(code);
  await bo.client.disconnect();
  await joining;
  await wait();
  assert.equal(db.get(`parties/${code}/members/uid-Bo`), null);
  assert.equal(bo.party(), undefined);
  const cy = await player(db, 'Cy');
  const opening = cy.client.createParty('Gone', 'public', 'Normal');
  await cy.client.disconnect();
  await opening;
  await wait();
  assert.deepEqual(Object.keys(db.get('parties')), [code]);
  assert.equal(db.get('public'), null);
  await closeAll();
});

test('a flood from one member is cut off', async () => {
  const db = fakeDatabase();
  const [ann, bo] = await party(db, ['Ann', 'Bo']);
  const base = `parties/${ann.party().code}`;
  ann.client.startParty();
  await wait();
  const forge = (data) => bo.store.write(`${base}/feed/${bo.uid}/${bo.store.key()}`, JSON.stringify(data));
  for (let i = 0; i < 20; i++) await forge({ type: 'hello' });
  await wait();
  assert.equal(ann.seen.coop.length, 1, 'one hello at a time');
  for (let i = 0; i < 1000; i++) await forge({ type: 'gesture', n: i });
  await wait();
  const gestures = ann.seen.coop.length - 1;
  assert.ok(gestures >= 150 && gestures <= 260, `${gestures} of 1000 came through`);
  await closeAll();
});

test('a request the database never answers is given up, so the next one is not held back', async () => {
  const never = () => new Promise(() => {});
  const sdk = async () => ({
    app: { initializeApp: () => ({}) },
    auth: { initializeAuth: () => ({ currentUser: { uid: 'uid-Ann' }, authStateReady: async () => {} }) },
    database: { getDatabase: () => ({}), ref: () => ({}), onValue: () => () => {}, onDisconnect: () => ({ remove: never, cancel: never }) },
  });
  const store = await createFirebaseCloud({ sdk, wait: 20 }).store(true);
  await assert.rejects(store.removeOnDisconnect('parties/ABCDEF/members/uid-Ann'), { code: 'db/timeout' });
  await assert.rejects(store.cancelOnDisconnect('parties/ABCDEF'), { code: 'db/timeout' });
});

test('the main Owner gives and takes the Owner role by username', async () => {
  const db = fakeDatabase();
  db.set('names/hunao', 'uid-HuNao');
  db.set('names/bobby', 'uid-Bobby');
  db.set('owners/uid-HuNao', 'main'); // set in the Firebase console
  const boss = await player(db, 'HuNao', { guest: false });
  const bo = await player(db, 'Bobby', { guest: false });
  assert.equal(boss.seen.joined.role, 'Owner');
  assert.equal(bo.seen.joined.role, '');
  assert.equal(bo.client.promoteUser('HuNao', 'Player'), false);
  assert.ok(boss.client.promoteUser('Bobby', 'Owner'));
  await wait();
  assert.equal(db.get('owners/uid-Bobby'), true);
  assert.equal(bo.seen.roles.at(-1)?.role, 'Owner');
  boss.client.promoteUser('Bobby', 'Player');
  await wait();
  assert.equal(db.get('owners/uid-Bobby'), null);
  boss.client.promoteUser('Nobody', 'Owner');
  await wait();
  assert.match(boss.seen.errors.at(-1), /no account/);
  await closeAll();
});

// ---- Voice calls (net/VoiceCall.js, set up through the party inboxes) ----

/** Peer connections that are connected once the caller takes the answer. */
const peers = [];
class Peer {
  constructor() { this.connectionState = 'new'; this.signalingState = 'stable'; peers.push(this); this.token = peers.length; }
  addTrack() {}
  addTransceiver() {}
  async addIceCandidate() {}
  sdp() { return `v=0\r\na=token:${this.token}\r\nm=audio 9 UDP/TLS/RTP/SAVPF 111\r\n`; }
  async createOffer() { return { type: 'offer', sdp: this.sdp() }; }
  async createAnswer() { return { type: 'answer', sdp: this.sdp() }; }
  async setLocalDescription(description) { this.localDescription = description; if (description.type === 'offer') this.signalingState = 'have-local-offer'; }
  async setRemoteDescription(description) {
    this.remoteDescription = description;
    if (description.type !== 'answer') return;
    this.signalingState = 'stable';
    for (const pc of [this, peers[Number(/a=token:(\d+)/.exec(description.sdp)[1]) - 1]]) { pc.connectionState = 'connected'; pc.onconnectionstatechange?.(); }
  }
  close() { this.connectionState = 'closed'; }
}

/** A player with a voice call, wired the way the menu wires it (ui/MultiplayerMenu.js): everything a client option. */
async function caller(db, username, options = {}) {
  const store = db.store(`uid-${username}`);
  const seen = { parties: [], coop: [], voice: [] };
  let call;
  const client = new CloudClient({
    openStore: async () => store, username, guest: true, times: { ...TIMES, live: 0 }, voiceOn: true, ...options,
    onParty: (party) => { seen.parties.push(party); call.setParty(party, client.memberName); },
    onPartyLeft: () => call.setParty(null, client.memberName),
    onModeration: () => call.setParty(null, client.memberName),
    onCoop: (from, data) => seen.coop.push({ from, data }),
    onVoice: (from, data) => { seen.voice.push({ from, data }); call.take(from, data); },
  });
  call = new VoiceCall({
    on: true, send: (to, data) => client.sendVoice(data, to), iceServers: [], peerClass: () => Peer,
    media: () => ({ getUserMedia: async () => ({ getTracks: () => [], getAudioTracks: () => [{ enabled: true }] }) }),
  });
  client.connect();
  await wait();
  const it = { client, call, store, seen, party: () => seen.parties.at(-1) };
  open.push(it);
  return it;
}

test('voice in a private party is set up through the inboxes, which are left empty, before and during a run', async () => {
  const db = fakeDatabase();
  const ann = await caller(db, 'Ann'); const bo = await caller(db, 'Bo'); const cy = await caller(db, 'Cy');
  await ann.client.createParty('Night', 'private', 'Normal'); await wait();
  const { code } = ann.party();
  for (const other of [bo, cy]) { await other.client.joinParty(code); await wait(); }
  await ann.call.join(); await bo.call.join(); await wait(100);
  assert.equal(ann.call.view().people[0].state, 'connected');
  assert.equal(bo.call.view().people[0].state, 'connected');
  assert.deepEqual(ann.call.view().hearers, ['Bo']);
  assert.deepEqual(cy.call.view().people.map((p) => p.name), ['Ann', 'Bo']);
  assert.deepEqual([...new Set(cy.seen.voice.map((m) => m.data.kind))], ['here'], 'no addresses for who has not joined');
  assert.equal(db.get(`parties/${code}/inbox`), null);

  // a whisper of the game still arrives during a run, and a voice message is not taken for one
  ann.client.startParty(); await wait();
  ann.client.sendCoop({ type: 'hello' }, 'Bo'); await wait();
  ann.call.setMuted(true); await wait();
  assert.deepEqual(bo.seen.coop.map((m) => m.data.type), ['hello']);
  assert.equal(bo.call.view().people[0].muted, true);

  // messages written by hand: the name comes from the member record, and an offer with addresses in it is refused
  const forge = (d) => bo.store.write(`parties/${code}/inbox/${ann.store.uid}/${bo.store.key()}`, { from: bo.store.uid, d });
  const made = '0123456789abcdef';
  await forge(JSON.stringify({ type: 'voice', kind: 'here', sid: made, name: 'Cy' }));
  await forge(JSON.stringify({ type: 'voice', kind: 'offer', sid: made, id: made, sdp: 'v=0\r\nm=audio 9 x 111\r\na=candidate:1 1 udp 1 10.0.0.1 9999 typ host\r\n' }));
  await wait(40);
  assert.deepEqual(ann.seen.voice.filter((m) => m.data.sid === made).map((m) => [m.from, m.data.kind]), [['Bo', 'here']]);
  assert.equal(db.get(`parties/${code}/inbox`), null);

  ann.client.kickMember('Bo'); await wait(100);
  assert.ok(!ann.call.view().people.some((p) => p.name === 'Bo'));
  assert.equal(bo.call.view().joined, false, 'the one sent away is out of the call too');
  await closeAll();
});

test('somebody else in a place under the same name: the voice connection to the one before is closed', async () => {
  const db = fakeDatabase();
  const ann = await caller(db, 'Ann'); const bo = await caller(db, 'Bo');
  await ann.client.createParty('Night', 'private', 'Normal'); await wait();
  const { code } = ann.party();
  await bo.client.joinParty(code); await wait();
  await ann.call.join(); await bo.call.join(); await wait(100);
  const link = ann.call.people.get('Bo').pc;
  assert.equal(link.connectionState, 'connected');
  // in one step, as after a moment without the line: Bo's place is gone and somebody else has the name
  const members = db.get(`parties/${code}/members`);
  db.set(`parties/${code}/members`, { [ann.store.uid]: members[ann.store.uid], 'uid-other': { ...members[bo.store.uid], joinedAt: members[bo.store.uid].joinedAt + 1 } });
  await wait();
  assert.deepEqual(ann.party().members, ['Ann', 'Bo'], 'by the names nothing has changed');
  assert.equal(link.connectionState, 'closed');
  await closeAll();
});

test('a public party carries no voice, and with the switch off nothing of it is sent or taken', async () => {
  const db = fakeDatabase();
  const ann = await caller(db, 'Ann'); const bo = await caller(db, 'Bo');
  await ann.client.createParty('Night', 'public', 'Normal'); await wait();
  await bo.client.joinParty(ann.party().code); await wait();
  await ann.call.join(); await bo.call.join(); await wait(60);
  assert.equal(ann.call.view().joined, false);
  const here = { type: 'voice', kind: 'here', sid: '0123456789abcdef', mic: true };
  assert.equal(ann.client.sendVoice(here, 'Bo'), false);
  await closeAll();

  const off = fakeDatabase();
  const cy = await caller(off, 'Cy', { voiceOn: false }); const di = await caller(off, 'Di');
  await cy.client.createParty('Night', 'private', 'Normal'); await wait();
  await di.client.joinParty(cy.party().code); await wait();
  assert.equal(cy.client.sendVoice(here, 'Di'), false);
  await di.call.join(); await wait(60);
  assert.deepEqual(cy.seen.voice, [], 'ignored');
  assert.equal(off.get(`parties/${cy.party().code}/inbox`), null, 'and cleared away');
  await closeAll();
});
