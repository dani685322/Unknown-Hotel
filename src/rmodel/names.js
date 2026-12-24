// The names players know, for files, pieces, pictures and sounds. Keys in the code (rush, seek, figure and so on) are historical:
// wherever a known key stands in a name, the name of the guest register or of the item table takes its place.

/** 'bookcase_a' → 'Bookcase a', 'WakeupTick' → 'Wakeup tick'. */
export function prettify(stem) {
  const words = String(stem).replace(/([a-z0-9])([A-Z])/g, '$1 $2').split(/[\s_.-]+/).filter(Boolean).join(' ').toLowerCase();
  return words.charAt(0).toUpperCase() + words.slice(1);
}
const capital = (text) => text.charAt(0).toUpperCase() + text.slice(1);

/**
 * entities/monsterModels.js says which file belongs to whom (`rush: new URL('../assets/creatures/rosace.glb', …)`).
 * Returns Map(file stem → key), so that a new creature gets its name as soon as it stands there and in the guest register.
 */
export function creatureKeys(source) {
  return new Map([...String(source).matchAll(/(\w+):\s*new URL\(\s*['"]\.\.\/assets\/creatures\/([\w-]+)\.glb['"]/g)].map(([, key, stem]) => [stem, key]));
}

/** Those who have a model but no page in the guest register. Anything else new gets its file name, made readable. */
export const OTHER_FIGURES = {
  explorer: 'The guest (your figure)',
  keeper: 'Mister Lost',
  watcher: 'Somebody at the window',
  creeper: 'The pale flowers',
  occupied: 'The taken wardrobe',
  hats: 'Hats (all of them)',
};

/** The name of a creature file. `residents` is RESIDENTS of the guest register. */
export function creatureName(stem, keys, residents) {
  const byId = new Map(residents.map((one) => [one.id, one]));
  const own = byId.get(keys.get(stem) ?? stem);
  if (own) return own.name;
  const [first, ...rest] = stem.split('_'); // 'sitter_frame': a thing that belongs to somebody
  const owner = byId.get(keys.get(first) ?? first);
  if (owner && rest.length) return `${owner.name}: ${rest.join(' ')}`;
  return OTHER_FIGURES[stem] ?? prettify(stem);
}

/** Code word → the name players know, for the names of sounds. */
export function playerWords(residents, items) {
  const words = new Map(residents.map(({ id, name }) => [id, name.replace(/^The /, '')]));
  for (const [id, name] of Object.entries(items)) if (id !== 'key') words.set(id, name); // 'playKeyTurn' is about any key
  return words;
}

/** 'playFigureSlam' → 'Butler: slam', 'playDoorOpen' → 'Door open', 'playTorch' → 'Torch'. */
export function soundName(method, words) {
  const parts = prettify(method.replace(/^play/, '')).split(' ');
  const [first, ...rest] = parts;
  const known = words.get(first.toLowerCase());
  if (known) return rest.length ? `${known}: ${rest.join(' ')}` : known;
  const renamed = (part) => { const other = words.get(part); return other && other.toLowerCase() !== part ? other.toLowerCase() : part; }; // 'held flashlight' → 'held torch'
  return capital(parts.map((part, i) => (i ? renamed(part) : part)).join(' '));
}
