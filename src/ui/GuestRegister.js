// The guest register on the title screen: an open book. First your stay and the gallery, then a page for every resident, and the badges at the end.
import { RESIDENTS, loadRegister, shownBadges } from '../data/register.js';
import { loadRunStats } from '../data/savedata.js';
import './register.css';

const picture = {
  rush: new URL('../assets/portraits/rush.webp', import.meta.url).href,
  ambush: new URL('../assets/portraits/ambush.webp', import.meta.url).href,
  screech: new URL('../assets/portraits/screech.webp', import.meta.url).href,
  eyes: new URL('../assets/portraits/eyes.webp', import.meta.url).href,
  figure: new URL('../assets/portraits/figure.webp', import.meta.url).href,
  seek: new URL('../assets/portraits/seek.webp', import.meta.url).href,
  gloam: new URL('../assets/portraits/gloam.webp', import.meta.url).href,
  concierge: new URL('../assets/portraits/concierge.webp', import.meta.url).href,
  porter: new URL('../assets/portraits/porter.webp', import.meta.url).href,
  linen: new URL('../assets/portraits/linen.webp', import.meta.url).href,
  sitter: new URL('../assets/portraits/sitter.webp', import.meta.url).href,
  timothy: new URL('../assets/portraits/timothy.webp', import.meta.url).href,
  dupe: new URL('../assets/portraits/dupe.webp', import.meta.url).href,
  hide: new URL('../assets/portraits/hide.webp', import.meta.url).href,
  clatter: new URL('../assets/portraits/clatter.webp', import.meta.url).href,
  drip: new URL('../assets/portraits/drip.webp', import.meta.url).href,
  stoker: new URL('../assets/portraits/stoker.webp', import.meta.url).href,
  livery: new URL('../assets/portraits/livery.webp', import.meta.url).href,
  drizzle: new URL('../assets/portraits/drizzle.webp', import.meta.url).href,
  runner: new URL('../assets/portraits/runner.webp', import.meta.url).href,
  auditor: new URL('../assets/portraits/auditor.webp', import.meta.url).href,
  wakeup: new URL('../assets/portraits/wakeup.webp', import.meta.url).href,
  turnkey: new URL('../assets/portraits/turnkey.webp', import.meta.url).href,
  hush: new URL('../assets/portraits/hush.webp', import.meta.url).href,
  locked: new URL('../assets/portraits/locked.webp', import.meta.url).href,
};
export const portraitOf = (id) => picture[id] ?? picture.locked;

const element = (tag, className, text = '') => {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text) node.textContent = text;
  return node;
};
const door = (number) => `Door ${String(number).padStart(3, '0')}`;

export class GuestRegister {
  constructor({ onTurn } = {}) {
    this.onTurn = onTurn;
    this.page = 0;
    this.root = element('div', 'book-window hidden');
    this.root.id = 'register-modal';
    this.root.setAttribute('role', 'dialog');
    this.root.setAttribute('aria-modal', 'true');
    this.root.setAttribute('aria-label', 'Guest register');
    this.root.tabIndex = -1; // a click on the paper keeps the keyboard in the book
    this.book = element('div', 'book');
    this.left = element('section', 'book-page book-left');
    this.right = element('section', 'book-page book-right');
    this.back = element('button', 'book-turn book-back', '‹');
    this.next = element('button', 'book-turn book-next', '›');
    this.back.setAttribute('aria-label', 'Page back');
    this.next.setAttribute('aria-label', 'Next page');
    this.shut = element('button', 'book-shut', 'Close the book');
    [this.back, this.next, this.shut].forEach((button) => { button.type = 'button'; });
    this.book.append(this.left, this.right);
    this.root.append(this.back, this.book, this.next, this.shut);
    document.body.append(this.root);
    this.back.addEventListener('click', () => this.turn(-1));
    this.next.addEventListener('click', () => this.turn(1));
    this.shut.addEventListener('click', () => this.close());
    this.root.addEventListener('mousedown', (event) => { if (event.target === this.root) this.close(); });
    this.root.addEventListener('keydown', (event) => {
      const act = { ArrowLeft: () => this.turn(-1), ArrowRight: () => this.turn(1), Escape: () => this.close() }[event.key];
      if (!act) return;
      event.preventDefault();
      event.stopPropagation();
      act();
    });
  }

  get pages() { return RESIDENTS.length + 2; }

  open(page = this.page) {
    this.page = page;
    this.root.classList.remove('hidden');
    this.show();
    this.next.focus();
  }
  close() {
    this.root.classList.add('hidden');
    this.onClose?.();
  }
  turn(by) {
    this.page = (this.page + by + this.pages) % this.pages;
    this.onTurn?.();
    this.show();
    this.book.classList.remove('is-turning-back', 'is-turning-on');
    void this.book.offsetWidth; // starts the animation again
    this.book.classList.add(by < 0 ? 'is-turning-back' : 'is-turning-on');
  }

  show() {
    const register = loadRegister();
    this.left.replaceChildren();
    this.right.replaceChildren();
    const resident = RESIDENTS[this.page - 1];
    if (this.page === 0) this.showStay(register);
    else if (resident) this.showResident(resident, register);
    else this.showBadges(register);
    this.left.classList.toggle('is-list', !resident);
    this.right.append(element('p', 'book-number', `${this.page + 1} of ${this.pages}`));
  }

  showResident({ id, name, from, room, about, survive }, { met }) {
    const times = met[id] ?? 0;
    const frame = element('div', 'book-portrait');
    const image = element('img');
    image.src = times ? portraitOf(id) : picture.locked;
    image.alt = times ? `Portrait of ${name}` : 'An empty place on the wall';
    image.width = 480;
    image.height = 600;
    frame.append(image);
    this.left.append(frame, element('p', 'book-caption', times ? name : 'Portrait missing'));
    if (!times) {
      this.right.append(element('h2', '', 'Not met yet'), element('p', '', `Somebody lives here whom you have not met. Other guests speak of ${room}, from ${door(from)} on.`), element('p', 'book-faded', 'This page fills itself when you do.'));
      return;
    }
    const facts = element('dl', 'book-facts');
    for (const [what, value] of [['Lives in', room], ['Seen from', door(from)], ['Your meetings', String(times)]]) facts.append(element('dt', '', what), element('dd', '', value));
    this.right.append(element('h2', '', name), element('p', '', about), element('h3', '', 'How to survive'), element('p', 'book-advice', survive), facts);
  }

  showStay({ met, badges, drawers }) {
    const stats = loadRunStats();
    this.left.append(element('h2', '', 'Your stay'));
    const facts = element('dl', 'book-facts');
    for (const [what, value] of [['Best door', door(stats.bestDoor)], ...(stats.bestBelow ? [['Deepest door', door(stats.bestBelow + 100)]] : []), ...(stats.bestStairs ? [['Back Stairs', `Door S${String(stats.bestStairs).padStart(2, '0')}${stats.fastStairs ? `, out in ${Math.floor(stats.fastStairs / 60)}:${String(stats.fastStairs % 60).padStart(2, '0')}` : ''}`]] : []), ['Runs', stats.runs], ['Left by the lift', stats.escapes], ['Never left', Math.max(0, stats.runs - stats.escapes)], ['Most gold', stats.bestGold], ['Drawers searched', drawers], ['Badges', `${badges.length} of ${shownBadges(badges).length}`]]) facts.append(element('dt', '', what), element('dd', '', String(value)));
    this.left.append(facts);
    this.right.append(element('h2', '', 'Who lives here'), element('p', '', `You have met ${RESIDENTS.filter(({ id }) => met[id]).length} of ${RESIDENTS.length}.`));
    const gallery = element('div', 'book-gallery');
    RESIDENTS.forEach(({ id, name }, index) => {
      const button = element('button');
      button.type = 'button';
      const known = Boolean(met[id]);
      button.setAttribute('aria-label', known ? name : 'Not met yet');
      button.title = known ? name : 'Not met yet';
      const image = element('img');
      image.src = known ? portraitOf(id) : picture.locked;
      image.alt = '';
      button.append(image);
      button.addEventListener('click', () => { this.turn(index + 1); this.next.focus(); });
      gallery.append(button);
    });
    this.right.append(gallery);
  }

  showBadges({ badges }) {
    const shown = shownBadges(badges);
    const half = Math.ceil(shown.length / 2);
    const list = (some) => {
      const rows = element('ul', 'book-badges');
      for (const { id, name, text } of some) {
        const row = element('li', badges.includes(id) ? 'is-earned' : '');
        const seal = element('i', '', name[0]);
        seal.setAttribute('aria-hidden', 'true');
        const words = element('div');
        words.append(element('b', '', name), element('span', '', text));
        row.append(seal, words);
        rows.append(row);
      }
      return rows;
    };
    this.left.append(element('h2', '', 'Badges'), list(shown.slice(0, half)));
    this.right.append(element('p', 'book-count', `${badges.length} of ${shown.length} earned`), list(shown.slice(half)));
  }
}
