// A fine weave for carpet and wallpaper, stamped once onto the pictures of graphics/wallpaper.js.
// It costs nothing while the game runs, and from a few metres away it blends into the colour.

const SIDE = 64;
const stamps = new Map();

/** A small square of light and dark threads that repeats without a seam. */
function stamp(kind) {
  if (stamps.has(kind)) return stamps.get(kind);
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = SIDE;
  const context = canvas.getContext('2d');
  let seed = kind === 'carpet' ? 11 : 23;
  const random = () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647; };
  const dot = (tone, x, y, wide = 1, high = 1) => {
    context.fillStyle = tone > 0 ? `rgba(255,222,188,${tone})` : `rgba(0,0,0,${-tone})`;
    context.fillRect(x, y, wide, high);
  };
  if (kind === 'carpet') { // knotted tufts in rows, every one a little lighter or darker, with its shadow below
    for (let y = 0; y < SIDE; y += 4) for (let x = 0; x < SIDE; x += 4) {
      const shift = (y / 4) % 2 ? 2 : 0;
      const tone = (random() - 0.5) * 0.34;
      dot(tone, (x + shift) % SIDE, y, 3, 3);
      dot(-0.22, (x + shift) % SIDE, y + 3, 4, 1);
    }
  } else { // paper pressed like linen: threads both ways, each of its own strength
    for (let x = 0; x < SIDE; x += 4) { dot(-0.06 - random() * 0.1, x, 0, 1, SIDE); dot(random() * 0.045, x + 2, 0, 1, SIDE); }
    for (let y = 0; y < SIDE; y += 4) dot(-random() * 0.09, 0, y, SIDE, 1);
    for (let i = 0; i < 150; i++) dot((random() - 0.6) * 0.16, Math.floor(random() * SIDE), Math.floor(random() * SIDE), 1, 3);
  }
  stamps.set(kind, canvas);
  return canvas;
}

/** Stamps `kind` ('carpet' or 'paper') over the colours of a picture and hands the picture back. */
export function weave(pair, kind) {
  const context = pair.color;
  if (!kind || !context.createPattern) return pair;
  context.save();
  context.fillStyle = context.createPattern(stamp(kind), 'repeat');
  context.fillRect(0, 0, context.canvas.width, context.canvas.height);
  context.restore();
  return pair;
}
