// The voice call on the page: the badge in the corner, which names everybody who can hear you, the box in the party
// lobby, the notice before the first join, a short note and chime when somebody comes into the party or the call, the
// sound of the others, and the V key. The call itself is in net/VoiceCall.js. Names from other players go in with
// textContent only. What is on the page is changed in place (mend): any member can change it at any moment, and a
// button that were drawn anew while somebody presses it would swallow the press. Styles: ui/party.css.

export const VOICE_NOTICE = 'Voice goes straight between your computers. People in your call can find out your internet address (roughly your town and internet provider) and your computer\'s address on your home or school network. A free Google server (stun.l.google.com) also sees your internet address to help you connect. Anyone with your party code can join and hear you. Only call people you know. The game records nothing, but it cannot stop someone else from recording. Headphones stop echoes.';
const CLOSED = {
  public: 'Voice calls are only for private parties. Open one without "Anyone may join it from the list" and share the code.',
  'was public': 'This party has been in the public list, so it has no voice call.',
};
const TOLD_KEY = 'unknown-hotel.voice-told'; // who has said yes to the notice in this tab
const NOTES = 3; // at most this many short notes at once
const NOTE_MS = 5000;
const CHIME_MS = 1500; // one chime for whatever comes together
const NOT_TYPING = ['button', 'checkbox', 'radio', 'range', 'submit']; // an input that takes no letters

/** "Anna", "Anna and Ben", "Anna, Ben and Cleo". */
export const listNames = (names) => (names.length < 2 ? names.join('') : `${names.slice(0, -1).join(', ')} and ${names.at(-1)}`);

function whoHears({ mic, muted, hearers }) {
  if (!mic) return 'Nobody can hear you.';
  if (!hearers.length) return 'Nobody can hear you yet.';
  return muted ? `Muted. When you unmute, ${listNames(hearers)} can hear you.` : `Can hear you: ${listNames(hearers)}`;
}

function stateWords({ name, state, muted, mic, silenced }) {
  const own = !mic ? 'listening only' : muted ? 'muted' : null;
  const words = {
    'cannot connect': `Could not connect to ${name}. This network may block calls. Still trying; leaving voice and joining again may help.`,
    'no microphones': 'not connected: neither of you has a microphone',
    connecting: 'connecting',
    connected: own ?? 'connected',
    'in the call': own ?? 'in the call',
  }[state];
  return silenced ? `${words}, silenced by you` : words;
}

const keyOf = (node) => `${node.tagName} ${node.dataset.key ?? node.className}`;

/** Gives `host` the children of `next`, keeping each one that was there already (matched by tag and key or class). */
function mend(host, next) {
  const wanted = new Set(next.map(keyOf));
  const kept = new Map();
  for (const old of [...host.children]) {
    if (wanted.has(keyOf(old)) && !kept.has(keyOf(old))) kept.set(keyOf(old), old);
    else old.remove();
  }
  next.forEach((node, at) => {
    const old = kept.get(keyOf(node));
    if (old) alike(old, node);
    if (host.children[at] !== (old ?? node)) host.insertBefore(old ?? node, host.children[at] ?? null);
  });
}

/** Makes a node that stays look and act like the one just made. */
function alike(old, node) {
  if (old.className !== node.className) old.className = node.className;
  if (node.dataset.state !== undefined && old.dataset.state !== node.dataset.state) old.dataset.state = node.dataset.state;
  old.onPress = node.onPress;
  if (node.children.length || old.children.length) mend(old, [...node.children]);
  else if (old.textContent !== node.textContent) old.textContent = node.textContent;
}

export class VoicePanel {
  constructor(voice, {
    document: doc = globalThis.document, window: win = globalThis.window, tab = { get: () => null, set() {} },
    volume = () => 0.55, onChange = () => {},
  } = {}) {
    Object.assign(this, { voice, doc, win, tab, volume, onChange });
    this.players = new Map(); // name → { audio, stream }
    this.blocked = false; // the browser would not play the others without a click
    this.asks = false; // the notice is on the screen
    this.listed = false; // the badge shows who is in, with the buttons to silence them
    this.drawn = '';
    this.chimedAt = 0;
    this.audio = null; // for the chime
    this.box = this.make('div', 'voice-box'); // the menu puts it into the party lobby
    this.corner = this.make('div', 'voice-corner');
    this.notes = this.make('div', 'voice-notes');
    this.notes.setAttribute('role', 'status');
    this.badge = this.make('section', 'voice-badge');
    this.badge.setAttribute('aria-label', 'Voice call');
    this.card = this.make('div', 'voice-card');
    this.card.setAttribute('role', 'dialog');
    this.card.setAttribute('aria-modal', 'true');
    this.card.setAttribute('aria-label', 'Before you join voice');
    this.box.hidden = this.badge.hidden = this.card.hidden = true;
    this.corner.append(this.notes, this.badge);
    doc.body.append(this.corner, this.card);
    for (const hint of doc.querySelectorAll('.voice-hint')) hint.classList.toggle('hidden', !voice.on);
    win.addEventListener('keydown', (event) => this.key(event), true);
    win.addEventListener('pagehide', () => voice.leave());
    voice.onChange = () => this.render();
    voice.onNotice = (news) => this.tell(news);
    this.render();
  }

  // ---- joining ----

  /** Every "Join voice" button comes here. The first time in this tab it shows the notice and asks for nothing yet. */
  requestJoin() {
    if (!this.voice.open || this.voice.joined || this.voice.asking) return;
    if (this.tab.get(TOLD_KEY) === this.voice.me) { this.voice.join(); return; }
    this.asks = true;
    this.render();
    this.no?.focus?.();
  }

  accept() {
    this.tab.set(TOLD_KEY, this.voice.me);
    this.asks = false;
    this.render();
    this.voice.join();
  }

  notNow() {
    this.asks = false;
    this.render();
  }

  /** The Options button during a run: out of the call, or in. */
  toggle() {
    if (this.voice.joined || this.voice.asking) this.voice.leave();
    else this.requestJoin();
  }

  /** V mutes and unmutes while you are in the call. While the notice is up, Escape and Tab belong to it. */
  key(event) {
    if (event.code === 'Escape' && this.asks) { event.stopPropagation(); this.notNow(); return; } // only the notice closes
    if (event.code === 'Tab' && this.asks) { // round its two buttons, not on into the page behind it
      event.preventDefault();
      event.stopPropagation();
      (this.doc.activeElement === this.no ? this.yes : this.no)?.focus?.();
      return;
    }
    if (event.code !== 'KeyV' || event.repeat || event.ctrlKey || event.metaKey || event.altKey) return;
    const at = this.doc.activeElement;
    if (['TEXTAREA', 'SELECT'].includes(at?.tagName) || at?.isContentEditable || (at?.tagName === 'INPUT' && !NOT_TYPING.includes(at.type))) return;
    if (!this.voice.joined || !this.voice.stream) return;
    event.preventDefault();
    event.stopPropagation(); // to the game, a V would be "any key", which skips what is being shown
    this.voice.setMuted(!this.voice.muted);
  }

  // ---- what is on the page ----

  make(tag, name = '', text) {
    const node = this.doc.createElement(tag);
    if (name) node.className = name;
    if (text !== undefined) node.textContent = text;
    return node;
  }

  button(key, label, press, name = '') {
    const button = this.make('button', name ? `voice-btn ${name}` : 'voice-btn', label);
    button.type = 'button';
    button.dataset.key = key;
    button.onPress = press; // kept up to date by mend, while the button stays
    button.addEventListener('click', () => { button.blur?.(); button.onPress(); }); // the keys go on to the game
    return button;
  }

  row(...buttons) {
    const row = this.make('div', 'voice-row');
    row.append(...buttons.filter(Boolean));
    return row;
  }

  line(name, words) {
    const line = this.make('p', name, words);
    line.dataset.key = name;
    return line;
  }

  status(state, words) {
    const line = this.make('p', 'voice-status', words);
    line.dataset.state = state;
    return line;
  }

  /** Who is in the call, how each one is doing, and a button to stop hearing one of them. */
  roster(view) {
    const list = this.make('ul', 'voice-people');
    for (const person of view.people) {
      const item = this.make('li');
      item.dataset.key = person.name;
      item.append(this.make('b', '', person.name), this.make('span', '', stateWords(person)));
      if (view.joined && person.state !== 'no microphones' && (person.mic || person.silenced)) {
        item.append(this.button('silence', person.silenced ? `Hear ${person.name} again` : `Silence ${person.name}`, () => this.voice.silence(person.name, !person.silenced)));
      }
      list.append(item);
    }
    return list;
  }

  /**
   * The state, who can hear you, and the buttons: the badge and the lobby box share this. The box always says who is in
   * and how each is doing; the badge lies over the game, so there the list comes with "People", under the buttons.
   */
  call(view, badge) {
    if (view.asking) return [this.status('asking', 'Asking for your microphone'), this.row(this.button('cancel', 'Cancel', () => this.voice.leave()))];
    const [state, words] = !view.mic ? ['listening', 'Listening only'] : view.muted ? ['muted', 'Mic muted'] : ['on', 'Mic on'];
    const lost = badge && !this.listed ? view.people.filter((person) => person.state === 'cannot connect').map((person) => person.name) : [];
    const buttons = this.row(
      view.mic && this.button('mute', view.muted ? 'Unmute (V)' : 'Mute (V)', () => this.voice.setMuted(!this.voice.muted)),
      this.button('leave', 'Leave', () => this.voice.leave()),
      badge && view.people.length > 0 && this.button('people', this.listed ? 'Close list' : 'People', () => { this.listed = !this.listed; this.render(); }),
      this.blocked && this.button('unblock', 'Click to hear the others', () => this.unblock()),
    );
    const who = !view.people.length ? this.line('voice-alone', 'Waiting for the others to join voice.') : !badge || this.listed ? this.roster(view) : null;
    return [
      this.status(state, words),
      this.line('voice-who', whoHears(view)),
      badge ? buttons : who, // on a low screen the badge is cut off at the bottom, never the buttons
      lost.length ? this.line('voice-problem voice-lost', `Could not connect to ${listNames(lost)}. This network may block calls.`) : null,
      badge ? who : buttons,
    ].filter(Boolean);
  }

  join() { return this.row(this.button('join', 'Join voice', () => this.requestJoin(), 'voice-join')); }

  problem(view) { return view.problem ? [this.line('voice-problem', view.problem)] : []; }

  render() {
    const view = this.voice.view();
    this.hear(view.people);
    if (this.asks && (!view.open || view.joined || view.asking)) this.asks = false;
    if (!view.joined && !view.asking) this.listed = false;
    const now = JSON.stringify({ ...view, people: view.people.map(({ stream, ...person }) => person), blocked: this.blocked, asks: this.asks, listed: this.listed });
    if (now === this.drawn) return; // nothing to change for the "here" of every few seconds
    this.drawn = now;
    this.drawBadge(view);
    this.drawBox(view);
    this.drawCard();
    this.drawOptions(view);
    this.onChange(view);
  }

  /** Bottom left, over the hotel too: while you are in the call, or somebody else is. */
  drawBadge(view) {
    const names = view.people.map((person) => person.name);
    const shows = view.open && Boolean(view.joined || view.asking || names.length || view.problem);
    this.badge.hidden = !shows;
    if (!shows) { this.badge.replaceChildren(); return; }
    const inside = view.joined || view.asking
      ? this.call(view, true)
      : [...(names.length ? [this.line('voice-who', `${listNames(names)} ${names.length === 1 ? 'is' : 'are'} in voice`)] : []), this.join()];
    mend(this.badge, [...inside, ...this.problem(view)]);
  }

  drawBox(view) {
    const shows = view.on && (view.open || Boolean(view.closed));
    this.box.hidden = !shows;
    if (!shows) { this.box.replaceChildren(); return; }
    const title = this.make('h3', '', 'Voice call');
    if (view.closed) { mend(this.box, [title, this.line('voice-closed', CLOSED[view.closed])]); return; }
    const inside = view.joined || view.asking ? this.call(view, false) : [...(view.people.length ? [this.roster(view)] : []), this.join()];
    mend(this.box, [title, ...inside, ...this.problem(view), this.line('voice-hint-line', 'People in your call can find out your internet address.')]);
  }

  /** Drawn once when it comes up: news from the call must not take the keyboard's place or a press from it. */
  drawCard() {
    if (this.card.hidden !== this.asks) return;
    this.card.hidden = !this.asks;
    if (!this.asks) { this.card.replaceChildren(); this.no = this.yes = null; return; }
    const sheet = this.make('div', 'voice-sheet');
    this.yes = this.button('yes', 'Join voice', () => this.accept(), 'voice-yes');
    this.no = this.button('no', 'Not now', () => this.notNow(), 'voice-no');
    sheet.append(this.make('h3', '', 'Before you join voice'), this.make('p', '', VOICE_NOTICE), this.row(this.yes, this.no));
    this.card.replaceChildren(sheet);
  }

  /** The button in Options, which is how to join or leave during a run. */
  drawOptions(view) {
    const button = this.doc.getElementById('options-voice');
    if (!button) return;
    button.classList.toggle('hidden', !view.open);
    button.textContent = view.joined || view.asking ? 'Leave voice' : 'Join voice';
  }

  // ---- what you hear ----

  /** One player for every voice that has come in; each goes when its stream goes. */
  hear(people) {
    const streams = new Map(people.filter((person) => person.stream).map((person) => [person.name, person]));
    for (const [name, { audio, stream }] of this.players) {
      if (streams.get(name)?.stream === stream) continue;
      audio.pause();
      audio.srcObject = null;
      this.players.delete(name);
    }
    for (const [name, { stream, silenced }] of streams) {
      let entry = this.players.get(name);
      if (!entry) {
        entry = { audio: new this.win.Audio(), stream };
        entry.audio.srcObject = stream;
        this.players.set(name, entry);
        this.play(entry.audio);
      }
      entry.audio.muted = silenced;
    }
    if (!streams.size) this.blocked = false;
  }

  play(audio) {
    audio.play()?.catch?.((error) => { if (error?.name === 'NotAllowedError') { this.blocked = true; this.render(); } });
  }

  unblock() {
    this.blocked = false;
    for (const { audio } of this.players.values()) this.play(audio);
    this.render();
  }

  // ---- somebody came ----

  /** Somebody came into the party or into the call: said for a few seconds, with a chime. */
  tell({ kind, name }) {
    const note = this.make('p', 'voice-note', kind === 'party' ? `${name} joined the party.` : `${name} is in the voice call.`);
    this.notes.append(note);
    while (this.notes.children.length > NOTES) this.notes.children[0].remove();
    this.win.setTimeout(() => note.remove(), NOTE_MS);
    this.chime();
  }

  /** Two soft notes, as loud as the game's sounds are set. */
  chime() {
    const level = Number(this.volume() ?? 0.55);
    if (!(level > 0) || Date.now() - this.chimedAt < CHIME_MS) return;
    this.chimedAt = Date.now();
    try {
      const Context = this.win.AudioContext ?? this.win.webkitAudioContext;
      if (!Context) return;
      this.audio ??= new Context();
      this.audio.resume?.()?.catch?.(() => {});
      const at = this.audio.currentTime;
      for (const [pitch, after] of [[660, 0], [880, 0.13]]) {
        const tone = this.audio.createOscillator();
        const gain = this.audio.createGain();
        tone.frequency.value = pitch;
        gain.gain.setValueAtTime(0.0001, at + after);
        gain.gain.exponentialRampToValueAtTime(0.16 * Math.min(1, level), at + after + 0.02);
        gain.gain.exponentialRampToValueAtTime(0.0001, at + after + 0.28);
        tone.connect(gain);
        gain.connect(this.audio.destination);
        tone.start(at + after);
        tone.stop(at + after + 0.3);
      }
    } catch { /* no sound: the note on the screen says it too */ }
  }
}

export default VoicePanel;
