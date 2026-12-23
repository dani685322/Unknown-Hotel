// The paper tag of a lost thing: it hangs out of the drawer that the thing lies in, and lies beside it once the drawer is open.
// All tags share one picture, one shape and one material.
import * as THREE from 'three';

const [WIDE, HIGH] = [0.085, 0.15];
let parts = null;

/** Buff paper with a red ring round its hole, and a line of ink that nobody can read any more. */
function paper() {
  const canvas = document.createElement('canvas');
  canvas.width = 96;
  canvas.height = 168;
  const pen = canvas.getContext('2d');
  pen.fillStyle = '#e2c890';
  pen.fillRect(0, 0, 96, 168);
  pen.strokeStyle = '#a57a3c';
  pen.lineWidth = 5;
  pen.strokeRect(2, 2, 92, 164);
  pen.strokeStyle = '#a3271c';
  pen.lineWidth = 7;
  pen.beginPath();
  pen.arc(48, 26, 11, 0, Math.PI * 2);
  pen.stroke();
  pen.fillStyle = '#20130a';
  pen.beginPath();
  pen.arc(48, 26, 7, 0, Math.PI * 2);
  pen.fill();
  pen.fillStyle = '#3b2415';
  pen.font = "800 30px Georgia, 'Times New Roman', serif";
  pen.textAlign = 'center';
  pen.fillText('LOST', 48, 78);
  pen.fillStyle = '#6a4c30';
  [[16, 98, 60], [16, 114, 48], [16, 130, 56]].forEach(([x, y, long]) => pen.fillRect(x, y, long, 4));
  const map = new THREE.CanvasTexture(canvas);
  map.encoding = THREE.sRGBEncoding;
  map.anisotropy = 4;
  return map;
}

function build() {
  const shape = new THREE.Shape(); // the two corners beside the hole are cut off; it hangs from the hole
  const [side, top, cut] = [WIDE / 2, HIGH * 0.155, 0.024];
  [[-side, top - HIGH], [side, top - HIGH], [side, top - cut], [side - cut, top], [cut - side, top], [-side, top - cut]].forEach(([x, y], i) => { if (i) shape.lineTo(x, y); else shape.moveTo(x, y); });
  const sheet = new THREE.ShapeGeometry(shape);
  const { position, uv } = sheet.attributes;
  for (let i = 0; i < uv.count; i++) uv.setXY(i, (position.getX(i) + side) / WIDE, (position.getY(i) - top + HIGH) / HIGH);
  const string = new THREE.BoxGeometry(0.006, 0.075, 0.006).translate(0, 0.0375, 0.001);
  const face = new THREE.MeshStandardMaterial({ map: paper(), roughness: 0.9, emissive: 0x3a2a12, emissiveIntensity: 0.5 });
  const cord = new THREE.MeshStandardMaterial({ color: 0x5a1c12, roughness: 0.95 });
  [sheet, string, face, cord].forEach((part) => { part.userData.shared = true; });
  return { sheet, string, face, cord };
}

/** A tag that hangs from its own origin: the end of the string. `lies`: it lies flat instead, the picture upward. */
export function luggageTag(lies = false) {
  parts ??= build();
  const tag = new THREE.Group();
  const sheet = new THREE.Mesh(parts.sheet, parts.face);
  const string = new THREE.Mesh(parts.string, parts.cord);
  sheet.receiveShadow = true;
  const hang = new THREE.Group();
  hang.add(sheet, string);
  hang.position.y = -0.075;
  tag.add(hang);
  if (lies) { hang.position.y = 0; tag.rotation.x = -Math.PI / 2; }
  return tag;
}

/** Where a tag hangs over the front of a drawer, seen from the dresser: beside the handle, from the upper edge. */
export const TAG_SPOTS = { drawerTop: [0.76, 1.135], drawerLeft: [-0.2, 0.815], drawerRight: [0.2, 0.815], drawerBottom: [0.76, 0.485] };
export const TAG_FRONT = 0.474;
