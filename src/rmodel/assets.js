// What the game is made of, as vite finds it: a new model, floor plan or picture is listed without anybody writing its name down.
// The one-file build (scripts/build-rmodel.mjs) puts the models into the page itself and hands out 'pack:' names instead of addresses.

export const creatureModels = import.meta.glob('../assets/creatures/*.glb', { query: '?url', import: 'default', eager: true });
export const roomModels = import.meta.glob('../assets/rooms/*.glb', { query: '?url', import: 'default', eager: true });
/** A model that is put anywhere else among the assets is listed too, so that none can be missed. */
export const otherModels = import.meta.glob(['../assets/**/*.glb', '!../assets/creatures/*.glb', '!../assets/rooms/*.glb'], { query: '?url', import: 'default', eager: true });
/** Floor plans as the text of their files, so that a saved copy is the file itself. Each is fetched when its room is chosen. */
export const layouts = import.meta.glob('../assets/rooms/*-layout.json', { query: '?raw', import: 'default' });
export const pictures = import.meta.glob('../assets/**/*.{webp,png,jpg,jpeg,gif,svg}', { query: '?url', import: 'default', eager: true });

// A few tables that the game keeps to itself are read from the text of its code.
const text = (found) => Object.values(found)[0] ?? '';
export const sources = {
  monsterModels: text(import.meta.glob('../entities/monsterModels.js', { query: '?raw', import: 'default', eager: true })), // which file is whose
  drawers: text(import.meta.glob('../core/closeUp.js', { query: '?raw', import: 'default', eager: true })), // what lies in them
  audio: import.meta.glob('../audio/*.js', { query: '?raw', import: 'default', eager: true }),
};

/** The call panel may not be there; its two notes are one of the game's sounds when it is. */
export const voicePanel = Object.values(import.meta.glob('../ui/VoicePanel.js', { eager: true }))[0]?.VoicePanel ?? null;
