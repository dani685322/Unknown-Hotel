import { ASSIGNABLE_ROLES, commandsFor, isAdminUsername } from '../Secret Folder/UsernameAdmin.js';
import { activeEntities, registerHotelCommands } from './hotelAdminCommands.js';

const HISTORY_KEY = 'unknown-hotel-admin-history';
const MAX_HISTORY = 50;
const MAX_OUTPUT = 500;
const BLOCKED_PATHS = new Set(['__proto__', 'prototype', 'constructor']);

export class Admin {
  constructor({ game, scene, player, entities, enabled = true }) {
    this.game = game;
    this.scene = scene;
    this.player = player;
    this.entities = entities;
    this.enabled = enabled;
    this.commands = {};
    this.history = this._readHistory();
    this.historyIndex = this.history.length;
    this.opened = false;

    this.root = document.createElement('section');
    this.root.id = game.isLegacyGame ? 'admin-panel' : 'admin-terminal';
    this.root.className = 'admin';
    this.root.hidden = true;
    this.root.setAttribute('aria-label', 'Developer console');
    this.root.innerHTML = '<header class="admin__header"><span>HOTEL SERVICE TERMINAL</span><button class="admin__close" type="button" aria-label="Close console">×</button></header><div class="admin__status" aria-label="Run status"></div><div class="admin__output" role="log" aria-live="polite"></div><div class="admin__suggest"></div><form class="admin__form"><label for="admin-command">&gt;</label><input id="admin-command" class="admin__input" type="text" autocomplete="off" spellcheck="false" aria-label="Console command"><span class="admin__hint">ENTER TO RUN</span></form>';
    document.body.append(this.root);

    this.output = this.root.querySelector('.admin__output');
    this.form = this.root.querySelector('.admin__form');
    this.input = this.root.querySelector('.admin__input');
    this.status = this.root.querySelector('.admin__status');
    this.suggestions = this.root.querySelector('.admin__suggest');
    this.input.addEventListener('input', () => this._renderSuggestions());
    this.root.querySelector('.admin__close').addEventListener('click', () => this.close());
    // Clicking the log must not leave the keyboard nowhere; selecting text to copy still works.
    this.root.addEventListener('click', (event) => {
      if (this.opened && !event.target.closest('button') && getSelection()?.isCollapsed !== false) this.input.focus();
    });
    this.form.addEventListener('submit', (event) => {
      event.preventDefault();
      const line = this.input.value;
      this.input.value = '';
      this.exec(line);
      this._renderSuggestions();
      this._renderStatus();
    });
    this._toggleHandler = (event) => this._onGlobalKey(event);
    document.addEventListener('keydown', this._toggleHandler, true);
    document.addEventListener('keyup', this._toggleHandler, true);

    this._registerBuiltins();
    this.write('Developer console ready. Type /help or help for commands.', 'system');
  }

  /**
   * `needs` names the permission when it differs from the command itself (promote needs "role").
   * `remote` is what runs here when another party member aims the command at this player.
   */
  register(name, help, run, { group = 'Commands', complete = null, needs = name, remote = null } = {}) {
    const key = String(name).trim().toLowerCase();
    if (!key || typeof run !== 'function') throw new TypeError('Command requires a name and run function');
    this.commands[key] = { help: String(help), run, group, complete, needs, remote };
    return this;
  }

  _registerBuiltins() {
    if (this.game.isLegacyGame) {
      registerHotelCommands(this);
      return;
    }
    this.register('help', 'list available commands', () =>
      Object.entries(this.commands).map(([name, command]) => `${name.padEnd(12)} ${command.help}`).join('\n'));
    this.register('noclip', 'toggle player collision', () => {
      this.game.noclip = !this.game.noclip;
      return `noclip ${this.game.noclip ? 'enabled' : 'disabled'}`;
    });
    this.register('god', 'toggle player invulnerability', () => {
      this.player.godmode = !this.player.godmode;
      return `godmode ${this.player.godmode ? 'enabled' : 'disabled'}`;
    });
    this.register('tp', 'tp <roomId>  teleport to a room', (args) => {
      const index = this._roomIndex(args[0]);
      if (index < 0) return 'Room not found. Use rooms to list room ids.';
      this.game.enterRoom(index);
      return `Teleported to ${this.game.room.desc.label}`;
    });
    this.register('spawn', 'spawn <chaser> [room]', (args) => {
      if (!args[0]) return 'Usage: spawn <chaser> [room]';
      const roomIndex = args[1] ? this._roomIndex(args[1]) : this.game.roomIndex;
      if (roomIndex < 0) return 'Room not found. Use rooms to list room ids.';
      if (roomIndex !== this.game.roomIndex) this.game.enterRoom(roomIndex);
      const entity = this.entities?.spawn(args[0].toLowerCase(), roomIndex);
      return entity ? `Spawned ${entity.type ?? args[0]} in Room ${String(roomIndex + 1).padStart(3, '0')}` : 'Nobody of that name can come here.';
    });
    this.register('kill', 'kill <entityId|entityType>', (args) => {
      if (!args[0]) return 'Usage: kill <entityId|entityType>';
      const removed = this.entities?.kill(args[0]);
      return removed ? `Removed ${args[0]}` : `Nobody called ${args[0]} is about.`;
    });
    this.register('promote', `promote <username> <${ASSIGNABLE_ROLES.join('|')}>`, (args) => {
      const username = args[0];
      const requestedRole = args.slice(1).join(' ').toLowerCase();
      const role = ASSIGNABLE_ROLES.find((candidate) => candidate.toLowerCase() === requestedRole);
      if (!username || !requestedRole) return 'Usage: promote <username> <role>';
      if (username.toLowerCase() === 'hunao') return 'HuNao is the Owner and cannot be promoted.';
      if (!role) return `Choose from: ${ASSIGNABLE_ROLES.join(', ')}`;
      const sent = this.game.multiplayer?.ws?.promoteUser(username, role);
      return sent ? `Promotion request sent for ${username}.` : 'Connect to the party server first.';
    });
    this.register('set', 'set <key> <value>  change a runtime tuning value', (args) => this._setValue(args));
    this.register('lamp', 'toggle the player lamp', () => {
      this.player.lampState = this.player.lampState === 'on' ? 'off' : 'on';
      return `lamp ${this.player.lampState}`;
    });
    this.register('timescale', 'timescale <n>  set simulation speed (0 to 4)', (args) => {
      const value = Number(args[0]);
      if (!Number.isFinite(value) || value < 0 || value > 4) return 'Timescale must be between 0 and 4.';
      this.game.timeScale = value;
      return `timescale ${value}`;
    });
    this.register('hide', 'toggle player hidden state', () => {
      this.player.hidden = !this.player.hidden;
      return `hidden ${this.player.hidden ? 'on' : 'off'}`;
    });
    this.register('rooms', 'list loaded room ids', () => {
      const rooms = this.game.run?.rooms ?? [];
      return rooms.length ? rooms.map((room, index) => `${String(index + 1).padStart(3, '0')}  ${room.label}  ${room.archetype}`).join('\n') : 'No run is loaded.';
    });
    this.register('clear', 'clear console output', () => {
      this.output.replaceChildren();
      return '';
    });
    this.register('close', 'close the developer console', () => {
      queueMicrotask(() => this.close());
      return 'Closing developer console.';
    });
    this.register('terminal', 'close the developer console', () => {
      queueMicrotask(() => this.close());
      return 'Closing developer console.';
    });
    this.register('stats', 'toggle the FPS and draw-call overlay', () => {
      this.game.statsElement.hidden = !this.game.statsElement.hidden;
      return `stats ${this.game.statsElement.hidden ? 'disabled' : 'enabled'}`;
    });
  }

  /**
   * What the signed-in account may run. Only the login and the role the server sent count, never a nickname. An online
   * account counts only by the role the database keeps for it (see commandsFor).
   */
  _permissions() {
    const session = this.game.ownerSession;
    if (this.game.isLegacyGame) return commandsFor(session?.username, session?.role, { byName: !session?.online });
    return new Set(!session?.online && isAdminUsername(session?.username) ? Object.values(this.commands).map(({ needs }) => needs) : []);
  }

  hasAccess() {
    return this._permissions().size > 0;
  }

  can(name) {
    return Object.hasOwn(this.commands, name) && this._permissions().has(this.commands[name].needs);
  }

  /** Names of the commands this account may run. */
  available() {
    const allowed = this._permissions();
    return Object.keys(this.commands).filter((name) => allowed.has(this.commands[name].needs));
  }

  /** Aims a command at one party member, or at every other one when `player` is undefined. */
  sendTo(player, command, args) {
    return this.game.multiplayer.party?.send({ type: 'admin', command, args: args.map(String) }, player) === true;
  }

  /** Another party member aimed a command here. The server has already checked that their role allows it. */
  receive(from, { command, args }) {
    const known = typeof command === 'string' && Object.hasOwn(this.commands, command) ? this.commands[command] : null;
    if (!known?.remote || !Array.isArray(args)) return;
    const result = known.remote(args.map(String));
    if (['god', 'noclip', 'speed'].includes(command)) this.game.effectsFrom?.set(command, from); // it ends when they go
    if (result) this.game.showBanner(`${from} used ${command}: ${result}`);
    this._renderStatus();
  }

  _readHistory() {
    try {
      const saved = JSON.parse(sessionStorage.getItem(HISTORY_KEY) ?? '[]');
      return Array.isArray(saved) ? saved.filter((line) => typeof line === 'string').slice(-MAX_HISTORY) : [];
    } catch {
      return [];
    }
  }

  _saveHistory() {
    try {
      sessionStorage.setItem(HISTORY_KEY, JSON.stringify(this.history.slice(-MAX_HISTORY)));
    } catch {
      // Storage can be disabled by browser privacy settings.
    }
  }

  write(text, kind = 'result') {
    if (!text) return;
    const line = document.createElement('div');
    line.className = `admin__line admin__line--${kind}`;
    line.textContent = text;
    this.output.append(line);
    while (this.output.childElementCount > MAX_OUTPUT) this.output.firstElementChild.remove();
    this.output.scrollTop = this.output.scrollHeight;
  }

  exec(line) {
    let commandLine = String(line ?? '').trim();
    if (commandLine.startsWith('/')) commandLine = commandLine.slice(1).trim();
    if (!commandLine) return '';
    // The keyboard shortcut already checks this, but commands can also be reached by calling exec() directly,
    // so the check lives here too. Display names never count; only the signed-in account does.
    if (!this.hasAccess()) {
      const refusal = this.game.ownerSession ? 'This account has no Admin commands. The owner can give it a role.' : 'Sign in first to use Admin commands.';
      this.write(refusal, 'error');
      return refusal;
    }
    this.write(`> ${commandLine}`, 'command');
    if (this.history.at(-1) !== commandLine) {
      this.history.push(commandLine);
      this.history = this.history.slice(-MAX_HISTORY);
      this._saveHistory();
    }
    this.historyIndex = this.history.length;

    const [name, ...args] = commandLine.match(/"[^"]*"|'[^']*'|\S+/g) ?? [];
    const cleanArgs = args.map((arg) => arg.replace(/^("|')|("|')$/g, ''));
    const command = Object.hasOwn(this.commands, name.toLowerCase()) ? this.commands[name.toLowerCase()] : null;
    if (!command) {
      const unknown = `Unknown command: ${name}. Type help for a list.`;
      this.write(unknown, 'error');
      return unknown;
    }
    if (!this.can(name.toLowerCase())) {
      const refusal = `Your role cannot use ${name}. Type help for your commands.`;
      this.write(refusal, 'error');
      return refusal;
    }
    try {
      const result = command.run(cleanArgs);
      if (result !== undefined && result !== null && result !== '') this.write(String(result), 'result');
      return result ?? '';
    } catch (error) {
      const message = error instanceof Error ? error.message : String(error);
      this.write(message, 'error');
      return message;
    }
  }

  _roomIndex(id) {
    const rooms = this.game.run?.rooms ?? [];
    if (!rooms.length || !id) return -1;
    const text = String(id).trim().toLowerCase();
    const number = Number(text.replace(/^room\s*0*/, ''));
    if (Number.isInteger(number) && number >= 1 && number <= rooms.length) return number - 1;
    return rooms.findIndex((room) => room.label.toLowerCase() === text);
  }

  _setValue(args) {
    const path = args[0]?.split('.');
    if (!path?.length || path.some((part) => !part || BLOCKED_PATHS.has(part))) return 'Usage: set <key> <value>';
    const valueText = args.slice(1).join(' ');
    if (!valueText) return 'Usage: set <key> <value>';
    const isPlayerSetting = path[0] === 'player';
    const root = isPlayerSetting ? this.player : this.game.tuning;
    const segments = isPlayerSetting ? path.slice(1) : path;
    if (!root || path[0] === 'scene' || path[0] === 'game') return 'set supports player.* and tuning keys only.';
    let target = root;
    for (const part of segments.slice(0, -1)) {
      if (!target[part] || typeof target[part] !== 'object') return `Unknown setting: ${args[0]}`;
      target = target[part];
    }
    const key = segments.at(-1);
    if (!(key in target) || typeof target[key] === 'object') return `Unknown setting: ${args[0]}`;
    const oldValue = target[key];
    let value = valueText;
    if (typeof oldValue === 'number') {
      value = Number(valueText);
      if (!Number.isFinite(value)) return 'Value must be a finite number.';
    } else if (typeof oldValue === 'boolean') {
      if (!['true', 'false'].includes(valueText.toLowerCase())) return 'Value must be true or false.';
      value = valueText.toLowerCase() === 'true';
    }
    target[key] = value;
    return `${args[0]}: ${oldValue} -> ${value}`;
  }

  _onGlobalKey(event) {
    if (!this.enabled) return;
    const editing = event.target?.closest?.('textarea, [contenteditable="true"], input:not([type="checkbox"], [type="radio"], [type="range"], [type="button"])');
    if (editing && !(this.opened && editing === this.input)) return;
    // Match the typed character as well as the US key position: "/" sits elsewhere on many keyboard layouts.
    const slash = event.code === 'Slash' || event.key === '/';
    const shortcut = event.code === 'Backquote' || event.key === '`' || (slash && !this.opened) || (event.code === 'KeyA' && event.ctrlKey && event.shiftKey);
    if (event.type === 'keydown' && shortcut && !event.repeat) {
      event.preventDefault();
      event.stopImmediatePropagation();
      if (this.hasAccess()) this.toggle();
      else if (!(slash && this.game.chat?.open())) this._refuse(); // for everybody else "/" opens the chat, as they may know it from other games
      return;
    }
    if (this.opened && !this.hasAccess()) {
      this.close();
      return;
    }
    if (this.opened) this._trap(event);
  }

  /** Says why the terminal will not open. The game's own banner is hidden behind the title, Options and death screens. */
  _refuse() {
    if (!this.notice) {
      this.notice = document.createElement('p');
      this.notice.className = 'admin-notice';
      this.notice.setAttribute('role', 'status');
      document.body.append(this.notice);
    }
    this.notice.textContent = this.game.ownerSession
      ? 'This account has no Admin commands. The owner can give it a role.'
      : 'Sign in to use the Admin terminal: Account on the title screen, or Options during a solo run.';
    this.notice.hidden = false;
    clearTimeout(this.noticeTimer);
    this.noticeTimer = setTimeout(() => { this.notice.hidden = true; }, 5000);
  }

  _trap(event) {
    event.stopImmediatePropagation();
    if (event.type !== 'keydown') return;
    const modifier = event.ctrlKey || event.metaKey || ['Shift', 'Control', 'Alt', 'Meta', 'CapsLock'].includes(event.key);
    if (!modifier && document.activeElement !== this.input) this.input.focus();
    if (event.key === 'Escape') {
      event.preventDefault();
      this.close();
    } else if (event.key === 'Tab') {
      event.preventDefault();
      this._complete();
    } else if (event.key === 'ArrowUp') {
      event.preventDefault();
      this.historyIndex = Math.max(0, this.historyIndex - 1);
      this.input.value = this.history[this.historyIndex] ?? '';
      this.input.setSelectionRange(this.input.value.length, this.input.value.length);
    } else if (event.key === 'ArrowDown') {
      event.preventDefault();
      this.historyIndex = Math.min(this.history.length, this.historyIndex + 1);
      this.input.value = this.history[this.historyIndex] ?? '';
      this.input.setSelectionRange(this.input.value.length, this.input.value.length);
    }
  }

  /** Candidates for the word being typed, plus the words before it. */
  _candidates() {
    const tokens = this.input.value.replace(/^\s*\//, '').trimStart().split(/\s+/);
    const prefix = tokens.at(-1).toLowerCase();
    let pool = [];
    if (tokens.length === 1) pool = this.available();
    else if (this.can(tokens[0].toLowerCase())) {
      pool = this.commands[tokens[0].toLowerCase()].complete?.(tokens.length - 2) ?? [];
    }
    return { tokens, matches: pool.filter((item) => item.toLowerCase().startsWith(prefix)) };
  }

  _complete() {
    const { tokens, matches } = this._candidates();
    if (!matches.length) return;
    // Fill in as much as every match agrees on, then add a space once only one is left.
    let shared = matches[0];
    for (const match of matches) while (!match.startsWith(shared)) shared = shared.slice(0, -1);
    tokens[tokens.length - 1] = matches.length === 1 ? `${matches[0]} ` : shared;
    this.input.value = tokens.join(' ');
    this._renderSuggestions();
  }

  _renderSuggestions() {
    if (!this.suggestions) return;
    const { tokens, matches } = this._candidates();
    const typed = this.input.value.trim();
    if (!typed) {
      this.suggestions.replaceChildren(document.createTextNode('Tab completes · ↑ ↓ history · Esc closes · try "tp library" or "help"'));
      return;
    }
    const isCommand = tokens.length === 1;
    const shown = matches.filter((match) => match !== tokens.at(-1).toLowerCase() || isCommand).slice(0, 6);
    if (!shown.length) {
      const known = Object.hasOwn(this.commands, tokens[0].toLowerCase());
      this.suggestions.textContent = known ? this.commands[tokens[0].toLowerCase()].help : 'No matching command.';
      return;
    }
    // Suggestions only fill in the input. Nothing runs until the owner presses Enter.
    this.suggestions.replaceChildren(...shown.map((match) => {
      const chip = document.createElement('button');
      chip.type = 'button';
      chip.className = 'admin__chip';
      chip.textContent = match;
      if (isCommand) chip.title = this.commands[match].help;
      chip.addEventListener('click', () => {
        this.input.value = `${[...tokens.slice(0, -1), match].join(' ')} `;
        this.input.focus();
        this._renderSuggestions();
      });
      return chip;
    }));
  }

  _renderStatus() {
    if (!this.status) return;
    const { game } = this;
    const cells = game.currentRoomData
      ? [
        ['Room', game.doorNo?.(game.currentRoomNum) ?? String(game.currentRoomNum).padStart(3, '0')],
        ['Type', game.currentRoomData.roomType],
        ['Vitality', game.isAlive ? Math.ceil(game.hp) : 'dead'],
        ['Stamina', Math.round(game.stamina)],
        ['Guests', activeEntities(game).map(({ type }) => type).join(', ') || 'clear'],
      ] : [['Room', 'no run']];
    if (game.godmode) cells.push(['God', 'on']);
    if (game.noclip) cells.push(['Noclip', 'on']);
    if (game.timeScale !== 1) cells.push(['Speed', `${game.timeScale}x`]);
    this.status.replaceChildren(...cells.map(([label, value]) => {
      const cell = document.createElement('span');
      const strong = document.createElement('b');
      strong.textContent = value;
      cell.append(`${label} `, strong);
      return cell;
    }));
  }
  open() {
    if (this.opened) return;
    if (!this.hasAccess()) {
      this._refuse();
      return;
    }
    this.opened = true;
    const movement = this.game.isLegacyGame ? this.game.moveState : this.game.input?.keys;
    if (movement) Object.assign(movement, { forward: false, back: false, backward: false, left: false, right: false });
    if (this.game.isLegacyGame) {
      this.game.isSprinting = false;
    }
    if (this.game.input) {
      this.game.input.sprint = false;
      this.game.input.crouch = false;
    }
    this.root.hidden = false;
    if (document.pointerLockElement) document.exitPointerLock();
    this._renderStatus();
    this._renderSuggestions();
    clearInterval(this.statusTimer);
    this.statusTimer = setInterval(() => this._renderStatus(), 250);
    this.input.focus();
  }

  close() {
    if (!this.opened) return;
    this.opened = false;
    clearInterval(this.statusTimer);
    this.root.hidden = true;
    const movement = this.game.isLegacyGame ? this.game.moveState : this.game.input?.keys;
    if (movement) Object.assign(movement, { forward: false, back: false, backward: false, left: false, right: false });
    if (this.game.input) {
      this.game.input.sprint = false;
      this.game.input.crouch = false;
      this.game.input.interactPressed = false;
      this.game.input.usePressed = false;
      this.game.input.dropPressed = false;
    }
    this.input.blur();
    if (this.game.state === 'playing') this.game.requestLock?.();
    else if (this.game.isLegacyGame && this.game.isAlive && !document.querySelector('#options-modal:not(.hidden), .desk-screen:not([hidden])')) {
      try {
        const lockRequest = this.game.canvas.requestPointerLock?.();
        lockRequest?.catch?.(() => {});
      } catch {
        // Pointer lock may be denied when a browser requires a fresh gesture.
      }
    }
  }

  toggle() {
    if (this.opened) this.close();
    else this.open();
  }

  destroy() {
    document.removeEventListener('keydown', this._toggleHandler, true);
    document.removeEventListener('keyup', this._toggleHandler, true);
    this.root.remove();
    this.notice?.remove();
    this.opened = false;
  }
}

export default Admin;
