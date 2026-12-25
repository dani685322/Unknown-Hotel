// src/core/mouseLock.js: the mouse lock of the game's canvas. When it is lost, and what the player is shown about it.

/**
 * Follows the pointer lock of the canvas. A lock the canvas held and then lost without the game asking for it (Escape, another
 * window, the browser taking it away) is a loss. The game asks for its own releases before it opens a menu, the chat, the Admin
 * terminal or the morning; those are not losses. Neither is the lever board closing itself (`busy`). A view that was only dragged
 * never held the lock, so there is nothing to lose.
 */
export class MouseLock {
  constructor() {
    this.held = false; // the canvas held the lock at the last change
    this.askedAway = false; // the game let the lock go on purpose, and the change that follows is not a loss
    this.lost = false; // lost without the game asking, and not won back since
  }

  /** The game is about to let the mouse go itself. */
  askToLetGo() {
    this.askedAway = true;
  }

  /** The lock moved. `caught` says whether the canvas holds it now. */
  change(caught, { busy = false } = {}) {
    if (caught) {
      this.held = true;
      this.askedAway = false;
      this.lost = false;
      return;
    }
    const lostNow = this.held && !this.askedAway && !busy;
    this.held = false;
    this.askedAway = false;
    if (lostNow) this.lost = true;
  }

  /** A new night starts: a loss from the night before does not freeze this one. */
  reset() {
    this.lost = false;
  }
}

/**
 * What the player is shown while the mouse is let go in a night: the veil that a solo night waits behind, the plate of a party that
 * plays on, or nothing. Only while alive: the down screen has its own, and nobody is steering while lying on the floor.
 */
export function mouseNotice({ lost, solo, alive }) {
  if (!lost || !alive) return null;
  return solo ? 'veil' : 'plate';
}
