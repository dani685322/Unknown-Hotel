// What a teammate has just said, on a slip of note paper over their head.
import * as THREE from 'three';
import { bubbleLines } from '../core/chatRules.js';

const LINE = 40; // pixels
const EDGE = 22;
const TAIL = 20;
const METRES = 0.0032; // for a pixel

/** A sprite with its foot at the origin, or null when there is nothing to say. Its picture and material belong to it alone. */
export function bubbleSprite(text) {
  const lines = bubbleLines(text);
  if (!lines.length) return null;
  const canvas = document.createElement('canvas');
  const pen = canvas.getContext('2d');
  const font = "600 30px Georgia, 'Times New Roman', serif";
  pen.font = font;
  const wide = Math.ceil(Math.max(70, ...lines.map((line) => pen.measureText(line).width))) + EDGE * 2;
  const high = lines.length * LINE + EDGE * 1.3;
  canvas.width = wide + 8;
  canvas.height = Math.ceil(high + TAIL + 8);
  pen.translate(4, 4);
  pen.beginPath();
  pen.moveTo(0, 0);
  pen.lineTo(wide, 0);
  pen.lineTo(wide, high);
  pen.lineTo(wide / 2 + 14, high);
  pen.lineTo(wide / 2, high + TAIL);
  pen.lineTo(wide / 2 - 14, high);
  pen.lineTo(0, high);
  pen.closePath();
  pen.fillStyle = '#dccaa3';
  pen.fill();
  pen.lineWidth = 3;
  pen.strokeStyle = '#6e4d1c';
  pen.stroke();
  pen.font = font;
  pen.fillStyle = '#2b1a10';
  pen.textAlign = 'center';
  pen.textBaseline = 'middle';
  lines.forEach((line, i) => pen.fillText(line, wide / 2, EDGE * 0.65 + LINE * (i + 0.5)));
  const map = new THREE.CanvasTexture(canvas);
  map.encoding = THREE.sRGBEncoding;
  map.minFilter = THREE.LinearFilter; // the picture has no power-of-two sides
  map.generateMipmaps = false;
  const sprite = new THREE.Sprite(new THREE.SpriteMaterial({ map, transparent: true, depthTest: false }));
  sprite.center.set(0.5, 0);
  sprite.scale.set(canvas.width * METRES, canvas.height * METRES, 1);
  sprite.renderOrder = 5; // in front of name plates
  return sprite;
}
