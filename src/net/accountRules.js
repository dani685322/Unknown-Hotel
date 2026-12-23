// Names for the online accounts of the one-file game. Firebase signs people in with an e-mail address, so a username
// becomes an address that no mailbox has; firebase/database.rules.json makes the same address out of a name. No browser here.
import { isAdminUsername } from '../../Secret Folder/UsernameAdmin.js';

export const ACCOUNT_DOMAIN = 'players.unknownhalls.invalid';
export const ACCOUNT_NAME = /^[A-Za-z0-9_]{3,14}$/;
export const PASSWORD_LENGTH = 6; // the least Firebase takes

/** What is wrong with a username and password, in words, or '' when they will do. */
export function accountProblem(name, password) {
  if (!ACCOUNT_NAME.test(String(name ?? ''))) return 'Usernames are 3 to 14 letters, digits or _.';
  if (String(password ?? '').length < PASSWORD_LENGTH) return `Use a password of at least ${PASSWORD_LENGTH} characters.`;
  return '';
}

export const accountEmail = (name) => `${String(name).trim().toLowerCase()}@${ACCOUNT_DOMAIN}`;

/**
 * The name a guest gets: the one they typed, unless an account has it or it is one of the Owner names, else a number.
 * `taken(name)` answers whether an account has the name.
 */
export async function guestNameFor(wish, taken, random = Math.random) {
  const plain = String(wish ?? '').replace(/[^A-Za-z0-9_]/g, '').slice(0, 14);
  if (plain && !isAdminUsername(plain) && !(await taken(plain))) return plain;
  return `Guest-${100 + Math.floor(random() * 9900)}`; // accounts cannot have the dash
}

// Firebase does not say which of the two was wrong, or that there is no such account yet: the message has to allow for all three.
const WRONG = 'Wrong username or password. No account online yet? Choose Sign up.';
const MESSAGES = {
  'auth/email-already-in-use': 'That username is taken. Log in instead, or pick another.',
  'auth/invalid-credential': WRONG,
  'auth/wrong-password': WRONG,
  'auth/user-not-found': WRONG,
  'auth/invalid-email': 'That username cannot be used.',
  'auth/weak-password': `Use a password of at least ${PASSWORD_LENGTH} characters.`,
  'auth/too-many-requests': 'Too many tries. Wait a minute and try again.',
  'auth/network-request-failed': 'The online service could not be reached. Check the internet.',
  'auth/operation-not-allowed': 'Accounts are not switched on for this game yet.',
  'auth/user-disabled': 'This account was switched off.',
  'db/timeout': 'The online service did not answer. Check the internet.',
};

export function authMessage(error) {
  return MESSAGES[error?.code] ?? `That did not work (${error?.code ?? error?.message ?? 'unknown error'}).`;
}
