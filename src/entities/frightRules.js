// Small frights: which wardrobes are taken, and when somebody stands at the window. Pure rules. The flowers of the winter garden are in flowerRules.js.

/** Whether this wardrobe is taken when it is opened for the first time: about one in fifteen, from Door 12 on. */
export const isTaken = (roomNum, index, seed) => roomNum >= 12 && ((seed % 9973) * 31 + roomNum * 17 + index * 7) % 15 === 0;

/** Whether somebody stands at the window in this flash of lightning. `n` counts the flashes near a window. */
export const someoneAtWindow = (n) => n % 4 === 2;

/** The best window for it: in front of you, neither at your nose nor lost in the dark. `windows` and `me` are { x, z }, `look` is a direction. */
export function windowInSight(windows, me, look) {
  let best = null;
  for (const one of windows) {
    const dx = one.x - me.x; const dz = one.z - me.z;
    const away = Math.hypot(dx, dz);
    if (away < 2.5 || away > 15) continue;
    const dot = (dx * look.x + dz * look.z) / (away * (Math.hypot(look.x, look.z) || 1));
    if (dot > 0.8 && (!best || away < best.away)) best = { window: one, away };
  }
  return best?.window ?? null;
}
