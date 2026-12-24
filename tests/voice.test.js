// Voice calls: the rules (net/voiceRules.js), the call itself with stand-ins for the browser, several players over one
// in-memory party channel (net/VoiceCall.js), and what the page shows, with a very small stand-in for the document
// (ui/VoicePanel.js). The server's part is in voice-server.test.js, the online parties' part in online-party.test.js.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { test } from 'node:test';
import { VoiceCall } from '../src/net/VoiceCall.js';
import { VoicePanel, VOICE_NOTICE, listNames } from '../src/ui/VoicePanel.js';
import {
  CANDIDATES, GONE_MS, HERE_MS, RETRY_MS, SLOW_MS, VOICE_ON, cleanVoice, readVoice, usableCandidate, voiceAllowance, withoutCandidates,
} from '../src/net/voiceRules.js';

const later = () => new Promise((done) => setImmediate(done));
const settle = async () => { for (let i = 0; i < 40; i++) await later(); };
const host = (n) => `candidate:1 1 udp 2122260223 192.168.1.${n} ${50000 + n} typ host generation 0`;

/** Players of one party: their calls, one channel between them, fake microphones and peer connections, one clock. */
function world() {
  let clock = 1000;
  const ticks = new Set();
  const calls = new Map();
  const log = [];
  let drop = () => false;
  const peers = [];
  class Peer {
    constructor() {
      Object.assign(this, { token: peers.length + 1, connectionState: 'new', signalingState: 'stable', remoteDescription: null, localDescription: null, candidates: [], tracks: [], partner: null, closed: false });
      peers.push(this);
    }
    addTrack(track) { this.tracks.push(track); }
    addTransceiver() { this.recvonly = true; }
    sdp() { return `v=0\r\na=token:${this.token}\r\nm=audio 9 UDP/TLS/RTP/SAVPF 111\r\n`; }
    async createOffer() { return { type: 'offer', sdp: this.sdp() }; }
    async createAnswer() { return { type: 'answer', sdp: this.sdp() }; }
    async setLocalDescription(description) {
      if (this.closed) throw new Error('closed');
      this.localDescription = description;
      this.signalingState = description.type === 'offer' ? 'have-local-offer' : 'stable';
      setImmediate(() => this.onicecandidate?.({ candidate: { candidate: host(this.token) } }));
    }
    async setRemoteDescription(description) {
      if (this.closed) throw new Error('closed');
      this.remoteDescription = description;
      if (description.type === 'offer') { this.signalingState = 'have-remote-offer'; return; }
      this.signalingState = 'stable';
      const other = peers[Number(/a=token:(\d+)/.exec(description.sdp)[1]) - 1];
      this.partner = other; other.partner = this;
      for (const pc of [this, other]) setImmediate(() => { if (pc.closed) return; pc.set('connected'); if (pc.partner?.tracks.length) pc.ontrack?.({ streams: [{ from: pc.partner.token }] }); });
    }
    async addIceCandidate(candidate) { this.candidates.push(candidate); }
    set(state) { this.connectionState = state; this.onconnectionstatechange?.(); }
    close() { this.closed = true; this.connectionState = 'closed'; const other = this.partner; this.partner = null; if (other && !other.closed) setImmediate(() => other.set('disconnected')); }
  }
  // `on` is said here and not left to the switch, so these tests hold whichever way the release sets it.
  const make = (name, { getUserMedia, on = true } = {}) => {
    const mic = { asked: 0, tracks: [] };
    const notices = [];
    const devices = {
      getUserMedia: getUserMedia ?? (async () => {
        mic.asked += 1;
        const track = { enabled: true, live: true, ended: [], stop() { this.live = false; }, addEventListener(type, run) { if (type === 'ended') this.ended.push(run); } };
        mic.tracks.push(track);
        return { getTracks: () => [track], getAudioTracks: () => [track] };
      }),
    };
    const call = new VoiceCall({
      on, iceServers: [], now: () => clock, media: () => devices, peerClass: () => Peer, onNotice: (news) => notices.push(`${news.kind} ${news.name}`),
      send: (to, data) => { const entry = { from: name, to, data }; log.push(entry); if (!drop(entry)) setImmediate(() => calls.get(to)?.take(name, structuredClone(data))); },
      every: (run) => { const timer = { run }; ticks.add(timer); return timer; }, stopEvery: (timer) => ticks.delete(timer),
    });
    calls.set(name, call);
    return { name, call, mic, notices };
  };
  const party = (list, visibility = 'private', code = 'ABC234') => {
    for (const it of list) it.call.setParty({ code, visibility, members: list.map((player) => player.name) }, it.name);
  };
  const advance = async (ms) => { for (let passed = 0; passed < ms; passed += HERE_MS) { clock += HERE_MS; for (const timer of [...ticks]) timer.run(); await settle(); } };
  const kinds = (filter = () => true) => log.filter(filter).map((entry) => entry.data.kind);
  return { make, party, advance, log, kinds, calls, peers, ticks, dropWhen: (fits) => { drop = fits; } };
}

const states = (it) => Object.fromEntries(it.call.view().people.map((person) => [person.name, person.state]));
const blocked = () => ({ getUserMedia: async () => { throw Object.assign(new Error('no'), { name: 'NotAllowedError' }); } });

test('unless told otherwise, a call goes by the one switch', () => {
  assert.equal(typeof VOICE_ON, 'boolean');
  assert.equal(new VoiceCall({ send: () => {} }).on, VOICE_ON);
});

test('two join one after the other: one offer, one answer, both connected, the addresses one by one', async () => {
  const w = world(); const [a, b] = [w.make('Anna'), w.make('Ben')]; w.party([a, b]);
  await a.call.join(); await settle(); await b.call.join(); await settle();
  assert.deepEqual(states(a), { Ben: 'connected' });
  assert.deepEqual(states(b), { Anna: 'connected' });
  assert.equal(w.kinds((e) => e.data.kind === 'offer').length, 1);
  assert.equal(w.log.find((e) => e.data.kind === 'offer').from, 'Anna');
  assert.equal(w.kinds((e) => e.data.kind === 'answer').length, 1);
  assert.equal(b.call.people.get('Anna').pc.candidates.length, 1);
  assert.equal(a.call.people.get('Ben').pc.candidates.length, 1);
  assert.ok(!w.log.some((e) => e.data.sdp?.includes('a=candidate:')));
  assert.ok(a.call.people.get('Ben').stream && b.call.people.get('Anna').stream);
});

test('everybody joins in the same instant: one connection per pair, no crossed offers', async () => {
  const w = world(); const list = ['Anna', 'Ben', 'Cleo', 'Dan'].map((n) => w.make(n)); w.party(list);
  await Promise.all(list.map((p) => p.call.join())); await settle();
  for (const p of list) assert.deepEqual(Object.values(states(p)), ['connected', 'connected', 'connected'], p.name);
  assert.equal(w.kinds((e) => e.data.kind === 'offer').length, 6);
});

test('who has not joined learns who is in the call, and nothing with an address', async () => {
  const w = world(); const [a, b, c] = ['Anna', 'Ben', 'Cleo'].map((n) => w.make(n)); w.party([a, b, c]);
  await a.call.join(); await b.call.join(); await settle(); await w.advance(3 * HERE_MS);
  assert.deepEqual(states(c), { Anna: 'in the call', Ben: 'in the call' });
  assert.deepEqual([...new Set(w.kinds((e) => e.to === 'Cleo'))], ['here']);
  assert.deepEqual(w.kinds((e) => e.from === 'Cleo'), []);
  assert.equal(c.mic.asked, 0);
});

test('a public party, or one that ever was public, has no voice', async () => {
  const w = world(); const [a, b] = [w.make('Anna'), w.make('Ben')];
  w.party([a, b], 'public'); await a.call.join(); await settle();
  assert.equal(a.mic.asked, 0); assert.equal(w.log.length, 0); assert.equal(a.call.view().closed, 'public');
  w.party([a, b], 'private'); await a.call.join(); await settle();
  assert.equal(a.mic.asked, 0, 'the code stays without voice'); assert.equal(a.call.view().closed, 'was public');
  w.party([a, b], 'private', 'XYZ789'); await a.call.join(); await settle();
  assert.equal(a.mic.asked, 1);
  w.party([a, b], 'public', 'XYZ789');
  assert.equal(a.mic.tracks[0].live, false, 'turning public ends the call');
});

test('mute only disables the track and tells the others, who are still listed as able to hear', async () => {
  const w = world(); const [a, b] = [w.make('Anna'), w.make('Ben')]; w.party([a, b]);
  await a.call.join(); await b.call.join(); await settle();
  a.call.setMuted(true); await settle();
  assert.equal(a.mic.tracks[0].enabled, false);
  assert.equal(b.call.view().people[0].muted, true);
  assert.deepEqual(a.call.view().hearers, ['Ben']);
  a.call.setMuted(false); await settle();
  assert.equal(b.call.view().people[0].muted, false);
});

test('everybody whose connection carries your microphone is listed, and only they', async () => {
  const w = world(); const [a, b, c] = [w.make('Anna'), w.make('Ben'), w.make('Cleo', blocked())]; w.party([a, b, c]);
  await a.call.join(); await settle();
  assert.deepEqual(a.call.view().hearers, [], 'nobody is connected yet');
  await b.call.join(); await settle();
  assert.deepEqual(a.call.view().hearers, ['Ben'], 'Cleo has not joined and hears nothing');
  await c.call.join(); await settle();
  assert.deepEqual(a.call.view().hearers.sort(), ['Ben', 'Cleo'], 'listening only is still hearing');
  assert.deepEqual(c.call.view().hearers, [], 'without a microphone nobody hears you');
});

test('leaving voice stops the microphone; joining again makes a new connection', async () => {
  const w = world(); const [a, b] = [w.make('Anna'), w.make('Ben')]; w.party([a, b]);
  await a.call.join(); await b.call.join(); await settle();
  const old = b.call.people.get('Anna').pc;
  a.call.leave(); await settle();
  assert.equal(a.mic.tracks[0].live, false);
  assert.ok(old.closed); assert.deepEqual(states(b), {});
  await a.call.join(); await settle();
  assert.deepEqual(states(a), { Ben: 'connected' }); assert.deepEqual(states(b), { Anna: 'connected' });
});

test('a lost "leave" and a new join: the new session replaces the old', async () => {
  const w = world(); const [a, b] = [w.make('Anna'), w.make('Ben')]; w.party([a, b]);
  await a.call.join(); await b.call.join(); await settle();
  w.dropWhen((e) => e.data.kind === 'leave');
  b.call.leave(); await b.call.join(); await settle();
  assert.deepEqual(states(a), { Ben: 'connected' }); assert.deepEqual(states(b), { Anna: 'connected' });
});

test('sent away: the others hang up at once, whatever that page goes on doing', async () => {
  const w = world(); const [a, b, c] = ['Anna', 'Ben', 'Cleo'].map((n) => w.make(n)); w.party([a, b, c]);
  await Promise.all([a, b, c].map((p) => p.call.join())); await settle();
  const toBen = a.call.people.get('Ben').pc;
  for (const it of [a, c]) it.call.setParty({ code: 'ABC234', visibility: 'private', members: ['Anna', 'Cleo'] }, it.name);
  assert.ok(toBen.closed); assert.deepEqual(Object.keys(states(a)), ['Cleo']);
  b.call.hello('Anna'); await settle();
  assert.deepEqual(Object.keys(states(a)), ['Cleo'], 'and nothing from them is taken');
  b.call.setParty(null, 'Ben');
  assert.equal(b.mic.tracks[0].live, false);
  assert.equal(w.ticks.size, 2, 'and its clock stops');
});

test('a seat lost for a moment (cloud): the others hang up, then everybody is connected again', async () => {
  const w = world(); const [a, b, c] = ['Anna', 'Ben', 'Cleo'].map((n) => w.make(n)); w.party([a, b, c]);
  await Promise.all([a, b, c].map((p) => p.call.join())); await settle();
  const without = (it) => it.call.setParty({ code: 'ABC234', visibility: 'private', members: ['Anna', 'Cleo'] }, it.name);
  without(a); without(c); await settle(); // Ben's own page hears nothing of it
  w.party([a, b, c]); await settle(); await w.advance(5 * HERE_MS);
  for (const p of [a, b, c]) assert.deepEqual(Object.values(states(p)), ['connected', 'connected'], p.name);
});

test('a lost offer is made again about every 20 s with no limit, and "cannot connect" counts from the first try', async () => {
  const w = world(); const [a, b] = [w.make('Anna'), w.make('Ben')]; w.party([a, b]);
  w.dropWhen((e) => e.data.kind === 'offer');
  await a.call.join(); await b.call.join(); await settle();
  await w.advance(SLOW_MS - HERE_MS);
  assert.deepEqual([states(a).Ben, states(b).Anna], ['connecting', 'connecting']);
  await w.advance(2 * HERE_MS);
  assert.deepEqual([states(a).Ben, states(b).Anna], ['cannot connect', 'cannot connect'], 'told after 15 s, not after the retries');
  await w.advance(120_000);
  const offers = w.log.filter((e) => e.data.kind === 'offer').length;
  assert.ok(offers >= 6 && offers <= 8, `an offer about every ${RETRY_MS / 1000} s, and it goes on: ${offers}`);
  assert.equal(states(a).Ben, 'cannot connect', 'a new try does not start the message over');
  w.dropWhen(() => false);
  await w.advance(RETRY_MS + HERE_MS);
  assert.deepEqual(states(a), { Ben: 'connected' });
});

test('a connection that drops and stays down is made again', async () => {
  const w = world(); const [a, b] = [w.make('Anna'), w.make('Ben')]; w.party([a, b]);
  await a.call.join(); await b.call.join(); await settle();
  const first = a.call.people.get('Ben').pc;
  first.set('failed'); await w.advance(2 * HERE_MS);
  assert.notEqual(a.call.people.get('Ben').pc, first);
  assert.deepEqual(states(a), { Ben: 'connected' });
});

test('somebody who fell silent and is not connected is forgotten', async () => {
  const w = world(); const [a, b] = [w.make('Anna'), w.make('Ben')]; w.party([a, b]);
  await b.call.join(); await settle();
  assert.deepEqual(states(a), { Ben: 'in the call' });
  w.dropWhen(() => true); await w.advance(GONE_MS + 2 * HERE_MS);
  assert.deepEqual(states(a), {});
});

test('a blocked microphone listens only, and two who only listen do not connect', async () => {
  const w = world(); const [a, b, c] = [w.make('Anna', blocked()), w.make('Ben'), w.make('Cleo', blocked())]; w.party([a, b, c]);
  await a.call.join(); await b.call.join(); await c.call.join(); await settle(); await w.advance(6 * HERE_MS);
  assert.match(a.call.view().problem, /blocked/);
  assert.ok(a.call.people.get('Ben').pc.recvonly, 'listening to Ben');
  assert.deepEqual(states(a), { Ben: 'connected', Cleo: 'no microphones' });
  assert.deepEqual(states(c), { Anna: 'no microphones', Ben: 'connected' });
  assert.equal(b.call.view().people.find((p) => p.name === 'Anna').mic, false);
  const between = w.log.filter((e) => [e.from, e.to].sort().join() === 'Anna,Cleo' && e.data.kind !== 'here');
  assert.deepEqual(between, [], 'no offer, no answer, no address');
  assert.equal(a.call.markOf('Cleo'), '\u{1F3A7}');
});

test('leaving while the browser still asks for the microphone stops the track', async () => {
  const w = world(); let give;
  const track = { live: true, stop() { this.live = false; } };
  const slow = w.make('Anna', { getUserMedia: () => new Promise((done) => { give = () => done({ getTracks: () => [track], getAudioTracks: () => [track] }); }) });
  w.party([slow, w.make('Ben')]);
  const joining = slow.call.join();
  assert.equal(slow.call.view().asking, true);
  slow.call.leave(); give(); await joining;
  assert.equal(track.live, false); assert.equal(slow.call.view().joined, false);
});

test('a microphone that stops leaves you listening, and the others hear of it', async () => {
  const w = world(); const [a, b] = [w.make('Anna'), w.make('Ben')]; w.party([a, b]);
  await a.call.join(); await b.call.join(); await settle();
  for (const run of a.mic.tracks[0].ended) run();
  await settle();
  assert.deepEqual([a.call.view().mic, a.call.view().joined], [false, true]);
  assert.match(a.call.view().problem, /stopped/);
  assert.equal(b.call.view().people[0].mic, false);
  assert.deepEqual(a.call.view().hearers, []);
});

test('a note for somebody new in the party or in the call, once for each time they come', async () => {
  const w = world(); const [a, b, c] = ['Anna', 'Ben', 'Cleo'].map((n) => w.make(n)); w.party([a, b]);
  assert.deepEqual(a.notices, [], 'who was there already is not news');
  w.party([a, b, c]);
  assert.deepEqual(a.notices, ['party Cleo']);
  await b.call.join(); await settle(); await w.advance(3 * HERE_MS);
  assert.deepEqual(a.notices, ['party Cleo', 'voice Ben']);
  b.call.leave(); await b.call.join(); await settle();
  assert.deepEqual(a.notices, ['party Cleo', 'voice Ben', 'voice Ben']);
});

test('one player can be silenced on this computer only, also after they come back', async () => {
  const w = world(); const [a, b] = [w.make('Anna'), w.make('Ben')]; w.party([a, b]);
  await a.call.join(); await b.call.join(); await settle();
  a.call.silence('Ben', true);
  assert.equal(a.call.view().people[0].silenced, true);
  assert.equal(b.call.view().people[0].silenced, false);
  b.call.leave(); await b.call.join(); await settle();
  assert.equal(a.call.view().people[0].silenced, true);
  a.call.silence('Ben', false);
  assert.equal(a.call.view().people[0].silenced, false);
});

test('with the switch off nothing of voice happens: nothing taken, nothing sent, no microphone', async () => {
  const w = world(); const [a, b] = [w.make('Anna', { on: false }), w.make('Ben')]; w.party([a, b]);
  await b.call.join(); await settle();
  await a.call.join(); await settle(); await w.advance(3 * HERE_MS);
  assert.equal(a.mic.asked, 0);
  assert.deepEqual(a.call.view().people, []);
  assert.deepEqual([a.call.view().on, a.call.view().open, a.call.view().closed], [false, false, '']);
  assert.deepEqual(w.kinds((e) => e.from === 'Anna'), []);
  assert.deepEqual(a.notices, []);
});

test('a member who keeps pretending to join anew cannot make a page open connections without end', async () => {
  const w = world(); const [a, b] = [w.make('Anna'), w.make('Ben')]; w.party([a, b]);
  await a.call.join(); await settle();
  for (let i = 0; i < 50; i++) a.call.take('Ben', { type: 'voice', kind: 'here', sid: String(i).padStart(16, '0'), mic: true });
  await settle();
  assert.equal(w.peers.length, 6);
});

test(`no more than ${CANDIDATES} addresses are taken for one connection`, async () => {
  const w = world(); const [a, b] = [w.make('Anna'), w.make('Ben')]; w.party([a, b]);
  await a.call.join(); await b.call.join(); await settle();
  for (const [me, them, sid] of [[a, 'Ben', b.call.sid], [b, 'Anna', a.call.sid]]) {
    const { id } = me.call.people.get(them);
    for (let i = 0; i < 100; i++) me.call.take(them, { type: 'voice', kind: 'ice', sid, id, candidate: host(i) });
    assert.equal(me.call.people.get(them).pc.candidates.length, CANDIDATES);
  }
});

test('only well-formed messages count', () => {
  const sid = '0123456789abcdef';
  const offer = { type: 'voice', kind: 'offer', sid, id: sid, sdp: 'v=0\r\nm=audio 9 x 111\r\n', extra: 'x' };
  assert.deepEqual(Object.keys(cleanVoice(offer)).sort(), ['id', 'kind', 'sdp', 'sid', 'type']);
  assert.deepEqual(cleanVoice({ type: 'voice', kind: 'here', sid, muted: 'yes', mic: 1, name: 'Anna' }), { type: 'voice', kind: 'here', sid, muted: false, mic: false });
  for (const bad of [
    { ...offer, sdp: 'v=0\r\nm=audio 9 x 111\r\nm=video 9 x 96\r\n' }, { ...offer, sdp: 'v=0\r\nm=application 9 x y\r\n' },
    { ...offer, sdp: `v=0\r\nm=audio 9 x 111\r\n${'a'.repeat(3500)}` }, { ...offer, sid: 'short' }, { ...offer, id: 5 }, { ...offer, kind: 'run' },
    { ...offer, sdp: `v=0\r\nm=audio 9 x 111\r\na=${host(1)}\r\n` }, { ...offer, kind: 'answer', sdp: `v=0\nm=audio 9 x 111\na=${host(1)}\n` },
    { ...offer, sdp: `v=0\r\nm=audio 9 x 111\r\nA=CANDIDATE:1 1 udp 1 10.0.0.1 9999 typ host\r\n` },
    { type: 'voice', kind: 'ice', sid, id: sid, candidate: 'candidate:1\r\na=x' }, { type: 'voice', kind: 'ice', sid, id: sid, candidate: `candidate:${'x'.repeat(300)}` },
    null, [], 'voice',
  ]) assert.equal(cleanVoice(bad), null, JSON.stringify(bad));
  assert.equal(readVoice('{'), null);
  assert.equal(readVoice(JSON.stringify({ ...offer, pad: 'x'.repeat(5000) })), null);
  assert.equal(withoutCandidates('v=0\r\na=candidate:1 x\r\na=end-of-candidates\r\nm=audio\r\n'), 'v=0\r\nm=audio\r\n');
  assert.equal(withoutCandidates('v=0\na=candidate:1 x\nm=audio\n'), 'v=0\r\nm=audio\r\n');
  const buckets = new Map(); let passed = 0;
  for (let i = 0; i < 500; i++) passed += voiceAllowance(buckets, 'x', 1000) ? 1 : 0;
  assert.equal(passed, 100);
  assert.ok(voiceAllowance(buckets, 'x', 1200)); assert.ok(voiceAllowance(buckets, 'x', 1200)); assert.ok(!voiceAllowance(buckets, 'x', 1200));
});

test('only UDP addresses given as numbers or a .local name, on ports from 1024, are tried', () => {
  for (const good of [
    host(1), 'candidate:2 1 UDP 1677729535 203.0.113.7 61000 typ srflx raddr 0.0.0.0 rport 0', 'candidate:3 1 udp 2113937151 4f1d3c2a-9b6e-4c0e-8a57-0d5c0e7f1a22.local 1024 typ host',
    'candidate:4 1 udp 2122262783 2001:db8::1 40000 typ host', 'candidate:5 1 udp 41885439 198.51.100.4 65535 typ relay',
  ]) assert.ok(usableCandidate(good), good);
  for (const bad of [
    'candidate:1 1 tcp 1518280447 192.168.1.2 50000 typ host tcptype passive', 'candidate:1 1 udp 1 router.example.com 50000 typ host', 'candidate:1 1 udp 1 intranet 50000 typ host',
    'candidate:1 1 udp 1 192.168.1.2 80 typ host', 'candidate:1 1 udp 1 192.168.1.2 1023 typ host', 'candidate:1 1 udp 1 192.168.1.2 65536 typ host', 'candidate:1 1 udp 1 192.168.1.256 5000 typ host',
    'candidate:1 1 udp 1 192.168.1.2 5000 type host', 'candidate:1 1 udp 1 192.168.1.2 5000 typ other', 'candidate:1 1  udp 1 192.168.1.2 5000 typ host', '1 1 udp 1 192.168.1.2 5000 typ host', 7,
  ]) assert.ok(!usableCandidate(bad), String(bad));
});

test('nothing is recorded, and only join() asks for the microphone', () => {
  const code = ['../src/net/voiceRules.js', '../src/net/VoiceCall.js', '../src/ui/VoicePanel.js'].map((file) => fs.readFileSync(new URL(file, import.meta.url), 'utf8'));
  for (const text of code) assert.doesNotMatch(text, /MediaRecorder|createDataChannel|captureStream|innerHTML|insertAdjacentHTML|outerHTML/);
  assert.equal(code.join('').split('getUserMedia(').length - 1, 1);
});

test('addresses of this computer itself, of everybody at once, and what is no address are refused', () => {
  const at = (address) => `candidate:1 1 udp 2122260223 ${address} 50000 typ host`;
  for (const address of ['127.0.0.1', '127.1.2.3', '0.0.0.0', '224.0.0.251', '239.255.255.250', '255.255.255.255', '::', '::1', '0:0:0:0:0:0:0:1', '::ffff:127.0.0.1', '::7f00:1', 'ff02::1', 'FF02::FB', 'a:b:c', '1:2']) assert.ok(!usableCandidate(at(address)), address);
  for (const address of ['10.0.0.5', '172.16.4.4', '169.254.10.2', '223.255.255.1', 'fe80::1c2a:3b4c', 'fd12:3456::1', '2001:db8::9', 'printer.local']) assert.ok(usableCandidate(at(address)), address);
});

test('the same name in another place drops the old connection; an unchanged place keeps it', async () => {
  const w = world(); const [a, b] = [w.make('Anna'), w.make('Ben')];
  const seated = (ben) => a.call.setParty({ code: 'ABC234', visibility: 'private', members: ['Anna', 'Ben'], seats: { Anna: 'u1 10', Ben: ben } }, 'Anna');
  w.party([a, b]); seated('u2 20'); b.call.setParty({ code: 'ABC234', visibility: 'private', members: ['Anna', 'Ben'] }, 'Ben');
  await a.call.join(); await b.call.join(); await settle();
  const old = a.call.people.get('Ben').pc;
  seated('u2 20');
  assert.equal(a.call.people.get('Ben').pc, old);
  assert.ok(!old.closed);
  seated('u9 99'); // somebody else is "Ben" now
  assert.ok(old.closed, 'whoever had the name before hears no more');
  assert.deepEqual(a.call.view().hearers, []);
  assert.ok(a.notices.includes('party Ben'));
});

test('a member who keeps inventing sessions cannot fill the screen with notes or make a page answer without end', async () => {
  const w = world(); const [a, b] = [w.make('Anna'), w.make('Ben')]; w.party([a, b]);
  await a.call.join(); await settle();
  const before = w.log.length; const notices = a.notices.length;
  for (let i = 0; i < 300; i++) a.call.take('Ben', { type: 'voice', kind: 'here', sid: i.toString(16).padStart(16, '0'), mic: true });
  await settle();
  assert.ok(a.notices.length - notices <= 3, `notes: ${a.notices.length - notices}`);
  assert.ok(w.log.slice(before).filter((e) => e.from === 'Anna' && e.data.kind === 'here').length <= 6, 'answers');
  await w.advance(2 * HERE_MS);
  a.call.take('Ben', { type: 'voice', kind: 'here', sid: 'abcdefabcdefabcd', mic: true });
  assert.equal(a.call.people.get('Ben').sid, 'abcdefabcdefabcd', 'and a real new one is taken again a little later');
});

test('a browser that will make no more connections is no unhandled error', async () => {
  const w = world(); const [a, b] = [w.make('Anna'), w.make('Ben')]; w.party([a, b]);
  a.call.peerClass = () => class { constructor() { throw new Error('Cannot create so many PeerConnections'); } };
  await a.call.join(); await b.call.join(); await settle();
  assert.equal(a.call.people.get('Ben').pc, null);
  a.call.leave();
});

// ---- The page ----

/** As much of the document and the window as the panel uses. */
function page() {
  const made = [];
  class Node {
    constructor(tag) {
      Object.assign(this, { tagName: tag.toUpperCase(), children: [], parent: null, dataset: {}, attributes: {}, className: '', textContent: '', hidden: false, listeners: {} });
      this.classList = {
        toggle: (name, force) => {
          const names = new Set(this.className.split(' ').filter(Boolean));
          if (force ?? !names.has(name)) names.add(name); else names.delete(name);
          this.className = [...names].join(' ');
        },
      };
      made.push(this);
    }
    append(...nodes) { for (const node of nodes) { node.remove(); node.parent = this; this.children.push(node); } }
    replaceChildren(...nodes) { for (const child of this.children) child.parent = null; this.children = []; this.append(...nodes); }
    remove() { if (this.parent) this.parent.children = this.parent.children.filter((child) => child !== this); this.parent = null; }
    insertBefore(node, before) {
      node.remove(); node.parent = this;
      const at = before ? this.children.indexOf(before) : -1;
      this.children.splice(at < 0 ? this.children.length : at, 0, node);
    }
    setAttribute(name, value) { this.attributes[name] = value; }
    addEventListener(type, run) { (this.listeners[type] ??= []).push(run); }
    click() { for (const run of this.listeners.click ?? []) run({}); }
    blur() {}
    focus() { doc.activeElement = this; }
    /** Every piece of text in it, as it would show. */
    get text() { return [this.textContent, ...this.children.map((child) => child.text)].filter(Boolean).join(' | '); }
    buttons() { return [...(this.tagName === 'BUTTON' ? [this] : []), ...this.children.flatMap((child) => child.buttons())]; }
    press(label) {
      const button = this.buttons().find((one) => one.textContent === label);
      assert.ok(button, `no button "${label}" in: ${this.text}`);
      button.click();
    }
  }
  const body = new Node('body');
  const options = new Node('button'); options.className = 'opt-btn hidden';
  const hint = new Node('span'); hint.className = 'voice-hint hidden';
  const doc = { body, activeElement: body, createElement: (tag) => new Node(tag), getElementById: (id) => (id === 'options-voice' ? options : null), querySelectorAll: (ask) => (ask === '.voice-hint' ? [hint] : []) };
  const listeners = {};
  const audios = [];
  const tones = [];
  const win = {
    addEventListener: (type, run) => (listeners[type] ??= []).push(run),
    setTimeout: () => 0,
    Audio: class { constructor() { this.muted = false; this.paused = true; audios.push(this); } play() { this.paused = false; return Promise.resolve(); } pause() { this.paused = true; } },
    AudioContext: class {
      currentTime = 0;
      destination = {};
      resume() { return Promise.resolve(); }
      createOscillator() { tones.push(1); return { frequency: {}, connect() {}, start() {}, stop() {} }; }
      createGain() { return { gain: { setValueAtTime() {}, exponentialRampToValueAtTime() {} }, connect() {} }; }
    },
  };
  const key = (code, more = {}) => {
    const event = { code, prevented: false, stopped: false, preventDefault() { this.prevented = true; }, stopPropagation() { this.stopped = true; }, ...more };
    for (const run of listeners.keydown ?? []) run(event);
    return event;
  };
  return { doc, win, body, options, hint, audios, tones, key };
}

/** A player with the panel on their page. */
function seated(w, name, options = {}) {
  const it = w.make(name, options);
  const tab = new Map();
  const view = page();
  const panel = new VoicePanel(it.call, { document: view.doc, window: view.win, tab: { get: (k) => tab.get(k) ?? null, set: (k, v) => tab.set(k, v) } });
  // the panel listens for the news itself; the notes are read off the page
  return { ...it, panel, view, tab };
}

test('every Join button shows the notice first, and the microphone is asked for only after it', async () => {
  const w = world(); const a = seated(w, 'Anna'); const b = w.make('Ben'); w.party([a, b]);
  await b.call.join(); await settle();
  assert.match(a.panel.badge.text, /Ben is in voice/);
  a.panel.badge.press('Join voice');
  assert.equal(a.panel.card.hidden, false);
  assert.ok(a.panel.card.text.includes(VOICE_NOTICE));
  for (const words of ['internet address', 'stun.l.google.com', 'home or school network', 'party code can join and hear you', 'records nothing', 'Headphones']) assert.ok(VOICE_NOTICE.includes(words), words);
  assert.equal(a.mic.asked, 0);
  a.panel.card.press('Not now');
  assert.equal(a.panel.card.hidden, true);
  a.panel.box.press('Join voice');
  assert.equal(a.panel.card.hidden, false, 'the lobby button asks the same way');
  a.view.key('Escape');
  a.panel.toggle();
  assert.equal(a.panel.card.hidden, false, 'and so does Options');
  assert.equal(a.mic.asked, 0);
  a.panel.card.press('Join voice');
  await settle();
  assert.equal(a.mic.asked, 1);
  assert.equal(a.view.options.textContent, 'Leave voice');
  a.panel.toggle(); // leave
  assert.equal(a.view.options.textContent, 'Join voice');
  a.panel.toggle();
  await settle();
  assert.equal(a.mic.asked, 2, 'told once in this tab, then it goes straight in');
  assert.equal(a.panel.card.hidden, true);
});

test('the badge names everybody who can hear you, as plain text, and a note with a chime says who came', async () => {
  const w = world(); const a = seated(w, 'Anna'); const b = w.make('<img src=x>'); const c = w.make('Cleo'); w.party([a, b]);
  await a.call.join(); await b.call.join(); await settle();
  assert.match(a.panel.badge.text, /Mic on/);
  assert.match(a.panel.badge.text, /Can hear you: <img src=x>/);
  w.party([a, b, c]);
  assert.match(a.panel.notes.text, /Cleo joined the party\./);
  await c.call.join(); await settle();
  assert.match(a.panel.badge.text, /Can hear you: <img src=x> and Cleo/);
  assert.match(a.panel.notes.text, /Cleo is in the voice call\./);
  assert.ok(a.view.tones.length >= 2, 'a chime');
  assert.ok(a.panel.notes.children.length <= 3);
  a.panel.badge.press('Mute (V)');
  await settle();
  assert.match(a.panel.badge.text, /Mic muted/);
  assert.match(a.panel.badge.text, /Muted\. When you unmute, <img src=x> and Cleo can hear you\./);
  assert.equal(listNames(['A', 'B', 'C']), 'A, B and C');
});

test('V mutes while you are in the call, not while you type, and Escape closes the notice only', async () => {
  const w = world(); const a = seated(w, 'Anna'); const b = w.make('Ben'); w.party([a, b]);
  assert.equal(a.view.key('KeyV').prevented, false, 'not in the call');
  await a.call.join(); await settle();
  assert.equal(a.view.key('KeyV').prevented, true);
  assert.equal(a.call.muted, true);
  a.view.key('KeyV');
  assert.equal(a.call.muted, false);
  for (const more of [{ repeat: true }, { ctrlKey: true }, { metaKey: true }, { altKey: true }]) a.view.key('KeyV', more);
  a.view.doc.activeElement = { tagName: 'INPUT' };
  a.view.key('KeyV');
  assert.equal(a.call.muted, false);
  a.call.leave(); a.tab.clear(); a.view.doc.activeElement = a.view.body;
  a.panel.requestJoin();
  assert.equal(a.view.key('Escape').stopped, true);
  assert.equal(a.panel.card.hidden, true);
  assert.equal(a.view.key('Escape').stopped, false, 'with no notice up, Escape is left alone');
});

test('"Silence NAME" stops that voice on this page only', async () => {
  const w = world(); const a = seated(w, 'Anna'); const b = seated(w, 'Ben'); w.party([a, b]);
  await a.call.join(); await b.call.join(); await settle();
  assert.equal(a.view.audios.length, 1);
  assert.equal(a.view.audios[0].paused, false);
  assert.ok(!a.panel.badge.buttons().some((button) => button.textContent === 'Silence Ben'), 'the badge over the game stays small');
  a.panel.badge.press('People');
  assert.ok(a.panel.box.buttons().some((button) => button.textContent === 'Silence Ben'), 'the lobby box always has it');
  a.panel.badge.press('Silence Ben');
  assert.equal(a.view.audios[0].muted, true);
  assert.equal(b.view.audios[0].muted, false);
  assert.match(a.panel.badge.text, /silenced by you/);
  a.panel.badge.press('Hear Ben again');
  assert.equal(a.view.audios[0].muted, false);
  b.call.leave(); await settle();
  assert.equal(a.view.audios[0].paused, true, 'the player goes with the voice');
});

test('with the switch off the page shows no voice control and V does nothing', async () => {
  const w = world(); const a = seated(w, 'Anna', { on: false }); const b = w.make('Ben'); w.party([a, b]);
  await b.call.join(); await settle();
  assert.deepEqual([a.panel.badge.hidden, a.panel.box.hidden, a.panel.card.hidden], [true, true, true]);
  assert.match(a.view.options.className, /hidden/);
  assert.match(a.view.hint.className, /hidden/);
  a.panel.requestJoin(); a.panel.toggle();
  assert.equal(a.panel.card.hidden, true);
  assert.equal(a.view.key('KeyV').prevented, false);
  assert.equal(a.mic.asked, 0);
  const on = seated(world(), 'Cleo');
  assert.doesNotMatch(on.view.hint.className, /hidden/);
});

test('news from the call changes the page in place: a button that is being pressed stays, and so does the notice', async () => {
  const w = world(); const a = seated(w, 'Anna'); const b = w.make('Ben'); const c = w.make('Cleo'); w.party([a, b, c]);
  const find = (where, label) => where.buttons().find((button) => button.textContent === label);
  a.panel.box.press('Join voice');
  const [yes, no] = [find(a.panel.card, 'Join voice'), find(a.panel.card, 'Not now')];
  assert.equal(a.view.doc.activeElement, no);
  await b.call.join(); await settle(); b.call.setMuted(true); await settle(); // the call changes under the notice
  assert.equal(find(a.panel.card, 'Join voice'), yes);
  assert.equal(find(a.panel.card, 'Not now'), no);
  yes.click(); await settle();
  assert.equal(a.call.joined, true);

  a.panel.badge.press('People');
  const [silence, leave, mute] = ['Silence Ben', 'Leave', 'Mute (V)'].map((label) => find(a.panel.badge, label));
  const inLobby = find(a.panel.box, 'Silence Ben');
  b.call.setMuted(false); await settle();
  await c.call.join(); await settle(); // somebody more, with their own row
  assert.equal(find(a.panel.badge, 'Silence Ben'), silence);
  assert.equal(find(a.panel.badge, 'Leave'), leave);
  assert.equal(find(a.panel.box, 'Silence Ben'), inLobby);
  assert.ok(find(a.panel.badge, 'Silence Cleo'));
  mute.click(); await settle();
  assert.equal(find(a.panel.badge, 'Unmute (V)'), mute, 'the same button, with its new words');
  b.call.leave(); await settle();
  assert.equal(find(a.panel.badge, 'Silence Ben'), undefined);
  mute.click(); await settle();
  assert.equal(a.call.muted, false, 'and a button that stayed does what it says now');
});

test('the badge is small over the game and says who cannot be reached; the notice keeps Tab to itself', async () => {
  const w = world(); const a = seated(w, 'Anna'); const b = w.make('Ben'); w.party([a, b]);
  w.dropWhen((entry) => entry.data.kind === 'offer');
  await a.call.join(); await b.call.join(); await settle(); await w.advance(SLOW_MS + HERE_MS);
  assert.match(a.panel.badge.text, /Could not connect to Ben\. This network may block calls\./);
  a.panel.badge.press('People');
  assert.doesNotMatch(a.panel.badge.text, /Could not connect to Ben\. This network may block calls\. \|/, 'said once, by Ben\'s own row');
  assert.match(a.panel.badge.text, /Still trying/);
  a.panel.badge.press('Close list');
  a.call.leave(); a.tab.clear(); a.panel.requestJoin();
  const press = () => a.view.key('Tab');
  const first = a.view.doc.activeElement;
  assert.equal(press().prevented, true);
  const second = a.view.doc.activeElement;
  assert.notEqual(second, first);
  press();
  assert.equal(a.view.doc.activeElement, first);
});

test('V works with a tick box or a slider in hand, not in a text box, and the game does not hear it', async () => {
  const w = world(); const a = seated(w, 'Anna'); const b = w.make('Ben'); w.party([a, b]);
  await a.call.join(); await settle();
  for (const type of ['checkbox', 'range']) {
    a.view.doc.activeElement = { tagName: 'INPUT', type };
    const before = a.call.muted;
    const event = a.view.key('KeyV');
    assert.equal(a.call.muted, !before, type);
    assert.equal(event.stopped, true);
  }
  for (const element of [{ tagName: 'INPUT', type: 'text' }, { tagName: 'INPUT', type: 'password' }, { tagName: 'TEXTAREA' }, { tagName: 'DIV', isContentEditable: true }]) {
    a.view.doc.activeElement = element;
    const before = a.call.muted;
    assert.equal(a.view.key('KeyV').prevented, false);
    assert.equal(a.call.muted, before);
  }
});

test('a public party says why it has no voice call, and offers no button', () => {
  const w = world(); const a = seated(w, 'Anna'); const b = w.make('Ben'); w.party([a, b], 'public');
  assert.equal(a.panel.box.hidden, false);
  assert.match(a.panel.box.text, /only for private parties/);
  assert.equal(a.panel.box.buttons().length, 0);
  assert.equal(a.panel.badge.hidden, true);
  assert.match(a.view.options.className, /hidden/);
});
