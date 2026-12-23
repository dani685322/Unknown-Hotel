// A paid receipt: a slip from the hotel's own till with a stamp across it. Drawn once, for the picture in your bag (assets/icons/receipt.webp was
// made with drawReceipt) and for the slip that lies in a drawer. The Night Auditor takes one instead of gold.
import * as THREE from 'three';

/** Draws the slip into a box of `width` by `height` pixels at (x, y), its lower edge torn off. */
export function drawReceipt(pen, x, y, width, height) {
  const unit = width / 100;
  pen.save();
  pen.translate(x, y);
  pen.beginPath();
  pen.moveTo(0, 0);
  pen.lineTo(width, 0);
  pen.lineTo(width, height - 6 * unit);
  for (let i = 10; i >= 0; i--) pen.lineTo((i * width) / 10, height - (i % 2 ? 0 : 6 * unit));
  pen.closePath();
  pen.fillStyle = '#efe3c2';
  pen.fill();
  pen.lineWidth = 1.5 * unit;
  pen.strokeStyle = '#8a7146';
  pen.stroke();
  pen.fillStyle = '#3a281a';
  pen.textAlign = 'center';
  pen.font = `700 ${13 * unit}px Georgia, serif`;
  pen.fillText('HOTEL', width / 2, 19 * unit);
  pen.fillRect(12 * unit, 25 * unit, width - 24 * unit, 1.2 * unit);
  for (const [from, long] of [[38, 62], [49, 48], [60, 70], [71, 40]]) { // what was had, in the night clerk's scrawl
    pen.beginPath();
    pen.moveTo(12 * unit, from * unit);
    for (let at = 12; at <= 12 + long * 0.75; at += 4) pen.lineTo(at * unit, (from + (at % 8 ? -2 : 1)) * unit);
    pen.stroke();
  }
  pen.fillRect(12 * unit, height - 30 * unit, width - 24 * unit, 1.2 * unit);
  pen.textAlign = 'right';
  pen.fillText('7.00', width - 13 * unit, height - 15 * unit);
  // the stamp, pressed a little askew
  pen.translate(width * 0.52, height * 0.6);
  pen.rotate(-0.32);
  pen.strokeStyle = '#1f7a47';
  pen.fillStyle = '#1f7a47';
  pen.lineWidth = 4 * unit;
  pen.strokeRect(-36 * unit, -17 * unit, 72 * unit, 34 * unit);
  pen.lineWidth = 1.4 * unit;
  pen.strokeRect(-30 * unit, -12 * unit, 60 * unit, 24 * unit);
  pen.textAlign = 'center';
  pen.textBaseline = 'middle';
  pen.font = `900 ${22 * unit}px Georgia, serif`;
  pen.fillText('PAID', 0, 1.5 * unit);
  pen.restore();
}

let made = null;
function slipParts() {
  if (!made) {
    const canvas = document.createElement('canvas');
    canvas.width = 128; canvas.height = 180;
    drawReceipt(canvas.getContext('2d'), 2, 2, 124, 176);
    const map = new THREE.CanvasTexture(canvas);
    map.encoding = THREE.sRGBEncoding;
    map.anisotropy = 4;
    const geometry = new THREE.PlaneGeometry(0.11, 0.155);
    geometry.rotateX(-Math.PI / 2);
    geometry.userData.shared = true;
    const material = new THREE.MeshStandardMaterial({ map, alphaTest: 0.5, roughness: 0.9 });
    material.userData.shared = true;
    made = { geometry, material, map };
  }
  return made;
}

/** The slip as it is held up between finger and thumb, or null without a page. Like everything in the hand it glows a little by itself. */
export function heldReceipt() {
  if (typeof document === 'undefined') return null;
  const { map } = slipParts();
  const material = new THREE.MeshStandardMaterial({ map, alphaTest: 0.5, roughness: 0.9, side: THREE.DoubleSide, emissive: new THREE.Color(1, 0.76, 0.5), emissiveMap: map, emissiveIntensity: 0.3 });
  const slip = new THREE.Mesh(new THREE.PlaneGeometry(0.085, 0.12), material);
  slip.frustumCulled = false;
  return slip;
}

/** The slip as it lies in a drawer. Without a page nothing is drawn. */
export function receiptSlip() {
  if (typeof document === 'undefined') return null;
  const { geometry, material } = slipParts();
  const slip = new THREE.Mesh(geometry, material);
  slip.position.y = 0.006;
  const holder = new THREE.Group(); // fillDrawer places and turns the holder; the slip keeps its own lift
  holder.add(slip);
  return holder;
}
