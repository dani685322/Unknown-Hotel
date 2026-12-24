// The voice call of one party: who is in it, and one peer connection to each of them. No page elements here (those are
// in ui/VoicePanel.js), and everything from the browser can be swapped in a test. The microphone is asked for in join()
// and nowhere else, and nothing is ever recorded.
import {
  CANDIDATES, DROPPED_MS, GONE_MS, HERE_MS, RETRY_MS, SLOW_MS, STUN, VOICE_ON,
  cleanVoice, isCaller, micTrouble, newId, usableCandidate, voiceAllowance, voiceOpen, withoutCandidates,
} from './voiceRules.js';

export class VoiceCall {
  constructor({
    send, onChange = () => {}, onNotice = () => {}, on = VOICE_ON, iceServers = [{ urls: STUN }], now = () => Date.now(),
    media = () => globalThis.navigator?.mediaDevices, peerClass = () => globalThis.RTCPeerConnection,
    every = (run, ms) => setInterval(run, ms), stopEvery = (timer) => clearInterval(timer),
  }) {
    Object.assign(this, { send, onChange, onNotice, on, iceServers, now, media, peerClass, every, stopEvery });
    this.party = null; // { code, visibility, members, seats }
    this.me = '';
    this.wasPublic = new Set(); // codes that were ever listed
    this.people = new Map(); // name → whoever said they are in the call
    this.fresh = new Map(); // name → how many new connections they may still cause
    this.arrivals = new Map(); // name → how many new sessions of theirs are still taken
    this.announced = new Map(); // what was announced → how often it may still be
    this.silenced = new Set(); // names this player does not want to hear, for as long as the page is open
    this.told = new Map(); // name → the session of theirs that was last announced
    this.joined = false;
    this.asking = 0; // the number of the join that waits for the browser
    this.asked = 0;
    this.sid = '';
    this.stream = null;
    this.muted = false;
    this.problem = '';
    this.clock = null;
  }

  get open() { return this.on && voiceOpen(this.party, this.wasPublic); }

  mates() { return this.party?.members.filter((name) => name !== this.me) ?? []; }

  /** Every change of the party goes through here: leaving, kicking, another code, a list entry. */
  setParty(party, me) {
    const before = this.mates();
    const seats = this.party?.seats;
    const entered = party?.code !== this.party?.code || me !== this.me; // another party, or none, or another name
    if (party?.visibility === 'public') this.wasPublic.add(party.code);
    if (entered) this.end();
    this.party = party ? { code: party.code, visibility: party.visibility, members: [...(party.members ?? [])], seats: new Map(Object.entries(party.seats ?? {})) } : null;
    this.me = me;
    if (!this.open) { this.end(); this.onChange(); return; }
    // The same name in somebody else's place (the online parties say whose it is): that is another person.
    const moved = new Set(entered ? [] : this.mates().filter((name) => before.includes(name) && seats.get(name) !== this.party.seats.get(name)));
    for (const name of [...this.people.keys()]) if (!this.mates().includes(name) || moved.has(name)) this.forget(name);
    if (!entered) {
      for (const name of this.mates()) {
        if (before.includes(name) && !moved.has(name)) continue;
        this.announce('party', name);
        if (this.joined) this.hello(name);
      }
    }
    this.clock ??= this.every(() => this.tick(), HERE_MS);
    this.onChange();
  }

  /** Only ever called from a button. */
  async join() {
    if (!this.open || this.joined || this.asking) return;
    if (!this.peerClass()) { this.problem = 'This browser cannot make voice calls.'; this.onChange(); return; }
    const attempt = this.asking = ++this.asked;
    this.problem = '';
    this.onChange();
    let stream = null;
    let problem = '';
    try {
      const devices = this.media();
      if (!devices?.getUserMedia) problem = micTrouble();
      else stream = await devices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true }, video: false });
    } catch (error) { problem = micTrouble(error); }
    if (this.asking !== attempt) { stream?.getTracks().forEach((track) => track.stop()); return; } // left while the browser was asking
    Object.assign(this, { asking: 0, joined: true, muted: false, stream, problem, sid: newId() });
    for (const track of stream?.getAudioTracks() ?? []) track.addEventListener?.('ended', () => this.micGone(stream));
    for (const person of this.people.values()) person.since = this.now();
    for (const name of this.mates()) this.hello(name);
    this.onChange();
  }

  /** The microphone was unplugged, or its permission taken back: carry on listening. */
  micGone(stream) {
    if (this.stream !== stream) return;
    this.stream = null;
    this.muted = false;
    this.problem = 'The microphone stopped. Leave voice and join again to use it.';
    for (const name of this.mates()) this.hello(name);
    this.onChange();
  }

  leave() {
    if (this.joined) for (const name of this.mates()) this.send(name, { type: 'voice', kind: 'leave', sid: this.sid });
    this.hangUp();
    this.onChange();
  }

  /** The microphone off and every connection closed. Who else is in the call stays known. */
  hangUp() {
    this.stream?.getTracks().forEach((track) => track.stop());
    Object.assign(this, { asking: 0, joined: false, muted: false, stream: null, problem: '', sid: '' });
    for (const person of this.people.values()) this.drop(person);
  }

  /** Out of everything: the party is left, or has no voice. */
  end() {
    this.hangUp();
    this.people.clear();
    this.told.clear();
    this.arrivals.clear();
    this.announced.clear();
    if (this.clock !== null) this.stopEvery(this.clock);
    this.clock = null;
  }

  setMuted(muted) {
    if (!this.joined || !this.stream) return;
    this.muted = Boolean(muted);
    for (const track of this.stream.getAudioTracks()) track.enabled = !this.muted;
    for (const name of this.mates()) this.hello(name);
    this.onChange();
  }

  /** Stops playing one member's voice on this computer only. */
  silence(name, silenced) {
    if (silenced) this.silenced.add(name);
    else this.silenced.delete(name);
    this.onChange();
  }

  /** A note and a chime, three in a row and then one in twenty seconds: coming and going cannot fill the screen. */
  announce(kind, name) {
    if (voiceAllowance(this.announced, `${kind} ${name}`, this.now(), 3, 0.05)) this.onNotice({ kind, name });
  }

  hello(name) { this.send(name, { type: 'voice', kind: 'here', sid: this.sid, muted: this.muted, mic: Boolean(this.stream) }); }

  /** A message from another member. The server or the database has said who they are; `name` never comes from the message. */
  take(name, data) {
    const message = cleanVoice(data);
    if (!message || !this.open || !this.mates().includes(name)) return;
    let person = this.people.get(name);
    if (message.kind === 'leave') {
      if (person?.sid === message.sid) { this.forget(name); this.onChange(); }
      return;
    }
    const isNew = person?.sid !== message.sid;
    if (isNew) {
      if (message.kind !== 'here' && message.kind !== 'offer') return;
      // Somebody who keeps inventing sessions: six are taken, then one every five seconds. Each costs an answer and a redraw.
      if (!voiceAllowance(this.arrivals, name, this.now(), 6, 0.2)) return;
      this.forget(name);
      person = { sid: message.sid, muted: false, mic: null, heardAt: 0, since: null, tried: 0, changed: 0, pc: null, id: '', stream: null, waiting: [], outbox: [], described: false, candidates: 0 };
      this.people.set(name, person);
      if (this.told.get(name) !== message.sid) { this.told.set(name, message.sid); this.announce('voice', name); }
    }
    person.heardAt = this.now();
    if (this.joined && person.pc?.connectionState !== 'connected') person.since ??= this.now(); // wanted from here on
    if (message.kind === 'here') {
      person.muted = message.muted;
      person.mic = message.mic;
      if (this.joined) { if (isNew) this.hello(name); this.callIfDue(name, person); }
    } else if (this.joined) {
      if (message.kind === 'offer') {
        if (!isCaller(this.me, name) && (this.stream || person.mic !== false) && this.mayConnect(name)) this.answer(name, person, message);
      } else if (message.kind === 'answer') {
        if (isCaller(this.me, name)) this.takeAnswer(person, message);
      } else this.takeCandidate(person, message);
    }
    this.onChange();
  }

  /**
   * The one who calls does so at once, and again while the other side keeps saying "here" and nothing connects. Two who
   * only listen have nothing to send each other, so they do not connect and learn nothing of each other's addresses.
   */
  callIfDue(name, person) {
    const state = person.pc?.connectionState;
    if (!isCaller(this.me, name) || state === 'connected' || (!this.stream && !person.mic)) return;
    if (person.pc) {
      const waited = this.now() - (state === 'disconnected' ? person.changed : person.tried);
      if (waited < (state === 'disconnected' || state === 'failed' ? DROPPED_MS : RETRY_MS)) return; // a short drop often heals by itself
    }
    if (this.mayConnect(name)) this.call(name, person);
  }

  /** Six new connections at once and one every five seconds after that: nobody can make this page churn. */
  mayConnect(name) { return voiceAllowance(this.fresh, name, this.now(), 6, 0.2); }

  connection(name, person, id) {
    person.pc?.close();
    person.pc = null; // the browser may refuse to make another one
    const Peer = this.peerClass();
    const pc = new Peer({ iceServers: this.iceServers });
    const now = this.now();
    Object.assign(person, { pc, id, tried: now, changed: now, since: person.since ?? now, stream: null, waiting: [], outbox: [], described: false, candidates: 0 });
    pc.onicecandidate = ({ candidate }) => {
      if (person.pc !== pc || !usableCandidate(candidate?.candidate)) return; // only what the other side would take
      const message = { type: 'voice', kind: 'ice', sid: this.sid, id, candidate: candidate.candidate };
      if (person.described) this.send(name, message);
      else person.outbox.push(message);
    };
    pc.ontrack = ({ streams, track }) => {
      if (person.pc !== pc) return;
      person.stream = streams[0] ?? new globalThis.MediaStream([track]);
      this.onChange();
    };
    pc.onconnectionstatechange = () => {
      if (person.pc !== pc) return;
      person.changed = this.now();
      if (pc.connectionState === 'connected') person.since = null;
      else person.since ??= person.changed;
      this.onChange();
    };
    return pc;
  }

  describe(name, person, kind) {
    this.send(name, { type: 'voice', kind, sid: this.sid, id: person.id, sdp: withoutCandidates(person.pc.localDescription.sdp) });
    person.described = true;
    for (const message of person.outbox.splice(0)) this.send(name, message);
  }

  async call(name, person) {
    try {
      const pc = this.connection(name, person, newId());
      if (this.stream) for (const track of this.stream.getAudioTracks()) pc.addTrack(track, this.stream);
      else pc.addTransceiver('audio', { direction: 'recvonly' });
      await pc.setLocalDescription(await pc.createOffer());
      if (person.pc === pc) this.describe(name, person, 'offer');
    } catch { /* closed meanwhile */ }
  }

  async answer(name, person, { id, sdp }) {
    try {
      const pc = this.connection(name, person, id);
      await pc.setRemoteDescription({ type: 'offer', sdp });
      if (person.pc !== pc) return;
      this.addWaiting(person);
      for (const track of this.stream?.getAudioTracks() ?? []) pc.addTrack(track, this.stream);
      await pc.setLocalDescription(await pc.createAnswer());
      if (person.pc === pc) this.describe(name, person, 'answer');
    } catch { /* closed meanwhile, or not a description after all */ }
  }

  async takeAnswer(person, { id, sdp }) {
    const { pc } = person;
    if (!pc || person.id !== id || pc.signalingState !== 'have-local-offer') return;
    try {
      await pc.setRemoteDescription({ type: 'answer', sdp });
      if (person.pc === pc) this.addWaiting(person);
    } catch { /* the next try will do */ }
  }

  takeCandidate(person, { id, candidate }) {
    if (!person.pc || person.id !== id || person.candidates >= CANDIDATES) return;
    person.candidates += 1;
    if (!person.pc.remoteDescription) { person.waiting.push(candidate); return; }
    person.pc.addIceCandidate({ candidate, sdpMLineIndex: 0 }).catch(() => {});
  }

  addWaiting(person) {
    for (const candidate of person.waiting.splice(0)) person.pc.addIceCandidate({ candidate, sdpMLineIndex: 0 }).catch(() => {});
  }

  drop(person) {
    person.pc?.close();
    Object.assign(person, { pc: null, id: '', stream: null, waiting: [], outbox: [], candidates: 0, since: null, tried: 0, changed: 0 });
  }

  forget(name) {
    const person = this.people.get(name);
    if (person) this.drop(person);
    this.people.delete(name);
  }

  /** Every few seconds: say "here", and let go of whoever has not been heard from and is not connected. */
  tick() {
    if (!this.open) return;
    if (this.joined) for (const name of this.mates()) this.hello(name);
    for (const [name, person] of this.people) {
      if (this.now() - person.heardAt > GONE_MS && person.pc?.connectionState !== 'connected') this.forget(name);
    }
    this.onChange();
  }

  /** What the page shows. */
  view() {
    const stateOf = (person) => {
      if (!this.joined) return 'in the call';
      const state = person.pc?.connectionState;
      if (state === 'connected') return 'connected';
      if (!this.stream && person.mic === false) return 'no microphones';
      return state === 'failed' || (person.since !== null && this.now() - person.since > SLOW_MS) ? 'cannot connect' : 'connecting';
    };
    const people = [...this.people];
    return {
      on: this.on, open: this.open, joined: this.joined, asking: Boolean(this.asking), muted: this.muted, mic: Boolean(this.stream), problem: this.problem,
      closed: !this.on || !this.party || this.open ? '' : this.party.visibility === 'public' ? 'public' : 'was public',
      people: people.map(([name, person]) => ({ name, muted: person.muted, mic: person.mic !== false, silenced: this.silenced.has(name), state: stateOf(person), stream: person.stream })),
      // Everybody whose connection carries this player's microphone. Muted or not, these are the ones who can hear.
      hearers: this.stream ? people.filter(([, person]) => ['connected', 'disconnected'].includes(person.pc?.connectionState)).map(([name]) => name) : [],
    };
  }

  /** The small mark beside a teammate's name in the hotel. */
  markOf(name) {
    const person = this.on ? this.people.get(name) : null;
    if (!person) return '';
    if (person.mic === false) return '\u{1F3A7}'; // headphones: listening only
    return person.muted || this.silenced.has(name) ? '\u{1F507}' : '\u{1F399}\u{FE0F}';
  }
}

export default VoiceCall;
