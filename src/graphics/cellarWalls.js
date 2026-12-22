// What is drawn behind and under the building parts of the Cellars: brick, glazed brick and rock, flagstones, wet slabs and gravel.
// Each picture repeats without a seam. Used by wallpaper.js, which keeps every picture once.

/** A generator of its own, so that a wall looks the same on every start of the game. */
function dice(seed) {
  let a = seed >>> 0;
  return () => { a = (a + 0x6d2b79f5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}
const rgb = (hex) => [1, 3, 5].map((at) => parseInt(hex.slice(at, at + 2), 16));
/** A colour between two others, as text for the canvas. */
const between = (from, to, share, alpha = 1) => { const [a, b] = [rgb(from), rgb(to)]; return `rgba(${a.map((v, i) => Math.round(v + (b[i] - v) * share)).join()},${alpha})`; };
const path = (points) => { const line = new Path2D(); points.forEach(([x, y], i) => (i ? line.lineTo(x, y) : line.moveTo(x, y))); line.closePath(); return line; };
/** Draws something at its place and once more a whole picture further, wherever it reaches over the edge. */
const wrapped = (w, h, x, y, r, draw) => { for (const dx of [-w, 0, w]) for (const dy of h ? [-h, 0, h] : [0]) if (x + dx > -r && x + dx < w + r && (!h || (y + dy > -r && y + dy < h + r))) draw(x + dx, y + dy); };

/** Dark under the ceiling and at the foot of a wall, with runs of water. */
function age(ctx, w, h, random, [, dark, light], { runs, aged }) {
  const soot = ctx.createLinearGradient(0, 0, 0, h);
  [[0, 0.72], [0.18, 0.28], [0.45, 0.06], [0.75, 0.2], [1, 0.66]].forEach(([at, strength]) => soot.addColorStop(at, between(dark, '#000000', 0.35, strength)));
  ctx.fillStyle = soot; ctx.fillRect(0, 0, w, h);
  for (let i = 0; i < runs; i++) {
    const x = random() * w; const from = random() * h * 0.5; const long = 120 + random() * 520; const wide = 4 + random() * 22;
    const run = ctx.createLinearGradient(0, from, 0, from + long);
    const pale = random() < 0.35;
    run.addColorStop(0, pale ? between(light, '#ffffff', 0.25, 0.22) : between(dark, '#000000', 0.5, 0.5)); run.addColorStop(1, 'rgba(0,0,0,0)');
    ctx.fillStyle = run; ctx.fillRect(x, from, wide, long);
  }
  if (aged) { ctx.fillStyle = 'rgba(2,3,4,0.45)'; ctx.fillRect(0, 0, w, h); }
}

function drawBrick(pair, w, h, style, aged, glazed) {
  const [main, dark, light] = style.tones;
  const { color: ctx, bump } = pair;
  const random = dice(glazed ? 77 : 41);
  ctx.fillStyle = glazed ? between(dark, '#000000', 0.4) : between(dark, light, 0.42); ctx.fillRect(0, 0, w, h); // the mortar
  bump.fillStyle = '#4c4c4c'; bump.fillRect(0, 0, w, h);
  const [across, rows] = [10, glazed ? 54 : 58];
  const [bw, bh] = [w / across, h / rows];
  for (let row = 0; row < rows; row++) for (let col = 0; col < across; col++) {
    const x = col * bw + (row % 2 ? bw / 2 : 0); const y = row * bh;
    const [tone, lean] = [random(), random()];
    if (!glazed && random() < (aged ? 0.04 : 0.012)) { wrapped(w, 0, x, y, bw, (px) => pair.fill(path([[px + 1, y + 1], [px + bw - 1, y + 1], [px + bw - 1, y + bh - 1], [px + 1, y + bh - 1]]), between(dark, '#000000', 0.6), '#202020')); continue; } // one is missing
    const color = tone < 0.2 ? between(main, dark, 0.3 + lean * 0.4) : tone > 0.86 ? between(main, light, 0.15 + lean * 0.3) : between(main, dark, lean * 0.26);
    const level = ['#7c7c7c', '#868686', '#8e8e8e'][Math.floor(random() * 3)];
    wrapped(w, 0, x, y, bw, (px) => {
      const inset = 1.6;
      pair.fill(path([[px + inset, y + inset], [px + bw - inset, y + inset], [px + bw - inset, y + bh - inset], [px + inset, y + bh - inset]]), color, level);
      if (glazed) { // the light catches the upper edge of the glaze
        ctx.fillStyle = between(light, '#ffffff', 0.3, 0.16 + tone * 0.16); ctx.fillRect(px + 4, y + 3, bw - 12, 2.4);
        if (tone > 0.9) { ctx.fillStyle = between(dark, light, 0.5, 0.8); ctx.fillRect(px + bw * 0.55, y + 3, bw * 0.3, bh - 6); } // burst off
      } else { ctx.fillStyle = between(dark, '#000000', 0.2, 0.25); ctx.fillRect(px + inset, y + bh - 5, bw - inset * 2, 3); }
    });
  }
  age(ctx, w, h, random, style.tones, { runs: glazed ? 26 : 16, aged });
}

function drawRock(pair, w, h, style, aged) {
  const [main, dark, light] = style.tones;
  const { color: ctx, bump } = pair;
  const random = dice(97);
  ctx.fillStyle = main; ctx.fillRect(0, 0, w, h);
  bump.fillStyle = '#6a6a6a'; bump.fillRect(0, 0, w, h);
  for (let i = 0; i < 420; i++) { // facets: a lit upper edge and a shadow below
    const [x, y, r] = [random() * w, random() * h, 14 + random() * 74];
    const corners = 4 + Math.floor(random() * 3); const turn = random() * 6;
    const points = Array.from({ length: corners }, (_, k) => { const a = turn + (k / corners) * Math.PI * 2; const d = r * (0.6 + random() * 0.55); return [Math.cos(a) * d * 1.25, Math.sin(a) * d * 0.8]; });
    const lit = random();
    const [color, level] = lit < 0.42 ? [between(main, dark, 0.3 + random() * 0.5, 0.75), '#505050'] : lit < 0.86 ? [between(main, light, random() * 0.32, 0.7), '#848484'] : [between(dark, '#000000', 0.4, 0.7), '#343434'];
    wrapped(w, 0, x, y, r * 1.6, (px, py) => {
      const shape = path(points.map(([a, b]) => [px + a, py + b]));
      pair.fill(shape, color, level);
      pair.line(shape, between(dark, '#000000', 0.3, 0.35), 1.6);
    });
  }
  for (let i = 0; i < 9; i++) { // veins that glitter a little
    let [x, y] = [random() * w, random() * h]; const points = [[x, y]];
    for (let k = 0; k < 7; k++) { x += (random() - 0.35) * 46; y += (random() - 0.5) * 70; points.push([x, y]); }
    wrapped(w, 0, 0, 0, w, (dx) => { const line = new Path2D(); points.forEach(([a, b], k) => (k ? line.lineTo(a + dx, b) : line.moveTo(a + dx, b))); pair.line(line, between(light, '#d8b46a', 0.55, 0.32), 1.4 + random() * 2, '#a0a0a0'); });
  }
  age(ctx, w, h, random, style.tones, { runs: 10, aged });
}

/** The wall of a depth, on a sheet that covers its whole height. */
export function drawCellarWall(pair, w, h, style, aged) {
  if (style.wall === 'rock') drawRock(pair, w, h, style, aged);
  else drawBrick(pair, w, h, style, aged, style.wall === 'glazed');
  return pair;
}

/** The ground of a depth. */
export function drawGround(pair, s, style) {
  const [main, dark, light] = style.soil;
  const { color: ctx, bump } = pair;
  const random = dice(style.ground.length * 131);
  ctx.fillStyle = between(dark, '#000000', 0.25); ctx.fillRect(0, 0, s, s);
  bump.fillStyle = '#3c3c3c'; bump.fillRect(0, 0, s, s);
  if (style.ground === 'gravel') {
    ctx.fillStyle = main; ctx.fillRect(0, 0, s, s);
    bump.fillStyle = '#6a6a6a'; bump.fillRect(0, 0, s, s);
    for (let i = 0; i < 90; i++) { const [x, y, r] = [random() * s, random() * s, 20 + random() * 70]; wrapped(s, s, x, y, r, (px, py) => { const spot = ctx.createRadialGradient(px, py, 1, px, py, r); const tone = random() < 0.6 ? between(dark, '#000000', 0.1, 0.3) : between(light, main, 0.4, 0.2); spot.addColorStop(0, tone); spot.addColorStop(1, 'rgba(0,0,0,0)'); ctx.fillStyle = spot; ctx.fillRect(px - r, py - r, r * 2, r * 2); }); }
    for (let i = 0; i < 1500; i++) {
      const [x, y, r] = [random() * s, random() * s, 1.2 + random() ** 3 * 9];
      const tone = random(); const points = Array.from({ length: 5 }, (_, k) => { const a = (k / 5) * Math.PI * 2 + tone; const d = r * (0.7 + random() * 0.5); return [Math.cos(a) * d, Math.sin(a) * d]; });
      wrapped(s, s, x, y, r * 2, (px, py) => pair.fill(path(points.map(([a, b]) => [px + a, py + b])), tone < 0.5 ? between(main, dark, tone) : between(main, light, (tone - 0.5) * 1.3), tone < 0.5 ? '#5c5c5c' : '#929292'));
    }
    return pair;
  }
  // Stones in courses: flags of many widths, or big square slabs that stand under water now and then.
  const wet = style.ground === 'slabs';
  const rows = wet ? 3 : 5; const high = s / rows;
  for (let row = 0; row < rows; row++) {
    const count = wet ? 3 : 3 + (row % 2); const shift = row * (wet ? s / 6 : 47);
    const cuts = Array.from({ length: count }, (_, k) => (k / count) * s + (wet ? 0 : (random() - 0.5) * (s / count) * 0.45));
    cuts.forEach((from, k) => {
      const to = k + 1 < count ? cuts[k + 1] : cuts[0] + s; const [tone, chip] = [random(), random()]; const seam = wet ? 2.4 : 3.2;
      const color = tone < 0.4 ? between(main, dark, tone) : between(main, light, (tone - 0.4) * 0.5);
      wrapped(s, 0, from + shift, 0, s, (px) => {
        const [l, r, t, b] = [px + seam, px + to - from - seam, row * high + seam, (row + 1) * high - seam];
        pair.fill(path([[l + chip * 9, t], [r, t + (1 - chip) * 4], [r - chip * 5, b], [l, b - chip * 7]]), color, ['#7a7a7a', '#828282', '#8a8a8a'][Math.floor(tone * 3)]);
      });
    });
  }
  for (let i = 0; i < 1400; i++) { const [x, y] = [random() * s, random() * s]; ctx.fillStyle = random() < 0.5 ? between(dark, '#000000', 0.3, 0.3) : between(light, '#ffffff', 0.1, 0.12); ctx.fillRect(x, y, 1 + random() * 3, 1 + random() * 2); }
  for (let i = 0; i < (wet ? 8 : 4); i++) {
    const [x, y, r] = [random() * s, random() * s, 40 + random() * 90];
    wrapped(s, s, x, y, r, (px, py) => { const damp = ctx.createRadialGradient(px, py, r * 0.2, px, py, r); damp.addColorStop(0, between(dark, '#000000', 0.45, 0.6)); damp.addColorStop(0.8, between(dark, '#000000', 0.45, 0.35)); damp.addColorStop(1, 'rgba(0,0,0,0)'); ctx.fillStyle = damp; ctx.fillRect(px - r, py - r, r * 2, r * 2); });
  }
  return pair;
}
