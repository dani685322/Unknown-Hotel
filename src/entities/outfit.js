// Puts hats and coats on the figure that your friends see. The hats are pieces of hats.glb, made to sit where the cap sits.
import { copyPiece } from '../props/hotelModels.js';
import { coatColor } from '../data/outfits.js';

/** `ownColor` is the coat this guest came in. */
export function dress(creature, { hat, coat }, ownColor) {
  const cap = creature.mesh.getObjectByName('cap');
  creature.hat?.parent?.remove(creature.hat);
  creature.hat = null;
  const piece = cap && hat !== 'cap' ? copyPiece(`hats:${hat}`) : null;
  if (cap) cap.visible = !piece;
  if (piece) {
    cap.parent.add(piece);
    creature.hat = piece;
  }
  const color = coatColor(coat) ?? ownColor;
  creature.mesh.traverse((part) => {
    if (part.isMesh && part.material.name === 'accent' && !part.material.userData.shared) part.material.color.setHex(color).convertSRGBToLinear();
  });
}
