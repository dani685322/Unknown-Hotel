// Turns the files and data of the game into the lists RModel shows. Pure: it is handed what vite has found, so tests can
// hand it what they find on the disk. New assets appear by themselves; nothing here lists a file.
import { creatureName, prettify } from './names.js';

export const CATEGORIES = [
  { id: 'creatures', name: 'Creatures' },
  { id: 'rooms', name: 'Rooms' },
  { id: 'items', name: 'Items' },
  { id: 'furniture', name: 'Furniture and props' },
  { id: 'hats', name: 'Hats' },
  { id: 'pictures', name: 'Pictures' },
  { id: 'sounds', name: 'Sounds' },
  { id: 'data', name: 'Data' },
];

/** '../assets/creatures/rosace.glb' (a key of import.meta.glob) → what it is. */
export function fileOf(key, ref) {
  const path = key.replace(/^(\.\.\/)+/, 'src/');
  const parts = path.split('/');
  const file = parts.at(-1);
  return { key, ref, path, file, stem: file.replace(/\.[^.]+$/, ''), folder: parts.slice(2, -1).join('/') };
}

export const modelFiles = (models) => Object.entries(models).map(([key, ref]) => fileOf(key, ref)).sort((a, b) => a.path.localeCompare(b.path));

/** The table of floors names its own rooms. Here: by the name of the room's file. */
export function placeNames(floors = {}) {
  const sameFile = { reception: 'lobby', finale: 'exit' }; // world/setRooms.js
  const names = {};
  for (const floor of Object.values(floors)) {
    for (const { roomType, subtitle } of Object.values(floor.fixed ?? {})) names[floor.scenes?.[roomType] ?? sameFile[roomType] ?? roomType] ??= subtitle;
  }
  return names;
}

/** Files whose own name does not say what they are. Anything new is named after its file. */
const FILE_WORDS = {
  arrival: 'The lift of the house', backstairs: 'The Back Stairs', dawn: 'Daylight, behind the last door', doorclock: 'The clock over a door',
  errands: 'The errands', fusebox: 'The fuse box', hall: 'The hallway', items: 'What you hold', keyoffice: 'The Key Office', parts: 'Parts of the halls',
  service: 'Behind the scenes', winding: 'The winding clock', 'furniture-wood': 'Furniture of wood', 'furniture-decor': 'Lamps and decoration',
  'furniture-live': 'Furniture that opens', 'furniture-more': 'Newer furniture',
};

/** A room is called what the game calls it, a kit after the places that are built from it. */
export function roomName(stem, special = {}, depths = {}, places = {}) {
  const own = special[stem]?.subtitle ?? places[stem] ?? FILE_WORDS[stem];
  if (own) return own;
  const kits = Object.values(depths).filter((depth) => depth.kit === stem).map((depth) => depth.name);
  return kits.length ? `${prettify(stem)} kit: ${kits.join(', ')}` : prettify(stem);
}

/** The guests of the house in the order of their book, then everybody else. */
export function creatureEntries(files, { keys, residents, portraits = {} }) {
  const order = (stem) => { const at = residents.findIndex(({ id }) => id === (keys.get(stem) ?? stem)); return at < 0 ? residents.length : at; };
  return files.filter((one) => one.folder === 'creatures').sort((a, b) => order(a.stem) - order(b.stem) || a.stem.localeCompare(b.stem)).map((one) => {
    const key = keys.get(one.stem) ?? one.stem;
    const resident = residents.find(({ id }) => id === key);
    return {
      ...one, id: `creatures/${one.stem}`, cat: 'creatures', kind: 'model', sub: one.file, creature: key, resident: resident?.id ?? null,
      name: creatureName(one.stem, keys, residents), group: resident ? 'In the guest register' : 'Others', thumb: resident ? portraits[resident.id] ?? null : null,
    };
  });
}

/** As in the index of a book: 'The Lobby' stands under L. */
export const byName = (a, b) => a.name.replace(/^(The|A) /, '').localeCompare(b.name.replace(/^(The|A) /, ''), 'en');

const GROUPS = ['Rooms with a floor plan', 'Building kits', 'Other models'];

/** Every file of the rooms, with its floor plan where there is one, and any model that stands somewhere else. */
export function roomEntries(files, layouts, { special, depths, places }) {
  const plans = new Map(Object.keys(layouts).map((key) => [key.split('/').at(-1).replace(/-layout\.json$/, ''), key]));
  return files.filter((one) => one.folder !== 'creatures').map((one) => {
    const room = one.folder === 'rooms';
    const layout = room ? plans.get(one.stem) ?? null : null;
    return {
      ...one, id: room ? `rooms/${one.stem}` : `rooms/${one.folder}/${one.stem}`, cat: 'rooms', kind: 'room', sub: layout ? `${one.file} + ${one.stem}-layout.json` : one.file,
      name: roomName(one.stem, special, depths, places), group: layout ? 'Rooms with a floor plan' : room ? 'Building kits' : 'Other models', layout,
    };
  }).sort((a, b) => GROUPS.indexOf(a.group) - GROUPS.indexOf(b.group) || byName(a, b)); // the rooms first, the kits after them
}

/** Pieces whose key says too little. Anything else is named after its key. */
const PIECE_WORDS = {
  cordboard: 'The night switchboard', dish_fish: 'Dish: fish', dish_roast: 'Dish: roast', dish_pudding: 'Dish: pudding', card: 'Menu card', card_fish: 'Menu card: fish',
  card_roast: 'Menu card: roast', card_pudding: 'Menu card: pudding', sack: 'Sack of coal', shovel: 'Coal shovel', coins_small: 'A few coins', coins_large: 'A pile of coins',
  lighterfuel: 'Lighter fuel', battery: 'Lamp battery', arm: 'Your arm',
};

/** What a piece is called: by the item table or Mister Lost's counter where it is one of their things. */
export function pieceName(piece, { items = {}, wares = [] } = {}) {
  const held = /^held_(\w+)$/.exec(piece);
  const id = held ? held[1] : piece;
  const item = items[id] ?? items[id.replace(/s$/, '')] ?? (id === 'roomkey' ? items.key : undefined);
  const name = item ?? PIECE_WORDS[piece] ?? wares.find((ware) => ware.piece === piece)?.name ?? prettify(id);
  return held ? `${name} (in your hand)` : name;
}

const ITEM_FILES = new Set(['items', 'errands']);

/**
 * The pieces of every kit file: what you carry into Items, hats into Hats, and all the rest into Furniture and props.
 * `heads` is Map(file path → summary of its GLB). `loot` are the pieces that lie in drawers.
 */
export function pieceEntries(files, heads, { items = {}, wares = [], hats = [], loot = new Set(), icons = {}, hatIcons = {}, special = {}, depths = {}, places = {} }) {
  const lists = { items: [], furniture: [], hats: [] };
  const iconOf = (piece) => { const id = piece.replace(/^held_/, ''); return icons[id] ?? icons[id.replace(/s$/, '')] ?? (id === 'roomkey' ? icons.key : null) ?? null; };
  const carried = new Set();
  for (const one of files) if (ITEM_FILES.has(one.stem)) for (const root of heads.get(one.path)?.roots ?? []) carried.add(root.name);
  const wanted = new Set([...loot, ...wares.map((ware) => ware.piece)]);
  const opens = new Set(files.filter((one) => one.stem === 'furniture-live').flatMap((one) => (heads.get(one.path)?.roots ?? []).map((root) => root.name)));
  for (const one of files) {
    const head = heads.get(one.path);
    if (!head) continue;
    const isHats = one.stem === 'hats';
    if (one.folder === 'creatures' && !isHats) continue; // every other kit, wherever it stands
    for (const root of head.roots) {
      const base = { ...one, id: `${one.folder === 'rooms' || isHats ? one.stem : `${one.folder}/${one.stem}`}/${root.name}`, kind: 'piece', piece: root.name, triangles: root.triangles, sub: `${one.file} › ${root.name}` };
      if (isHats) {
        const hat = hats.find(({ id }) => id === root.name);
        lists.hats.push({ ...base, id: `hats/${root.name}`, cat: 'hats', name: hat?.name ?? prettify(root.name), group: 'From the Cloakroom', thumb: hatIcons[root.name] ?? null, hat: hat ?? null });
        continue;
      }
      const own = one.stem.startsWith('furniture') || ITEM_FILES.has(one.stem); // what the game takes by its bare name (props/hotelModels.js)
      const name = own ? pieceName(root.name, { items, wares }) : prettify(root.name);
      const group = roomName(one.stem, special, depths, places);
      if (ITEM_FILES.has(one.stem)) lists.items.push({ ...base, id: `items/${one.stem}/${root.name}`, cat: 'items', name, group: one.stem === 'items' ? 'In your hand and in puzzles' : 'For errands', thumb: iconOf(root.name) });
      else {
        const replaced = carried.has(root.name) && wanted.has(root.name); // an older one of the same thing
        if (own && wanted.has(root.name) && !replaced) lists.items.push({ ...base, id: `items/${one.stem}/${root.name}`, cat: 'items', name, group: 'Found in drawers or on the counter', thumb: iconOf(root.name) });
        const older = replaced ? 'An older one: the game uses the one in items.glb.'
          : one.stem.startsWith('furniture') && one.stem !== 'furniture-live' && opens.has(root.name) ? 'The game uses the one in furniture-live.glb, which opens.' : null;
        lists.furniture.push({ ...base, id: `furniture/${base.id}`, cat: 'furniture', name, group: `${group} (${one.file})`, note: older });
      }
    }
  }
  return lists;
}

/** Every picture file, grouped by its folder. */
export function pictureEntries(pictures, { residents, items = {}, hats = [], shop = [] }) {
  const groups = { icons: 'Item pictures', 'icons/hats': 'Hat pictures', portraits: 'Portraits of the guest register', title: 'Title screen' };
  return Object.entries(pictures).map(([key, url]) => fileOf(key, url)).sort((a, b) => a.path.localeCompare(b.path)).map((one) => {
    const { stem, folder } = one;
    const name = folder === 'icons' ? items[stem] ?? shop.find(({ id }) => id === stem)?.name ?? prettify(stem)
      : folder === 'icons/hats' ? hats.find(({ id }) => id === stem)?.name ?? prettify(stem)
        : folder === 'portraits' ? residents.find(({ id }) => id === stem)?.name ?? (stem === 'locked' ? 'Empty frame (not met yet)' : prettify(stem))
          : prettify(stem);
    return { ...one, id: `pictures/${folder}/${stem}`, cat: 'pictures', kind: 'picture', url: one.ref, name, sub: one.file, group: groups[folder] ?? prettify(folder || 'Pictures'), thumb: one.ref };
  });
}

/** What the game has a picture of but no model, such as the oil you buy: it stands on its shelf as that picture. `shelved` are the entries with models. */
export function pictureOnly(pictures, folder, cat, shelved) {
  const used = new Set(shelved.map((one) => one.thumb));
  return pictures.filter((one) => one.folder === folder && !used.has(one.url)).map((one) => ({ ...one, id: `${cat}/picture/${one.stem}`, cat, group: 'Only a picture, no model' }));
}

/** The pages of the guest register. */
export function dataEntries(residents, badges, portraits = {}) {
  const where = (one) => (one.floor === 3 ? 'The Back Stairs' : one.below ? 'The Cellars' : 'The Hotel');
  return [
    ...residents.map((resident) => ({ id: `data/${resident.id}`, cat: 'data', kind: 'data', name: resident.name, sub: 'src/data/register.js', group: where(resident), thumb: portraits[resident.id] ?? null, resident, path: 'src/data/register.js', words: [resident.room, resident.about, resident.survive].join(' ') })),
    { id: 'data/badges', cat: 'data', kind: 'data', name: 'Badges', sub: 'src/data/register.js', group: 'The end of the book', badges, path: 'src/data/register.js' },
  ];
}

/** What lies in the drawers, read from core/closeUp.js (its FINDS and JUNK), and the fuel that stands there for a battery. */
export function drawerPieces(source) {
  const list = (name) => new RegExp(`const ${name} = \\[(.*?)\\];`, 's').exec(String(source))?.[1] ?? '';
  return new Set([...[...list('FINDS').matchAll(/\['(\w+)'/g)].map((found) => found[1]), ...[...list('JUNK').matchAll(/'(\w+)'/g)].map((found) => found[1]), 'lighterfuel', 'roomkey']);
}

/** Whether an entry has every word of the search somewhere in its name, file, group or, for a page of the register, in what it says. */
export function matches(entry, query) {
  const text = `${entry.name} ${entry.sub ?? ''} ${entry.group ?? ''} ${entry.piece ?? ''} ${entry.words ?? ''}`.toLowerCase();
  return query.toLowerCase().split(/\s+/).filter(Boolean).every((word) => text.includes(word));
}
