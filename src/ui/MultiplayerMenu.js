import { WebSocketClient } from '../net/WebSocketClient.js';
import { CloudClient } from '../net/CloudClient.js';
import { createFirebaseCloud } from '../net/firebaseCloud.js';
import { findBackend } from '../net/backend.js';
import { VoiceCall } from '../net/VoiceCall.js';
import { VoicePanel } from './VoicePanel.js';
import { accountProblem, authMessage } from '../net/accountRules.js';
import { saveAccountData } from '../data/savedata.js';
import { forgetAccountForDevice, recognizeSavedAccount, rememberAccountForDevice } from '../data/ipadressrecognize.js';
import { escapeHtml } from '../core/escapeHtml.js';
import { HOUSE_RULES, goldFactor, readRules } from '../data/houseRules.js';
import { FLOORS, readFloor } from '../world/floors.js';
import './party.css';

/** A browser can forbid pages to keep anything. Then a login lasts as long as the page, and everything else works. */
const keeper = (name) => ({
  get(key) { try { return globalThis[name].getItem(key); } catch { return null; } },
  set(key, value) { try { globalThis[name].setItem(key, value); } catch { /* not kept */ } },
  remove(key) { try { globalThis[name].removeItem(key); } catch { /* nothing was kept */ } },
});
const tab = keeper('sessionStorage');
const device = keeper('localStorage');

const ACCOUNT_KEY = 'unknown-hotel.playerspassword.txt';
const SESSION_ACCOUNT_KEY = 'unknown-hotel.signed-in-account';
const SERVER_KEY = 'unknown-hotel.websocket-url';
// The launcher page keeps its login under the same key, so signing in once covers both pages of this browser tab.
const LOGIN_KEY = 'unknown-hotel.platform-session';
const DIFFICULTIES = ['Easy', 'Normal', 'Hard', 'Extreme', 'Hell'];
const PLACES = 4;
const COATS = ['#c79a4b', '#38bdf8', '#34d399', '#f472b6']; // you first, then the others as their coats are coloured in the hotel
/** Five plates to choose the difficulty from. Everyone sees them, only the leader can press them. */
const levels = (chosen, locked = false) => `<div class="desk-levels" role="group" aria-label="Difficulty">${DIFFICULTIES.map((name) => `<button type="button" data-level="${name}" aria-pressed="${name === chosen}" ${locked ? 'disabled' : ''}>${name}</button>`).join('')}</div>`;

/** Up into the hotel or down into the Cellars. */
const floors = (chosen, locked = false) => `<div class="desk-levels desk-floors" role="group" aria-label="Floor">${Object.entries(FLOORS).map(([number, { name, doors }]) => `<button type="button" data-floor="${number}" aria-pressed="${Number(number) === chosen}" ${locked ? 'disabled' : ''}><b>${name}</b><small>${doors}</small></button>`).join('')}</div>`;

/** Which house rules hold in the party. Only the leader gets the button that changes them. */
function rulesLine(party, isLeader) {
  const rules = readRules(party.rules);
  const names = HOUSE_RULES.filter(({ id }) => rules.includes(id)).map(({ name }) => name);
  const worth = Math.round(goldFactor(party.difficulty ?? 'Normal', rules) * 100);
  return `<div class="party-rules">${isLeader ? '<button type="button" id="party-rules" class="opt-btn">House rules</button>' : ''}<span>${names.length ? `<b>${names.join(', ')}</b>. ` : isLeader ? '' : 'No house rules. '}Everybody takes home ${worth}% of their gold.</span></div>`;
}

export class MultiplayerMenu {
  constructor({ onClose, onSession, onChat, onPartyStarted, onPartyLeft, onPlayerState, onRoomState, onRoleUpdate, onServerError, onCoop, onRules, onStart, onParty, onRegister, onVoiceChange, volume }) {
    this.onClose = onClose;
    this.onSession = onSession;
    this.onChat = onChat;
    this.onPartyStarted = onPartyStarted;
    this.onPartyLeft = onPartyLeft;
    this.onPlayerState = onPlayerState;
    this.onRoomState = onRoomState;
    this.onRoleUpdate = onRoleUpdate;
    this.onServerError = onServerError;
    this.onCoop = onCoop;
    this.onRules = onRules;
    this.onStart = onStart; // begins the run instead of the plain message to the server
    this.onParty = onParty;
    this.onRegister = onRegister; // opens the guest register
    this.preparing = null; // the code of a party whose building is still being loaded
    this.root = document.createElement('section');
    this.root.className = 'opt-window desk-screen';
    this.root.hidden = true;
    document.body.append(this.root);
    this.account = tab.get(SESSION_ACCOUNT_KEY)
      ?? recognizeSavedAccount();
    this.ws = null;
    this.players = [];
    this.session = null;
    this.party = null;
    this.publicParties = [];
    this.difficulty = 'Normal';
    this.pendingPartyCode = null;
    this.cloud = null;
    // Through this project's server, or online through Firebase (see findBackend). A page opened as a file knows at once.
    this.online = globalThis.location?.protocol === 'file:';
    this.ready = findBackend().then((backend) => {
      if (this.online === (backend === 'cloud')) return;
      this.online = backend === 'cloud';
      if (!this.session) this.renderAuth();
    });
    // The voice call of a private party, and what of it is on the page. It hears of every change of the party (below).
    this.voice = new VoiceCall({ send: (to, data) => this.ws?.sendVoice(data, to) });
    this.voicePanel = new VoicePanel(this.voice, { tab, volume, onChange: () => onVoiceChange?.() });
    this.renderAuth();
  }

  /** The party as the server or the database last told it. Every change goes on to the voice call, which ends with it. */
  get party() { return this.knownParty; }

  set party(party) {
    this.knownParty = party;
    this.voice?.setParty(party, this.me);
  }

  /** The Firebase side, made when first needed. */
  service() {
    this.cloud ??= createFirebaseCloud();
    return this.cloud;
  }

  onlineSession({ name, guest, owner }) {
    return { token: null, username: name, role: owner ? 'Owner' : guest ? 'guest' : '', server: 'online', online: true, guest };
  }

  open() {
    this.root.hidden = false;
    // Leaving the lobby disconnects, so reconnect when a signed-in player comes back to it.
    const state = this.ws?.socket?.readyState;
    if (this.session && state !== WebSocket.OPEN && state !== WebSocket.CONNECTING) this.renderLobby();
  }

  /** Picks up the login this tab already has, after a reload or from the launcher. The server decides who it belongs to. */
  async restoreSession() {
    await this.ready;
    if (this.online) {
      try {
        const who = await this.service().restore();
        if (!who || this.session) return; // nobody was signed in, or somebody signed in while we were asking
        this.account = who.name;
        this.session = this.onlineSession(who);
        this.onSession?.(this.session);
        if (!this.root.hidden) this.renderLobby(`Signed in as ${who.name}.`);
      } catch { /* no internet: the player can sign in by hand later */ }
      return;
    }
    let saved = null;
    try { saved = JSON.parse(tab.get(LOGIN_KEY)); } catch { /* unreadable means signed out */ }
    if (typeof saved?.token !== 'string') return;
    try {
      const response = await fetch(`${location.origin}/api/me`, { headers: { Authorization: `Bearer ${saved.token}` } });
      if (this.session) return; // someone signed in while we were asking
      if (response.status === 401) tab.remove(LOGIN_KEY);
      if (!response.ok) return;
      const { username, role } = await response.json();
      this.account = username;
      this.session = { token: saved.token, role, username, server: location.origin };
      this.onSession?.(this.session);
      if (!this.root.hidden) this.renderLobby(`Signed in as ${username}.`);
    } catch { /* The server is away; the player can still sign in by hand. */ }
  }

  /** Opened from the account button: sign-in when signed out, otherwise the account choices. */
  openAccount() {
    this.root.hidden = false;
    if (this.session) this.renderAccount();
    else this.renderAuth();
  }

  renderAccount() {
    const { username, role } = this.session;
    const roleName = role && role !== 'user' && role !== 'guest' ? role : 'Player';
    this.root.innerHTML = `
      <div class="opt-panel is-small">
        <div class="opt-head"><h2>${escapeHtml(username)}</h2></div>
        <div class="desk-body">
          <p>${escapeHtml(roleName.charAt(0).toUpperCase() + roleName.slice(1))} of the hotel</p>
          <p class="desk-note">${role === 'guest' ? 'Signed in with a guest account' : 'Signed in with an account'}</p>
          <div class="desk-choices">
            <button type="button" data-account="lobby">Party</button>
            <button type="button" data-account="register">Guest register</button>
            <button type="button" data-account="change">Change account</button>
            <button type="button" data-account="signout" class="is-bad">Sign out</button>
            <button type="button" data-account="back">Back</button>
          </div>
        </div>
      </div>`;
    const actions = {
      lobby: () => this.renderLobby(),
      register: () => this.openRegister(),
      change: () => this.renderAuth(`${username} stays signed in until the other account signs in.`),
      signout: () => this.signOut(),
      back: () => { this.root.hidden = true; },
    };
    this.root.querySelectorAll('[data-account]').forEach((button) => {
      button.addEventListener('click', actions[button.dataset.account]);
    });
    this.root.querySelector('[data-account="back"]').focus();
  }

  openRegister() {
    this.root.hidden = true;
    this.onRegister?.();
  }

  signOut() {
    const { session } = this;
    if (!session) return;
    this.leaveServer();
    this.session = null;
    this.account = null;
    tab.remove(SESSION_ACCOUNT_KEY);
    tab.remove(LOGIN_KEY);
    forgetAccountForDevice();
    this.endSession(session);
    this.onSession?.(null);
    this.renderAuth(`${session.username} is signed out.`);
  }

  /** Drops the lobby connection and any party that came with it. Online, the promise ends once the party has heard. */
  leaveServer() {
    const { ws, party } = this;
    this.ws = null;
    this.party = null;
    this.leaving = ws?.disconnect() ?? this.leaving;
    if (party) this.onPartyLeft?.();
    return this.leaving;
  }

  /** The same, without waiting long: without a connection the goodbye is never heard, and closing the page says it too. */
  leaveSoon() {
    return Promise.race([Promise.resolve(this.leaveServer()).catch(() => {}), new Promise((done) => setTimeout(done, 1500))]);
  }

  /** Tells the server to stop accepting an old login. Signing out still works here if the server is away. */
  endSession(session) {
    if (session.online) {
      this.leaveSoon().then(() => this.service().signOut(session.guest)).catch(() => {});
      return;
    }
    fetch(`${session.server}/api/auth/logout`, { method: 'POST', headers: { Authorization: `Bearer ${session.token}` } }).catch(() => {});
  }

  /** The server decides roles. An owner can change one while the player is signed in. */
  setRole(role) {
    if (!this.session || typeof role !== 'string') return;
    if (this.session.role === 'guest' && !role) return; // still a guest
    this.session.role = role === 'Player' ? '' : role;
    this.onSession?.(this.session);
  }

  /** The signed-in username. The lobby nickname is only decoration and never identifies anyone. */
  get me() {
    return this.ws?.memberName ?? this.session?.username ?? this.account; // online, a second guest of a name gets a number
  }

  readAccounts() {
    try {
      const value = JSON.parse(device.get(ACCOUNT_KEY) ?? '[]');
      return Array.isArray(value) ? value : [];
    } catch {
      return [];
    }
  }

  writeAccounts(accounts) {
    device.set(ACCOUNT_KEY, JSON.stringify(accounts));
  }

  async hashPassword(password, salt) {
    const bytes = new TextEncoder().encode(`${salt}:${password}`);
    const digest = await crypto.subtle.digest('SHA-256', bytes);
    return [...new Uint8Array(digest)].map((byte) => byte.toString(16).padStart(2, '0')).join('');
  }

  randomSalt() {
    return [...crypto.getRandomValues(new Uint8Array(16))]
      .map((byte) => byte.toString(16).padStart(2, '0')).join('');
  }

  renderAuth(message = '', mode = 'login', username = '') {
    const joining = mode === 'register';
    this.root.innerHTML = `
      <div class="opt-panel is-small">
        <div class="opt-head"><h2>${joining ? 'Check in' : 'Welcome back'}</h2><button type="button" class="opt-close" aria-label="Back">&times;</button></div>
        <div class="desk-body">
          <div class="desk-tabs">
            <button type="button" data-auth-mode="login" class="${joining ? '' : 'active'}">Log in</button>
            <button type="button" data-auth-mode="register" class="${joining ? 'active' : ''}">Sign up</button>
          </div>
          <form class="desk-form">
            <label class="desk-field">Username<input name="username" value="${escapeHtml(username)}" maxlength="${this.online ? 14 : 24}" autocomplete="username" required></label>
            <label class="desk-field">Password<input name="password" type="password" minlength="6" maxlength="64" autocomplete="${joining ? 'new-password' : 'current-password'}" required></label>
            ${this.online
              ? '<p class="desk-note">An online account: no e-mail, and a forgotten password cannot be brought back.</p>'
              : `<details><summary class="desk-note">Server</summary><label class="desk-field"><input name="server" value="${escapeHtml(this.getApiUrl())}" aria-label="Server address" required></label></details>`}
            <button type="submit" class="desk-plate" name="mode" value="${mode}">${joining ? 'Create account' : 'Log in'}</button>
          </form>
          <form class="desk-guest">
            <span>No account? No problem.</span>
            <div class="desk-row"><input name="name" maxlength="14" autocomplete="off" spellcheck="false" placeholder="Your name" aria-label="Your name as a guest"><button type="submit" class="opt-btn">Play as guest</button></div>
          </form>
          <p class="desk-note" role="status">${escapeHtml(message)}</p>
          <button type="button" class="desk-link" data-register>Open the guest register</button>
        </div>
      </div>`;
    this.root.querySelector('[data-register]').addEventListener('click', () => this.openRegister());
    this.root.querySelector('.desk-guest').addEventListener('submit', (event) => this.enterAsGuest(event));
    this.root.querySelector('.opt-close').addEventListener('click', () => (this.session ? this.renderAccount() : this.close()));
    this.root.querySelectorAll('[data-auth-mode]').forEach((button) => {
      button.addEventListener('click', () => this.renderAuth('', button.dataset.authMode));
    });
    this.root.querySelector('.desk-form').addEventListener('submit', (event) => this.submitAuth(event));
  }

  async submitAuth(event) {
    event.preventDefault();
    const form = event.currentTarget;
    const values = new FormData(form);
    const username = String(values.get('username')).trim();
    const password = String(values.get('password'));
    const mode = event.submitter?.value;
    const button = event.submitter;
    await this.ready;
    if (this.online) { await this.signInOnline(mode, username, password, button); return; }
    const server = String(values.get('server')).trim().replace(/\/$/, '').replace(/^ws:/, 'http:').replace(/^wss:/, 'https:');
    if (!/^https?:\/\//i.test(server)) {
      this.renderAuth('Enter a valid http:// or https:// authentication server URL.', mode, username);
      return;
    }
    if (!username || password.length < 6) {
      this.renderAuth('Username and a password of at least 6 characters are required.', mode, username);
      return;
    }
    try {
      const response = await fetch(`${server}/api/auth/${mode === 'register' ? 'register' : 'login'}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ username, password }),
      });
      const result = await response.json().catch(() => ({ error: `Server returned HTTP ${response.status}` }));
      if (!response.ok) {
        this.renderAuth(result.error ?? 'Login failed.', mode, username);
        return;
      }
      this.takeSession({ token: result.token, role: result.role, username: result.username, server });
      tab.set(SESSION_ACCOUNT_KEY, result.username);
      saveAccountData(result.username);
      rememberAccountForDevice(result.username);
      const socketUrl = server === location.origin
        ? `${location.protocol === 'https:' ? 'wss:' : 'ws:'}//${location.host}/ws`
        : `${server.replace(/^https:/, 'wss:').replace(/^http:/, 'ws:')}/ws`;
      device.set(SERVER_KEY, socketUrl);
      if (server === location.origin) tab.set(LOGIN_KEY, JSON.stringify({ token: result.token, username: result.username, role: result.role }));
      else tab.remove(LOGIN_KEY); // only ever send a login back to the server it came from
      this.onSession?.(this.session);
      this.renderLobby(`${mode === 'register' ? 'Account created' : 'Signed in'} as ${result.username}.`);
    } catch (error) {
      const detail = error instanceof Error ? error.message : 'network request failed';
      this.renderAuth(`Could not reach the authentication server: ${detail}`, mode, username);
    }
  }

  /** An online account, new or old. It is checked by Firebase, and Owner powers come only from the database. */
  async signInOnline(mode, username, password, button) {
    const problem = accountProblem(username, password);
    if (problem) { this.renderAuth(problem, mode, username); return; }
    if (button) button.disabled = true;
    try {
      if (this.session?.online) await this.leaveSoon(); // the party hears from the account that is leaving
      const who = mode === 'register' ? await this.service().signUp(username, password) : await this.service().signIn(username, password);
      this.takeSession(this.onlineSession(who));
      tab.set(SESSION_ACCOUNT_KEY, who.name);
      saveAccountData(who.name);
      rememberAccountForDevice(who.name);
      this.onSession?.(this.session);
      this.renderLobby(`${mode === 'register' ? 'Account created' : 'Signed in'} as ${who.name}.`);
    } catch (error) {
      this.renderAuth(authMessage(error), mode, username);
    }
  }

  /** A new login takes the place of the one before it. */
  takeSession(session) {
    const previous = this.session;
    if (previous) {
      this.leaveServer();
      // Another online account of the same kind has put the old one out already.
      if (!(previous.online && session.online && previous.guest === session.guest)) this.endSession(previous);
    }
    this.account = session.username;
    this.session = session;
  }

  /** In without an account. It lasts as long as this tab; nothing about a guest is remembered. */
  async enterAsGuest(event) {
    event.preventDefault();
    const name = String(new FormData(event.currentTarget).get('name') ?? '').trim();
    await this.ready;
    if (this.online) {
      try {
        if (this.session?.online) await this.leaveSoon();
        const who = await this.service().signInGuest(name);
        this.takeSession(this.onlineSession(who));
        this.onSession?.(this.session);
        this.renderLobby(`You are ${who.name}. Pick a party from the list, or type its code.`);
      } catch (error) {
        this.renderAuth(authMessage(error));
      }
      return;
    }
    try {
      const response = await fetch(`${location.origin}/api/auth/guest`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ name }) });
      const result = await response.json().catch(() => ({ error: `Server returned HTTP ${response.status}` }));
      if (!response.ok) { this.renderAuth(result.error ?? 'That did not work.'); return; }
      this.takeSession({ token: result.token, role: result.role, username: result.username, server: location.origin });
      device.set(SERVER_KEY, `${location.protocol === 'https:' ? 'wss:' : 'ws:'}//${location.host}/ws`);
      tab.set(LOGIN_KEY, JSON.stringify({ token: result.token, username: result.username, role: result.role }));
      this.onSession?.(this.session);
      this.renderLobby(`You are ${result.username}. Pick a party from the list, or type its code.`);
    } catch (error) {
      this.renderAuth(`Could not reach the server: ${error instanceof Error ? error.message : 'network request failed'}`);
    }
  }

  renderLobby(message = '') {
    this.root.innerHTML = `
      <div class="opt-panel">
        <div class="opt-head"><h2 id="party-title">Party</h2><button type="button" id="beta-close" class="opt-close" aria-label="Back">&times;</button></div>
        <div class="desk-body">
          <div class="desk-two" id="party-doors">
            <section>
              <h3>Open a party</h3>
              <label class="desk-field">Name of the party<input id="party-nickname" maxlength="32" value="${escapeHtml(`${this.account ?? 'Explorer'}'s party`)}"></label>
              ${levels(this.difficulty)}
              <label class="desk-check"><input id="party-public" type="checkbox" ${this.online ? '' : 'checked'}>Anyone may join it from the list</label>
              <div class="desk-row"><button type="button" id="party-create" class="desk-plate">Open the party</button></div>
            </section>
            <section>
              <h3>Join a party</h3>
              <div class="desk-row"><label class="desk-field">Code<input id="party-code" maxlength="6" size="8" autocomplete="off" autocapitalize="characters" spellcheck="false"></label><button type="button" id="party-join" class="opt-btn" style="align-self:end;min-height:44px">Join</button></div>
              <div class="desk-list" id="public-parties"></div>
              <button type="button" id="party-refresh" class="desk-link">Look again</button>
            </section>
          </div>
          <div id="party-view" hidden></div>
          <div class="party-foot"><span class="desk-status" id="beta-status" role="status" data-kind="pending">Not connected yet</span><span class="desk-note" id="beta-player-list"></span></div>
          <p class="desk-note" role="status">${escapeHtml(message)}</p>
          <input id="beta-server" value="${escapeHtml(this.getServerUrl())}" hidden>
        </div>
      </div>`;
    this.root.querySelectorAll('#party-doors [data-level]').forEach((button) => button.addEventListener('click', () => {
      this.difficulty = button.dataset.level;
      this.root.querySelectorAll('#party-doors [data-level]').forEach((other) => other.setAttribute('aria-pressed', String(other === button)));
    }));
    this.root.querySelector('#party-code').addEventListener('keydown', (event) => { if (event.key === 'Enter') this.joinParty(); });
    this.root.querySelector('#beta-close').addEventListener('click', () => this.close());
    this.root.querySelector('#party-refresh').addEventListener('click', () => this.refreshPublicParties());
    this.root.querySelector('#party-create').addEventListener('click', () => this.createParty());
    this.root.querySelector('#party-join').addEventListener('click', () => this.joinParty());
    this.updatePlayerList();
    this.updatePartyView();
    queueMicrotask(() => this.connectLobby());
  }

  getServerUrl() {
    const saved = device.get(SERVER_KEY);
    if (saved && !saved.includes('-8080.app.github.dev') && !saved.includes(':8080')) return saved;
    return `${location.protocol === 'https:' ? 'wss:' : 'ws:'}//${location.host}/ws`;
  }

  getApiUrl() {
    return location.origin;
  }

  connectLobby() {
    const input = this.root.querySelector('#beta-server');
    const url = input?.value.trim();
    if (!this.online && !/^wss?:\/\//i.test(url ?? '')) {
      this.setLobbyStatus('Enter a ws:// or wss:// server URL.', 'error');
      return;
    }
    if (!this.online) device.set(SERVER_KEY, url);
    // The client that is replaced says nothing more, so its party ends here, and the call with it.
    if (this.party) { this.party = null; this.updatePartyView(); }
    this.ws?.disconnect();
    let connectionError = false;
    this.setLobbyStatus('Connecting...', 'pending');
    const handlers = {
      onOpen: () => {
        this.setLobbyStatus('Authenticating...', 'pending');
      },
      onJoined: (joined) => {
        connectionError = false;
        this.setRole(joined.role);
        this.setLobbyStatus('Connected', 'ok');
        if (this.pendingPartyCode) {
          const code = this.pendingPartyCode;
          this.pendingPartyCode = null;
          this.setLobbyStatus(`Joining party ${code}...`, 'pending');
          this.ws.joinParty(code);
        }
      },
      onClose: () => {
        if (this.ws !== client) return; // an older connection that has already been replaced
        if (!connectionError) this.setLobbyStatus('Disconnected', 'error');
        if (!this.party) return;
        this.party = null;
        this.updatePartyView();
        this.onPartyLeft?.();
      },
      onCoop: (from, data) => this.onCoop?.(from, data),
      onVoice: (from, data) => this.voice.take(from, data),
      onError: (message) => {
        connectionError = !client.authenticated; // a wrong code must not hide a later "Disconnected"
        this.setLobbyStatus(message, 'error');
        this.onServerError?.(message); // the lobby may be hidden behind a run
      },
      onMessage: (message) => this.onChat?.(message),
      onGameChat: (message) => this.onChat?.(message),
      onParty: (party) => {
        this.party = party;
        this.updatePartyView();
        if (this.preparing !== party.code) this.setLobbyStatus(`Joined ${party.name}`, 'ok');
        this.onParty?.(party);
        if (party.started) this.onPartyStarted?.(party);
      },
      onPublicParties: (parties) => {
        this.publicParties = parties;
        this.updatePublicParties();
      },
      onModeration: () => {
        this.party = null;
        this.updatePartyView();
      },
      onPartyLeft: () => {
        this.party = null;
        this.updatePartyView();
        this.onPartyLeft?.();
      },
      onPartyJoined: (joined) => {
        this.setLobbyStatus(`Joined ${joined.name ?? 'party'} (${joined.code})`, 'ok');
      },
      onPlayers: (players) => {
        this.players = players;
        this.updatePlayerList();
      },
      onPlayerState: (state) => this.onPlayerState?.(state),
      onPartyStarted: (party) => {
        this.setLobbyStatus('Starting Hotel...', 'pending');
        this.onPartyStarted?.(party);
      },
      onRoomState: (state) => this.onRoomState?.(state),
      onRoleUpdated: (update) => {
        if (update.username === this.session?.username) this.setRole(update.role);
        this.onRoleUpdate?.(update);
      },
    };
    const guest = Boolean(this.session?.guest);
    const client = this.online
      ? new CloudClient({ openStore: () => this.service().store(guest), username: this.account, guest, ...handlers })
      : new WebSocketClient({ url, username: this.account, token: this.session?.token, ...handlers });
    this.ws = client;
    client.connect();
  }

  refreshPublicParties() {
    const state = this.ws?.socket?.readyState;
    if (state === WebSocket.OPEN) {
      this.ws.listPublicParties();
      return;
    }
    if (state !== WebSocket.CONNECTING) this.connectLobby();
  }

  createParty() {
    const name = this.root.querySelector('#party-nickname')?.value.trim() || `${this.account ?? 'Explorer'}'s party`;
    const visibility = this.root.querySelector('#party-public')?.checked ? 'public' : 'private';
    const { difficulty } = this;
    if (!this.ws?.socket || this.ws.socket.readyState !== WebSocket.OPEN) {
      this.setLobbyStatus('Connect to the server first.', 'error');
      return;
    }
    this.ws.createParty(name, visibility, difficulty);
  }

  joinParty() {
    const code = this.root.querySelector('#party-code')?.value.trim().toUpperCase();
    if (!code) {
      this.setLobbyStatus('Enter a party code.', 'error');
      return;
    }
    if (!this.ws?.socket || this.ws.socket.readyState !== WebSocket.OPEN) {
      this.pendingPartyCode = code;
      this.setLobbyStatus('Connecting before joining...', 'pending');
      this.connectLobby();
      return;
    }
    this.setLobbyStatus(`Joining party ${code}...`, 'pending');
    this.ws.joinParty(code);
  }

  /** Leaves the party, and its voice call first, so the microphone goes off at once. */
  leaveParty() {
    this.voice.leave();
    this.ws?.leaveParty();
  }

  /** While a building is being loaded nobody can press the start button a second time, which would send everybody back to Reception. */
  setPreparing(code) {
    this.preparing = code;
    this.updatePartyView();
    if (!code || !this.party) return;
    this.setLobbyStatus(this.waitingWords(), 'pending');
  }

  waitingWords() { return FLOORS[readFloor(this.party?.floor)].words.loading; }

  updatePartyView() {
    const view = this.root.querySelector('#party-view');
    if (!view) return; // the account or the sign-in is on the screen
    // In a party only the party matters: everything about opening and joining steps aside.
    const { party } = this;
    view.hidden = !party;
    this.root.querySelector('#party-doors').hidden = Boolean(party);
    this.root.querySelector('#party-title').textContent = party ? party.name : 'Party';
    if (!party) { view.innerHTML = ''; return; }
    const isLeader = party.leader === this.me;
    const guests = [party.leader, ...party.members.filter((member) => member !== party.leader)];
    const bots = party.bots ?? [];
    const hooks = guests.map((member, i) => {
      const name = escapeHtml(member);
      const tools = isLeader && member !== this.me ? `<div><button type="button" class="desk-link" data-leader="${name}">Make leader</button><button type="button" class="desk-link" data-kick="${name}">Send away</button><button type="button" class="desk-link is-bad" data-ban="${name}">Ban</button></div>` : '';
      return `<div class="party-guest" style="--guest:${member === this.me ? COATS[0] : COATS[1 + (i % 3)]}"><b>${name}</b><em>${member === party.leader ? 'Leads the party' : 'Party member'}${member === this.me ? ' (you)' : ''}</em><small>${(party.guests ?? []).includes(member) ? 'Signed in with a guest account' : 'Signed in with an account'}</small>${tools}</div>`;
    });
    hooks.push(...bots.map((bot) => `<div class="party-guest" style="--guest:#a5d6a0"><b>${escapeHtml(bot)}</b><em>Hotel buddy</em>${isLeader ? `<div><button type="button" class="desk-link" data-remove-bot="${escapeHtml(bot)}">Send away</button></div>` : ''}</div>`));
    while (hooks.length < PLACES) hooks.push(`<div class="party-guest is-empty">Free place${isLeader && !bots.length && hooks.length === guests.length ? '<button type="button" id="party-add-bot" class="desk-link" style="justify-self:center">Call a hotel buddy</button>' : ''}</div>`);
    const canStart = guests.length + bots.length >= 2;
    const waits = this.preparing === party.code;
    view.innerHTML = `<div class="desk-body" style="padding:0">
      <div class="party-code"><strong>${escapeHtml(party.code)}</strong><p>Tell your friends this code${party.visibility === 'public' ? ', or let them pick the party from the list' : ''}.</p><button type="button" id="party-copy" class="opt-btn">Copy the code</button></div>
      <div class="party-rack">${hooks.join('')}</div>
      <div class="voice-slot"></div>
      ${floors(readFloor(party.floor), !isLeader)}
      ${levels(party.difficulty ?? 'Normal', !isLeader)}
      ${rulesLine(party, isLeader)}
      <div class="party-foot">${waits ? `<button type="button" class="desk-plate" disabled>${this.waitingWords()}</button>` : isLeader ? `<button type="button" id="party-start" class="desk-plate" ${canStart ? '' : 'disabled'}>${canStart ? FLOORS[readFloor(party.floor)].words.start : 'Waiting for a second guest'}</button>` : '<button type="button" class="desk-plate" disabled>The leader opens the door</button>'}<button type="button" id="party-leave" class="desk-link is-bad">Leave the party</button></div>
    </div>`;
    view.querySelector('.voice-slot').replaceWith(this.voicePanel.box); // one box for the call, kept whole while the lobby is drawn anew
    view.querySelector('#party-copy')?.addEventListener('click', async (event) => {
      try { await navigator.clipboard.writeText(party.code); event.target.textContent = 'Copied'; } catch { event.target.textContent = 'Please copy it by hand'; }
    });
    view.querySelector('#party-leave')?.addEventListener('click', () => this.leaveParty());
    view.querySelectorAll('[data-leader]').forEach((button) => {
      button.addEventListener('click', () => this.ws?.makeLeader(button.dataset.leader));
    });
    view.querySelectorAll('[data-kick]').forEach((button) => {
      button.addEventListener('click', () => this.ws?.kickMember(button.dataset.kick));
    });
    view.querySelectorAll('[data-ban]').forEach((button) => {
      button.addEventListener('click', () => this.ws?.banMember(button.dataset.ban));
    });
    view.querySelector('#party-rules')?.addEventListener('click', () => this.onRules?.({ difficulty: party.difficulty ?? 'Normal', rules: party.rules }, ({ rules }) => this.ws?.setRules(rules)));
    view.querySelector('#party-add-bot')?.addEventListener('click', () => this.ws?.addBot());
    view.querySelectorAll('[data-level]').forEach((button) => button.addEventListener('click', () => this.ws?.setDifficulty(button.dataset.level)));
    view.querySelectorAll('[data-floor]').forEach((button) => button.addEventListener('click', () => this.ws?.setFloor(Number(button.dataset.floor))));
    view.querySelector('#party-start')?.addEventListener('click', ({ currentTarget: button }) => {
      if (!this.ws?.socket || this.ws.socket.readyState !== WebSocket.OPEN) {
        this.setLobbyStatus('Not connected. Please close this and open it again.', 'error');
        return;
      }
      this.setLobbyStatus('Starting Hotel...', 'pending');
      button.disabled = true; // a second click would start a second run
      setTimeout(() => { button.disabled = false; }, 3500);
      if (this.onStart) this.onStart(); else this.ws.startParty();
    });
    view.querySelectorAll('[data-remove-bot]').forEach((button) => {
      button.addEventListener('click', () => this.ws?.removeBot(button.dataset.removeBot));
    });
  }

  updatePublicParties() {
    const host = this.root.querySelector('#public-parties');
    if (!host) return;
    host.innerHTML = this.publicParties.length
      ? this.publicParties.map((party) => `<div><div><b>${escapeHtml(party.name)}</b><span>${escapeHtml(party.members)} of ${PLACES} guests, ${escapeHtml(party.difficulty ?? 'Normal')}${readFloor(party.floor) > 1 ? `, ${FLOORS[readFloor(party.floor)].short}` : ''}</span></div><button type="button" class="opt-btn" data-public-code="${escapeHtml(party.code)}">Join</button></div>`).join('')
      : '<p>No open parties right now.</p>';
    host.querySelectorAll('[data-public-code]').forEach((button) => {
      button.addEventListener('click', () => this.ws?.joinParty(button.dataset.publicCode));
    });
  }

  setLobbyStatus(message, kind) {
    const status = this.root.querySelector('#beta-status');
    if (status) {
      status.textContent = message;
      status.dataset.kind = kind;
    }
  }

  updatePlayerList() {
    const list = this.root.querySelector('#beta-player-list');
    if (!list) return;
    const names = [this.me, ...this.players.map((player) => typeof player === 'string' ? player : player.username).filter(Boolean)].filter((name, index, values) => values.indexOf(name) === index);
    const others = names.length - 1;
    list.textContent = others > 0 ? `${others} other ${others === 1 ? 'guest is' : 'guests are'} at the desk` : '';
  }

  downloadAccounts() {
    const blob = new Blob([JSON.stringify(this.readAccounts(), null, 2)], { type: 'text/plain;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = 'playerspassword.txt';
    link.click();
    URL.revokeObjectURL(url);
  }

  close() {
    this.voice.setParty(null, this.me); // closing leaves the party: the microphone goes off now, not once the line has closed
    this.ws?.disconnect();
    this.root.hidden = true;
    this.onClose?.();
  }
}

export default MultiplayerMenu;
