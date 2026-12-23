// Which way this page plays together: through this project's own server when the page came from it, else online
// through Firebase (the one-file game on a Chromebook, and the copy on GitHub Pages).
import { FIREBASE_CONFIG } from './firebaseConfig.js';

export async function findBackend({ location = globalThis.location, fetch = globalThis.fetch, config = FIREBASE_CONFIG } = {}) {
  if (!config?.apiKey || !location) return 'server';
  if (location.protocol === 'file:') return 'cloud';
  try {
    const response = await fetch(`${location.origin}/api/health`, { signal: AbortSignal.timeout(4000) });
    if (response.ok && (await response.json())?.service === 'Unknown Hotel multiplayer server') return 'server';
  } catch { /* nothing like a server answers there */ }
  return 'cloud';
}
