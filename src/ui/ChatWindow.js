// The chat while you play: a window at the top left that pops up when somebody writes, opens with T and goes away again by itself.
// Everything players write goes into the page as text, never as HTML. The markup is in index.html, the look in chat.css.
import { CHAT, EVERYTHING, PARTY, belongsTo, chatTabs, heardBy } from '../core/chatRules.js';

const isColor = (color) => /^#[0-9a-f]{6}$/i.test(color);

export class ChatWindow {
  /** `mates()`: names you can whisper to. `mayOpen()`: whether there is a game to chat in. `send(text, whom)`. */
  constructor({ mates, mayOpen, send }) {
    Object.assign(this, { mates, mayOpen, send });
    this.messages = [];
    this.tab = EVERYTHING;
    this.unread = new Map(); // tab → how many
    this.pinned = false;
    this.typing = false;
    this.root = document.getElementById('chat-window');
    this.button = document.getElementById('btn-chat');
    if (!this.root || !this.button) return;
    this.tabs = this.root.querySelector('.chat-tabs');
    this.log = document.getElementById('chat-feed');
    this.form = this.root.querySelector('form');
    this.input = this.form.querySelector('input');
    this.count = this.button.querySelector('b');
    this.input.maxLength = CHAT.length + 40; // a command may be longer than a message
    this.button.addEventListener('click', () => this.toggle());
    this.form.addEventListener('submit', (event) => { event.preventDefault(); this.submit(); });
    this.input.addEventListener('focus', () => { this.typing = true; this.show(); });
    // Clicking away closes the window; switching to another program keeps a half-typed message.
    this.input.addEventListener('blur', (event) => { if (document.hasFocus() && !this.root.contains(event.relatedTarget)) this.close(); });
    this.input.addEventListener('keydown', (event) => this.key(event));
    this.input.addEventListener('keyup', (event) => event.stopPropagation());
    this.root.addEventListener('mousedown', (event) => { if (this.typing && event.target !== this.input) event.preventDefault(); }); // the keyboard stays in the typing line
    this.root.addEventListener('click', () => { if (this.mayOpen()) this.input.focus(); });
    this.drawTabs();
  }

  /** Opens the window with the keyboard in it. Returns whether that was possible. */
  open(text = '') {
    if (!this.root || !this.mayOpen()) return false;
    this.drawTabs();
    this.input.value = text;
    this.typing = true;
    this.show();
    this.input.focus();
    return true;
  }

  /** Back to the game. What was written stays readable for a moment. */
  close() {
    if (!this.typing) return;
    this.typing = false;
    this.input.value = '';
    if (document.activeElement === this.input) this.input.blur();
    this.show();
    this.lingers(3);
  }

  /** The button: keeps the window open while you play, or puts it away. */
  toggle() {
    this.pinned = !this.pinned && !this.typing;
    this.typing = false;
    clearTimeout(this.timer);
    this.root.classList.remove('is-news');
    if (this.pinned) { this.drawTabs(); this.read(); }
    this.show();
    this.button.blur(); // or the space bar would press it again
  }

  submit() {
    const text = this.input.value.trim();
    const whom = heardBy(this.tab);
    this.close(); // first, so a command that opens the terminal keeps the keyboard
    if (text && text.toLowerCase() !== '/close chat') this.send(text, whom);
  }

  key(event) {
    event.stopPropagation(); // the game must not hear what you type
    if (event.code === 'Escape') { event.preventDefault(); this.close(); }
    if (event.code === 'Tab') { // the mouse belongs to the game, so the keyboard changes tabs
      event.preventDefault();
      const all = chatTabs(this.mates()).map(({ id }) => id);
      this.choose(all[(all.indexOf(this.tab) + (event.shiftKey ? all.length - 1 : 1)) % all.length]);
    }
  }

  choose(tab) {
    this.tab = tab;
    this.drawTabs();
    this.drawLog();
    this.read();
  }

  /** `whom`: null for the hotel's own notices, '' for the party, a name for a whisper with them. `own`: you wrote it yourself. */
  add({ sender, text, color, role = '', whom = null, own = false }) {
    const message = { sender: String(sender ?? 'Hotel').slice(0, 24), text: String(text ?? '').slice(0, 160), color: isColor(color) ? color : '#fbbf24', role: String(role ?? '').slice(0, 24), whom, own };
    this.messages.push(message);
    if (this.messages.length > CHAT.keeps) this.messages.shift();
    if (!this.root) return;
    const seen = (this.typing || this.pinned) && belongsTo(message, this.tab);
    if (!own && whom !== null && !seen) this.unread.set(whom || PARTY, (this.unread.get(whom || PARTY) ?? 0) + 1);
    if (!belongsTo(message, this.tab) && !this.typing && !this.pinned) this.tab = EVERYTHING; // what pops up can always be seen
    this.drawLog();
    this.drawTabs();
    if (!this.typing && !this.pinned) this.lingers(CHAT.popsUp);
  }

  /** The window stays for so many seconds, without its tabs and its typing line. */
  lingers(seconds) {
    if (this.pinned) return;
    this.root.classList.add('is-news');
    clearTimeout(this.timer);
    this.timer = setTimeout(() => this.root.classList.remove('is-news'), seconds * 1000);
    this.log.scrollTop = this.log.scrollHeight;
  }

  show() {
    const open = this.typing || this.pinned;
    this.root.classList.toggle('is-open', open);
    this.root.classList.toggle('is-typing', this.typing);
    this.button.setAttribute('aria-expanded', String(open));
    if (open) this.read();
    this.log.scrollTop = this.log.scrollHeight;
  }

  /** What stands in the open tab has been read. */
  read() {
    if (this.tab === EVERYTHING) this.unread.clear(); else this.unread.delete(this.tab);
    this.drawTabs();
  }

  /** A new run or another party starts with an empty page. */
  clear() {
    this.messages = [];
    this.unread.clear();
    this.tab = EVERYTHING;
    if (!this.root) return;
    this.drawTabs();
    this.drawLog();
  }

  drawTabs() {
    const tabs = chatTabs(this.mates());
    // They have left. A whisper that is being typed stays theirs, or Enter would send it to everybody: sending it says they are gone.
    if (!tabs.some(({ id }) => id === this.tab) && !(this.typing && heardBy(this.tab))) { this.tab = EVERYTHING; this.drawLog(); }
    const state = JSON.stringify([tabs, this.tab, [...this.unread]]);
    if (state === this.drawn) return;
    this.drawn = state;
    this.tabs.replaceChildren(...tabs.map(({ id, name }) => {
      const tab = document.createElement('button');
      tab.type = 'button';
      tab.tabIndex = -1;
      tab.setAttribute('role', 'tab');
      tab.setAttribute('aria-selected', String(id === this.tab));
      tab.textContent = name.slice(0, 14);
      if (id !== this.tab && this.unread.get(id)) tab.dataset.unread = '';
      tab.addEventListener('click', () => this.choose(id));
      return tab;
    }));
    const whom = heardBy(this.tab);
    this.input.placeholder = whom ? `Whisper to ${whom.slice(0, 14)}` : tabs.length > 1 ? 'Say something to your party' : 'Type here, or / for a command';
    const news = [...this.unread.values()].reduce((sum, n) => sum + n, 0);
    this.count.hidden = !news;
    this.count.textContent = news > 9 ? '9+' : String(news);
  }

  drawLog() {
    if (!this.log) return;
    this.log.replaceChildren(...this.messages.filter((message) => belongsTo(message, this.tab)).map((message) => {
      const line = document.createElement('p');
      if (message.whom === null) line.className = 'is-notice';
      else if (message.whom) line.className = 'is-whisper';
      if (message.role && message.role !== 'Player') line.append(Object.assign(document.createElement('em'), { textContent: message.role }), ' ');
      const name = document.createElement('strong');
      name.style.color = message.color;
      name.textContent = `${message.sender}${message.whom ? (message.own ? ` to ${message.whom.slice(0, 14)}` : ' whispers') : ''}:`;
      line.append(name, ` ${message.text}`);
      return line;
    }));
    this.log.scrollTop = this.log.scrollHeight;
  }
}
