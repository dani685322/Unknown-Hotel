// RModel: everything the game is made of, to look at and to listen to. Our own viewer, for our own files.
// The lists are made here from what vite finds (assets.js); a model is loaded only when it is chosen, and only one is kept.
import { SoundEngine } from '../audio/soundEngine.js';
import { hotelSounds } from '../audio/hotelSounds.js';
import { monsterSoundMethods } from '../audio/monsterSounds.js';
import { coverSounds } from '../audio/coverSounds.js';
import { smallSounds } from '../audio/smallSounds.js';
import { lobbySounds } from '../audio/lobbySounds.js';
import { CALL_SOUNDS, ROOM_SOUNDS, roomSoundMethods } from '../audio/roomSounds.js';
import { drizzleSounds } from '../audio/drizzleSounds.js';
import { wakeupSounds } from '../audio/wakeupSounds.js';
import { auditorSounds } from '../audio/auditorSounds.js';
import { runnerSounds } from '../audio/runnerSounds.js';
import { weatherSounds } from '../audio/weatherSounds.js';
import { FLOORS as FOOTSTEP_FLOORS } from '../audio/footsteps.js';
import { BADGES, RESIDENTS } from '../data/register.js';
import { ITEM_NAMES } from '../data/itemNames.js';
import { SHOP_ITEMS } from '../data/shop.js';
import { HATS } from '../data/outfits.js';
import { WARES } from '../data/lostProperty.js';
import { SPECIAL_ROOMS } from '../world/specialRooms.js';
import { DEPTHS } from '../world/wings.js';
import { FLOORS } from '../world/floors.js';
import * as found from './assets.js';
import { CATEGORIES, creatureEntries, dataEntries, drawerPieces, matches, modelFiles, pictureEntries, pictureOnly, pieceEntries, placeNames, roomEntries } from './catalog.js';
import { creatureKeys } from './names.js';
import { bytesOf, headOf, kilobytes, save } from './files.js';
import { Viewer } from './viewer.js';
import { soundEntries } from './sounds.js';
import { SoundDesk } from './sounddesk.js';
import { canvasesOf, drawnPictures } from './pictures.js';
import { madeEntries } from './made.js';
import { byId, el, slug, thumbOf } from './ui.js';

// ------------------------------------------------------------------ the lists
const byStem = (folder) => Object.fromEntries(modelFiles(found.pictures).filter((file) => file.folder === folder).map((file) => [file.stem, file.ref]));
const portraits = byStem('portraits');
const places = placeNames(FLOORS);
const creatureFiles = modelFiles(found.creatureModels);
const roomFiles = modelFiles(found.roomModels);
const otherFiles = modelFiles(found.otherModels);
const made = madeEntries().map((one) => ({ ...one, thumb: one.icon ? byStem('icons')[one.icon] ?? null : null }));

const lists = new Map(CATEGORIES.map(({ id }) => [id, []]));
lists.set('creatures', creatureEntries(creatureFiles, { keys: creatureKeys(found.sources.monsterModels), residents: RESIDENTS, portraits }));
lists.set('rooms', roomEntries([...roomFiles, ...otherFiles], found.layouts, { special: SPECIAL_ROOMS, depths: DEPTHS, places }));
lists.set('items', made.filter((entry) => entry.cat === 'items'));
lists.set('furniture', made.filter((entry) => entry.cat === 'furniture'));
lists.set('pictures', [...pictureEntries(found.pictures, { residents: RESIDENTS, items: ITEM_NAMES, hats: HATS, shop: SHOP_ITEMS }), ...drawnPictures()]);
lists.set('sounds', soundEntries({
  Engine: SoundEngine,
  modules: [
    ['The house', hotelSounds], ['Small residents and the night', smallSounds], ['Who comes through the halls', coverSounds], ['The Drizzle', drizzleSounds],
    ['The Wake-Up Call', wakeupSounds], ['The Night Auditor', auditorSounds], ['The Runner', runnerSounds], ['Lobbies and the switchboard', lobbySounds],
    ['Shushing and falling', monsterSoundMethods], ['Leaks and drops', roomSoundMethods], ['The storm', weatherSounds],
  ],
  audio: found.sources.audio, ROOM_SOUNDS, CALL_SOUNDS, FLOORS: FOOTSTEP_FLOORS,
  residents: RESIDENTS, items: ITEM_NAMES, special: SPECIAL_ROOMS, depths: DEPTHS, places, voicePanel: found.voicePanel,
}));
lists.set('data', dataEntries(RESIDENTS, BADGES, portraits));

// ------------------------------------------------------------------ the pieces of the kits, from the front part of each file
const kits = [...roomFiles, ...otherFiles, ...creatureFiles.filter((file) => file.stem === 'hats')];
const heads = new Map();
let kitsRead = 0;

function shelve() {
  const pieces = pieceEntries(kits, heads, {
    items: ITEM_NAMES, wares: WARES, hats: HATS, loot: drawerPieces(found.sources.drawers), icons: byStem('icons'), hatIcons: byStem('icons/hats'),
    special: SPECIAL_ROOMS, depths: DEPTHS, places,
  });
  for (const cat of ['items', 'furniture', 'hats']) lists.set(cat, [...pieces[cat], ...made.filter((entry) => entry.cat === cat)]);
  if (kitsRead >= kits.length) { // only now is it known which pictures have no model
    for (const [cat, folder] of [['items', 'icons'], ['hats', 'icons/hats']]) lists.set(cat, [...lists.get(cat), ...pictureOnly(lists.get('pictures'), folder, cat, lists.get(cat))]);
  }
  renderTabs();
  if (!state.query && !['items', 'furniture', 'hats'].includes(state.category)) return;
  const scroll = byId('list').scrollTop; // somebody may be reading it already
  renderList({ atOnce: scroll > 0 });
  byId('list').scrollTop = scroll;
}

async function readKits() {
  let next = 0;
  const reader = async () => {
    while (next < kits.length) {
      const file = kits[next++];
      try { heads.set(file.path, await headOf(file.ref)); } catch (error) { console.warn(`${file.file}:`, error); }
      kitsRead += 1;
      if (kitsRead % 16 === 0) shelve();
    }
  };
  await Promise.all(Array.from({ length: 4 }, reader));
  shelve();
}

/** A shelf that is filled from inside the kits cannot be counted until they are read. */
const unread = (category) => ['items', 'furniture', 'hats'].includes(category) && kitsRead < kits.length;

const entryOf = (id) => { for (const list of lists.values()) { const one = list.find((entry) => entry.id === id); if (one) return one; } return null; };

// ------------------------------------------------------------------ what is on the screen
const state = { category: 'creatures', query: '', only: null, selected: null }; // only: of what a search finds, one shelf alone
let entry = null; // what was chosen last
let viewer = null;
let view = null; // of a model: { show: 'all' | 'room' | a piece | 'node', clip, node, left, missing }
let picture = null; // { entry, layers, layer, tiled, actual }
let loaded = null; // { ref, model }: the one model that is kept
const plans = new Map(); // floor plans that have been read: key of the layout → its text
let token = 0; // only the latest choice may still change the stage

const desk = new SoundDesk(SoundEngine, () => renderPlaying());
try {
  viewer = new Viewer(byId('stage'));
  viewer.onTime = renderTime;
  viewer.onState = () => renderPlayButton();
  viewer.show(false);
} catch (error) {
  console.error(error);
}

// ------------------------------------------------------------------ the list
/** What the list shows: the groups of one category, or everything that the search finds, one group for each category. */
function shelves() {
  if (state.query) return CATEGORIES.filter(({ id }) => !state.only || id === state.only).map((cat) => ({ title: cat.name, entries: lists.get(cat.id).filter((one) => matches(one, state.query)) }));
  const groups = new Map();
  for (const one of lists.get(state.category)) (groups.get(one.group) ?? groups.set(one.group, []).get(one.group)).push(one);
  return [...groups].map(([title, entries]) => ({ title, entries }));
}

function openShelf(category) {
  state.category = category;
  byId('search').value = '';
  search('');
}

/** While something is searched for, a tab narrows what was found to its shelf; a second press takes that back. */
function search(query, only = null) {
  state.query = query;
  state.only = only;
  renderTabs();
  renderList();
  byId('list').scrollTop = 0;
}

function renderTabs() {
  byId('tabs').replaceChildren(...CATEGORIES.map((cat) => {
    const list = lists.get(cat.id);
    const count = state.query ? list.filter((one) => matches(one, state.query)).length : list.length;
    return el('button', {
      type: 'button', class: 'tab', role: 'tab', 'aria-selected': String(cat.id === (state.query ? state.only : state.category)),
      onclick: () => (state.query ? search(state.query, state.only === cat.id ? null : cat.id) : openShelf(cat.id)),
    }, cat.name, el('i', {}, unread(cat.id) ? '…' : String(count)));
  }));
}

/** The small second line of a row. Among what a search finds, a sound or a page also says which shelf it stands on. */
const lineOf = (one) => (state.query && ['sound', 'data', 'drawn'].includes(one.kind) && one.group !== one.sub ? [one.group, one.sub].filter(Boolean).join(' · ') : one.sub);

function rowOf(one) {
  const classes = ['row', one.id === state.selected ? 'on' : '', one.id === desk.current?.entry.id ? 'sounding' : ''];
  const line = lineOf(one);
  return el('button', { type: 'button', class: classes.filter(Boolean).join(' '), 'data-id': one.id },
    thumbOf(one), el('span', { class: 'label' }, el('b', {}, one.name), line ? el('small', {}, line) : null));
}

/** So many rows of what a search finds are drawn; a category is always shown whole. */
const MOST_FOUND = 400;
/** A long shelf is filled a part at a time, so that it is there at once even on a slow computer. */
const AT_ONCE = 120;
let filling = 0; // only the newest list may still grow
let growing = false; // rows of it are still to come

function renderList({ atOnce = false } = {}) {
  const box = byId('list');
  const mine = ++filling;
  const rows = []; // [the section it belongs to, the entry]
  let total = 0;
  for (const { title, entries } of shelves()) {
    const shown = state.query ? entries.slice(0, Math.max(0, MOST_FOUND - rows.length)) : entries;
    if (shown.length) {
      const section = el('section', { class: 'group' }, el('h3', {}, title, el('small', {}, String(entries.length))));
      for (const one of shown) rows.push([section, one]);
    }
    total += entries.length;
  }
  const after = [];
  if (!total) after.push(el('p', { class: 'empty' }, state.query ? 'Nothing is called that.' : 'Nothing here yet.'));
  if (state.query && total > MOST_FOUND) after.push(el('p', { class: 'empty' }, `And ${total - MOST_FOUND} more. Type more to narrow it down, or open a category.`));
  const add = (from, to) => {
    for (const [section, one] of rows.slice(from, to)) {
      if (!section.isConnected) box.append(section);
      section.append(rowOf(one));
    }
    growing = to < rows.length;
    if (!growing) box.append(...after);
  };
  box.replaceChildren();
  const chosen = rows.findIndex(([, one]) => one.id === state.selected);
  const first = atOnce ? rows.length : Math.max(AT_ONCE, chosen + 30); // what is chosen must be there to be brought into view
  add(0, first);
  const more = (from) => setTimeout(() => {
    if (mine !== filling) return;
    add(from, from + AT_ONCE * 2);
    if (from + AT_ONCE * 2 < rows.length) more(from + AT_ONCE * 2);
  });
  if (first < rows.length) more(first);
  const reading = kitsRead < kits.length && (state.query || ['items', 'furniture', 'hats'].includes(state.category));
  byId('count').replaceChildren(`${total} ${state.query ? 'found' : total === 1 ? 'entry' : 'entries'}${state.only ? ` under ${CATEGORIES.find(({ id }) => id === state.only).name}` : ''}${reading ? ` · reading the kits ${kitsRead}/${kits.length}` : ''}`,
    ...(state.only ? [' · ', el('button', { type: 'button', class: 'link', onclick: () => search(state.query) }, 'all that was found')] : []));
}

/** Dark ink on nothing, such as the signs, would vanish on the dark squares: such a picture gets light ones. */
function wantsLight(canvas) {
  const small = document.createElement('canvas');
  small.width = Math.min(96, canvas.width);
  small.height = Math.min(96, canvas.height);
  const pen = small.getContext('2d', { willReadFrequently: true });
  pen.drawImage(canvas, 0, 0, small.width, small.height);
  const { data } = pen.getImageData(0, 0, small.width, small.height);
  let clear = 0;
  let ink = 0;
  let bright = 0;
  for (let i = 0; i < data.length; i += 4) {
    if (data[i + 3] < 26) { clear += 1; continue; }
    ink += data[i + 3];
    bright += (data[i + 3] * (0.21 * data[i] + 0.72 * data[i + 1] + 0.07 * data[i + 2])) / 255;
  }
  return clear > data.length / 20 && ink > 0 && bright / ink < 0.3;
}

/** Marks what is chosen and brings its row into the list's view (only the list scrolls). */
function mark() {
  const list = byId('list');
  for (const row of list.querySelectorAll('.row')) row.classList.toggle('on', row.dataset.id === state.selected);
  const chosen = list.querySelector('.row.on');
  if (!chosen) return;
  const down = chosen.getBoundingClientRect().top - list.getBoundingClientRect().top;
  if (down < 26 || down + chosen.offsetHeight > list.clientHeight) list.scrollTop += down - list.clientHeight / 2;
}

/** The layouts of rmodel.html in which the whole page scrolls: a phone held upright, or sideways. */
const PAGE_SCROLLS = '(max-width: 700px), (max-height: 500px) and (min-width: 701px) and (pointer: coarse)';

byId('list').addEventListener('click', (event) => {
  const row = event.target.closest('.row');
  const one = row && entryOf(row.dataset.id);
  if (!one) return;
  select(one);
  if (matchMedia(PAGE_SCROLLS).matches) byId('stagecol').scrollIntoView({ block: 'start' }); // on a phone the view may be out of sight
});

let typing = null;
byId('search').addEventListener('input', (event) => {
  clearTimeout(typing);
  typing = setTimeout(() => search(event.target.value.trim()), 120);
});

// ------------------------------------------------------------------ choosing
function stageShows(kind) {
  dropPicture();
  viewer?.show(kind === 'model');
  byId('stage').dataset.shows = kind;
  for (const name of ['welcome', 'picture', 'sound', 'page']) byId(name).hidden = name !== kind;
  byId('tools-model').hidden = kind !== 'model';
  byId('tools-picture').hidden = kind !== 'picture';
  byId('transport').hidden = true;
  note('');
}
const note = (text) => { byId('note').textContent = text; byId('note').hidden = !text; };
const busy = (text) => { byId('busy').textContent = text; byId('busy').hidden = !text; };

function select(one, { sounding = true } = {}) {
  token += 1;
  entry = one;
  state.selected = one.id;
  if (!state.query && state.category !== one.cat) { // chosen from somewhere else than the list
    state.category = one.cat;
    renderTabs();
    renderList();
  } else if (growing && !byId('list').querySelector(`.row[data-id="${CSS.escape(one.id)}"]`)) renderList({ atOnce: true }); // its row is not there yet
  mark();
  history.replaceState(null, '', `#${one.id}`);
  busy('');
  if (one.kind === 'sound') showSound(one, sounding);
  else if (one.kind === 'picture' || one.kind === 'drawn') showPicture(one, token);
  else if (one.kind === 'data') showPage(one);
  else showModel(one, token);
}

// ------------------------------------------------------------------ models
/** The clip a model is shown with first: how it is when nothing happens to it, not how it is sent away. */
const FIRST_CLIPS = ['idle', 'wait', 'hang', 'walk', 'glide', 'tick', 'prowl', 'march', 'crawl', 'roll', 'run', 'pose_1'];

/** What the pieces of one file are called on the shelves, for the “Show” list. */
function pieceNames(path) {
  const names = new Map();
  for (const cat of ['items', 'furniture', 'hats']) for (const one of lists.get(cat)) if (one.path === path && !names.has(one.piece)) names.set(one.piece, one.name);
  return names;
}

async function showModel(one, mine) {
  stageShows('model');
  if (!viewer) { note('This browser cannot draw in 3D (WebGL is off). Sounds, pictures and data still work.'); renderInfo(); return; }
  busy('Opening…');
  try {
    if (one.layout && !plans.has(one.layout)) plans.set(one.layout, await found.layouts[one.layout]());
    if (mine !== token) return;
    let model;
    if (one.kind === 'made') model = viewer.wrap(one.build(), one.name);
    else if (loaded?.ref === one.ref && viewer.model === loaded.model) model = loaded.model;
    else {
      model = await viewer.read(await bytesOf(one.ref), one);
      if (mine !== token) { viewer.discard(model); return; }
      loaded = { ref: one.ref, model };
    }
    viewer.set(model);
    if (one.kind === 'made') loaded = null; // the file that was kept is gone from the stage
    const show = one.kind === 'room' && one.layout ? 'room' : one.kind === 'piece' ? one.piece : 'all';
    present(show);
    const clips = model.clips.map((clip) => clip.name);
    if (clips.length) {
      playClip(FIRST_CLIPS.find((name) => clips.includes(name)) ?? clips[0]);
      if (show === 'all') viewer.frameClip(); // room for the whole of its movement
    }
  } catch (error) {
    if (mine !== token) return;
    console.error(error);
    viewer.clear();
    loaded = null;
    note(`This could not be opened: ${error.message}`);
    renderInfo();
  } finally {
    if (mine === token) busy('');
  }
}

/** Shows the whole file ('all'), the room of its floor plan ('room') or one piece by its name. */
function present(show) {
  const { model } = viewer;
  view = { show, clip: view?.clip ?? null, node: null, left: [], missing: [] };
  note('');
  viewer.rest();
  if (show === 'room') view.missing = viewer.assemble(JSON.parse(plans.get(entry.layout)));
  else if (show === 'all') view.left = viewer.whole();
  else viewer.piece(show);
  view.clip = null;
  const names = entry.path ? pieceNames(entry.path) : new Map();
  if (view.left.length) note(`Left out here because it is far bigger than the rest: ${view.left.map((name) => names.get(name) ?? name).join(', ')}. Choose it under “Show”.`);
  if (view.missing.length) note(`The floor plan also asks for what the game draws by code: ${view.missing.join(', ')}.`);
  const called = model.roots.map(({ name }) => names.get(name) ?? name);
  const pieces = model.roots.map(({ name }, i) => [name, called.indexOf(called[i]) === called.lastIndexOf(called[i]) ? called[i] : `${called[i]} (${name})`]);
  const options = [
    ...(entry.layout ? [['room', 'The room as built']] : []),
    ...(model.roots.length > 1 ? [['all', `All ${model.roots.length} pieces`], ...pieces] : [['all', 'Everything']]),
  ];
  byId('show').replaceChildren(...options.map(([value, text]) => el('option', { value }, text)));
  byId('show').value = show;
  for (const part of byId('tools-model').querySelectorAll('.room-only')) part.hidden = show !== 'room';
  renderTransport();
  renderInfo();
}

function playClip(name) {
  viewer.playClip(name);
  view.clip = name;
  renderTransport();
  renderInfo();
}

function renderTransport() {
  const clips = viewer.model?.clips ?? [];
  byId('transport').hidden = !clips.length || view.show === 'room';
  byId('clips').replaceChildren(...clips.map((clip) => el('button', { type: 'button', class: clip.name === view.clip ? 'chip on' : 'chip', onclick: () => playClip(clip.name) }, clip.name)));
  renderPlayButton();
  renderTime();
}

function renderPlayButton() {
  byId('play').textContent = viewer?.playing ? 'Pause' : 'Play';
}

function renderTime() {
  const action = viewer?.action;
  const length = action?.getClip().duration ?? 0;
  const at = action?.time ?? 0;
  byId('scrub').value = length ? String(at / length) : '0';
  byId('time').textContent = `${at.toFixed(2)} / ${length.toFixed(2)} s`;
}

/** A path may break after any of its slashes, not in the middle of a name. */
const breakable = (text) => String(text).split('/').flatMap((part, i) => (i ? ['/', el('wbr'), part] : [part]));
const fact = (name, value) => (value === null || value === undefined || value === '' ? null : [el('dt', {}, name), el('dd', {}, String(value))]);
/** A long value, such as a path, has the whole width to itself. */
const where = (name, path) => (path ? [el('dt', { class: 'long' }, name), el('dd', { class: 'long' }, ...breakable(path))] : null);
const action = (text, onclick, settings = {}) => el('button', { type: 'button', class: 'plate', onclick, ...settings }, text);

function renderInfo() {
  const box = byId('info');
  if (!entry) { box.replaceChildren(); return; }
  if (entry.kind === 'sound' || entry.kind === 'picture' || entry.kind === 'drawn' || entry.kind === 'data') return;
  const model = viewer?.model;
  const stats = model ? viewer.stats() : null;
  const nodes = model ? viewer.nodes().filter(({ root }) => view.show === 'all' || view.show === 'room' || view.show === 'node' || root === view.show) : [];
  const made = entry.kind === 'made';
  const piece = entry.kind === 'piece';
  const plan = plans.get(entry.layout) ?? null;
  box.replaceChildren(...[
    el('h2', {}, entry.name),
    el('p', { class: 'where' }, entry.group),
    entry.hat ? el('p', {}, entry.hat.text) : null,
    entry.note ? el('p', { class: 'warn' }, entry.note) : null,
    entry.resident ? action('Read the guest register page', () => select(entryOf(`data/${entry.resident}`))) : null,
    el('dl', {},
      where(made ? 'Made by' : 'File', made ? `src/${entry.sub}` : entry.path),
      fact('Piece', piece ? entry.piece : null),
      fact('File size', model?.bytes ? kilobytes(model.bytes.byteLength) : null),
      fact('Floor plan', plan ? `${entry.stem}-layout.json, ${kilobytes(new Blob([plan]).size)}` : null),
      fact('Triangles', stats ? stats.triangles.toLocaleString('en-US') : null),
      fact('Meshes', stats?.meshes),
      fact('Materials', stats?.materials.length),
      fact('Pieces in file', model && !made ? model.roots.length : null),
      fact('Nodes', nodes.length || null),
      fact('Clips', model?.clips.length || null)),
    el('div', { class: 'actions' },
      made ? null : action(`Save a copy of ${entry.file}`, () => save(entry.file, new Blob([model.bytes], { type: 'model/gltf-binary' })), { disabled: !model?.bytes }),
      plan ? action('Save the floor plan', () => save(`${entry.stem}-layout.json`, new Blob([plan], { type: 'application/json' }))) : null,
      action('Screenshot', screenshot, { disabled: !model })),
    stats?.materials.length ? el('h3', {}, 'Materials') : null,
    stats?.materials.length ? el('ul', { class: 'materials' }, ...stats.materials.map(({ name, color, glows }) => el('li', {},
      el('span', { class: glows ? 'swatch glows' : 'swatch', style: color ? `--c: ${color}` : null }), name))) : null,
    model?.clips.length ? el('h3', {}, 'Animations') : null,
    model?.clips.length ? el('ul', { class: 'clips' }, ...model.clips.map((clip) => el('li', {}, el('button', { type: 'button', class: clip.name === view.clip ? 'link on' : 'link', onclick: () => { if (view.show === 'room') present('all'); playClip(clip.name); } }, clip.name), ` ${clip.duration.toFixed(2)} s`))) : null,
    nodes.length ? el('h3', {}, 'Nodes') : null,
    view?.show === 'node' ? action('Show everything again', showAll) : null,
    nodes.length ? el('ul', { class: 'nodes' }, ...nodes.map((node) => el('li', { style: `padding-left: ${node.depth * 12}px` },
      el('button', { type: 'button', class: view.node === node.object ? 'link on' : 'link', onclick: () => showNode(node) }, node.name)))) : null,
  ].filter(Boolean));
}

/** Back from one node to all of it, and moving again if it was. */
function showAll() {
  const { clip } = view;
  present(entry.kind === 'piece' ? entry.piece : entry.layout ? 'room' : 'all');
  if (clip && view.show === 'all') { playClip(clip); viewer.frameClip(); }
}

function showNode({ object }) {
  note('');
  viewer.node(object);
  view = { ...view, show: 'node', node: object };
  byId('transport').hidden = !viewer.model.clips.length;
  const scroll = byId('info').scrollTop;
  renderInfo();
  byId('info').scrollTop = scroll;
}

async function screenshot() {
  save(`rmodel-${slug(entry.name)}.png`, await viewer.snapshot());
}

byId('reset').addEventListener('click', () => {
  if (viewer?.action && view.show === 'all') viewer.frameClip(); // another clip may move farther than the first one
  else viewer?.reset();
});
byId('wire').addEventListener('change', (event) => viewer?.setWireframe(event.target.checked));
byId('grid').addEventListener('change', (event) => viewer?.setGrid(event.target.checked));
byId('shade').addEventListener('input', (event) => viewer?.setShade(Number(event.target.value)));
byId('show').addEventListener('change', (event) => present(event.target.value));
byId('ceiling').addEventListener('change', (event) => { viewer?.setCeiling(event.target.checked); renderInfo(); });
byId('moving').addEventListener('change', (event) => { if (viewer) viewer.moving = event.target.checked; });
byId('play').addEventListener('click', () => { if (!viewer.action && view.clip) viewer.playClip(view.clip); else viewer.toggle(); renderPlayButton(); });
byId('scrub').addEventListener('input', (event) => {
  if (!viewer.action && view.clip) viewer.playClip(view.clip);
  if (!viewer.action) return;
  viewer.scrub(Number(event.target.value) * viewer.action.getClip().duration);
  renderPlayButton();
  renderTime();
});
byId('speed').addEventListener('change', (event) => { if (viewer) viewer.speed = Number(event.target.value); });
byId('loop').addEventListener('change', (event) => viewer?.setLoop(event.target.checked));
byId('rest').addEventListener('click', () => { viewer.rest(); view.clip = null; renderTransport(); renderInfo(); });

// ------------------------------------------------------------------ pictures
function loadImage(url) {
  return new Promise((done, failed) => {
    const image = new Image();
    image.onload = () => done(image);
    image.onerror = () => failed(new Error('The picture could not be read.'));
    image.src = url;
  });
}

/** A canvas gives its memory back at once when it has no size; a school computer has little to spare. */
function dropPicture() {
  for (const canvas of [...(picture?.layers ?? []).map((layer) => layer.canvas), ...byId('frame').children]) canvas.width = canvas.height = 0;
  picture = null;
  byId('frame').replaceChildren();
}

async function showPicture(one, mine) {
  stageShows('picture');
  byId('layer').replaceChildren();
  try {
    let layers;
    let bytes = null;
    if (one.kind === 'drawn') {
      busy('Drawing…');
      await new Promise((done) => setTimeout(done, 20)); // let the word be seen before the work starts
      if (mine !== token) return;
      layers = one.draw();
      if (!layers.length) throw new Error('Nothing was drawn.');
    } else {
      const image = await loadImage(one.url);
      const canvas = document.createElement('canvas');
      canvas.width = image.naturalWidth || 256;
      canvas.height = image.naturalHeight || 256;
      canvas.getContext('2d').drawImage(image, 0, 0, canvas.width, canvas.height);
      layers = [{ label: 'Colour', canvas }];
      bytes = (await (await fetch(one.url)).blob()).size;
    }
    if (mine !== token) return;
    picture = { entry: one, layers, layer: 0, tiled: false, actual: false, bytes };
    byId('layer').replaceChildren(...layers.map(({ label }, i) => el('option', { value: String(i) }, label)));
    byId('layer').parentElement.hidden = layers.length < 2;
    byId('tile').checked = false;
    byId('light').checked = wantsLight(layers[0].canvas);
    paintPicture();
  } catch (error) {
    if (mine !== token) return;
    console.error(error);
    note(`This picture could not be shown: ${error.message}`);
  } finally {
    if (mine === token) { busy(''); renderPictureInfo(one); }
  }
}

function paintPicture() {
  const { layers, layer, tiled, actual } = picture;
  const { canvas, repeats } = layers[layer];
  byId('tile').parentElement.hidden = !repeats;
  const times = tiled && repeats ? 3 : 1;
  const shown = document.createElement('canvas');
  shown.width = canvas.width * times;
  shown.height = canvas.height * times;
  const pen = shown.getContext('2d');
  for (let x = 0; x < times; x++) for (let y = 0; y < times; y++) pen.drawImage(canvas, x * canvas.width, y * canvas.height);
  shown.className = actual ? 'actual' : canvas.width <= 128 && canvas.height <= 128 ? 'fit small' : 'fit';
  shown.setAttribute('role', 'img');
  shown.setAttribute('aria-label', picture.entry.name);
  for (const old of byId('frame').children) old.width = old.height = 0;
  byId('frame').replaceChildren(shown);
  byId('frame').classList.toggle('light', byId('light').checked);
  byId('fit').textContent = actual ? 'Fit to the view' : 'Actual size';
}

function renderPictureInfo(one) {
  const { layers, layer, bytes } = picture ?? { layers: [], layer: 0 };
  const shown = layers[layer]?.canvas;
  const drawn = one.kind === 'drawn';
  byId('info').replaceChildren(...[
    el('h2', {}, one.name),
    el('p', { class: 'where' }, one.group),
    drawn ? el('p', {}, 'Drawn by the game’s code; there is no picture file.') : null,
    el('dl', {},
      where(drawn ? 'Drawn by' : 'File', drawn ? `src/${one.sub}` : one.path),
      fact('File size', bytes ? kilobytes(bytes) : null),
      fact('Dimensions', shown ? `${shown.width} × ${shown.height}` : null),
      fact('Layers', layers.length > 1 ? layers.map(({ label }) => label).join(', ') : null)),
    el('div', { class: 'actions' },
      action(drawn ? 'Save a copy (PNG)' : `Save a copy of ${one.sub}`, savePicture, { disabled: !shown }),
      action('Screenshot', () => byId('frame').firstElementChild.toBlob((blob) => save(`rmodel-${slug(one.name)}.png`, blob)), { disabled: !shown })),
  ].filter(Boolean));
}

async function savePicture() {
  const { entry: one, layers, layer } = picture;
  if (one.kind === 'picture') save(one.sub, await (await fetch(one.url)).blob());
  else layers[layer].canvas.toBlob((blob) => save(`${slug(one.name)}${layers.length > 1 ? `-${slug(layers[layer].label)}` : ''}.png`, blob));
}

byId('fit').addEventListener('click', () => { if (picture) { picture.actual = !picture.actual; paintPicture(); } });
byId('tile').addEventListener('change', (event) => { if (picture) { picture.tiled = event.target.checked; paintPicture(); } });
byId('layer').addEventListener('change', (event) => {
  if (!picture) return;
  picture.layer = Number(event.target.value);
  byId('light').checked = wantsLight(picture.layers[picture.layer].canvas);
  paintPicture();
  renderPictureInfo(picture.entry);
});
byId('light').addEventListener('change', () => { if (picture) paintPicture(); });

// ------------------------------------------------------------------ sounds
let chosenSound = null;
const options = new Map(); // entry id → { key: value }

function optionsOf(one) {
  if (!options.has(one.id)) options.set(one.id, Object.fromEntries((one.options ?? []).map(({ key, value }) => [key, value])));
  return options.get(one.id);
}

let waving = 0; // the one loop that draws the line

function play(one) {
  if (!desk.play(one, optionsOf(one))) note('This sound could not be played.');
  else note('');
  cancelAnimationFrame(waving);
  waving = requestAnimationFrame(wave);
}

function showSound(one, sounding) {
  stageShows('sound');
  chosenSound = one;
  byId('sound-name').textContent = one.name;
  byId('sound-about').textContent = one.about;
  const values = optionsOf(one);
  byId('sound-options').replaceChildren(...(one.options ?? []).map(({ key, label, min, max }) => el('label', { class: 'slide' }, label,
    el('input', { type: 'range', min: String(min), max: String(max), step: '0.01', value: String(values[key]), oninput: (event) => { values[key] = Number(event.target.value); } }))));
  byId('info').replaceChildren(
    el('h2', {}, one.name),
    el('p', { class: 'where' }, one.group),
    el('p', {}, one.loop ? 'Goes on until you stop it.' : 'Plays once.'),
    el('dl', {}, fact('Call', one.sub), fact('Kind', 'Made by code while it plays; there is no sound file.')),
  );
  if (sounding) play(one);
}

function renderPlaying() {
  const playing = desk.current?.entry;
  byId('now').hidden = !playing;
  byId('now-name').textContent = playing?.name ?? '';
  byId('sound').classList.toggle('playing', Boolean(playing) && playing === chosenSound);
  for (const row of byId('list').querySelectorAll('.row')) row.classList.toggle('sounding', row.dataset.id === playing?.id);
}

/** The line that shows what is heard. */
function wave() {
  const canvas = byId('wave');
  const pen = canvas.getContext('2d');
  const { width, height } = canvas;
  pen.clearRect(0, 0, width, height);
  pen.strokeStyle = '#f0d493';
  pen.lineWidth = 2;
  pen.beginPath();
  if (desk.meter) {
    desk.meter.getFloatTimeDomainData(desk.samples);
    const peak = desk.samples.reduce((most, value) => Math.max(most, Math.abs(value)), 0.08); // quiet sounds are drawn larger
    desk.samples.forEach((value, i) => {
      const x = (i / (desk.samples.length - 1)) * width;
      const y = height / 2 - (value / peak) * height * 0.45;
      if (i) pen.lineTo(x, y); else pen.moveTo(x, y);
    });
  }
  pen.stroke();
  if (desk.current && !byId('sound').hidden) waving = requestAnimationFrame(wave);
}

byId('sound-play').addEventListener('click', () => chosenSound && play(chosenSound));
byId('sound-stop').addEventListener('click', () => desk.stop());
byId('now-stop').addEventListener('click', () => desk.stop());
byId('volume').addEventListener('input', (event) => desk.setVolume(Number(event.target.value)));

// ------------------------------------------------------------------ the guest register
function showPage(one) {
  stageShows('page');
  const sheet = byId('sheet');
  if (one.badges) {
    sheet.replaceChildren(el('h2', {}, 'Badges'), el('p', { class: 'where' }, 'What can be earned, at the end of the book.'),
      el('ul', { class: 'badges' }, ...one.badges.map((badge) => el('li', {}, el('b', {}, badge.name), el('span', {}, badge.text), badge.retired ? el('small', {}, 'No longer to be earned.') : null))));
  } else {
    const { resident } = one;
    const door = typeof resident.from === 'number' ? `Door ${String(resident.from).padStart(3, '0')}` : `Door ${resident.from}`;
    sheet.replaceChildren(
      one.thumb ? el('img', { class: 'portrait', src: one.thumb, alt: `Portrait of ${resident.name}` }) : el('div', { class: 'portrait none' }, 'No portrait yet'),
      el('h2', {}, resident.name),
      el('p', { class: 'where' }, `From ${door} · ${resident.room} · ${one.group}`),
      el('p', {}, resident.about),
      el('h4', {}, 'How to get past'),
      el('p', {}, resident.survive),
    );
  }
  const models = one.resident ? lists.get('creatures').filter((creature) => creature.resident === one.resident.id) : [];
  byId('info').replaceChildren(...[
    el('h2', {}, one.name),
    el('p', { class: 'where' }, one.group),
    el('dl', {}, where('File', one.path), fact('Key', one.resident?.id)),
    el('div', { class: 'actions' },
      ...models.map((creature) => action(`Show ${creature.file}`, () => select(creature))),
      action('Save a copy (JSON)', () => save(`${one.badges ? 'badges' : one.resident.id}.json`, new Blob([JSON.stringify(one.badges ?? one.resident, null, 2)], { type: 'application/json' })))),
  ].filter(Boolean));
}

// ------------------------------------------------------------------ keys
document.addEventListener('keydown', (event) => {
  const target = event.target instanceof Element ? event.target : document.body;
  if (event.ctrlKey || event.metaKey || event.altKey) return; // the browser's own keys
  const typingThere = target.closest('input[type="search"], input[type="text"], select, textarea');
  if (event.key === 'Escape') {
    if (state.query) { byId('search').value = ''; search(''); } else desk.stop();
    return;
  }
  if (typingThere) return;
  if (event.key === '/') { event.preventDefault(); byId('search').focus(); return; }
  if ((event.key === 'ArrowDown' || event.key === 'ArrowUp') && !target.closest('input, #info, #page, #frame')) { // those scroll or slide by themselves
    const rows = [...byId('list').querySelectorAll('.row')];
    if (!rows.length) return;
    event.preventDefault();
    const at = rows.findIndex((row) => row.dataset.id === state.selected);
    const next = rows[Math.max(0, Math.min(rows.length - 1, at < 0 ? 0 : at + (event.key === 'ArrowDown' ? 1 : -1)))];
    next.focus({ preventScroll: true });
    next.scrollIntoView({ block: 'nearest' });
    select(entryOf(next.dataset.id));
    return;
  }
  if (target.closest('button:not(.row), input') && event.key === ' ') return; // the button does its own
  if (event.key === ' ') {
    event.preventDefault();
    if (entry?.kind === 'sound') { if (desk.current) desk.stop(); else play(entry); }
    else if (!byId('transport').hidden) byId('play').click();
  } else if (event.key === 'r') byId('reset').click();
  else if (event.key === 'w' || event.key === 'g') byId(event.key === 'w' ? 'wire' : 'grid').click();
});

// ------------------------------------------------------------------ the start
function welcome() {
  stageShows('welcome');
  const count = (id) => (unread(id) ? '…' : String(lists.get(id).length));
  byId('tally').replaceChildren(...CATEGORIES.map(({ id, name }) => el('li', {}, el('button', { type: 'button', onclick: () => openShelf(id) }, el('b', {}, count(id)), name.toLowerCase()))));
  byId('info').replaceChildren(el('h2', {}, 'The cabinet'), el('p', {}, 'Choose something from the list, or search. New files of the game show up here by themselves.'),
    el('h3', {}, 'Looking'), el('dl', {}, fact('Turn', 'drag'), fact('Closer', 'scroll or pinch'), fact('Move', 'right drag, or two fingers')),
    el('h3', {}, 'Keys'), el('dl', {}, fact('/', 'search'), fact('↑ ↓', 'the one above, the one below'), fact('Space', 'play or stop'), fact('R', 'reset the view'), fact('W', 'wireframe'), fact('G', 'floor grid'), fact('Esc', 'stop, or clear the search')));
}

/** The entry that the address asks for, after its '#'. A garbled one asks for nothing. */
const fromAddress = () => { try { return decodeURIComponent(location.hash.slice(1)); } catch { return ''; } };

addEventListener('hashchange', () => { // a link to one entry, followed while the page is open
  const one = entryOf(fromAddress());
  if (one && one.id !== state.selected) select(one, { sounding: false });
});

const wanted = fromAddress();
if (wanted) state.category = wanted.split('/')[0];
if (!CATEGORIES.some(({ id }) => id === state.category)) state.category = 'creatures';
renderTabs();
renderList();
welcome();
readKits().then(() => {
  const one = wanted && !entry ? entryOf(wanted) : null;
  if (one) select(one, { sounding: false }); // the page was opened, or loaded again, on one entry; a sound waits for a click
  else if (!entry) welcome();
});

// Let the checks look inside (scripts and tests only read it).
window.rmodel = { lists, select: (id) => { const one = entryOf(id); if (one) select(one); return Boolean(one); }, get viewer() { return viewer; }, desk, canvasesOf, ready: () => kitsRead >= kits.length };
