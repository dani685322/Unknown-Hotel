// The petals of the pale flowers. The model from Blender is a ring with thorny arms; these close its middle, from the rim inward,
// so that a flower that bars the way looks shut from afar. One shape and one material for all of them, and one call to draw each.
import * as THREE from 'three';

const PETALS = 7;
const RIM = 0.4; // metres in the model, which is 0.93 m wide
const ROWS = 7;
const COLUMNS = 5;
const once = (make) => { let made = null; return () => (made ??= make()); };
const shared = (thing) => { thing.userData.shared = true; return thing; };

const shape = once(() => {
  const closed = []; const open = []; const colors = []; const index = [];
  const wide = (Math.PI / PETALS) * 1.45; // each lies half over the next
  for (let petal = 0; petal < PETALS; petal++) {
    const turn = (petal / PETALS) * Math.PI * 2;
    const first = closed.length / 3;
    for (let row = 0; row < ROWS; row++) for (let column = 0; column < COLUMNS; column++) {
      const along = row / (ROWS - 1); // 0 at the rim, 1 in the middle
      const across = (column / (COLUMNS - 1)) * 2 - 1;
      const swirl = turn + across * wide + along * 0.55;
      const place = (list, radius, height) => list.push(Math.cos(swirl) * radius, height, Math.sin(swirl) * radius);
      place(closed, RIM * (1 - along * 0.985), 0.03 + 0.05 * Math.sin(along * Math.PI * 0.8) + across * 0.022 * (1 - along * 0.6));
      place(open, RIM * (1.04 - along * 0.1), 0.03 + along * 0.05);
      // Green at the rim, cream inside, and darker along its edges and its middle, so that you can tell the petals apart.
      const light = (0.62 + 0.38 * along) * (Math.abs(across) > 0.9 ? 0.62 : across === 0 ? 0.86 : 1);
      colors.push(0.6 * light, 0.64 * light, (0.4 + 0.14 * along) * light);
      if (row && column) { const at = first + row * COLUMNS + column; index.push(at, at - 1, at - COLUMNS, at - 1, at - COLUMNS - 1, at - COLUMNS); }
    }
  }
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(closed, 3));
  geometry.setAttribute('color', new THREE.Float32BufferAttribute(colors, 3));
  geometry.setIndex(index);
  geometry.computeVertexNormals();
  geometry.morphAttributes.position = [new THREE.Float32BufferAttribute(open, 3)];
  return shared(geometry);
});
const look = once(() => shared(new THREE.MeshStandardMaterial({ vertexColors: true, side: THREE.DoubleSide, roughness: 0.72, morphTargets: true })));

/** Petals for one flower, lying in the plane of its ring. */
export function createPetals() {
  const petals = new THREE.Mesh(shape(), look());
  petals.visible = false;
  return petals;
}
/** `shut` from 0 to 1, as in flowerRules.js. */
export function closePetals(petals, shut) {
  petals.visible = shut > 0;
  petals.morphTargetInfluences[0] = 1 - shut;
}
/** For the warm-up on the title screen. */
export const petalSamples = () => { const petals = createPetals(); petals.visible = true; return [petals]; };
