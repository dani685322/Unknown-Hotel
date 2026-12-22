// Who may use Admin commands. The browser and the server both import this file.
// Always pass the signed-in username and the role stored on that account, never a nickname or display name.

/** These accounts always have every command. */
export const ADMIN_USERNAMES = new Set(['hunao', 'des', 'hanako', 'zyro', 'tetoidk']);

export function isAdminUsername(username) {
	// Plain characters only: some letters of other alphabets turn into ours when they are made small.
	return typeof username === 'string' && /^[\x20-\x7E]+$/.test(username) && ADMIN_USERNAMES.has(username.trim().toLowerCase());
}

export const CHAT_ROLES = [
	'Owner GF',
	'Owner Brother',
	'Co-Owner',
	'Princess',
	'Server Maintenance',
	'Server Booster',
	'Admin',
	'Super Admin',
];

/** Every role that /role can give. "Player" takes a role away again. */
export const ASSIGNABLE_ROLES = ['Owner', ...CHAT_ROLES, 'Player'];

const TRAVEL = ['tp', 'bring', 'open'];
const PLAYER = ['god', 'noclip', 'heal', 'damage', 'revive'];
const ITEMS = ['give', 'fuel', 'gold', 'inventory'];
const ENTITIES = ['spawn', 'kill', 'entities'];
const EVERYTHING = [...TRAVEL, ...PLAYER, ...ITEMS, ...ENTITIES, 'speed', 'stats', 'seed', 'restart'];
/** Harmless commands that come with any role. */
const BASIC = ['help', 'roles', 'rooms', 'where', 'clear', 'close', 'terminal'];

/** Edit this table to change what a role can do. Only owners can hand out roles. */
export const ROLE_COMMANDS = {
	Owner: [...EVERYTHING, 'role'],
	'Co-Owner': EVERYTHING,
	'Super Admin': [...TRAVEL, ...PLAYER, ...ITEMS, ...ENTITIES, 'speed', 'stats'],
	Admin: [...TRAVEL, 'heal', 'revive', ...ITEMS, ...ENTITIES],
	'Server Maintenance': ['stats', 'seed', 'restart', 'speed', 'kill', 'entities'],
	'Owner GF': ['open', ...PLAYER, ...ITEMS],
	'Owner Brother': ['open', ...PLAYER, ...ITEMS],
	Princess: ['open', ...PLAYER, ...ITEMS],
	'Server Booster': ['heal', 'fuel', 'inventory', 'stats'],
};

/** Finds a role however it was typed: "co-owner", "Owner GF", "player". */
export function findRole(text) {
	const wanted = String(text ?? '').trim().toLowerCase();
	return ASSIGNABLE_ROLES.find((role) => role.toLowerCase() === wanted) ?? null;
}

/** The set of commands an account may run. Empty for ordinary players and for anyone signed out. */
export function commandsFor(username, role) {
	if (typeof username !== 'string' || !username) return new Set();
	const name = isAdminUsername(username) ? 'Owner' : findRole(role);
	const granted = name && Object.hasOwn(ROLE_COMMANDS, name) ? ROLE_COMMANDS[name] : null;
	return new Set(granted ? [...granted, ...BASIC] : []);
}
