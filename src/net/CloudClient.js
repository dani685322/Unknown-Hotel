// Online parties without a server of our own: the same methods, callbacks and messages as WebSocketClient, kept in the
// Firebase Realtime Database. firebase/database.rules.json decides who may write where, and since anybody can write their
// own page, every player's game checks what it receives (partyRules.js): who counts as a member, who leads, who may what.
// The menu and the game cannot tell the two clients apart.
//
// `openStore()` gives the database as the signed-in player: { uid, now(), stamp(), read, write (null removes), key,
// listen(path, onValue), listenLatest(path, child, count, onValue), listenNew(path, sinceKey, onChild),
// removeOnDisconnect, cancelOnDisconnect, onConnected }.
import { BUILD, isOut, readFloor, seedForFloor, lastRoomOf } from '../world/floors.js';
import { readRules } from '../data/houseRules.js';
import { commandsFor, findRole } from '../../Secret Folder/UsernameAdmin.js';
import { ACCOUNT_NAME } from './accountRules.js';
import {
  BUDDY, CHAT_LENGTH, CHAT_MS, CODE_LENGTH, CODE_LETTERS, COOP_LENGTH, COOP_MESSAGES_PER_SECOND, DIFFICULTIES, DOOR_MS, PLACES, START_MS,
  filterChat, mayRelayCoop,
} from './partyRules.js';
import { VOICE_LENGTH, VOICE_ON, cleanVoice, readVoice, voiceAllowance } from './voiceRules.js';

const CONNECTING = 0; const OPEN = 1; const CLOSING = 2; const CLOSED = 3; // the numbers of WebSocket, which the menu asks about
export const TIMES = {
  live: 90, // at most this often: where a player is
  still: 1000, // and this often while nothing changes, so that silence still means gone
  news: 10_000, // how long a message stays before its sender clears it away
  list: 30_000, // the leader keeps the party in the public list this fresh
  stale: 120_000, // older entries of the list belong to pages that are gone
  connect: 12_000,
};
const CODE = new RegExp(`^[${CODE_LETTERS}]{${CODE_LENGTH}}$`);
const LISTED = 20; // parties shown in the public list, the freshest first
const FLOOD_PER_SECOND = COOP_MESSAGES_PER_SECOND + 20; // news a member may send, over time
const FLOOD_BURST = 200; // and at once, as when a slow line catches up
const HELLO_MS = 3000;
const NOTHING = new Set();
const same = (a, b) => String(a).toLowerCase() === String(b).toLowerCase();
const round = (value) => (Number.isFinite(value) ? Math.round(value * 100) / 100 : value);
const inOrder = (members) => (a, b) => (members[a].joinedAt - members[b].joinedAt) || (a < b ? -1 : 1);

/**
 * The members who count, in the order they came: the first of each name, and no more than there are places. A page that
 * writes into the database by hand can add records, so every game works this out the same way for itself.
 */
export function seatsOf(members, bots) {
  const names = new Set();
  const seats = [];
  for (const uid of Object.keys(members ?? {}).sort(inOrder(members))) {
    const name = String(members[uid]?.name).toLowerCase();
    if (seats.length >= PLACES - (bots ? 1 : 0) || names.has(name)) continue;
    names.add(name);
    seats.push(uid);
  }
  return seats;
}

/** Where a player is, without what the database path says anyway, without empty fields, and no longer than it must be. */
function compact({ type, id, name, ...state }) {
  const short = {};
  for (const [key, value] of Object.entries(state)) {
    if (value === false || value === undefined || value === null || (value === 0 && (key === 'downed' || key === 'gold'))) continue;
    short[key] = Array.isArray(value) ? value.map(round) : round(value);
  }
  return short;
}

export class CloudClient {
  constructor({ openStore, username, guest = false, onOpen, onClose, onError, onJoined, onPlayers, onParty, onPublicParties, onModeration, onPartyLeft, onPartyJoined, onPartyStarted, onRoleUpdated, onCoop, onVoice, voiceOn = VOICE_ON, times = TIMES }) {
    Object.assign(this, { openStore, username, guest, onOpen, onClose, onError, onJoined, onPlayers, onParty, onPublicParties, onModeration, onPartyLeft, onPartyJoined, onPartyStarted, onRoleUpdated, onCoop, onVoice, voiceOn, times });
    this.socket = null;
    this.authenticated = false;
    this.store = null;
    this.party = null; // everything about the party this player is in
    this.stops = []; // listeners outside a party
    this.owners = {}; // uid → the mark of the accounts with Owner powers
    this.publicRaw = {};
    this.publicList = [];
    this.entering = false;
    this.sent = { second: 0, count: 0 };
    // Tells this page's seat in a party apart from one the same account takes from another page.
    this.seat = [...crypto.getRandomValues(new Uint8Array(8))].map((byte) => byte.toString(16).padStart(2, '0')).join('');
  }

  /** The name this player has in the party, which for a guest may carry a number. */
  get memberName() { return this.party?.myName; }

  isOwnerUid(uid) { return this.owners[uid] === true || this.owners[uid] === 'main'; }

  connect() {
    if (this.socket && (this.socket.readyState === CONNECTING || this.socket.readyState === OPEN)) return false;
    const socket = { readyState: CONNECTING };
    this.socket = socket;
    this.open(socket).catch((error) => { if (this.socket === socket) this.fail(error); });
    return true;
  }

  async open(socket) {
    const store = await this.openStore();
    if (this.socket !== socket) return;
    this.store = store;
    await this.whenConnected(store);
    if (this.socket !== socket) return;
    socket.readyState = OPEN;
    this.authenticated = true;
    this.onOpen?.();
    let first = true;
    this.stops.push(store.listen('owners', (owners) => {
      const before = this.isOwnerUid(store.uid);
      this.owners = owners ?? {};
      const now = this.isOwnerUid(store.uid);
      if (first) {
        first = false;
        this.onJoined?.({ type: 'joined', username: this.username, role: now ? 'Owner' : this.guest ? 'guest' : '' });
        this.onPlayers?.([]);
      } else if (now !== before) this.onRoleUpdated?.({ type: 'role_updated', username: this.username, role: now ? 'Owner' : 'Player' });
    }));
    this.stops.push(store.listenLatest('public', 'at', LISTED * 2, (list) => { this.publicRaw = list ?? {}; this.listPublicParties(); }));
  }

  whenConnected(store) {
    return new Promise((resolve, reject) => {
      let stop = null;
      const timer = setTimeout(() => { stop?.(); reject(new Error('The online service did not answer. Check the internet.')); }, this.times.connect);
      stop = store.onConnected((connected) => {
        if (!connected) return;
        clearTimeout(timer);
        resolve();
        queueMicrotask(() => stop?.());
      });
    });
  }

  fail(error) {
    const socket = this.socket;
    if (socket) socket.readyState = CLOSED;
    this.socket = null;
    this.authenticated = false;
    this.onError?.(error?.message ?? 'Could not reach the online service.');
    this.onClose?.();
  }

  ready() { return this.socket?.readyState === OPEN && Boolean(this.store); }

  /** The public parties as last heard, without those whose leader has not been heard from for a while. */
  listPublicParties() {
    if (!this.store) return;
    const now = this.store.now();
    const byCode = new Map();
    for (const entry of Object.values(this.publicRaw)) {
      if (!entry || !CODE.test(entry.code) || !(now - entry.at < this.times.stale) || !(entry.members >= 1)) continue;
      if (!(byCode.get(entry.code)?.at >= entry.at)) byCode.set(entry.code, entry);
    }
    this.publicList = [...byCode.values()].sort((a, b) => b.at - a.at).slice(0, LISTED)
      .map((party) => ({ code: party.code, name: String(party.name), leader: String(party.leader), members: Math.min(PLACES, Number(party.members)), difficulty: DIFFICULTIES.includes(party.difficulty) ? party.difficulty : 'Normal', floor: readFloor(party.floor) }));
    this.onPublicParties?.(this.publicList);
  }

  // ---- Opening, joining and leaving ----

  makeCode() {
    const bytes = crypto.getRandomValues(new Uint8Array(CODE_LENGTH));
    return [...bytes].map((byte) => CODE_LETTERS[byte % CODE_LETTERS.length]).join('');
  }

  memberRecord(name) { return { name, joinedAt: this.store.stamp(), build: BUILD, guest: this.guest, seat: this.seat }; }

  /** Opening or joining: one at a time, and nothing of it stays if the lobby is closed on the way. */
  enterParty(work) {
    if (!this.ready()) return Promise.resolve();
    if (this.party || this.entering) { this.onError?.('Leave your current party first.'); return Promise.resolve(); }
    this.entering = true;
    const socket = this.socket;
    const gone = () => this.socket !== socket || socket.readyState !== OPEN;
    this.entry = work(gone).finally(() => { this.entering = false; });
    return this.entry;
  }

  createParty(name, visibility, difficulty) {
    return this.enterParty(async (gone) => {
      const mine = this.store.uid;
      const info = {
        name: (typeof name === 'string' && name.trim().slice(0, 30)) || `${this.username}'s party`,
        visibility: visibility === 'public' ? 'public' : 'private',
        leader: mine,
        difficulty: DIFFICULTIES.includes(difficulty) ? difficulty : 'Normal',
        rules: '[]', floor: 1, bots: 0, build: BUILD, createdAt: this.store.stamp(),
      };
      try {
        for (let attempt = 0; ; attempt++) {
          const code = this.makeCode();
          try {
            await this.store.write(`parties/${code}`, { info, members: { [mine]: this.memberRecord(this.username) } });
          } catch (error) {
            if (attempt >= 3) throw error; // a code somebody has is refused, so try another
            continue;
          }
          if (gone()) { await this.store.write(`parties/${code}`, null).catch(() => {}); return; }
          await this.enter(code, this.username);
          return;
        }
      } catch (error) {
        if (!gone()) this.onError?.(`The party could not be opened (${error?.message ?? error}).`);
      }
    });
  }

  joinParty(code) {
    return this.enterParty(async (gone) => {
      const wanted = String(code ?? '').trim().toUpperCase();
      if (!CODE.test(wanted)) { this.onError?.('Party code not found.'); return; }
      const base = `parties/${wanted}`;
      const mine = this.store.uid;
      try {
        const info = await this.store.read(`${base}/info`);
        const members = info ? await this.store.read(`${base}/members`) : null;
        if (gone()) return;
        if (!info || !members) { this.onError?.('Party code not found.'); return; }
        const banned = await this.store.read(`${base}/banned`) ?? {};
        if (gone()) return;
        if (banned[mine] !== undefined || Object.values(banned).some((name) => same(name, this.username))) { this.tellModerated('party_banned', 'You are banned from this party.'); return; }
        if (info.build !== BUILD) { this.onError?.('The hotel has been rebuilt. Reload the page, then you can join.'); return; }
        const others = seatsOf(members, info.bots).filter((uid) => uid !== mine);
        if (others.length + (info.bots ? 1 : 0) >= PLACES) { this.onError?.('This party is full. Maximum 4 players.'); return; }
        const name = this.freeName(others.map((uid) => members[uid].name));
        if (!name) { this.onError?.(`Somebody in that party is already called ${this.username}.`); return; }
        await this.store.write(`${base}/members/${mine}`, this.memberRecord(name));
        if (gone()) { await this.store.write(`${base}/members/${mine}`, null).catch(() => {}); return; }
        this.onPartyJoined?.({ type: 'party_joined', code: wanted, name: info.name });
        await this.enter(wanted, name);
      } catch (error) {
        if (!gone()) this.onError?.(`Could not join that party (${error?.message ?? error}).`);
      }
    });
  }

  freeName(taken) {
    const free = (name) => !taken.some((other) => same(other, name));
    if (free(this.username)) return this.username;
    if (!this.guest) return null;
    return [2, 3, 4, 5, 6].map((number) => `${this.username.slice(0, 18)}-${number}`).find(free) ?? null;
  }

  async enter(code, myName) {
    const base = `parties/${code}`;
    const mine = this.store.uid;
    const party = {
      code, base, myName, info: undefined, members: undefined, run: undefined, joinedAt: null, stops: [], runStop: null, watched: new Map(),
      since: this.store.key(`${base}/feed`), heard: new Map(), sent: [], announced: null, outs: new Map(), rates: new Map(), armed: null, arming: Promise.resolve(), liveAt: 0, liveText: '', startedAt: 0,
    };
    this.party = party;
    await this.store.write(`${base}/inbox/${mine}`, null).catch(() => {}); // whispers from before
    if (this.party !== party) return;
    party.stops.push(
      this.store.listen(`${base}/info`, (info) => this.takeInfo(party, info)),
      this.store.listen(`${base}/members`, (members) => this.takeMembers(party, members)),
      this.store.listen(`${base}/kicked/${mine}`, (at) => this.takeKick(party, at)),
      this.store.listenNew(`${base}/inbox/${mine}`, '', (key, value) => this.takeWhisper(party, key, value)),
      this.store.onConnected((connected) => { if (connected && party.dropped) { party.dropped = false; party.armed = null; this.arm(party); } else if (!connected) party.dropped = true; }),
    );
    party.runStop = this.store.listen(`${base}/run`, (run) => this.takeRun(party, run));
    party.timer = setInterval(() => this.listParty(party), this.times.list);
    party.timer?.unref?.();
  }

  leaveParty() { this.leaving = this.leave(true).catch(() => {}); return this.leaving; }

  /** Leaves the party. `tell` says whether the menu hears of it now (else its closing connection tells it). */
  async leave(tell) {
    const party = this.party;
    if (!party) return;
    this.drop(party);
    if (tell) this.onPartyLeft?.();
    const { base } = party;
    const mine = this.store.uid;
    let failed = false;
    const quiet = (promise) => promise.catch(() => { failed = true; });
    await quiet(party.arming);
    const members = await this.store.read(`${base}/members`).catch(() => party.members) ?? {};
    const others = seatsOf(members, party.info?.bots).filter((uid) => uid !== mine);
    const leads = Boolean(party.info && members[mine] && this.leaderOf({ ...party, members }) === mine);
    await quiet(this.store.write(`public/${mine}`, null));
    if (!others.length) { // the last one out takes the party along
      if (!leads) await quiet(this.store.write(`${base}/members/${mine}`, null));
      await quiet(this.store.write(base, null));
    } else {
      if (leads && party.info.leader === mine) await quiet(this.store.write(`${base}/info/leader`, others[0]));
      for (const path of [`live/${mine}`, `feed/${mine}`, `inbox/${mine}`, `members/${mine}`]) await quiet(this.store.write(`${base}/${path}`, null));
    }
    if (failed) return; // what could not be removed now is still removed when the page closes
    await quiet(this.store.cancelOnDisconnect(base));
    await quiet(this.store.cancelOnDisconnect(`public/${mine}`));
  }

  drop(party) {
    this.party = null;
    clearInterval(party.timer);
    for (const stop of party.stops) stop();
    party.runStop?.();
    this.unwatch(party);
  }

  /** Calls off what this page's closing would remove. Used when the page leaves a party without removing anything. */
  callOff(party) {
    const store = this.store;
    return party.arming.then(() => store.cancelOnDisconnect(party.base)).then(() => store.cancelOnDisconnect(`public/${store.uid}`)).catch(() => {});
  }

  tellModerated(kind, message) {
    this.onModeration?.(message);
    this.onError?.(message);
    this.onPartyLeft?.();
  }

  /** The party is gone while this player is still in it. */
  closed(party) {
    if (this.party !== party) return;
    this.drop(party);
    this.onError?.('The party has closed.');
    this.onPartyLeft?.();
  }

  /** Leaves the party and stops listening. The promise ends when the database has heard of it. */
  disconnect() {
    const socket = this.socket;
    if (!socket || socket.readyState >= CLOSING) return this.leaving ?? Promise.resolve();
    socket.readyState = CLOSING;
    this.leaving = Promise.all([this.entry, this.leave(false)]).then(() => {}, () => {});
    for (const stop of this.stops.splice(0)) stop();
    this.authenticated = false;
    queueMicrotask(() => {
      socket.readyState = CLOSED;
      if (this.socket === socket) this.socket = null;
      this.onClose?.();
    });
    return this.leaving;
  }

  // ---- What the database says ----

  takeInfo(party, info) {
    if (this.party !== party) return;
    if (!info) { this.closed(party); return; }
    party.info = info;
    this.settle(party);
  }

  takeMembers(party, members) {
    if (this.party !== party) return;
    const mine = this.store.uid;
    if (!members?.[mine]) { this.lost(party, members); return; }
    party.members = members;
    const record = members[mine];
    if (record.seat !== this.seat) {
      // The same account came in again from another tab or computer: this one steps aside and leaves the seat to it.
      this.drop(party);
      this.callOff(party); // else closing this page would take the other page's seat (or the whole party) along
      this.onError?.('This account joined the party from another page.');
      this.onPartyLeft?.();
      return;
    }
    party.joinedAt = record.joinedAt;
    party.rejoining = false;
    this.settle(party);
  }

  /** My own seat is gone: sent away, or the line dropped and the server cleared it away. */
  async lost(party, members) {
    if (!members) { this.closed(party); return; }
    if (party.rejoining) return;
    const mine = this.store.uid;
    party.rejoining = true;
    const [banned, kicked] = await Promise.all([
      this.store.read(`${party.base}/banned/${mine}`).catch(() => null),
      this.store.read(`${party.base}/kicked/${mine}`).catch(() => null),
    ]);
    if (this.party !== party) return;
    if (banned !== null && banned !== undefined) { this.drop(party); this.tellModerated('party_banned', 'You were banned from this party.'); return; }
    if (kicked > (party.joinedAt ?? 0)) { this.drop(party); this.tellModerated('party_kicked', 'You were kicked from this party.'); return; }
    const now = Date.now();
    party.rejoins = (party.rejoins ?? []).filter((time) => now - time < 60_000);
    if (party.rejoins.length >= 3) { this.drop(party); this.onError?.('The connection to the party was lost.'); this.onPartyLeft?.(); return; }
    party.rejoins.push(now);
    party.joinedAt = null;
    party.armed = null;
    await this.store.write(`${party.base}/members/${mine}`, this.memberRecord(party.myName)).then(() => this.listenAgain(party), () => this.closed(party));
  }

  /** While the seat was gone, the database stopped the listening that only members may do: start it afresh. */
  listenAgain(party) {
    if (this.party !== party) return;
    party.runStop?.();
    this.unwatch(party);
    party.since = this.store.key(`${party.base}/feed`); // old news stays old
    party.runStop = this.store.listen(`${party.base}/run`, (run) => this.takeRun(party, run));
    this.settle(party);
  }

  takeKick(party, at) {
    if (this.party !== party || !at || !(at > (party.joinedAt ?? Infinity))) return;
    this.store.read(`${party.base}/banned/${this.store.uid}`).catch(() => null).then((banned) => {
      if (this.party !== party) return;
      this.drop(party);
      this.tellModerated(banned ? 'party_banned' : 'party_kicked', banned ? 'You were banned from this party.' : 'You were kicked from this party.');
    });
  }

  takeRun(party, run) {
    if (this.party !== party) return;
    const before = party.run;
    party.run = run ?? null;
    if (before !== undefined && run && run.n !== before?.n) party.outs.clear();
    this.settle(party);
  }

  seats(party) { return seatsOf(party.members, party.info?.bots); }

  /** The leader is whom the party says, or when they are gone, whoever has been here longest. */
  leaderOf(party) {
    const seats = this.seats(party);
    return seats.includes(party.info.leader) ? party.info.leader : seats[0];
  }

  /** There is no room for this player after all: two came in at once, or somebody with the same name was first. */
  stepOut(party) {
    const mine = this.store.uid;
    const taken = this.seats(party).some((uid) => same(party.members[uid].name, party.myName));
    this.drop(party);
    this.callOff(party).then(() => Promise.all(['live', 'feed', 'inbox', 'members'].map((part) => this.store.write(`${party.base}/${part}/${mine}`, null).catch(() => {}))));
    this.onError?.(taken ? `Somebody in that party is already called ${party.myName}.` : 'This party is full. Maximum 4 players.');
    this.onPartyLeft?.();
  }

  /** After a change: who is in, who leads, what happens if the line drops, the public list, and one message to the menu. */
  settle(party) {
    if (party.pending) return;
    party.pending = true;
    queueMicrotask(() => {
      party.pending = false;
      if (this.party !== party || !party.info || !party.members || party.run === undefined) return;
      const mine = this.store.uid;
      const seats = this.seats(party);
      if (!seats.includes(mine)) { if (party.members[mine]) this.stepOut(party); return; }
      for (const uid of seats) if (uid !== mine && !party.watched.has(uid)) this.watch(party, uid);
      for (const uid of [...party.watched.keys()]) if (!seats.includes(uid)) this.unwatch(party, uid);
      const leader = this.leaderOf(party);
      if (leader === mine && party.info.leader !== mine && !party.claiming) {
        party.claiming = true;
        this.store.write(`${party.base}/info/leader`, mine).catch(() => {}).finally(() => { party.claiming = false; });
      }
      const speed = party.info.speed;
      if (leader === mine && speed && !seats.some((uid) => party.members[uid].name === speed.from)) {
        this.store.write(`${party.base}/info/speed`, null).catch(() => {}); // their speed goes with them
      }
      this.arm(party);
      this.listParty(party);
      this.tell(party);
    });
  }

  /** What the database removes by itself if this page closes or loses the internet. One at a time, in order. */
  arm(party) {
    party.arming = party.arming.then(() => this.armNow(party));
    return party.arming;
  }

  async armNow(party) {
    if (this.party !== party || !party.members || !party.info) return;
    const mine = this.store.uid;
    const alone = this.seats(party).length <= 1 && this.leaderOf(party) === mine;
    if (party.armed === alone) return;
    party.armed = alone;
    try {
      await this.store.cancelOnDisconnect(party.base);
      await this.store.cancelOnDisconnect(`public/${mine}`);
      if (this.party !== party) return;
      for (const path of [`live/${mine}`, `feed/${mine}`, `inbox/${mine}`, `members/${mine}`]) await this.store.removeOnDisconnect(`${party.base}/${path}`);
      await this.store.removeOnDisconnect(`public/${mine}`);
      if (alone && this.party === party) await this.store.removeOnDisconnect(party.base);
    } catch { party.armed = null; }
  }

  /** The leader's page keeps its own entry of the public list, and nobody else's. */
  listParty(party) {
    if (this.party !== party || !party.info || !party.members) return;
    const mine = this.store.uid;
    const path = `public/${mine}`;
    if (party.info.visibility !== 'public' || this.leaderOf(party) !== mine || party.info.leader !== mine) {
      if (party.listed) this.store.write(path, null).catch(() => {});
      party.listed = null;
      return;
    }
    const entry = {
      code: party.code, name: party.info.name, leader: party.myName, members: this.seats(party).length + (party.info.bots ? 1 : 0),
      difficulty: party.info.difficulty ?? 'Normal', floor: readFloor(party.info.floor),
    };
    const text = JSON.stringify(entry);
    const now = this.store.now();
    if (party.listed?.text === text && now - party.listed.at < this.times.list) return;
    party.listed = { text, at: now };
    this.store.write(path, { ...entry, at: this.store.stamp() }).catch(() => {});
  }

  /** The party as the server would tell it. */
  message(party) {
    const { info, members, run } = party;
    const seats = this.seats(party);
    const rules = (text) => { try { return readRules(JSON.parse(text)); } catch { return []; } };
    // The leader writes the speed down, so it counts only when it names somebody here who may set it.
    const speed = seats.some((uid) => members[uid].name === info.speed?.from && !members[uid].guest && this.isOwnerUid(uid)) ? info.speed : null;
    return {
      type: 'party',
      code: party.code,
      name: info.name,
      visibility: info.visibility,
      leader: members[this.leaderOf(party)].name,
      members: seats.map((uid) => members[uid].name),
      // Whose place each name is: it changes when somebody comes in (again), so a voice call cannot stay with another person.
      seats: Object.fromEntries(seats.map((uid) => [members[uid].name, `${uid} ${members[uid].joinedAt}`])),
      guests: seats.filter((uid) => members[uid].guest).map((uid) => members[uid].name),
      bots: info.bots ? [BUDDY] : [],
      difficulty: info.difficulty ?? 'Normal',
      rules: rules(info.rules),
      floor: readFloor(info.floor),
      run: run ? { difficulty: run.difficulty, rules: rules(run.rules), floor: readFloor(run.floor) } : null,
      started: Boolean(run),
      finished: Boolean(run?.finished),
      speed,
      runSeed: run?.seed ?? null,
      roomIndex: run?.room ?? 0,
    };
  }

  tell(party) {
    const message = this.message(party);
    if (party.run && party.run.n !== party.announced) {
      const startedNow = party.announced !== null;
      party.announced = party.run.n;
      if (startedNow) this.onPartyStarted?.({ ...message, type: 'party_started' });
    } else if (!party.run) party.announced = 0;
    this.onParty?.(message);
  }

  // ---- Shared runs ----

  /** The commands a member's account may use: only the accounts the database marks as Owner have any. */
  commandsOf(uid) {
    return commandsFor('member', this.isOwnerUid(uid) ? 'Owner' : '', { byName: false });
  }

  uidOf(party, name) {
    return this.seats(party).find((uid) => same(party.members[uid].name, name)) ?? null;
  }

  watch(party, uid) {
    party.watched.set(uid, [
      this.store.listen(`${party.base}/live/${uid}`, (text) => { if (text) this.take(party, uid, text, false, 'state'); }),
      this.store.listenNew(`${party.base}/feed/${uid}`, party.since, (key, text) => {
        if (key <= (party.heard.get(uid) ?? '')) return; // heard already, before they dropped out for a moment
        party.heard.set(uid, key);
        this.take(party, uid, text, false);
      }),
    ]);
  }

  unwatch(party, only) {
    for (const [uid, stops] of party.watched) {
      if (only !== undefined && uid !== only) continue;
      for (const stop of stops) stop();
      party.watched.delete(uid);
      party.outs.delete(uid);
    }
  }

  takeWhisper(party, key, value) {
    if (this.party !== party) return;
    this.store.write(`${party.base}/inbox/${this.store.uid}/${key}`, null).catch(() => {});
    if (!value || typeof value.d !== 'string') return;
    const voice = readVoice(value.d); // a call is set up in the lobby too, so this comes before the run
    if (voice) this.takeVoice(party, value.from, voice);
    else this.take(party, value.from, value.d, true);
  }

  /** A voice-call message from another member, in a private party only. Who sent it is what the database says. */
  takeVoice(party, uid, message) {
    if (!this.voiceOn || uid === this.store.uid || party.info?.visibility !== 'private' || !party.members || !this.seats(party).includes(uid)) return;
    if (voiceAllowance(party.rates, `voice ${uid}`)) this.onVoice?.(party.members[uid].name, message);
  }

  /** A voice-call message to one member, through their inbox. Only in private parties. */
  sendVoice(data, to) {
    const party = this.party;
    const message = cleanVoice(data);
    if (!this.voiceOn || !this.ready() || !message || party?.info?.visibility !== 'private' || !party.members) return false;
    const uid = this.uidOf(party, to);
    const text = JSON.stringify(message);
    if (!uid || uid === this.store.uid || text.length > VOICE_LENGTH) return false;
    const path = `${party.base}/inbox/${uid}`;
    this.store.write(`${path}/${this.store.key(path)}`, { from: this.store.uid, d: text }).catch(() => {});
    return true;
  }

  /** Whether a member sends more news than a game ever does. */
  flooding(party, uid) {
    const now = Date.now();
    const rate = party.rates.get(`all ${uid}`) ?? { left: FLOOD_BURST, at: now };
    const left = Math.min(FLOOD_BURST, rate.left + ((now - rate.at) / 1000) * FLOOD_PER_SECOND);
    party.rates.set(`all ${uid}`, { left: left < 1 ? left : left - 1, at: now });
    return left < 1;
  }

  /** A message from another member, checked as the server checks it. */
  take(party, uid, text, whisper, type) {
    if (this.party !== party || uid === this.store.uid || typeof text !== 'string' || text.length > COOP_LENGTH) return;
    if (!party.run || !party.info || !party.members || !this.seats(party).includes(uid)) return;
    if (type !== 'state' && this.flooding(party, uid)) return; // where somebody is, is one value: it cannot pile up
    const member = party.members[uid];
    let data;
    try { data = JSON.parse(text); } catch { return; }
    if (!data || typeof data !== 'object' || Array.isArray(data)) return;
    if (type) data.type = type;
    if (typeof data.type !== 'string') return;
    const leader = this.leaderOf(party);
    const commands = member.guest ? NOTHING : this.commandsOf(uid); // Owner powers belong to accounts
    if (!mayRelayCoop(data, { leader: leader === uid, may: (command) => commands.has(command) })) return;
    if (data.type === 'hello') {
      if (Date.now() - (party.rates.get(`hello ${uid}`) ?? 0) < HELLO_MS) return;
      party.rates.set(`hello ${uid}`, Date.now());
    }
    if (data.type === 'doorOpened') {
      if (!(Number.isInteger(data.newRoomNum) && data.newRoomNum >= 1 && data.newRoomNum <= lastRoomOf(party.run.seed) + 1)) return;
      if (!commands.has('open')) {
        const rate = party.rates.get(`door ${uid}`);
        if (rate && data.newRoomNum !== rate.door && Date.now() - rate.at < DOOR_MS) return;
        party.rates.set(`door ${uid}`, { door: data.newRoomNum, at: Date.now() });
      }
    }
    if (data.type === 'state') this.noteOut(party, uid, data);
    const relayed = { ...data, id: member.name, name: member.name };
    if (data.type === 'chat') {
      const last = party.rates.get(`chat ${uid}`) ?? 0;
      if (Date.now() - last < CHAT_MS) return;
      party.rates.set(`chat ${uid}`, Date.now());
      relayed.text = filterChat(String(data.text ?? '')).slice(0, CHAT_LENGTH);
      relayed.role = !member.guest && this.isOwnerUid(uid) ? 'Owner' : '';
      relayed.whisper = whisper;
    }
    if (data.type === 'admin' && data.command === 'speed' && !whisper && leader === this.store.uid) this.keepSpeed(party, data.args, member.name);
    this.onCoop?.(member.name, relayed);
  }

  /** Whether everybody is out: as on the server, the leader's own position decides. */
  noteOut(party, uid, data) {
    if (data.roomNum === undefined || !party.run) return;
    party.outs.set(uid, isOut(data.roomNum, party.run.seed));
    const mine = this.store.uid;
    if (uid !== mine || this.leaderOf(party) !== mine) return;
    const out = party.outs.get(mine);
    if (out !== party.run.finished && party.finishing !== out) {
      party.finishing = out;
      this.store.write(`${party.base}/run/finished`, out).catch(() => {}).finally(() => { party.finishing = undefined; });
    }
  }

  /** The speed somebody with Owner powers set for everybody, for those who come later. The leader writes it down. */
  keepSpeed(party, args, from) {
    const value = Number(args?.[0]);
    if (args?.[0] === undefined || !Number.isFinite(value) || value < 0 || value > 4) return;
    this.store.write(`${party.base}/info/speed`, value === 1 ? null : { value, from }).catch(() => {});
  }

  within(most) {
    const second = Math.floor(Date.now() / 1000);
    if (this.sent.second !== second) this.sent = { second, count: 0 };
    this.sent.count += 1;
    return this.sent.count <= most;
  }

  /** Sends a shared-run message to the rest of the party, or to one member when `to` is given. */
  sendCoop(data, to) {
    const party = this.party;
    if (!this.ready() || !party?.run || !party.members || !party.info || !data || typeof data !== 'object') return false;
    const mine = this.store.uid;
    const commands = this.commandsOf(mine);
    if (!mayRelayCoop(data, { leader: this.leaderOf(party) === mine, may: (command) => commands.has(command) })) return false;
    if (data.type === 'state') {
      this.noteOut(party, mine, data);
      if (to === undefined) return this.sendWhere(party, data);
    }
    const text = JSON.stringify(data);
    if (text.length > COOP_LENGTH || !this.within(COOP_MESSAGES_PER_SECOND)) return false;
    if (data.type === 'admin' && data.command === 'speed' && to === undefined && this.leaderOf(party) === mine) this.keepSpeed(party, data.args, party.myName);
    if (to !== undefined) {
      const uid = this.uidOf(party, to);
      if (!uid) return false;
      const path = `${party.base}/inbox/${uid}`;
      this.store.write(`${path}/${this.store.key(path)}`, { from: mine, d: text }).catch(() => {});
      return true;
    }
    const path = `${party.base}/feed/${mine}`;
    const key = this.store.key(path);
    this.store.write(`${path}/${key}`, text).catch(() => {});
    this.clearNews(party, key);
    return true;
  }

  clearNews(party, key) {
    const now = Date.now();
    party.sent.push({ key, at: now });
    while (party.sent.length && now - party.sent[0].at > this.times.news) {
      this.store.write(`${party.base}/feed/${this.store.uid}/${party.sent.shift().key}`, null).catch(() => {});
    }
  }

  /** Where this player is: one place in the database that is written over. */
  sendWhere(party, data) {
    const state = compact(data);
    const { at, ...rest } = state;
    const still = JSON.stringify(rest);
    const now = Date.now();
    if (now - party.liveAt < this.times.live || (still === party.liveText && now - party.liveAt < this.times.still)) return true; // the next one will say it
    party.liveAt = now;
    party.liveText = still;
    const text = JSON.stringify(state);
    if (text.length <= 2000) this.store.write(`${party.base}/live/${this.store.uid}`, text).catch(() => {});
    return true;
  }

  startParty(seed) {
    const party = this.party;
    if (!this.ready() || !party?.info || !party.members) return false;
    const mine = this.store.uid;
    if (this.leaderOf(party) !== mine) { this.onError?.('Only the party leader can start the game.'); return false; }
    const members = this.seats(party).map((uid) => party.members[uid]);
    if (members.length + (party.info.bots ? 1 : 0) < 2) { this.onError?.('At least 2 people or bots are required to start.'); return false; }
    const behind = members.filter((member) => member.build !== BUILD).map((member) => member.name);
    if (behind.length) { this.onError?.(`${behind.join(', ')} still ${behind.length === 1 ? 'has' : 'have'} an older page open. Reload it, then the night can begin.`); return false; }
    if (Date.now() - party.startedAt < START_MS) return true; // a double click: the first one counts
    party.startedAt = Date.now();
    const chosen = Number(seed);
    const mayChoose = Number.isInteger(chosen) && chosen >= 1 && chosen <= 999_999 && this.commandsOf(mine).has('seed');
    const floor = readFloor(party.info.floor);
    const run = {
      n: (party.run?.n ?? 0) + 1,
      seed: seedForFloor(mayChoose ? chosen : crypto.getRandomValues(new Uint32Array(1))[0] || 1, floor), // the seed says which floor it is
      difficulty: party.info.difficulty ?? 'Normal', rules: party.info.rules ?? '[]', floor, room: 0, finished: false, startedAt: this.store.stamp(),
    };
    party.outs.clear();
    this.store.write(`${party.base}/run`, run).catch((error) => this.onError?.(`The run could not start (${error?.message ?? error}).`));
    return true;
  }

  sendRoomState(roomIndex) {
    const party = this.party;
    if (!party?.run || !party.members || this.leaderOf(party) !== this.store.uid || !Number.isInteger(roomIndex)) return;
    this.store.write(`${party.base}/run/room`, Math.max(0, Math.min(lastRoomOf(party.run.seed), roomIndex))).catch(() => {});
  }

  // ---- The leader's buttons ----

  /** Runs `change(party)` when this player leads the party. */
  asLeader(change, refusal) {
    const party = this.party;
    if (!this.ready() || !party?.info || !party.members) return;
    if (this.leaderOf(party) !== this.store.uid) { if (refusal) this.onError?.(refusal); return; }
    Promise.resolve(change(party)).catch((error) => this.onError?.(error?.message ?? 'That did not work.'));
  }

  setInfo(party, field, value) { return this.store.write(`${party.base}/info/${field}`, value); }

  setRules(rules) { this.asLeader((party) => this.setInfo(party, 'rules', JSON.stringify(readRules(rules)))); }

  setFloor(floor) { this.asLeader((party) => this.setInfo(party, 'floor', readFloor(floor))); }

  setDifficulty(difficulty) { if (DIFFICULTIES.includes(difficulty)) this.asLeader((party) => this.setInfo(party, 'difficulty', difficulty)); }

  makeLeader(username) {
    this.asLeader((party) => {
      const uid = this.uidOf(party, username);
      return uid ? this.setInfo(party, 'leader', uid) : undefined;
    }, 'Only the party leader can transfer leadership.');
  }

  addBot() {
    this.asLeader((party) => {
      if (this.seats(party).length + (party.info.bots ? 1 : 0) >= PLACES) { this.onError?.('This party is full. Maximum 4 players.'); return undefined; }
      if (party.info.bots) { this.onError?.('A party can have one bot.'); return undefined; }
      return this.setInfo(party, 'bots', 1);
    }, 'Only the party leader can add bots.');
  }

  removeBot() { this.asLeader((party) => this.setInfo(party, 'bots', 0), 'Only the party leader can remove bots.'); }

  kickMember(username) { this.sendAway(username, false); }

  banMember(username) { this.sendAway(username, true); }

  sendAway(username, ban) {
    this.asLeader(async (party) => {
      const uid = this.uidOf(party, username);
      if (!uid || uid === this.store.uid) return;
      if (ban) await this.store.write(`${party.base}/banned/${uid}`, party.members[uid].name);
      await this.store.write(`${party.base}/kicked/${uid}`, this.store.stamp());
      for (const path of [`members/${uid}`, `live/${uid}`, `feed/${uid}`, `inbox/${uid}`]) await this.store.write(`${party.base}/${path}`, null);
    }, 'Only the party leader can moderate members.');
  }

  // ---- Roles ----

  promoteUser(username, role) {
    const wanted = findRole(role);
    if (!this.ready() || !this.commandsOf(this.store.uid).has('role')) { this.onError?.('You are not allowed to change roles.'); return false; }
    if (!wanted || !ACCOUNT_NAME.test(String(username ?? ''))) { this.onError?.('Choose a player and a role.'); return false; }
    this.changeRole(String(username), wanted).catch(() => this.onError?.('Only the main owner can give or take away the Owner role.'));
    return true;
  }

  async changeRole(username, role) {
    const uid = await this.store.read(`names/${username.toLowerCase()}`);
    if (!uid) { this.onError?.(`There is no account called ${username}. They sign up on the Party screen first.`); return; }
    if (uid === this.store.uid) { this.onError?.('You cannot change your own role.'); return; }
    await this.store.write(`owners/${uid}`, role === 'Owner' ? true : null);
    this.onRoleUpdated?.({ type: 'role_updated', username, role, promotedBy: this.username });
  }

  inviteUser() {
    this.onError?.('Nobody needs an invitation here: friends sign up on the Party screen.');
    return true;
  }

  // The one-file game has no use for these; they are here so that both kinds of client answer the same calls.
  sendChat() {}
  sendGameChat() { return false; }
  sendGameTyping() { return false; }
  sendPlayerState() {}
  sendGamePlayerState() {}
}

export default CloudClient;
