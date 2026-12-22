// The notice by the reception where you choose the house rules: enamel signs that you turn over, and what they are worth in gold.
import { DIFFICULTIES, HOUSE_RULES, goldFactor, isKind, readRules, toggleRule } from '../data/houseRules.js';
import { FLOORS, readFloor } from '../world/floors.js';
import './rules.css';

const element = (tag, className, text = '') => {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text) node.textContent = text;
  return node;
};

export class HouseRules {
  constructor({ onTurn } = {}) {
    this.onTurn = onTurn;
    this.root = element('div', 'opt-window rules-window hidden');
    this.root.id = 'rules-modal';
    this.root.tabIndex = -1;
    this.root.setAttribute('role', 'dialog');
    this.root.setAttribute('aria-modal', 'true');
    this.root.setAttribute('aria-label', 'Difficulty');
    const panel = element('div', 'opt-panel rules-panel');
    const head = element('div', 'opt-head');
    this.shut = element('button', 'opt-close', '×');
    this.shut.type = 'button';
    this.shut.setAttribute('aria-label', 'Close');
    this.title = element('h2', '', 'Difficulty');
    head.append(this.title, this.shut);
    this.body = element('div', 'rules-body');
    this.floors = element('div', 'desk-levels rules-floors');
    this.floors.setAttribute('role', 'group');
    this.floors.setAttribute('aria-label', 'Floor');
    this.levels = element('div', 'desk-levels');
    this.levels.setAttribute('role', 'group');
    this.levels.setAttribute('aria-label', 'Difficulty');
    this.signs = element('div', 'rules-signs');
    this.body.append(this.floors, this.levels, this.signs);
    const foot = element('div', 'rules-foot');
    this.worth = element('strong');
    this.note = element('span');
    this.done = element('button', 'desk-plate', 'Done');
    this.done.type = 'button';
    const words = element('p', 'rules-worth');
    words.setAttribute('role', 'status');
    words.append(this.worth, this.note);
    foot.append(words, this.done);
    panel.append(head, this.body, foot);
    this.root.append(panel);
    document.body.append(this.root);
    this.shut.addEventListener('click', () => this.close());
    this.done.addEventListener('click', () => this.close());
    this.root.addEventListener('mousedown', (event) => { if (event.target === this.root) this.close(); });
    this.root.addEventListener('keydown', (event) => {
      event.stopPropagation(); // the game behind it must not hear the keys
      if (event.key === 'Escape') { event.preventDefault(); this.close(); }
    });
  }

  /** `withLevels` is off in a party, where the difficulty has its own place on the desk. `onChange` hears of every click. */
  open({ difficulty, rules, floor = 1, withLevels = true, onChange }) {
    Object.assign(this, { difficulty, rules: readRules(rules), floor: readFloor(floor), onChange });
    this.title.textContent = withLevels ? 'Difficulty' : 'House rules';
    this.levels.hidden = !withLevels;
    this.floors.hidden = !withLevels;
    this.root.classList.remove('hidden');
    this.show();
    this.done.focus();
  }
  close() { this.root.classList.add('hidden'); }

  choose(change) {
    Object.assign(this, change);
    this.onTurn?.();
    this.onChange?.({ difficulty: this.difficulty, rules: this.rules, floor: this.floor });
    this.show();
  }

  show() {
    const focused = document.activeElement?.dataset?.rule ?? document.activeElement?.dataset?.level ?? document.activeElement?.dataset?.floor;
    this.floors.replaceChildren(...Object.entries(FLOORS).map(([number, { name, doors }]) => {
      const button = element('button', '');
      button.type = 'button';
      button.dataset.floor = number;
      button.setAttribute('aria-pressed', String(Number(number) === this.floor));
      button.append(element('b', '', name), element('small', '', doors));
      button.addEventListener('click', () => this.choose({ floor: Number(number) }));
      return button;
    }));
    this.levels.replaceChildren(...DIFFICULTIES.map((name) => {
      const button = element('button', '', name);
      button.type = 'button';
      button.dataset.level = name;
      button.setAttribute('aria-pressed', String(name === this.difficulty));
      button.addEventListener('click', () => this.choose({ difficulty: name }));
      return button;
    }));
    const sign = ({ id, name, text, gold }) => {
      const button = element('button', `rules-sign${gold < 0 ? ' is-kind' : ''}`);
      button.type = 'button';
      button.dataset.rule = id;
      button.setAttribute('aria-pressed', String(this.rules.includes(id)));
      button.append(element('b', '', name), element('span', '', text), element('em', '', `${gold > 0 ? '+' : '−'}${Math.abs(gold)}% gold`));
      button.addEventListener('click', () => this.choose({ rules: toggleRule(this.rules, id) }));
      return button;
    };
    this.signs.replaceChildren(
      element('h3', '', 'Harder'), ...HOUSE_RULES.filter(({ gold }) => gold > 0).map(sign),
      element('h3', '', 'Kinder'), ...HOUSE_RULES.filter(({ gold }) => gold < 0).map(sign),
    );
    this.worth.textContent = `You take home ${Math.round(goldFactor(this.difficulty, this.rules) * 100)}% of your gold.`;
    this.note.textContent = isKind(this.rules) ? 'With a kinder rule a run earns no badges.' : 'They hold from your next run on.';
    if (focused) this.root.querySelector(`[data-rule="${focused}"], [data-level="${focused}"], [data-floor="${focused}"]`)?.focus();
  }
}
