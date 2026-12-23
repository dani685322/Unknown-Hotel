// Sets the newer furniture (furniture-more.glb, world/furnishings.js) into a room. Every copy shares its geometry and
// materials. Only the record on a gramophone moves: the needle lies at its end, and it still turns.
import * as THREE from 'three';
import { copyPiece } from './hotelModels.js';
import { FURNITURE, footOf } from '../world/furnishings.js';

/** A dark block where a piece would stand, so that nobody walks into thin air when the model did not load. */
function plainBlock(piece) {
  const [minX, maxX, minZ, maxZ] = FURNITURE[piece].foot;
  const block = new THREE.Mesh(new THREE.BoxGeometry(maxX - minX, FURNITURE[piece].high, maxZ - minZ).translate((minX + maxX) / 2, FURNITURE[piece].high / 2, (minZ + maxZ) / 2),
    new THREE.MeshStandardMaterial({ color: 0x1a0d07, roughness: 0.8 }));
  const group = new THREE.Group();
  group.add(block);
  return group;
}

/** Puts them into the room's group, in room coordinates; what moves goes onto `tickers`. */
export function standFurniture(group, spots, tickers) {
  for (const { piece, x, y = 0, z, rotY = 0 } of spots) {
    const model = copyPiece(piece) ?? plainBlock(piece);
    model.position.set(x, y, z);
    model.rotation.y = rotY;
    group.add(model);
    const record = model.getObjectByName('gramophoneDisc');
    if (!record) continue;
    model.userData.tick = (time) => { record.rotation.y = (time * 0.9) % (Math.PI * 2); };
    tickers.push(model);
  }
}

/** The colliders of the pieces, as createRoom wants them: centre and half extents. */
export const furnitureColliders = (spots) => spots.map((spot) => {
  const { minX, maxX, minZ, maxZ } = footOf(spot);
  return [(minX + maxX) / 2, (minZ + maxZ) / 2, (maxX - minX) / 2, (maxZ - minZ) / 2];
});
