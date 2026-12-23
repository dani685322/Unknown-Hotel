// The wings of the hotel: every stretch of rooms has its own wallpaper, carpet and light. Pure, so it can be tested.
import { createSeededRng } from './legacyRoomGeneration.js';
import { floorRecord } from './floors.js';

/**
 * paper: ground, stripe or second tone, motif, and the fine line in gold or silver. carpet: ground, pattern, motif.
 * lamp: the light of chandeliers. sky: what little light comes from nowhere (ceiling side, floor side). fog: the dark at the end of the hall.
 */
export const WINGS = {
  crimson: {
    name: 'The Crimson Wing', pattern: 'diamond',
    paper: ['#3d1a17', '#5a2a22', '#8a4a35', '#c29a4e'], carpet: ['#471015', '#a87d32', '#c99c47'],
    lamp: 0xe89b48, glow: 0xffc66b, sky: [0x5a3a2a, 0x160c0a], fog: 0x0a0605,
  },
  emerald: {
    name: 'The Emerald Wing', pattern: 'leaf',
    paper: ['#12302a', '#1b463b', '#4f8f6c', '#c7b36a'], carpet: ['#0f2c26', '#24493a', '#6f7a43'],
    lamp: 0xd9b867, glow: 0xffdf95, sky: [0x3d5648, 0x0b1410], fog: 0x050a08,
  },
  midnight: {
    name: 'The Midnight Wing', pattern: 'keyhole',
    paper: ['#152038', '#1f2f50', '#7f93bd', '#c9d2e4'], carpet: ['#131b30', '#46547a', '#8c99b8'],
    lamp: 0xb9c4e6, glow: 0xdbe6ff, sky: [0x36425f, 0x0b0e18], fog: 0x04060c,
  },
  violet: {
    name: 'The Violet Wing', pattern: 'fan',
    paper: ['#2c1838', '#402452', '#9a6fae', '#d8b76c'], carpet: ['#26132f', '#452a54', '#87683d'],
    lamp: 0xdc9a86, glow: 0xffc8a8, sky: [0x4c3557, 0x120a16], fog: 0x08040a,
  },
  amber: {
    name: 'The Amber Wing', pattern: 'trellis',
    paper: ['#4c3517', '#644820', '#b98a45', '#f0d089'], carpet: ['#432610', '#8a6229', '#b98f47'],
    lamp: 0xffa94a, glow: 0xffd48a, sky: [0x66492a, 0x1a100a], fog: 0x0c0804,
  },
};

/**
 * The depths of the Cellars, from the top down. kit: the building parts from Blender. wall and ground: what is drawn behind and under them,
 * each with its main tone, its dark and its light one. The rest is as above.
 */
export const DEPTHS = {
  vaults: {
    name: 'The Vaults', kit: 'vault', wall: 'brick', tones: ['#5a3526', '#24140e', '#7d6a54'], ground: 'flags', soil: ['#4a4038', '#231d19', '#64574a'],
    lamp: 0xffb45a, glow: 0xffd08a, sky: [0x5a3c26, 0x150c08], fog: 0x0a0604,
  },
  works: {
    name: 'The Waterworks', kit: 'works', wall: 'glazed', tones: ['#1f3a30', '#0c1512', '#5f7f6c'], ground: 'slabs', soil: ['#27302e', '#111716', '#43504c'],
    lamp: 0xcfe8c0, glow: 0xe4ffd8, sky: [0x3a5044, 0x0a100e], fog: 0x040807,
  },
  mine: {
    name: 'The Diggings', kit: 'mine', wall: 'rock', tones: ['#3d3229', '#191410', '#6a5844'], ground: 'gravel', soil: ['#3a2f26', '#1d1712', '#5b4c3c'],
    lamp: 0xff9a45, glow: 0xffc080, sky: [0x4e3c2b, 0x120d09], fog: 0x080504,
  },
  luggage: {
    name: 'The Luggage Tunnels', kit: 'luggage', wall: 'brick', tones: ['#8d8576', '#3a342c', '#b9b09c'], ground: 'flags', soil: ['#4c463c', '#25211b', '#6d6454'],
    lamp: 0xffc47a, glow: 0xffdca8, sky: [0x5e5240, 0x17130e], fog: 0x0a0806,
  },
  drowned: {
    name: 'The Drowned Cellars', kit: 'vault', wall: 'brick', tones: ['#2f4440', '#121a18', '#6d8577'], ground: 'flags', soil: ['#2f3a38', '#141a19', '#4c5c57'],
    lamp: 0x9fe0cc, glow: 0xc8fff0, sky: [0x34504c, 0x08100f], fog: 0x03090a, flood: { y: 0.05, color: '#0d1f1e' }, // ankle-deep
  },
  deep: {
    name: 'The Deep', kit: 'mine', wall: 'rock', tones: ['#222a38', '#0c0f16', '#46607a'], ground: 'gravel', soil: ['#262b33', '#10131a', '#414c5a'],
    lamp: 0x7fc4ff, glow: 0xb8e2ff, sky: [0x2c3c56, 0x080b12], fog: 0x03050a,
  },
  engine: {
    name: 'The Engine Floor', kit: 'works', wall: 'glazed', tones: ['#46211a', '#180b08', '#8a5a40'], ground: 'slabs', soil: ['#33241f', '#160e0c', '#553c32'],
    lamp: 0xff8a50, glow: 0xffb890, sky: [0x5a3024, 0x140a08], fog: 0x0a0403,
  },
};
/** Colours and patterns of a wing or a depth. */
export const styleOf = (name) => WINGS[name] ?? DEPTHS[name];


/** Which wing each stretch belongs to. The lobby is always crimson, the others come in a different order in every run. */
export function wingOrder(seed) {
  const { stretches } = floorRecord(seed);
  if (stretches) return stretches.map(({ style }) => style);
  const rng = createSeededRng((seed ^ 0x77e11a5) >>> 0);
  const others = Object.keys(WINGS).slice(1);
  for (let i = others.length - 1; i > 0; i--) {
    const j = Math.floor(rng() * (i + 1));
    [others[i], others[j]] = [others[j], others[i]];
  }
  return ['crimson', ...others, 'crimson'];
}

export function wingOf(roomNum, seed) {
  const { stretches, starts } = floorRecord(seed);
  if (stretches) return (stretches.findLast(({ from }) => roomNum >= from) ?? stretches[0]).style;
  const stretch = starts.findLastIndex((start) => roomNum >= start);
  return wingOrder(seed)[Math.max(0, stretch)];
}

/** The name to show when a door leads into another wing, or null. */
export function newWing(roomNum, seed) {
  const { stretches, starts } = floorRecord(seed);
  if (stretches) return (roomNum > 0 && stretches.find(({ from }) => from === roomNum)?.name) || null;
  return roomNum > 0 && starts.includes(roomNum) ? styleOf(wingOf(roomNum, seed)).name : null;
}
