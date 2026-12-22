// A file that does not come at once is asked for again: the network of a school is sometimes away for a second.
const PAUSES = [500, 1500]; // milliseconds before the second and the third try

/** Runs `load` up to three times and passes on the last error. */
export async function patiently(load, pauses = PAUSES) {
  for (const pause of pauses) {
    try { return await load(); } catch { await new Promise((resolve) => setTimeout(resolve, pause)); }
  }
  return load();
}
