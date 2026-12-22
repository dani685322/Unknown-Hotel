// Playing without an account. A guest has a name that nobody else is using, no password, no commands, and nothing that is stored.
import { isAdminUsername } from '../Secret Folder/UsernameAdmin.js';

export const GUESTS = { most: 100, perAddress: 12, everyMs: 10 * 60 * 1000, staysMs: 12 * 60 * 60 * 1000 };

/** Names such as "Guest-417" are given out by the server, so nobody can sign up with one. */
export const isGuestName = (username) => typeof username === 'string' && /^guest-/i.test(username);

/**
 * The name a guest gets: the one they typed, or a number. `taken` tells whether an account or another guest has a name already;
 * the names with Owner powers are never free, not even with a number behind them.
 */
export function guestName(wish, taken, isOwner = () => false, random = Math.random) {
  const plain = typeof wish === 'string' ? wish.replace(/[^A-Za-z0-9_]/g, '').slice(0, 14) : '';
  const own = plain && !isAdminUsername(plain) && !isOwner(plain) ? plain : '';
  for (let i = 0; own && i < 20; i++) {
    const name = `${own}${i ? `-${i + 1}` : ''}`;
    if (!taken(name)) return name;
  }
  for (let i = 0; i < 50; i++) {
    const name = `Guest-${100 + Math.floor(random() * 9900)}`;
    if (!taken(name)) return name;
  }
  return null;
}

/** Decides whether one more guest may come in from an address. Keeps its own list of when the last ones came. */
export function createGuestDoor() {
  const came = new Map(); // address → times
  return {
    mayEnter(address, guestsNow, now = Date.now()) {
      if (guestsNow >= GUESTS.most) return false;
      for (const [from, times] of came) if (times.at(-1) < now - GUESTS.everyMs) came.delete(from);
      const times = (came.get(address) ?? []).filter((time) => time > now - GUESTS.everyMs);
      if (times.length >= GUESTS.perAddress) return false;
      came.set(address, [...times, now]);
      return true;
    },
  };
}
