// Fading between a creature's clips, from wherever each one is. The mixer's own cross-fade jumps when a clip is left
// while it is still coming in (standing, walking and running follow each other in a tenth of a second).

/** One frame: the clip being played comes in at an even pace, the others give way so that together they stay whole. */
export function stepFades(fading, current, dt, seconds) {
  if (fading.size < 2 && current.weight >= 1) return;
  const next = seconds > 0 ? Math.min(1, current.weight + dt / seconds) : 1;
  let others = 0;
  fading.forEach((action) => { if (action !== current) others += action.weight; });
  fading.forEach((action) => {
    if (action === current) return;
    const weight = others > 0 ? (action.weight * (1 - next)) / others : 0;
    action.setEffectiveWeight(weight);
    if (weight > 0.001) return;
    action.stop();
    fading.delete(action);
  });
  current.setEffectiveWeight(others > 0 ? next : 1);
}
