// Who may use Admin commands. The browser and the server both import this file.
// Always pass the signed-in username and the role stored on that account, never a nickname or display name.

/** These accounts always have every command. */
export const ADMIN_USERNAMES = new Set(['hunao', 'des', 'hanako', 'zyro', 'tetoidk']);

export function isAdminUsername(username) {
	// Plain characters only: some letters of other alphabets turn into ours when they are made small.
	return typeof username === 'string' && /^[\x20-\x7E]+$/.test(username) && ADMIN_USERNAMES.has(username.trim().toLowerCase());
}

/** What /role can give. There is one role: whoever is no Owner is an ordinary player. "Player" takes the role away again. */
export const ASSIGNABLE_ROLES = ['Owner', 'Player'];

/** What an Owner can do. Ordinary players have no commands. */
export const ROLE_COMMANDS = {
	Owner: [
		'tp', 'bring', 'open',
		'god', 'noclip', 'heal', 'damage', 'revive',
		'give', 'fuel', 'gold', 'inventory',
		'spawn', 'kill', 'entities',
		'speed', 'stats', 'seed', 'restart', 'role',
	],
};
/** Harmless commands that come with the role. */
const BASIC = ['help', 'roles', 'rooms', 'where', 'clear', 'close', 'terminal'];

/** Finds a role however it was typed: "owner", "Player". Roles of earlier versions are no roles any more. */
export function findRole(text) {
	const wanted = String(text ?? '').trim().toLowerCase();
	return ASSIGNABLE_ROLES.find((role) => role.toLowerCase() === wanted) ?? null;
}

/**
 * The set of commands an account may run. Empty for ordinary players and for anyone signed out.
 * `byName: false` is for the online accounts of the one-file game, where no server checks who takes a name first
 * (anybody could sign up as a name on the list): for them only the role stored for that account counts.
 */
export function commandsFor(username, role, { byName = true } = {}) {
	if (typeof username !== 'string' || !username) return new Set();
	const name = byName && isAdminUsername(username) ? 'Owner' : findRole(role);
	const granted = name && Object.hasOwn(ROLE_COMMANDS, name) ? ROLE_COMMANDS[name] : null;
	return new Set(granted ? [...granted, ...BASIC] : []);
}
