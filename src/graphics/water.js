// Dark standing water for the Cellars: one flat sheet whose fine waves drift slowly, so that lamps glint in it.
import * as THREE from 'three';

const WAVE_METRES = 5; // one picture of the ripples covers this much
let ripples = null;

/** Ripples as a height map that repeats without a seam. One picture for all the water there is. */
function rippleTexture() {
  if (ripples) return ripples;
  const size = 256;
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = size;
  const pen = canvas.getContext('2d');
  const picture = pen.createImageData(size, size);
  const turns = [[1, 2, 0.4], [3, 1, 1.9], [-2, 3, 0.8], [5, -2, 2.6], [-4, -5, 1.2], [7, 3, 0.1]]; // whole waves across the picture, down it, and where they start
  for (let y = 0; y < size; y++) {
    const bend = turns.map((_, i) => Math.sin((y / size) * Math.PI * 2 + i) * 0.6); // the same all along a row, so worked out once
    for (let x = 0; x < size; x++) {
      let height = 0;
      for (let i = 0; i < turns.length; i++) {
        const [across, down, start] = turns[i];
        height += Math.sin(((x * across + y * down) / size) * Math.PI * 2 + start + bend[i]) / (1 + i * 0.45);
      }
      const at = (y * size + x) * 4;
      picture.data[at] = picture.data[at + 1] = picture.data[at + 2] = 128 + height * 32;
      picture.data[at + 3] = 255;
    }
  }
  pen.putImageData(picture, 0, 0);
  ripples = new THREE.CanvasTexture(canvas);
  ripples.wrapS = ripples.wrapT = THREE.RepeatWrapping;
  return ripples;
}

/** `pool` is { x, z, width, length, y, color } in room coordinates. The game calls `userData.tick` with the time while the room is in sight. */
export function createWater({ x, z, width, length, y = 0.02, color = '#0c1a1c', opacity = y < -0.05 ? 0.72 : 0.86 }) { // deep water is clearer: things stand in it
  const bump = rippleTexture();
  const geometry = new THREE.PlaneGeometry(width, length);
  const { uv } = geometry.attributes;
  for (let i = 0; i < uv.count; i++) uv.setXY(i, uv.getX(i) * (width / WAVE_METRES), uv.getY(i) * (length / WAVE_METRES));
  const surface = new THREE.Mesh(geometry, new THREE.MeshStandardMaterial({ color, bumpMap: bump, bumpScale: 0.06, roughness: 0.14, metalness: 0.35, transparent: true, opacity }));
  surface.rotation.x = -Math.PI / 2;
  surface.position.set(x, y, z);
  surface.receiveShadow = true;
  surface.userData.tick = (time) => { bump.offset.set((Math.sin(time * 0.05) * 0.4 + time * 0.012) % 1, (time * 0.018) % 1); };
  return surface;
}

/** A drop of it for the warm-up on the title screen: its shader, and the picture of the ripples, are then ready before the first bath. */
export const waterSample = () => createWater({ x: 0, z: 0, width: 1, length: 1 });
