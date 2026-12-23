// Wallpaper and carpet for each wing of the hotel, drawn once and shared by all its rooms.
import * as THREE from 'three';
import { DEPTHS, WINGS } from '../world/wings.js';
import { drawCellarWall, drawGround } from './cellarWalls.js';
import { weave } from './weave.js';

/** How many metres of wall or floor one picture covers. */
export const PAPER_METRES = 2.4;
export const CARPET_METRES = 3.6;
const PAPER = [512, 1024]; // the whole height of a wall
const CARPET = 512;

const board = (width, height) => {
  const canvas = document.createElement('canvas');
  canvas.width = width; canvas.height = height;
  return canvas.getContext('2d');
};

/** Draws the same shape in colour and, raised, on the bump map. */
class Pair {
  constructor(width, height) {
    this.color = board(width, height);
    this.bump = board(width / 2, height / 2);
    this.bump.scale(0.5, 0.5);
    this.bump.fillStyle = '#707070';
    this.bump.fillRect(0, 0, width, height);
  }
  fill(path, color, level = null) {
    this.color.fillStyle = color; this.color.fill(path);
    if (level) { this.bump.fillStyle = level; this.bump.fill(path); }
  }
  line(path, color, width, level = null) {
    this.color.strokeStyle = color; this.color.lineWidth = width; this.color.stroke(path);
    if (level) { this.bump.strokeStyle = level; this.bump.lineWidth = width; this.bump.stroke(path); }
  }
}

const shape = (draw) => { const path = new Path2D(); draw(path); return path; };
const placed = (path, x, y, scaleX = 1, scaleY = 1, turn = 0) => { const whole = new Path2D(); whole.addPath(path, new DOMMatrix().translate(x, y).rotate(turn).scale(scaleX, scaleY)); return whole; };

// Each motif is about 100 units tall, centred on 0, 0.
const MOTIFS = {
  diamond: { fill: shape((p) => { p.moveTo(0, -46); p.lineTo(26, 0); p.lineTo(0, 46); p.lineTo(-26, 0); p.closePath(); }), line: shape((p) => { p.moveTo(0, -30); p.lineTo(16, 0); p.lineTo(0, 30); p.lineTo(-16, 0); p.closePath(); p.moveTo(0, -62); p.lineTo(0, -50); p.moveTo(0, 50); p.lineTo(0, 62); }) },
  leaf: {
    fill: shape((p) => { p.moveTo(0, 48); for (const s of [1, -1]) { p.moveTo(0, 46); p.bezierCurveTo(s * 40, 34, s * 46, 2, s * 20, -8); p.bezierCurveTo(s * 40, -22, s * 26, -42, 0, -52); p.bezierCurveTo(s * 12, -26, s * 8, -6, 0, 46); } }),
    line: shape((p) => { p.moveTo(0, 60); p.lineTo(0, -44); for (const s of [1, -1]) { p.moveTo(0, 30); p.quadraticCurveTo(s * 18, 22, s * 27, 6); p.moveTo(0, 0); p.quadraticCurveTo(s * 12, -8, s * 18, -24); } }),
  },
  keyhole: { fill: shape((p) => { p.arc(0, -14, 19, 0, Math.PI * 2); p.moveTo(-9, 0); p.lineTo(9, 0); p.lineTo(17, 42); p.lineTo(-17, 42); p.closePath(); }), line: shape((p) => { p.ellipse(0, 2, 40, 58, 0, 0, Math.PI * 2); for (let i = 0; i < 8; i++) { const a = (i / 8) * Math.PI * 2 + 0.39; p.moveTo(Math.cos(a) * 46, 2 + Math.sin(a) * 64); p.lineTo(Math.cos(a) * 54, 2 + Math.sin(a) * 74); } }) },
  fan: { fill: shape((p) => { p.moveTo(0, 44); p.arc(0, 44, 62, Math.PI * 1.18, Math.PI * 1.82); p.closePath(); }), line: shape((p) => { for (let i = 0; i <= 6; i++) { const a = Math.PI * (1.18 + (0.64 * i) / 6); p.moveTo(0, 44); p.lineTo(Math.cos(a) * 78, 44 + Math.sin(a) * 78); } p.moveTo(Math.cos(Math.PI * 1.18) * 78, 44 + Math.sin(Math.PI * 1.18) * 78); p.arc(0, 44, 78, Math.PI * 1.18, Math.PI * 1.82); }) },
  trellis: { fill: shape((p) => { for (let i = 0; i < 6; i++) { const a = (i / 6) * Math.PI * 2; p.moveTo(0, 0); p.ellipse(Math.cos(a) * 15, Math.sin(a) * 15, 13, 7.5, a, 0, Math.PI * 2); } }), line: shape((p) => { p.arc(0, 0, 5, 0, Math.PI * 2); }) },
};

function drawPaper({ paper: [ground, second, motif, fine], pattern }, aged) {
  const [w, h] = PAPER;
  const pair = new Pair(w, h);
  const { color: ctx, bump } = pair;
  ctx.fillStyle = ground; ctx.fillRect(0, 0, w, h);
  if (pattern === 'diamond' || pattern === 'keyhole') {
    for (let x = 0; x < w; x += 256) {
      ctx.fillStyle = second; ctx.fillRect(x + 128, 0, 128, h);
      ctx.fillStyle = fine; ctx.globalAlpha = 0.5;
      for (const line of [120, 260]) ctx.fillRect(x + line, 0, 3, h);
      ctx.globalAlpha = 1;
      bump.fillStyle = '#828282'; bump.fillRect(x + 128, 0, 128, h);
    }
  }
  if (pattern === 'trellis') {
    const lattice = shape((p) => { for (let x = -h; x < w + h; x += 128) { p.moveTo(x, 0); p.lineTo(x + h / 1.5, h); p.moveTo(x, 0); p.lineTo(x - h / 1.5, h); } });
    pair.line(lattice, second, 13, '#888888');
    ctx.globalAlpha = 0.45; pair.line(lattice, fine, 2.5); ctx.globalAlpha = 1;
  }
  const { fill, line } = MOTIFS[pattern];
  const [stepX, stepY] = { diamond: [128, 128], leaf: [128, 146.3], keyhole: [256, 204.8], fan: [128, 85.33], trellis: [128, 192] }[pattern];
  const size = { diamond: 0.78, leaf: 1.05, keyhole: 0.9, fan: 0.84, trellis: 1.15 }[pattern];
  for (let row = -1, y = -stepY / 2; y < h + stepY; row++, y += stepY) {
    for (let x = -stepX; x < w + stepX; x += stepX) {
      const at = [x + (row % 2 ? stepX / 2 : 0) + (pattern === 'keyhole' ? 64 : 0), y, size, size];
      if (pattern === 'fan') pair.fill(placed(shape((p) => p.arc(0, 44, 80, Math.PI * 1.18, Math.PI * 1.82)), ...at), second);
      ctx.globalAlpha = 0.62; pair.fill(placed(fill, ...at), motif, '#a4a4a4');
      ctx.globalAlpha = 0.55; pair.line(placed(line, ...at), fine, 2.4, '#b4b4b4');
      ctx.globalAlpha = 1;
    }
  }
  // Two centuries of smoke: darker under the ceiling and near the floor, with faint runs of damp.
  const smoke = ctx.createLinearGradient(0, 0, 0, h);
  [[0, 0.62], [0.16, 0.2], [0.5, 0.04], [0.8, 0.22], [1, 0.6]].forEach(([at, dark]) => smoke.addColorStop(at, `rgba(8,4,2,${dark})`));
  ctx.fillStyle = smoke; ctx.fillRect(0, 0, w, h);
  for (let i = 0; i < (aged ? 26 : 9); i++) {
    const x = Math.random() * w;
    const long = 120 + Math.random() * (aged ? 620 : 300);
    const run = ctx.createLinearGradient(0, 0, 0, long);
    run.addColorStop(0, `rgba(6,3,2,${aged ? 0.42 : 0.2})`); run.addColorStop(1, 'rgba(6,3,2,0)');
    ctx.fillStyle = run; ctx.fillRect(x, 0, 6 + Math.random() * 26, long);
  }
  if (aged) { // the dark rooms: torn strips down to bare plaster, everything dimmed
    ctx.fillStyle = 'rgba(4,2,2,0.5)'; ctx.fillRect(0, 0, w, h);
    for (let i = 0; i < 5; i++) {
      const x = Math.random() * (w - 90) + 20; const top = Math.random() * h * 0.45; const long = 130 + Math.random() * 280;
      const tear = shape((p) => { p.moveTo(x, top); for (let s = 0; s <= 8; s++) p.lineTo(x + 26 + Math.random() * 30, top + (long * s) / 8); for (let s = 8; s >= 0; s--) p.lineTo(x - Math.random() * 16, top + (long * s) / 8); p.closePath(); });
      pair.fill(tear, 'rgba(92,80,66,0.5)', '#3c3c3c');
    }
  }
  return pair;
}

function drawCarpet({ carpet: [ground, line, motif], pattern }) {
  const s = CARPET;
  const pair = new Pair(s, s);
  const { color: ctx, bump } = pair;
  ctx.fillStyle = ground; ctx.fillRect(0, 0, s, s);
  for (let i = 0; i < 5200; i++) {
    const [x, y] = [Math.random() * s, Math.random() * s];
    const light = Math.random() > 0.5;
    ctx.fillStyle = light ? 'rgba(255,220,190,0.055)' : 'rgba(0,0,0,0.16)'; ctx.fillRect(x, y, 2, 2);
    bump.fillStyle = light ? '#868686' : '#545454'; bump.fillRect(x, y, 2, 2);
  }
  const step = s / 4;
  const around = (draw) => { for (let y = -step; y <= s; y += step) for (let x = -step; x <= s; x += step) draw(x + step / 2, y + step / 2, Math.round(x / step + y / step)); };
  const diamond = shape((p) => { p.moveTo(0, -54); p.lineTo(54, 0); p.lineTo(0, 54); p.lineTo(-54, 0); p.closePath(); });
  if (pattern === 'diamond') around((x, y) => { pair.line(placed(diamond, x, y), line, 5, '#a8a8a8'); pair.fill(placed(shape((p) => p.arc(0, 0, 10, 0, Math.PI * 2)), x, y), motif, '#b8b8b8'); });
  if (pattern === 'leaf') around((x, y, n) => { ctx.globalAlpha = 0.8; pair.fill(placed(MOTIFS.leaf.fill, x, y, 0.72, 0.72, n % 2 ? 45 : -45), line, '#a0a0a0'); pair.line(placed(MOTIFS.leaf.line, x, y, 0.72, 0.72, n % 2 ? 45 : -45), motif, 2.5, '#b8b8b8'); ctx.globalAlpha = 1; });
  if (pattern === 'keyhole') around((x, y, n) => { pair.line(placed(shape((p) => p.rect(-60, -60, 120, 120)), x, y), line, 3, '#a0a0a0'); if (n % 2 === 0) pair.fill(placed(MOTIFS.keyhole.fill, x, y, 0.75, 0.75), motif, '#b0b0b0'); else pair.line(placed(shape((p) => { p.arc(0, 0, 30, 0, Math.PI * 2); }), x, y), line, 4, '#a8a8a8'); });
  if (pattern === 'fan') for (let row = -1, y = 0; y <= s + 64; row++, y += 64) for (let x = -128; x <= s + 128; x += 128) { const at = [x + (row % 2 ? 64 : 0), y]; for (const [r, tone] of [[62, line], [44, ground], [30, motif], [18, ground]]) pair.fill(placed(shape((p) => { p.arc(0, 0, r, Math.PI, 0); p.closePath(); }), ...at), tone, tone === ground ? '#6c6c6c' : '#a4a4a4'); }
  if (pattern === 'trellis') around((x, y) => { pair.line(placed(diamond, x, y, 1.18, 1.18), line, 9, '#a8a8a8'); pair.line(placed(diamond, x, y, 1.18, 1.18), ground, 3); pair.fill(placed(MOTIFS.trellis.fill, x, y, 1.1, 1.1), motif, '#b4b4b4'); });
  return pair;
}

/** The long rug over a wooden floor: the carpet of the wing between two borders. Repeats along its length. */
function drawRunner(wing) {
  const { carpet: [ground, line, motif] } = wing;
  const pair = drawCarpet(wing);
  const s = CARPET;
  for (const side of [0, 1]) {
    const at = (from, wide) => shape((p) => p.rect(side ? s - from - wide : from, 0, wide, s));
    pair.fill(at(0, 74), ground, '#6a6a6a');
    pair.fill(at(8, 5), motif, '#9c9c9c');
    pair.fill(at(18, 40), line, '#8c8c8c');
    pair.fill(at(64, 5), motif, '#9c9c9c');
    for (let y = 0; y < s; y += 64) {
      const x = side ? s - 38 : 38;
      pair.fill(shape((p) => { p.moveTo(x, y + 6); p.lineTo(x + 16, y + 32); p.lineTo(x, y + 58); p.lineTo(x - 16, y + 32); p.closePath(); }), ground, '#747474');
      pair.fill(shape((p) => { p.moveTo(x, y + 20); p.lineTo(x + 7, y + 32); p.lineTo(x, y + 44); p.lineTo(x - 7, y + 32); p.closePath(); }), motif, '#a8a8a8');
    }
  }
  return pair;
}

/** Herringbone parquet, waxed for a hundred years and walked on for longer. The picture repeats in both directions. */
function drawParquet() {
  const s = CARPET;
  const pair = new Pair(s, s);
  const { color: ctx, bump } = pair;
  ctx.fillStyle = '#1c0f08'; ctx.fillRect(0, 0, s, s);
  bump.fillStyle = '#4a4a4a'; bump.fillRect(0, 0, s, s);
  const [long, wide] = [128, 32]; // four to one, so that the zigzag closes after 128 dots
  const tones = ['#5b341b', '#673c20', '#4e2c17', '#72462a', '#583219', '#61391e'];
  let n = 0;
  const plank = (x, y, across) => {
    const [w, h] = across ? [long, wide] : [wide, long];
    // The same plank has to look the same where the picture starts again.
    const at = ((Math.round(x + s * 4) % s) * 7 + (Math.round(y + s * 4) % s) * 13 + (across ? 5 : 0)) >>> 0;
    const tone = tones[at % tones.length];
    const box = shape((p) => p.rect(x + 1, y + 1, w - 2, h - 2));
    pair.fill(box, tone, ['#787878', '#7e7e7e', '#747474'][at % 3]);
    ctx.save(); ctx.clip(box);
    for (let i = 0; i < 7; i++) { // the grain runs along the plank
      const off = ((at * (i + 3) * 37) % 100) / 100;
      ctx.fillStyle = i % 2 ? 'rgba(20,9,4,0.28)' : 'rgba(170,110,60,0.13)';
      if (across) ctx.fillRect(x, y + off * h, w, 1 + (i % 3)); else ctx.fillRect(x + off * w, y, 1 + (i % 3), h);
    }
    ctx.restore();
    n += 1;
  };
  for (let row = -5; row < 21; row++) for (let col = -5; col < 6; col++) {
    const x = row * wide + col * long * 2; const y = row * wide;
    for (const shift of [-long * 2, 0, long * 2]) { plank(x + shift, y, true); plank(x + shift + 7 * wide, y, false); }
  }
  for (let i = 0; i < 26; i++) { // scuffs
    const [x, y] = [Math.random() * s, Math.random() * s];
    ctx.strokeStyle = 'rgba(200,160,110,0.07)'; ctx.lineWidth = 1 + Math.random() * 2; ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(x + (Math.random() - 0.5) * 60, y + (Math.random() - 0.5) * 60); ctx.stroke();
  }
  return pair;
}

/** Cement tiles behind the scenes: grey and bottle green, cracked and never quite clean. */
function drawTiles() {
  const s = CARPET;
  const pair = new Pair(s, s);
  const { color: ctx, bump } = pair;
  ctx.fillStyle = '#1a1b18'; ctx.fillRect(0, 0, s, s);
  bump.fillStyle = '#3e3e3e'; bump.fillRect(0, 0, s, s);
  const step = s / 8;
  for (let row = 0; row < 8; row++) for (let col = 0; col < 8; col++) {
    const light = (row + col) % 2;
    const shade = ((row * 5 + col * 3) % 7) / 7;
    pair.fill(shape((p) => p.rect(col * step + 2, row * step + 2, step - 4, step - 4)), light ? `rgb(${118 + shade * 22},${114 + shade * 20},${98 + shade * 16})` : `rgb(${42 + shade * 14},${58 + shade * 14},${50 + shade * 12})`, '#8a8a8a');
  }
  for (let i = 0; i < 9; i++) {
    const [x, y, r] = [Math.random() * s, Math.random() * s, 30 + Math.random() * 90];
    const stain = ctx.createRadialGradient(x, y, 4, x, y, r); stain.addColorStop(0, 'rgba(16,12,8,0.42)'); stain.addColorStop(1, 'rgba(16,12,8,0)');
    ctx.fillStyle = stain; ctx.fillRect(x - r, y - r, r * 2, r * 2);
  }
  for (let i = 0; i < 7; i++) {
    let [x, y] = [Math.random() * s, Math.random() * s];
    const crack = shape((p) => { p.moveTo(x, y); for (let k = 0; k < 6; k++) { x += (Math.random() - 0.5) * 44; y += (Math.random() - 0.5) * 44; p.lineTo(x, y); } });
    pair.line(crack, 'rgba(12,10,8,0.8)', 1.6, '#303030');
  }
  return pair;
}

/** Painted plaster above the tiles: drab cream, brown under the ceiling, with runs of damp and patches that have come off. */
function drawPlaster(aged) {
  const [w, h] = PAPER;
  const pair = new Pair(w, h);
  const { color: ctx } = pair;
  ctx.fillStyle = aged ? '#4b4535' : '#8a8064'; ctx.fillRect(0, 0, w, h);
  for (let i = 0; i < 900; i++) { ctx.fillStyle = Math.random() > 0.5 ? 'rgba(255,245,210,0.03)' : 'rgba(30,22,10,0.05)'; const r = 6 + Math.random() * 40; ctx.fillRect(Math.random() * w, Math.random() * h, r, r * 0.6); }
  const smoke = ctx.createLinearGradient(0, 0, 0, h);
  [[0, 0.72], [0.12, 0.34], [0.4, 0.08], [0.7, 0.18], [1, 0.55]].forEach(([at, dark]) => smoke.addColorStop(at, `rgba(24,15,7,${dark})`));
  ctx.fillStyle = smoke; ctx.fillRect(0, 0, w, h);
  for (let i = 0; i < 20; i++) {
    const x = Math.random() * w; const long = 180 + Math.random() * 560;
    const run = ctx.createLinearGradient(0, 0, 0, long); run.addColorStop(0, 'rgba(52,30,10,0.42)'); run.addColorStop(1, 'rgba(52,30,10,0)');
    ctx.fillStyle = run; ctx.fillRect(x, 0, 4 + Math.random() * 20, long);
  }
  for (let i = 0; i < (aged ? 7 : 4); i++) {
    const [cx, cy, r] = [Math.random() * w, h * (0.12 + Math.random() * 0.42), 24 + Math.random() * 46];
    const patch = shape((p) => { for (let k = 0; k <= 14; k++) { const a = (k / 14) * Math.PI * 2; const d = r * (0.65 + ((k * 37) % 10) / 22); p.lineTo(cx + Math.cos(a) * d, cy + Math.sin(a) * d * 0.8); } p.closePath(); });
    pair.fill(patch, '#5a3a2a', '#3a3a3a');
    pair.line(patch, 'rgba(210,200,170,0.25)', 2, '#909090');
  }
  return pair;
}

function toMaps({ color, bump }) {
  const texture = (canvas) => {
    const map = new THREE.CanvasTexture(canvas);
    map.wrapS = map.wrapT = THREE.RepeatWrapping;
    map.anisotropy = 4;
    return map;
  };
  const map = texture(color.canvas);
  map.encoding = THREE.sRGBEncoding;
  return { map, bumpMap: texture(bump.canvas) };
}

const drawn = new Map();
const once = (key, draw) => { if (!drawn.has(key)) drawn.set(key, toMaps(draw())); return drawn.get(key); };

/** The wallpaper of a wing; `aged` for its dark rooms. */
export const wallpaperOf = (wing, aged = false) => once(`${wing}:paper:${aged}`, () => (DEPTHS[wing] ? drawCellarWall(new Pair(...PAPER), ...PAPER, DEPTHS[wing], aged) : weave(drawPaper(WINGS[wing], aged), 'paper')));
/** What you walk on in a depth of the Cellars. */
export const groundOf = (depth) => once(`${depth}:ground`, () => drawGround(new Pair(CARPET, CARPET), CARPET, DEPTHS[depth]));
export const RUNNER = { wide: 2.8, metres: 2.8 };
export const runnerOf = (wing) => once(`${wing}:runner`, () => weave(drawRunner(WINGS[wing]), 'carpet'));
/** Floors that are no carpet: 'wood' in the finer halls, 'stone' behind the scenes. */
export const FLOOR_METRES = 3.2;
export const floorOfKind = (kind) => once(`floor:${kind}`, kind === 'wood' ? drawParquet : drawTiles);
export const plasterOf = (aged = false) => once(`plaster:${aged}`, () => drawPlaster(aged));
export const carpetOf = (wing) => once(`${wing}:carpet`, () => weave(drawCarpet(WINGS[wing]), 'carpet'));

/** A flat wall or floor whose pattern keeps its true size, whatever the size of the room. */
export function patternedPlane(width, height, metresAcross, metresUp) {
  const geometry = new THREE.PlaneGeometry(width, height);
  const { uv } = geometry.attributes;
  for (let i = 0; i < uv.count; i++) uv.setXY(i, uv.getX(i) * (width / metresAcross), uv.getY(i) * (height / metresUp));
  return geometry;
}
