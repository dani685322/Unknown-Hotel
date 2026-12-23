// What a party allows. The project's own server (server/index.js) and the online parties of the one-file game
// (CloudClient.js, which has no server to decide, so every player's game checks for itself) both go by this.
// No browser and no Node in here.

export const PLACES = 4;
export const DIFFICULTIES = ['Easy', 'Normal', 'Hard', 'Extreme', 'Hell'];
/** Letters and digits of a party code, without the ones that look alike. */
export const CODE_LETTERS = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789';
export const CODE_LENGTH = 6;
export const BUDDY = 'Bot 1'; // the hotel has room for one companion
export const START_MS = 2500; // a second click on the start button counts for nothing
export const DOOR_MS = 700; // nobody can cross even the shortest room faster, so a flood of opened doors is cheating
export const CHAT_MS = 700;
export const CHAT_LENGTH = 80;
export const COOP_LENGTH = 4096; // characters in one message
export const COOP_MESSAGES_PER_SECOND = 40;

export const COOP_FROM_ANYONE = new Set(['state', 'doorOpened', 'puzzle', 'gesture', 'helpUp', 'chat', 'hello']);
export const COOP_FROM_LEADER = new Set(['spawnEntity', 'welcome', 'warp']);
// The same messages, accepted from a member whose account role allows the matching Admin command.
export const COOP_FROM_ROLE = { spawnEntity: 'spawn', warp: 'tp' };
// Admin commands that may be carried out in other party members' games.
export const COOP_ADMIN_COMMANDS = new Set(['god', 'noclip', 'heal', 'damage', 'revive', 'give', 'fuel', 'gold', 'kill', 'speed']);

/**
 * Whether a shared-run message may be passed on. `leader` says whether its sender leads the party, and `may(command)`
 * whether the sender's account may use an Admin command.
 */
export function mayRelayCoop(data, { leader, may }) {
  if (COOP_FROM_ANYONE.has(data.type)) return true;
  if (COOP_FROM_LEADER.has(data.type) && leader) return true;
  if (Object.hasOwn(COOP_FROM_ROLE, data.type)) return may(COOP_FROM_ROLE[data.type]);
  if (data.type !== 'admin' || !COOP_ADMIN_COMMANDS.has(data.command)) return false;
  if (!Array.isArray(data.args) || data.args.length > 4 || data.args.some((arg) => typeof arg !== 'string' || arg.length > 32)) return false;
  return may(data.command);
}

const SLURS = /\b(faggot|nigger|kike|chink|spic|tranny|whore)\b/gi;

export function filterChat(text) {
  return String(text)
    .replace(SLURS, (word) => '*'.repeat(word.length))
    .replace(/https?:\/\/\S+/gi, '[link removed]')
    .slice(0, 500);
}
