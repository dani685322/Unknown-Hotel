// Pictures of the things you carry (rendered from the models by blender/items.py), and how messages on the screen are read.
// No page needed, so it can be tested.

const PICTURES = {
  lighter: new URL('../assets/icons/lighter.webp', import.meta.url).href,
  flashlight: new URL('../assets/icons/flashlight.webp', import.meta.url).href,
  key: new URL('../assets/icons/key.webp', import.meta.url).href,
  lockpick: new URL('../assets/icons/lockpick.webp', import.meta.url).href,
  vitamins: new URL('../assets/icons/vitamins.webp', import.meta.url).href,
  crucifix: new URL('../assets/icons/crucifix.webp', import.meta.url).href,
  revive: new URL('../assets/icons/revive.webp', import.meta.url).href,
  receipt: new URL('../assets/icons/receipt.webp', import.meta.url).href, // drawn with props/receiptSlip.js
};
const PARCEL = '<svg viewBox="0 0 32 32" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M7 12l9-5 9 5v9l-9 5-9-5z"/><path d="M7 12l9 5 9-5M16 17v9"/></svg>';

/** The fixed picture of an item. Item names from saves or other players never end up in it. */
export const iconFor = (id) => (Object.hasOwn(PICTURES, id) ? `<img src="${PICTURES[id]}" alt="" draggable="false">` : PARCEL);

/** How many are in the party, as the badge in the corner says it: the others may all have gone. */
export const playerCount = (n) => `${n} ${n === 1 ? 'Player' : 'Players'}`;

/** How full a lamp is, from 0 to 1, or null for things that do not run on fuel. */
export function fuelLevel(item) {
  if (!item || !['lighter', 'flashlight'].includes(item.id)) return null;
  return Math.max(0, Math.min(1, (Number(item.charges) || 0) / (Number(item.maxCharges) || 100)));
}

/** The small text in the corner of a slot: which door a key fits, or how many there are. */
export function slotNote(item) {
  if (!item) return '';
  if (item.id === 'key') return /\d+/.exec(item.name ?? '')?.[0] ?? '';
  if (item.maxCharges > 1 && fuelLevel(item) === null) return `×${Math.ceil(item.charges)}`;
  return '';
}

// Messages are written with a leading emoji, which says what kind they are. The screen shows the kind instead.
const DANGER = ['⚡', '🟢', '🏃', '👁', '🕯', '💥', '🖐', '🕷', '🌑', '🪫'];
const GOOD = ['✨', '🔓', '🔑', '🗝', '🔕', '🩹', '☕', '🪙', '🧳', '📚', '🔦', '👑'];
const LEADING = /^(?:\p{Extended_Pictographic}|\p{Emoji_Modifier}|\u200d|\ufe0f)+\s*/u;

/** Splits a message into its kind ('danger', 'good' or 'info') and plain text. */
export function readMessage(message) {
  const text = String(message ?? '');
  const lead = LEADING.exec(text)?.[0] ?? '';
  const words = text.slice(lead.length).trim();
  const starts = (list) => list.some((mark) => lead.startsWith(mark));
  if (starts(DANGER) || /\(-\d+ Vitality\)/.test(words)) return { kind: 'danger', words };
  return { kind: starts(GOOD) ? 'good' : 'info', words };
}
