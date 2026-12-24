// A few things of the game have no model file: their code builds them. They stand beside the others, built by that same code when chosen.
import * as THREE from 'three';
import * as halls from '../props/Props.js';
import * as tags from '../props/luggageTag.js';
import * as slips from '../props/receiptSlip.js';
import * as errand from '../props/errandPieces.js';
import * as lever from '../props/leverBoard.js';
import * as runner from '../entities/runnerDrawing.js';
import * as lamps from '../entities/callLamps.js';

/** The number of one call, on the lamp that lights up beside a door. */
function callLamp() {
  const lamp = lamps.callLamps()[0];
  const holder = new THREE.Group();
  lamp.light({ group: holder }, { side: 1, z: 0, number: 42 });
  lamp.step(1); // folded out all the way
  return holder;
}

/** The key that waits on a dresser, turning. The hallway's props build it from the house's brass (legacyGame.js). */
function roomKey() {
  const brassMat = new THREE.MeshStandardMaterial({ color: 0xd9b24c, metalness: 0.82, roughness: 0.26 });
  return halls.PropLibrary.prototype.keyPickup.call({ brassMat });
}

const MADE = [
  ['items', 'Room key, waiting to be picked up', 'props/Props.js', roomKey],
  ['items', 'A paid receipt', 'props/receiptSlip.js', () => slips.receiptSlip(), 'receipt'], // the last word: its picture, in icons/
  ['furniture', 'Tag of a lost thing', 'props/luggageTag.js', () => tags.luggageTag()],
  ['furniture', 'Lever board of the fuse box', 'props/leverBoard.js', () => lever.buildLeverBoard().group],
  ['furniture', 'Fire door of a boiler', 'props/errandPieces.js', () => errand.fireDoor().group],
  ['furniture', 'Coal pan of the counterweight', 'props/errandPieces.js', () => errand.coalPan(0.4)],
  ['furniture', 'A free hook on a board', 'props/errandPieces.js', () => errand.freeHook()],
  ['furniture', 'Sign plate of an errand', 'props/errandPieces.js', () => errand.signPlate('key')],
  ['furniture', 'Carpet of the Runner, laid out', 'entities/runnerDrawing.js', () => runner.createCarpet({ near: 3, far: -3 }, 0).group],
  ['furniture', 'Call lamp of the Concierge', 'entities/callLamps.js', callLamp],
];

/** Entries for Items and for Furniture and props. */
export const madeEntries = () => MADE.map(([cat, name, file, build, icon = null]) => ({
  id: `${cat}/made/${name.toLowerCase().replace(/[^a-z0-9]+/g, '-')}`, cat, kind: 'made', name, group: 'Made by code, without a model file', sub: file, build, icon,
}));
