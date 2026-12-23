// APEX: a group chat of our own beside the game, opened from the launcher. It has its own tables, its own addresses
// under /api/apex/ and its own live connection at /ws/apex. The game's chat is left as it is; blocks and reports are
// shared with it.
//
// What holds everywhere in here:
//  - rights come from the signed-in account, never from anything a request says about who it is;
//  - a space is read by its members only, a direct message by its two people only;
//  - what somebody wrote is kept as plain text, and the page shows it as plain text;
//  - every value that comes from outside goes into the database as a bound parameter.
import crypto from 'node:crypto';
import { WebSocket } from 'ws';

export const APEX = { text: 500, lines: 20, reason: 160, page: 40, made: 5, joined: 30, channels: 20, spaceName: 30, channelName: 24, windows: 6 };

/** How often: [so many times, within so many milliseconds], counted for each account. */
export const RATES = {
  request: [150, 10_000],
  say: [5, 5_000],
  sayMinute: [40, 60_000],
  typing: [1, 1_500],
  join: [8, 60_000],
  make: [6, 10 * 60_000],
  manage: [20, 60_000],
  report: [5, 60_000],
  connect: [30, 60_000], // each one is told to everybody
};

const HOUSE = { name: 'Unknown Halls', channels: ['front-desk', 'find-a-party', 'lost-and-found'] };
const FIRST_CHANNELS = ['lobby', 'plans', 'anything-else'];
const CODE_LETTERS = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789';
const CODE_SHAPE = /^[A-HJ-NP-Z2-9]{8}$/;
/** Stands in a report for the words of a direct message, which the Owner is not one of the two people of. */
const KEPT_PRIVATE = '(A direct message. Its words stay between its two people.)';
// Control characters, and the unseen marks that can turn writing round or make one name look like another.
const UNSEEN = /[\u0000-\u0008\u000B-\u001F\u007F-\u009F\u00AD\u061C\u180E\u200B\u200C\u200E\u200F\u2028-\u202E\u2060-\u2069\uFEFF]/g;
// Something a person can see: not only spaces, marks that take no room of their own, and letters drawn as nothing.
const VISIBLE = /[^\s\p{Cc}\p{Cf}\p{M}\u115F\u1160\u2800\u3164\uFFA0]/u;
const BLANK_LETTERS = /[\u115F\u1160\u2800\u3164\uFFA0]/g; // taken out of names altogether
const BODY_BYTES = 8192;

class Refusal extends Error {
  constructor(status, message) { super(message); this.status = status; }
}
const refuse = (status, message) => { throw new Refusal(status, message); };

export function createLimiter() {
  const times = new Map(); // "kind name" → when
  return (kind, who, now = Date.now()) => {
    const [most, within] = RATES[kind];
    const key = `${kind} ${who}`;
    const recent = (times.get(key) ?? []).filter((time) => time > now - within);
    const allowed = recent.length < most;
    if (allowed) recent.push(now);
    times.set(key, recent);
    return allowed;
  };
}

async function readBody(request) {
  const parts = [];
  let size = 0;
  for await (const part of request) {
    size += part.length;
    if (size <= BODY_BYTES) parts.push(part);
  }
  if (size > BODY_BYTES) refuse(413, 'That is too much at once.');
  let value;
  try { value = JSON.parse(Buffer.concat(parts).toString('utf8') || '{}'); } catch { refuse(400, 'That was not understood.'); }
  if (!value || typeof value !== 'object' || Array.isArray(value)) refuse(400, 'That was not understood.');
  return value;
}

const fromQuery = (query) => ({
  ...(query.has('channel') ? { channel: Number(query.get('channel')) } : {}),
  ...(query.has('with') ? { with: query.get('with') } : {}),
  space: Number(query.get('space')),
  before: Number(query.get('before')),
});

const isId = (value) => Number.isSafeInteger(value) && value > 0;
const publicMessage = (row) => ({ id: row.id, username: row.username, text: row.text, sentAt: row.sentAt, editedAt: row.editedAt ?? null });

export function createApex({ database, sessions, authorize, filterChat, chatRole, sendJson }) {
  database.exec(`
    CREATE TABLE IF NOT EXISTS apex_spaces (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      name TEXT NOT NULL,
      maker TEXT NOT NULL,
      invite_code TEXT UNIQUE,
      created_at INTEGER NOT NULL
    );
    CREATE TABLE IF NOT EXISTS apex_members (
      space_id INTEGER NOT NULL,
      username TEXT NOT NULL,
      joined_at INTEGER NOT NULL,
      PRIMARY KEY(space_id, username)
    );
    CREATE TABLE IF NOT EXISTS apex_channels (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      space_id INTEGER NOT NULL,
      name TEXT NOT NULL,
      created_at INTEGER NOT NULL,
      UNIQUE(space_id, name)
    );
    CREATE TABLE IF NOT EXISTS apex_talks (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      user_a TEXT NOT NULL,
      user_b TEXT NOT NULL,
      UNIQUE(user_a, user_b)
    );
    CREATE TABLE IF NOT EXISTS apex_messages (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      channel_id INTEGER,
      talk_id INTEGER,
      username TEXT NOT NULL,
      text TEXT NOT NULL,
      created_at INTEGER NOT NULL,
      edited_at INTEGER
    );
    CREATE TABLE IF NOT EXISTS apex_reads (
      username TEXT NOT NULL,
      place TEXT NOT NULL,
      last_id INTEGER NOT NULL,
      PRIMARY KEY(username, place)
    );
    CREATE TABLE IF NOT EXISTS apex_reports (
      message_id INTEGER NOT NULL,
      reporter TEXT NOT NULL,
      PRIMARY KEY(message_id, reporter)
    );
    CREATE INDEX IF NOT EXISTS idx_apex_members_username ON apex_members(username);
    CREATE INDEX IF NOT EXISTS idx_apex_messages_channel ON apex_messages(channel_id, id);
    CREATE INDEX IF NOT EXISTS idx_apex_messages_talk ON apex_messages(talk_id, id);
  `);

  const statements = new Map();
  const query = (sql) => statements.get(sql) ?? statements.set(sql, database.prepare(sql)).get(sql);
  const get = (sql, ...values) => query(sql).get(...values);
  const all = (sql, ...values) => query(sql).all(...values);
  const run = (sql, ...values) => query(sql).run(...values);
  const together = (work) => {
    database.exec('BEGIN IMMEDIATE');
    try {
      const result = work();
      database.exec('COMMIT');
      return result;
    } catch (error) {
      database.exec('ROLLBACK');
      throw error;
    }
  };

  const limit = createLimiter();
  const slow = (kind, me) => { if (!limit(kind, me.key)) refuse(429, 'Slow down a little, and try again in a moment.'); };

  const addChannelRow = (spaceId, name) => Number(run('INSERT INTO apex_channels (space_id, name, created_at) VALUES (?, ?, ?)', spaceId, name, Date.now()).lastInsertRowid);
  const addMemberRow = (spaceId, key) => run('INSERT OR IGNORE INTO apex_members (space_id, username, joined_at) VALUES (?, ?, ?)', spaceId, key, Date.now());

  // The one built-in space has no maker: the site's Owner looks after it. Everybody who opens APEX is in it.
  let house = get("SELECT id FROM apex_spaces WHERE maker = ''")?.id;
  if (!house) {
    house = together(() => {
      const id = Number(run("INSERT INTO apex_spaces (name, maker, invite_code, created_at) VALUES (?, '', NULL, ?)", HOUSE.name, Date.now()).lastInsertRowid);
      for (const name of HOUSE.channels) addChannelRow(id, name);
      return id;
    });
  }

  // ---- who is who, and what is theirs ----

  const account = (session) => ({ key: session.username.toLowerCase(), name: session.username, owner: chatRole(session.username) === 'Owner' });
  const nameOf = (key) => get('SELECT username FROM users WHERE lower(username) = ?', key)?.username ?? key;
  const isBlocked = (blocker, blocked) => Boolean(get('SELECT 1 FROM chat_blocks WHERE blocker = ? AND blocked = ?', blocker, blocked));
  const isMember = (key, spaceId) => Boolean(get('SELECT 1 FROM apex_members WHERE space_id = ? AND username = ?', spaceId, key));
  const runs = (me, space) => (space.maker ? space.maker === me.key : me.owner);

  function spaceOf(me, id) {
    const space = isId(id) && get('SELECT s.id, s.name, s.maker FROM apex_spaces s JOIN apex_members m ON m.space_id = s.id AND m.username = ? WHERE s.id = ?', me.key, id);
    return space || refuse(404, 'That space is not one of yours.');
  }

  function channelOf(me, id) {
    const channel = isId(id) && get('SELECT c.id, c.name, c.space_id AS spaceId, s.maker FROM apex_channels c JOIN apex_spaces s ON s.id = c.space_id JOIN apex_members m ON m.space_id = s.id AND m.username = ? WHERE c.id = ?', me.key, id);
    return channel || refuse(404, 'There is no such channel for you.');
  }

  /** Somebody to write to: an account that has been on APEX, and not yourself. */
  function personOf(me, name) {
    const found = typeof name === 'string' && name.length <= 64
      && get('SELECT u.username FROM users u JOIN apex_members m ON m.space_id = ? AND m.username = lower(u.username) WHERE lower(u.username) = lower(?)', house, name.trim());
    if (!found || found.username.toLowerCase() === me.key) refuse(404, 'Nobody of that name is on APEX.');
    return found.username;
  }

  const talkOf = (first, second) => get('SELECT id FROM apex_talks WHERE user_a = ? AND user_b = ?', ...[first, second].sort())?.id ?? null;

  /** The channel or the direct talk a request means, only if this account may be there. `column` is one of two fixed words. */
  function placeOf(me, from) {
    if (from.channel !== undefined && from.with === undefined) {
      const channel = channelOf(me, from.channel);
      return { channel, column: 'channel_id', id: channel.id, mark: `c:${channel.id}` };
    }
    if (from.with !== undefined && from.channel === undefined) {
      const other = personOf(me, from.with);
      const id = talkOf(me.key, other.toLowerCase());
      return { other, column: 'talk_id', id, mark: id && `t:${id}` };
    }
    return refuse(400, 'Say where: a channel or a person.');
  }

  const messageRow = (id) => (isId(id) ? get('SELECT id, channel_id AS channelId, talk_id AS talkId, username, text, created_at AS sentAt, edited_at AS editedAt FROM apex_messages WHERE id = ?', id) : undefined);
  const gone = () => refuse(404, 'That message is not there.');

  /** A message this account may see. One they may not see is answered exactly like one that does not exist. */
  function seen(me, id) {
    const row = messageRow(id) ?? gone();
    if (row.channelId) {
      if (!get('SELECT 1 FROM apex_channels c JOIN apex_members m ON m.space_id = c.space_id AND m.username = ? WHERE c.id = ?', me.key, row.channelId)) gone();
    } else if (!get('SELECT 1 FROM apex_talks WHERE id = ? AND (user_a = ? OR user_b = ?)', row.talkId, me.key, me.key)) gone();
    return row;
  }

  // ---- the live connection ----

  const live = new Set(); // { socket, token, me }, signed in
  const online = (key) => [...live].some((one) => one.me.key === key);

  function push(one, value) {
    if (!sessions.has(one.token)) { one.socket.close(4001, 'Signed out.'); return; } // nothing more after signing out
    if (one.socket.readyState === WebSocket.OPEN) one.socket.send(JSON.stringify(value));
  }
  const everybody = (value) => { for (const one of live) push(one, value); };
  const toUser = (key, value) => { for (const one of live) if (one.me.key === key) push(one, value); };

  /** To the members of a space. Whoever blocked `author` hears nothing of them. */
  function toSpace(spaceId, value, author) {
    if (!live.size) return;
    const members = new Set(all('SELECT username FROM apex_members WHERE space_id = ?', spaceId).map((row) => row.username));
    for (const one of live) {
      if (!members.has(one.me.key)) continue;
      if (author && one.me.key !== author && isBlocked(one.me.key, author)) continue;
      push(one, value);
    }
  }

  /** Tells those who may see a message that it is new, edited or deleted. */
  function deliver(row, type, author) {
    const what = type === 'deleted' ? { id: row.id } : { message: publicMessage(row) };
    if (row.channelId) {
      const spaceId = get('SELECT space_id AS id FROM apex_channels WHERE id = ?', row.channelId).id;
      toSpace(spaceId, { type, channel: row.channelId, ...what }, author);
      return;
    }
    const talk = get('SELECT user_a, user_b FROM apex_talks WHERE id = ?', row.talkId); // these two and nobody else
    for (const [to, other] of [[talk.user_a, talk.user_b], [talk.user_b, talk.user_a]]) {
      if (author && to !== author && isBlocked(to, author)) continue;
      toUser(to, { type, with: nameOf(other), ...what });
    }
  }

  // ---- reading ----

  const markRead = (me, mark, id) => run('INSERT INTO apex_reads (username, place, last_id) VALUES (?, ?, ?) ON CONFLICT(username, place) DO UPDATE SET last_id = MAX(last_id, excluded.last_id)', me.key, mark, id);
  const lastRead = (me, mark) => get('SELECT last_id AS id FROM apex_reads WHERE username = ? AND place = ?', me.key, mark)?.id ?? 0;

  function unread(me, column, id, mark) { // counted up to 100
    return get(`SELECT COUNT(*) AS n FROM (SELECT 1 FROM apex_messages WHERE ${column} = ? AND id > ? AND lower(username) != ?
      AND NOT EXISTS (SELECT 1 FROM chat_blocks WHERE blocker = ? AND blocked = lower(apex_messages.username)) LIMIT 100)`, id, lastRead(me, mark), me.key, me.key).n;
  }

  /** What was written before somebody came into a space is not news to them. */
  const startReading = (key, spaceId) => run(`INSERT OR REPLACE INTO apex_reads (username, place, last_id)
    SELECT ?, 'c:' || c.id, COALESCE((SELECT MAX(id) FROM apex_messages WHERE channel_id = c.id), 0) FROM apex_channels c WHERE c.space_id = ?`, key, spaceId);

  function enterHouse(me) {
    if (addMemberRow(house, me.key).changes === 0) return;
    startReading(me.key, house);
    toSpace(house, { type: 'changed', space: house });
  }

  function stateOf(me) {
    const spaces = all("SELECT s.id, s.name, s.maker, s.invite_code AS code FROM apex_spaces s JOIN apex_members m ON m.space_id = s.id AND m.username = ? ORDER BY s.maker != '', m.joined_at, s.id", me.key)
      .map((space) => ({
        id: space.id,
        name: space.name,
        builtIn: !space.maker,
        yours: space.maker === me.key,
        runs: runs(me, space),
        code: space.code,
        channels: all('SELECT id, name FROM apex_channels WHERE space_id = ? ORDER BY id', space.id)
          .map((channel) => ({ id: channel.id, name: channel.name, unread: unread(me, 'channel_id', channel.id, `c:${channel.id}`) })),
      }));
    const talks = all(`SELECT t.id, CASE WHEN t.user_a = ? THEN t.user_b ELSE t.user_a END AS other, MAX(x.id) AS lastId
      FROM apex_talks t JOIN apex_messages x ON x.talk_id = t.id
        AND NOT EXISTS (SELECT 1 FROM chat_blocks WHERE blocker = ? AND blocked = lower(x.username))
      WHERE t.user_a = ? OR t.user_b = ? GROUP BY t.id ORDER BY lastId DESC LIMIT 100`, me.key, me.key, me.key, me.key)
      .map((talk) => ({ with: nameOf(talk.other), online: online(talk.other), unread: unread(me, 'talk_id', talk.id, `t:${talk.id}`) }));
    const blocked = all('SELECT u.username FROM chat_blocks b JOIN users u ON lower(u.username) = b.blocked WHERE b.blocker = ? ORDER BY u.username', me.key).map((row) => row.username);
    return { me: { username: me.name, owner: me.owner }, spaces, talks, blocked, limits: { message: APEX.text, spaces: APEX.made } };
  }

  function membersOf(me, { space: id }) {
    const space = spaceOf(me, id);
    return {
      members: all('SELECT u.username FROM apex_members m JOIN users u ON lower(u.username) = m.username WHERE m.space_id = ? ORDER BY m.username LIMIT 500', space.id)
        .map(({ username }) => ({ username, online: online(username.toLowerCase()), runs: space.maker ? username.toLowerCase() === space.maker : chatRole(username) === 'Owner' })),
    };
  }

  function history(me, input) {
    const place = placeOf(me, input);
    if (!place.id) return { with: place.other, messages: [], more: false, lastRead: 0 };
    const rows = all(`SELECT id, username, text, created_at AS sentAt, edited_at AS editedAt FROM apex_messages
      WHERE ${place.column} = ? AND id < ? AND NOT EXISTS (SELECT 1 FROM chat_blocks WHERE blocker = ? AND blocked = lower(apex_messages.username))
      ORDER BY id DESC LIMIT ?`, place.id, isId(input.before) ? input.before : Number.MAX_SAFE_INTEGER, me.key, APEX.page + 1);
    return { ...(place.other ? { with: place.other } : {}), messages: rows.slice(0, APEX.page).reverse().map(publicMessage), more: rows.length > APEX.page, lastRead: lastRead(me, place.mark) };
  }

  // ---- writing ----

  /** Text from outside: no unseen characters, not empty, not too long. */
  function words(value, most = APEX.text) {
    if (typeof value !== 'string') refuse(400, 'Write something first.');
    const text = value.replace(/\r\n?/g, '\n').replace(/\t/g, ' ').replace(UNSEEN, '').replace(/\n{3,}/g, '\n\n').trim();
    if (!VISIBLE.test(text)) refuse(400, 'Write something first.');
    if (text.length > most) refuse(400, `At most ${most} letters.`);
    if (text.split('\n').length > APEX.lines) refuse(400, `At most ${APEX.lines} lines.`); // one message must not push all others away
    return text;
  }

  /** Blocking closes a direct talk in both directions: for new words and for changing old ones. */
  function openBetween(me, other) {
    if (isBlocked(me.key, other)) refuse(403, 'You have blocked this person. Unblock them to write.');
    if (isBlocked(other, me.key)) refuse(403, 'Your message cannot be delivered to this person.');
  }

  function say(me, input) {
    const text = words(input.text);
    const place = placeOf(me, input);
    const other = place.other?.toLowerCase();
    if (other) openBetween(me, other);
    slow('say', me);
    slow('sayMinute', me);
    const id = place.id ?? Number(run('INSERT INTO apex_talks (user_a, user_b) VALUES (?, ?)', ...[me.key, other].sort()).lastInsertRowid);
    const stored = run(`INSERT INTO apex_messages (${place.column}, username, text, created_at) VALUES (?, ?, ?, ?)`, id, me.name, filterChat(text), Date.now());
    const row = messageRow(Number(stored.lastInsertRowid));
    markRead(me, other ? `t:${id}` : place.mark, row.id);
    deliver(row, 'message', me.key);
    return { status: 201, message: publicMessage(row) };
  }

  function edit(me, input) {
    const text = words(input.text);
    const row = seen(me, input.id);
    if (row.username.toLowerCase() !== me.key) refuse(403, 'You can only edit your own messages.');
    if (row.talkId) {
      const talk = get('SELECT user_a AS a, user_b AS b FROM apex_talks WHERE id = ?', row.talkId);
      openBetween(me, talk.a === me.key ? talk.b : talk.a);
    }
    slow('say', me);
    slow('sayMinute', me);
    run('UPDATE apex_messages SET text = ?, edited_at = ? WHERE id = ?', filterChat(text), Date.now(), row.id);
    const changed = messageRow(row.id);
    deliver(changed, 'edited', me.key);
    return { message: publicMessage(changed) };
  }

  function remove(me, input) {
    const row = messageRow(input.id) ?? gone();
    const own = row.username.toLowerCase() === me.key;
    if (row.channelId) {
      const space = get('SELECT s.id, s.maker FROM apex_channels c JOIN apex_spaces s ON s.id = c.space_id WHERE c.id = ?', row.channelId);
      // The site's Owner may take down any message in a space, also one they only know of from a report.
      if (!me.owner) {
        if (!isMember(me.key, space.id)) gone();
        if (!own && space.maker !== me.key) refuse(403, 'You cannot delete this message.');
      }
    } else {
      seen(me, row.id); // for anybody but the two it does not exist, the Owner included
      if (!own) refuse(403, 'Only its writer can delete a direct message.');
    }
    run('DELETE FROM apex_messages WHERE id = ?', row.id);
    deliver(row, 'deleted');
    return { deleted: row.id };
  }

  /** Goes into the same report book as the game's chat, so the Owner finds everything in one place. */
  function report(me, input) {
    const reason = words(input.reason, APEX.reason);
    const row = seen(me, input.id);
    if (row.username.toLowerCase() === me.key) refuse(400, 'That one is your own.');
    slow('report', me);
    together(() => {
      if (run('INSERT OR IGNORE INTO apex_reports (message_id, reporter) VALUES (?, ?)', row.id, me.key).changes === 0) refuse(409, 'You already reported this message.');
      // A copy as it was when reported: editing or deleting it afterwards does not undo the report.
      const copy = run("INSERT INTO chat_messages (scope, scope_id, username, text, created_at) VALUES ('apex', ?, ?, ?, ?)",
        row.channelId ? `channel:${row.channelId}` : 'direct', row.username, row.channelId ? row.text : KEPT_PRIVATE, row.sentAt);
      run('INSERT INTO chat_reports (message_id, reporter, reason, created_at) VALUES (?, ?, ?, ?)', Number(copy.lastInsertRowid), me.name, reason, Date.now());
    });
    return { status: 201, reported: true };
  }

  function read(me, input) {
    const place = placeOf(me, input);
    if (!place.id || !isId(input.lastId)) return { read: 0 };
    const newest = get(`SELECT COALESCE(MAX(id), 0) AS id FROM apex_messages WHERE ${place.column} = ?`, place.id).id;
    const upTo = Math.min(input.lastId, newest);
    markRead(me, place.mark, upTo);
    return { read: upTo };
  }

  // ---- spaces and channels ----

  function spaceName(value) {
    const name = filterChat(words(value, APEX.spaceName).replace(BLANK_LETTERS, '').replace(/\s+/g, ' ').trim()).slice(0, APEX.spaceName);
    if ([...name].filter((letter) => VISIBLE.test(letter)).length < 2) refuse(400, 'Give it a name of 2 letters or more.');
    // Compared by its plain letters alone, so that wide or fancy letters, gaps and dots do not pass for the house.
    const plain = name.normalize('NFKC').toLowerCase().replace(/[^\p{L}\p{N}]/gu, '');
    if (['unknownhalls', 'apex'].includes(plain)) refuse(400, 'That name belongs to the house. Choose another.');
    return name;
  }

  function channelName(value) {
    const name = words(value, APEX.channelName).replace(BLANK_LETTERS, '').toLowerCase().replace(/\s+/g, '-').replace(/[^\p{L}\p{N}_-]/gu, '').replace(/^-+|-+$/g, '');
    if (!name) refuse(400, 'Use letters or numbers in the name.');
    if (filterChat(name) !== name) refuse(400, 'Choose another name.');
    return name;
  }

  function newCode() {
    for (;;) {
      const code = Array.from({ length: 8 }, () => CODE_LETTERS[crypto.randomInt(CODE_LETTERS.length)]).join('');
      if (!get('SELECT 1 FROM apex_spaces WHERE invite_code = ?', code)) return code;
    }
  }

  const roomForOneMore = (me) => {
    if (get('SELECT COUNT(*) AS n FROM apex_members WHERE username = ? AND space_id != ?', me.key, house).n >= APEX.joined) refuse(409, `You can be in ${APEX.joined} spaces. Leave one first.`);
  };

  function makeSpace(me, input) {
    const name = spaceName(input.name);
    slow('make', me);
    if (get('SELECT COUNT(*) AS n FROM apex_spaces WHERE maker = ?', me.key).n >= APEX.made) refuse(409, `You can make ${APEX.made} spaces. Remove one first.`);
    roomForOneMore(me);
    const id = together(() => {
      const made = Number(run('INSERT INTO apex_spaces (name, maker, invite_code, created_at) VALUES (?, ?, ?, ?)', name, me.key, newCode(), Date.now()).lastInsertRowid);
      addMemberRow(made, me.key);
      for (const channel of FIRST_CHANNELS) addChannelRow(made, channel);
      return made;
    });
    toUser(me.key, { type: 'changed', space: id });
    return { status: 201, space: id };
  }

  function join(me, input) {
    slow('join', me); // before looking anything up: nobody finds a code by trying many
    const code = typeof input.code === 'string' ? input.code.trim().toUpperCase() : '';
    const space = CODE_SHAPE.test(code) ? get('SELECT id FROM apex_spaces WHERE invite_code = ?', code) : undefined;
    if (!space) refuse(404, 'No space has that invite code.');
    if (!isMember(me.key, space.id)) {
      roomForOneMore(me);
      addMemberRow(space.id, me.key);
      startReading(me.key, space.id);
      toSpace(space.id, { type: 'changed', space: space.id });
    }
    return { space: space.id };
  }

  function leave(me, input) {
    const space = spaceOf(me, input.space);
    if (!space.maker) refuse(400, 'Everybody stays in Unknown Halls.');
    if (space.maker === me.key) refuse(400, 'You made this space. You can remove it instead.');
    slow('manage', me);
    run("DELETE FROM apex_reads WHERE username = ? AND place IN (SELECT 'c:' || id FROM apex_channels WHERE space_id = ?)", me.key, space.id);
    run('DELETE FROM apex_members WHERE space_id = ? AND username = ?', space.id, me.key);
    toSpace(space.id, { type: 'changed', space: space.id });
    toUser(me.key, { type: 'changed', space: space.id });
    return { left: space.id };
  }

  const clearChannel = (id) => {
    run('DELETE FROM apex_messages WHERE channel_id = ?', id);
    run('DELETE FROM apex_reads WHERE place = ?', `c:${id}`);
    run('DELETE FROM apex_channels WHERE id = ?', id);
  };

  function removeSpace(me, input) {
    const space = spaceOf(me, input.space);
    if (!space.maker) refuse(400, 'Unknown Halls cannot be removed.');
    if (space.maker !== me.key) refuse(403, 'Only its maker can remove a space.');
    slow('manage', me);
    const members = all('SELECT username FROM apex_members WHERE space_id = ?', space.id);
    together(() => {
      for (const { id } of all('SELECT id FROM apex_channels WHERE space_id = ?', space.id)) clearChannel(id);
      run('DELETE FROM apex_members WHERE space_id = ?', space.id);
      run('DELETE FROM apex_spaces WHERE id = ?', space.id);
    });
    for (const { username } of members) toUser(username, { type: 'changed', space: space.id });
    return { removed: space.id };
  }

  function addChannel(me, input) {
    const space = spaceOf(me, input.space);
    if (!runs(me, space)) refuse(403, 'Only the maker of this space can add channels.');
    const name = channelName(input.name);
    slow('manage', me);
    if (get('SELECT COUNT(*) AS n FROM apex_channels WHERE space_id = ?', space.id).n >= APEX.channels) refuse(409, `A space holds ${APEX.channels} channels.`);
    if (get('SELECT 1 FROM apex_channels WHERE space_id = ? AND name = ?', space.id, name)) refuse(409, 'There is a channel of that name already.');
    const id = addChannelRow(space.id, name);
    toSpace(space.id, { type: 'changed', space: space.id });
    return { status: 201, channel: id };
  }

  function removeChannel(me, input) {
    const channel = channelOf(me, input.channel);
    if (!runs(me, { maker: channel.maker })) refuse(403, 'Only the maker of this space can remove channels.');
    slow('manage', me);
    if (get('SELECT COUNT(*) AS n FROM apex_channels WHERE space_id = ?', channel.spaceId).n <= 1) refuse(409, 'A space needs one channel at least.');
    together(() => clearChannel(channel.id));
    toSpace(channel.spaceId, { type: 'changed', space: channel.spaceId });
    return { removed: channel.id };
  }

  // ---- the doors in ----

  const routes = new Map([
    ['GET /api/apex/state', stateOf],
    ['GET /api/apex/members', membersOf],
    ['GET /api/apex/messages', history],
    ['POST /api/apex/messages', say],
    ['POST /api/apex/messages/edit', edit],
    ['POST /api/apex/messages/delete', remove],
    ['POST /api/apex/messages/report', report],
    ['POST /api/apex/read', read],
    ['POST /api/apex/spaces', makeSpace],
    ['POST /api/apex/spaces/join', join],
    ['POST /api/apex/spaces/leave', leave],
    ['POST /api/apex/spaces/delete', removeSpace],
    ['POST /api/apex/channels', addChannel],
    ['POST /api/apex/channels/delete', removeChannel],
  ]);

  async function handle(request, response) {
    try {
      const session = authorize(request);
      if (!session) refuse(401, 'Please sign in.');
      if (session.role === 'guest') refuse(403, 'APEX needs an account. Guests cannot use it.');
      const url = new URL(request.url, 'http://apex.local');
      const route = routes.get(`${request.method} ${url.pathname}`) ?? refuse(404, 'Not found');
      const me = account(session);
      slow('request', me);
      const input = request.method === 'POST' ? await readBody(request) : fromQuery(url.searchParams);
      enterHouse(me);
      const { status = 200, ...value } = route(me, input);
      sendJson(response, status, value);
    } catch (error) {
      if (error instanceof Refusal) return sendJson(response, error.status, { error: error.message });
      console.error('An APEX request failed:', error?.message);
      sendJson(response, 500, { error: 'Something went wrong.' });
    }
  }

  function typing(me, message) {
    const place = placeOf(me, message); // throws for a place that is not theirs
    if (!limit('typing', me.key)) return;
    if (place.channel) {
      toSpace(place.channel.spaceId, { type: 'typing', channel: place.id, username: me.name }, me.key);
      return;
    }
    const other = place.other.toLowerCase();
    if (!isBlocked(me.key, other) && !isBlocked(other, me.key)) toUser(other, { type: 'typing', with: me.name, username: me.name });
  }

  /** The server's one WebSocket server hands every connection here first; those to /ws/apex are APEX's own. */
  function takesSocket(socket, request) {
    if (String(request?.url ?? '').split('?')[0] !== '/ws/apex') return false;
    socket.on('error', () => {});
    socket.isAlive = true;
    socket.on('pong', () => { socket.isAlive = true; });
    let one = null;
    let count = 0;
    let since = Date.now();
    const deadline = setTimeout(() => socket.close(4001, 'Sign in first.'), 10_000);
    deadline.unref();
    socket.on('message', (raw) => {
      try {
        if (Date.now() - since > 5000) { since = Date.now(); count = 0; }
        if (++count > 40 || raw.length > 2048) { socket.close(1008, 'Too much.'); return; }
        const message = JSON.parse(raw.toString());
        if (one) {
          if (!sessions.has(one.token)) socket.close(4001, 'Signed out.');
          else if (message?.type === 'typing') typing(one.me, message);
          return;
        }
        const session = message?.type === 'auth' && typeof message.token === 'string' ? sessions.get(message.token) : null;
        if (!session) { socket.close(4001, 'Please sign in.'); return; }
        if (session.role === 'guest') { socket.close(4003, 'APEX needs an account.'); return; }
        clearTimeout(deadline);
        const me = account(session);
        if (!limit('connect', me.key)) { socket.close(1013, 'Try again in a moment.'); return; }
        const mine = [...live].filter((other) => other.me.key === me.key);
        if (mine.length >= APEX.windows) { live.delete(mine[0]); mine[0].socket.close(4008, 'Too many windows.'); }
        enterHouse(me);
        const already = online(me.key);
        one = { socket, token: message.token, me };
        live.add(one);
        push(one, { type: 'ready', username: me.name });
        if (!already) everybody({ type: 'presence', username: me.name, online: true });
      } catch { /* not understood, or a place they may not write in: nothing happens */ }
    });
    socket.on('close', () => {
      clearTimeout(deadline);
      if (one && live.delete(one) && !online(one.me.key)) everybody({ type: 'presence', username: one.me.name, online: false });
    });
    return true;
  }

  const heartbeat = setInterval(() => {
    for (const { socket, token } of live) {
      if (!sessions.has(token)) socket.close(4001, 'Signed out.');
      else if (!socket.isAlive) socket.terminate();
      else { socket.isAlive = false; socket.ping(); }
    }
  }, 30_000);
  heartbeat.unref();

  return { handle, takesSocket };
}
