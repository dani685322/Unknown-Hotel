// The storm outside: drops that run down the windows of the hallways, and lightning behind every pane of the hotel.
import * as THREE from 'three';
import { lightning } from './flashes.js';

/** The glass of a hallway window from the kit: half its width, bottom, top, and how far it stands off the wall. */
const PANE = { half: 0.71, bottom: 1.33, top: 3.98, out: 0.036 };
const SKY_GLOW = 2.2;
const skies = new Set();
let glass = null;

/** Panes with the night sky behind them. Lightning makes all of them brighter at once. */
export const addSky = (material) => skies.add(material);

/** Streaks and drops, drawn so that the picture repeats without a seam from top to bottom. */
function dropsTexture() {
  const canvas = document.createElement('canvas');
  canvas.width = 128;
  canvas.height = 256;
  const pen = canvas.getContext('2d');
  pen.fillStyle = '#000';
  pen.fillRect(0, 0, 128, 256);
  let roll = 7;
  const next = () => { roll = (roll * 16807) % 2147483647; return roll / 2147483647; };
  for (let i = 0; i < 70; i++) {
    const x = next() * 128;
    const y = next() * 256;
    const long = 10 + next() * 52;
    for (const shift of [0, -256]) {
      const run = pen.createLinearGradient(0, y + shift, 0, y + shift + long);
      run.addColorStop(0, 'rgba(255,255,255,0)');
      run.addColorStop(0.85, `rgba(255,255,255,${0.1 + next() * 0.2})`);
      run.addColorStop(1, 'rgba(255,255,255,0.75)');
      pen.fillStyle = run;
      pen.fillRect(x, y + shift, 0.8 + next() * 1.3, long);
    }
  }
  const texture = new THREE.CanvasTexture(canvas);
  texture.wrapS = texture.wrapT = THREE.RepeatWrapping;
  return texture;
}

/** Rain on the windows of one hallway, in a single draw. `windows` are the placements of the kit's window pieces. */
export function createWindowRain(windows) {
  if (!windows.length) return null;
  glass ??= {
    pane: new THREE.PlaneGeometry(PANE.half * 2, PANE.top - PANE.bottom).translate(0, (PANE.top + PANE.bottom) / 2, PANE.out),
    wet: new THREE.MeshBasicMaterial({ map: dropsTexture(), color: 0x86a0c8, transparent: true, opacity: 0.55, blending: THREE.AdditiveBlending, depthWrite: false }),
  };
  glass.pane.userData.shared = true;
  glass.wet.userData.shared = true;
  const panes = new THREE.InstancedMesh(glass.pane, glass.wet, windows.length);
  const spot = new THREE.Object3D();
  windows.forEach(({ x, y = 0, z, rotY = 0 }, i) => {
    spot.position.set(x, y, z);
    spot.rotation.y = rotY;
    spot.updateMatrix();
    panes.setMatrixAt(i, spot.matrix);
  });
  panes.frustumCulled = false;
  return panes;
}

/** One frame of the storm. Returns how strong the lightning is just now, from 0 to 1. */
export function updateWeather(time) {
  const flash = lightning(time);
  skies.forEach((material) => { material.emissiveIntensity = SKY_GLOW * (1 + flash * 1.7); });
  if (glass) glass.wet.map.offset.y = (time * 0.42) % 1; // the drops run down
  return flash;
}
