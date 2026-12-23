// Entry point for the page in index.html. The catalog stays lightweight; the
// Three.js runtime is loaded only after a player opens a game view.
const isPlayView = new URLSearchParams(location.search).get('play') === '1';
const requestedGame = new URLSearchParams(location.search).get('game') || 'unknown-halls';
document.body.classList.toggle('platform-view', !isPlayView);
document.body.classList.toggle('creator-view', isPlayView && requestedGame !== 'unknown-halls');

// Title-screen buttons only work once the engine module has loaded. Never leave them silently dead:
// show progress while loading and a readable error if loading or startup fails.
function setStartStatus(message, isError = false) {
  const status = document.getElementById('game-start-status');
  if (!status) return;
  status.hidden = !message;
  status.textContent = message;
  status.dataset.kind = isError ? 'error' : 'info';
}

function reportStartupFailure(reason) {
  if (window.doorsGame) return; // the engine is up; in-game errors are handled elsewhere
  const text = reason instanceof Error ? reason.message : String(reason ?? 'unknown error');
  console.error('Unknown Halls failed to start:', reason);
  setStartStatus(`The game could not start: ${text}. Reload the page, or open http://localhost:5173 in Chrome or Edge if you are using an embedded browser.`, true);
}

if (isPlayView) {
  window.addEventListener('error', (event) => reportStartupFailure(event.error ?? event.message));
  window.addEventListener('unhandledrejection', (event) => reportStartupFailure(event.reason));
  if (requestedGame === 'unknown-halls') {
    const loading = 'Loading the 3D engine…';
    setStartStatus(loading);
    import('./legacyGame.js')
      .then(() => { if (window.doorsGame && document.getElementById('game-start-status')?.textContent === loading) setStartStatus(''); }) // the game may have put news of its own there
      .catch(reportStartupFailure);
  } else {
    import('./ui/CreatorGameView.js').then(({ default: CreatorGameView }) => {
      new CreatorGameView(document.getElementById('platform-shell'), requestedGame);
    }).catch(reportStartupFailure);
  }
} else {
  import('./ui/PlatformShell.js').then(({ default: PlatformShell }) => {
    new PlatformShell(document.getElementById('platform-shell'));
  }).catch((error) => {
    console.error('Unknown Halls launcher failed to load:', error);
    const shell = document.getElementById('platform-shell');
    if (shell) shell.textContent = `The launcher could not load: ${error instanceof Error ? error.message : error}. Reload the page.`;
  });
}
