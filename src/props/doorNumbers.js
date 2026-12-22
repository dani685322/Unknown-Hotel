// The small numbers on the guest doors of a hallway: one mesh for all doors of a room, from one shared picture of ten digits.
import * as THREE from 'three';

const DIGIT = { width: 0.052, height: 0.078 };
let digits = null;

function digitMaterial() {
  if (digits) return digits;
  const canvas = document.createElement('canvas');
  canvas.width = 640; canvas.height = 96;
  const ctx = canvas.getContext('2d');
  ctx.fillStyle = '#c79a4b'; ctx.fillRect(0, 0, 640, 96);
  ctx.fillStyle = '#1c1007'; ctx.font = "bold 74px 'Cinzel', Georgia, serif"; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
  for (let i = 0; i < 10; i++) ctx.fillText(String(i), i * 64 + 32, 52);
  const map = new THREE.CanvasTexture(canvas);
  map.encoding = THREE.sRGBEncoding;
  map.anisotropy = 4;
  digits = new THREE.MeshStandardMaterial({ map, roughness: 0.5, metalness: 0.1, emissive: 0x120a06, emissiveIntensity: 0.5 });
  digits.userData.shared = true;
  return digits;
}

/** `numbers` is [{ text, x, y, z, rotY }] in room coordinates. */
export function createDoorNumbers(numbers) {
  const points = [];
  const normals = [];
  const uvs = [];
  for (const { text, x, y, z, rotY } of numbers) {
    const across = { x: Math.cos(rotY), z: -Math.sin(rotY) };
    const out = { x: Math.sin(rotY), z: Math.cos(rotY) };
    [...text].forEach((digit, i) => {
      const left = (i - text.length / 2) * DIGIT.width;
      const corner = (right, top) => {
        const along = left + (right ? DIGIT.width : 0);
        points.push(x + across.x * along, y + (top ? 0.5 : -0.5) * DIGIT.height, z + across.z * along);
        normals.push(out.x, 0, out.z);
        uvs.push((Number(digit) + (right ? 1 : 0)) / 10, top ? 1 : 0);
      };
      for (const [right, top] of [[0, 0], [1, 0], [1, 1], [0, 0], [1, 1], [0, 1]]) corner(right, top);
    });
  }
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(points, 3));
  geometry.setAttribute('normal', new THREE.Float32BufferAttribute(normals, 3));
  geometry.setAttribute('uv', new THREE.Float32BufferAttribute(uvs, 2));
  return new THREE.Mesh(geometry, digitMaterial());
}
