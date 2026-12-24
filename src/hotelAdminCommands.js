// Admin commands for the first-person hotel. Access control lives in Admin.js; which role gets which command
// is decided by Secret Folder/UsernameAdmin.js, and the server checks it again before anything reaches another player.
import { ROOM_KEYWORDS, ROOM_WORDS, resolveRoomTarget, roomWord } from './core/roomTarget.js';
import { RACE, coatsText } from './core/raceClock.js';
import { splitPlayers } from './core/adminTargets.js';
import { roomKey, MOST_OF_A_KIND, isStacked } from './core/runRules.js';
import { SPECIAL_ROOMS } from './world/specialRooms.js';
import { FLOORS, doorName, floorOfRun, isOut, lastRoomOf, seedForFloor } from './world/floors.js';
import { loadHouseRules, saveHouseRules } from './data/houseRules.js';
import { HALL_SHAPES } from './world/hallShapes.js';
import { ASSIGNABLE_ROLES, ROLE_COMMANDS, findRole } from '../Secret Folder/UsernameAdmin.js';

/** The number on the door, which counts on in the Cellars. */
const pad = (room) => doorName(room, globalThis.doorsGame?.sessionSeed);
const lastRoom = () => lastRoomOf(globalThis.doorsGame?.sessionSeed);
const gone = (room) => isOut(room, globalThis.doorsGame?.sessionSeed);
const roomIds = () => Array.from({ length: lastRoom() + 1 }, (_, room) => pad(room));

const ENTITIES = {
  rush: { slot: 'rushEntity', spawn: (game) => game.spawnRushOrAmbush(false) },
  ambush: { slot: 'rushEntity', spawn: (game) => game.spawnRushOrAmbush(true) },
  screech: { slot: 'screechEntity', spawn: (game) => game.spawnScreech() },
  eyes: { slot: 'eyesEntity', spawn: (game) => game.spawnEyes(game.currentRoomData) },
  gloam: { slot: 'gloamEntity', spawn: (game) => game.spawnGloam(game.currentRoomData) },
  porter: { slot: 'porterEntity', spawn: (game) => game.spawnGuest('porter') },
  linen: { slot: 'linenEntity', spawn: (game) => game.spawnGuest('linen') },
  sitter: { slot: 'sitterEntity', spawn: (game) => game.spawnGuest('sitter') },
  concierge: {
    slot: 'conciergeEntity',
    spawn: (game) => {
      game.sendConcierge(game.currentRoomData); // only in his corridor, and then for everybody in it
      if (game.conciergeEntity) game.multiplayer?.broadcast({ type: 'spawnEntity', entityType: 'concierge', room: game.currentRoomNum });
    },
  },
  figure: {
    slot: 'figureEntity',
    spawn: (game) => {
      game.spawnFigure(); // the Butler works only in the dining hall, the Stoker only in the Boiler House
      game.spawnHunter?.(); // and each of them hunts in the last room of his floor
      if (!game.figureEntity) return;
      game.multiplayer.broadcast({ type: 'spawnEntity', entityType: 'figure', room: game.currentRoomNum });
    },
  },
  seek: { slot: 'seekEntity', spawn: (game) => game.takeMasterKey() }, // only in its own hall
  drizzle: { slot: 'drizzleEntity', spawn: (game) => game.spawnDrizzle(game.currentRoomData) }, // only in an ordinary hallway, at any hour
  wakeup: { slot: 'wakeupEntity', spawn: (game) => game.spawnWakeup(game.currentRoomData) },
  auditor: { slot: 'auditorEntity', spawn: (game) => game.spawnAuditor(game.currentRoomData) },
  runner: { slot: 'runnerEntity', spawn: (game) => game.layRunner(game.currentRoomData, { stirs: true }) }, // lays one where there is none, and wakes it at once
};
ENTITIES.chaser = ENTITIES.seek;
// The Cellars give these parts to others.
ENTITIES.clatter = ENTITIES.rush;
ENTITIES.stoker = ENTITIES.figure;
/** What an administrator types and reads, and the key it stands for. */
const GUESTS = { rosace: 'rush', girandole: 'ambush', latchling: 'screech', gazelier: 'eyes', gloam: 'gloam', porter: 'porter', linen: 'linen', sitter: 'sitter', concierge: 'concierge', butler: 'figure', hush: 'figure', latchkey: 'seek', turnkey: 'seek', clatter: 'clatter', stoker: 'stoker', drizzle: 'drizzle', wakeup: 'wakeup', alarm: 'wakeup', auditor: 'auditor', runner: 'runner' };
const guestName = (key, entity) => ({ rush: entity?.kind === 'clatter' ? 'clatter' : 'rosace', figure: { stoker: 'stoker', hush: 'hush' }[entity?.kind] ?? 'butler', seek: entity?.kind === 'turnkey' ? 'turnkey' : 'latchkey' }[key] ?? Object.keys(GUESTS).find((name) => GUESTS[name] === key) ?? key);
const OTHER_NAMES = new Set(['chaser', 'clatter', 'stoker']);

/** What `give` understands: name, picture, uses, and the key the game knows it by where that is another word. */
const ITEMS = {
  lighter: ['Lighter', '🔥', 100], torch: ['Torch', '🔦', 100, 'flashlight'],
  coffee: ['Night coffee', '☕', 3, 'vitamins'], hairpin: ['Hairpin', '📌', 3, 'lockpick'], sign: ['Do Not Disturb sign', '🔕', 1, 'crucifix'],
  key: ['Room key', '🔑', 1], receipt: ['Paid receipt', '🧾', 2],
};

export function activeEntities(game) {
  const found = [];
  for (const [type, { slot }] of Object.entries(ENTITIES)) {
    const entity = game[slot];
    if (!entity || OTHER_NAMES.has(type)) continue;
    if (slot === 'rushEntity' && entity.isAmbush !== (type === 'ambush')) continue;
    found.push({ type: guestName(type, entity), entity });
  }
  return found;
}

/** on/off, or the opposite of `current` when nothing was typed. Null means the word made no sense. */
function parseSwitch(value, current) {
  if (value === undefined) return !current;
  const text = String(value).toLowerCase();
  if (['on', 'true', '1', 'yes'].includes(text)) return true;
  if (['off', 'false', '0', 'no'].includes(text)) return false;
  return null;
}

/** Aimed commands that help a run along: whoever they help earns no badges in it. Teleports and solved rooms note that themselves, and just asking for a number is free. */
const HELPING = new Set(['god', 'noclip', 'heal', 'revive', 'give', 'fuel', 'gold']);

export function registerHotelCommands(admin) {
  const { game } = admin;
  let previousRoom = null;

  const me = () => game.multiplayer.myId;
  const others = () => (game.multiplayer.party ? (game.accountMenu.party?.members ?? []).filter((id) => id !== me()) : []);
  const playerWords = () => (others().length ? ['all', ...others()] : []);
  const list = (names) => (names.length < 2 ? names.join('') : `${names.slice(0, -1).join(', ')} and ${names.at(-1)}`);

  const targetRoom = (args) => resolveRoomTarget(args.join(' '), {
    floor: floorOfRun(game.sessionSeed), current: game.currentRoomNum, previous: previousRoom, planAt: (room) => game.legacyRoomPlan(room),
  });
  const describe = (room) => {
    const plan = game.legacyRoomPlan(room);
    return `${pad(room)}  ${roomWord(plan.roomType === 'standard' ? plan.variation : plan.roomType).padEnd(10)} ${plan.subtitle}`;
  };
  // The world keeps moving behind the terminal, so get it out of the way when something may be coming.
  const done = (message) => {
    queueMicrotask(() => admin.close());
    if (!game.hasAnnouncedMonster()) game.showBanner(message); // never over a monster's warning
    return message;
  };
  const warp = (room, quiet = false, together = false) => {
    const from = game.currentRoomNum;
    game.suppressSpawns = quiet;
    try { if (!game.warpToRoom(room, false, together)) return false; } finally { game.suppressSpawns = false; }
    if (from !== room) previousRoom = from;
    return true;
  };
  const inRun = (run) => (args) => {
    if (!game.currentRoomData) return 'Start a run first.';
    if (!game.isAlive) return gone(game.currentRoomNum) ? 'This run is finished. Use restart for a new one.' : 'You are down. Use revive first.';
    return run(args);
  };
  const add = (group, name, help, run, complete, options = {}) => admin.register(name, help, run, { group, complete, ...options });
  const roomArgs = () => [...ROOM_KEYWORDS, ...roomIds()];

  /**
   * Adds a command that can be aimed at other players: "heal", "heal Claude", "heal all", "give key @Claude".
   * Without a name it affects the person typing. The other players' own games carry it out.
   */
  const addAimed = (group, name, help, act, complete, switchState) => {
    const run = !HELPING.has(name) ? act : (args) => { if (args.length || name !== 'gold') game.assisted = true; return act(args); };
    const aimed = (args) => {
      const { players, rest, unknown } = splitPlayers(args, { me: me(), others: others() });
      if (unknown) return `${unknown} is not in your party.`;
      const away = players.filter((player) => player !== me());
      // Toggling several players at once would leave them in different states, so say on or off outright.
      if (switchState && away.length && !rest.length) rest.push(players.includes(me()) && switchState() ? 'off' : 'on');
      const lines = players.includes(me()) ? [run(rest)] : [];
      const sent = away.filter((player) => admin.sendTo(player, name, rest));
      if (sent.length) lines.push(`${name}${rest.length ? ` ${rest.join(' ')}` : ''}: sent to ${list(sent)}.`);
      if (sent.length < away.length) lines.push('The party server did not answer.');
      const down = name === 'revive' ? [] : sent.filter((player) => game.multiplayer.remotePlayers.get(player)?.hp <= 0);
      if (down.length) lines.push(`${list(down)} ${down.length > 1 ? 'are' : 'is'} down: use revive first.`);
      return lines.join('\n');
    };
    add(group, name, help, aimed, (index) => [...(complete?.(index) ?? []), ...playerWords()], { remote: run });
  };
  /** Adds a command that always happens in every player's game, so a shared run stays the same for everyone. */
  const everywhere = (name, args) => { if (game.multiplayer.party) admin.sendTo(undefined, name, args); }; // also when nobody is there yet: the server tells it to whoever comes

  // ---- Travel ----
  const leader = () => game.multiplayer.party?.leader;
  /**
   * Sends other players to a room, or right beside this player when `beside` is set. `coming` means this player
   * goes there too, and `quiet` that the room gets no monster of its own, because one is about to be spawned.
   */
  const send = (names, room, { beside = false, coming = false, quiet = false } = {}) => names.filter((player) => game.multiplayer.party?.send({
    type: 'warp', room,
    together: names.includes(leader()) || (leader() === me() && (coming || room === game.currentRoomNum)),
    ...(quiet ? { quiet } : {}),
    ...(beside ? { x: game.playerPos.x, rz: game.playerPos.z - game.currentRoomData.origin.z } : {}),
  }, player) === true);
  const bring = (names) => {
    const sent = send(names, game.currentRoomNum, { beside: true });
    return sent.length ? `Brought ${list(sent)} to you.` : 'Nobody else is in your party.';
  };
  const goTo = (player) => {
    const avatar = game.multiplayer.remotePlayers.get(player);
    if (!avatar) return `${player} has not entered the hotel yet.`;
    if (gone(avatar.roomNum)) return `${player} has already escaped.`;
    if (avatar.roomNum !== game.currentRoomNum) warp(avatar.roomNum, false, player === leader());
    else { game.assisted = true; game.placePlayer(avatar.targetPos.x, avatar.targetPos.z + 1); }
    return done(`Teleported to ${player}.`);
  };
  add('Travel', 'tp', 'tp <room> [player|all]  012, +5, -3, next, prev, back, lobby, library, dinner, concierge, chase, courtyard, finale, dark, locked, kitchen, laundry…\n    tp 48  just you     tp 48 all  everyone     tp 48 Claude  only Claude\n    tp Claude  go to Claude     tp all  bring everyone to you', inRun((args) => {
    const { players, rest, unknown, named } = splitPlayers(args, { me: me(), others: others() });
    if (unknown) return `${unknown} is not in your party.`;
    const away = players.filter((player) => player !== me());
    // "tp Claude me" brings Claude here, as "tp all" does for everyone.
    if (named && !rest.length) return players.includes(me()) ? bring(away) : goTo(away[0]);
    const room = targetRoom(rest);
    if (room < 0) return `No room or player matches "${rest.join(' ')}". Try a number from ${pad(0)} to ${pad(lastRoom())}, next, back or library.`;
    const place = describe(room).replace(/ {2,}/g, ' ');
    // The others go first, so they are already there when this game announces a monster.
    const sent = send(away, room, { coming: players.includes(me()) });
    if (sent.length < away.length) return 'The party server did not answer.';
    if (!players.includes(me())) return `Teleported ${list(sent)} to ${place}`;
    warp(room, false, sent.includes(leader()));
    return done(`Teleported ${sent.length ? `you and ${list(sent)}` : 'you'} to ${place}`);
  }), () => [...playerWords(), ...roomArgs()]);
  add('Travel', 'bring', 'bring <player|all>  bring players to where you stand', inRun((args) => {
    const { players, unknown, named } = splitPlayers(args, { me: me(), others: others() });
    if (unknown) return `${unknown} is not in your party.`;
    return bring((named ? players : others()).filter((player) => player !== me()));
  }), playerWords, { needs: 'tp' });
  add('Travel', 'open', 'open  unlock and open the way to the next room', inRun(() => {
    const next = pad(game.currentRoomNum + 1);
    const door = game.interactables.find((item) => item.type === 'door' && item.title.includes(next));
    if (!door) return 'This room has no exit door.';
    game.solveRoom();
    const from = game.currentRoomNum;
    game.forgetCloset();
    door.locked = false;
    door.onInteract(door);
    if (game.noclip && game.isAlive && game.currentRoomNum !== from) game.placePlayer(0, game.currentRoomData.origin.z - 2.2);
    return `Opened Door ${next}.`;
  }));
  add('Travel', 'rooms', 'rooms [all|dark|locked|miscount|...]  list this run\'s rooms', (args) => {
    if (!game.currentRoomData) return 'Start a run first.';
    const asked = String(args[0] ?? '').toLowerCase();
    const filter = Object.hasOwn(ROOM_WORDS, asked) ? ROOM_WORDS[asked] : asked;
    const all = Array.from({ length: lastRoom() + 1 }, (_, room) => ({ room, plan: game.legacyRoomPlan(room) }));
    let shown = all;
    if (filter && filter !== 'all') shown = all.filter(({ plan }) => plan.roomType === filter || plan.variation === filter);
    else if (!filter) shown = all.filter(({ room }) => room >= game.currentRoomNum - 2 && room <= game.currentRoomNum + 12);
    if (!shown.length) return `No ${asked} rooms in this run.`;
    const lines = shown.map(({ room }) => `${room === game.currentRoomNum ? '>' : ' '} ${describe(room)}`);
    if (!filter) lines.push('  Showing nearby rooms. Use "rooms all" or "rooms dark" for more.');
    return lines.join('\n');
  }, () => ['all', 'standard', 'dark', 'locked', 'miscount', ...Object.keys(HALL_SHAPES), ...Object.keys(SPECIAL_ROOMS)]);
  add('Travel', 'where', 'where  show the room and player coordinates', () => {
    if (!game.currentRoomData) return 'Start a run first.';
    const p = game.playerPos;
    return `${describe(Math.min(lastRoom(), game.currentRoomNum))}\n     x ${p.x.toFixed(2)}  y ${p.y.toFixed(2)}  z ${p.z.toFixed(2)}`;
  });

  // ---- Player ----
  addAimed('Player', 'god', 'god [on|off] [player|all]  toggle invulnerability', (args) => {
    const next = parseSwitch(args[0], game.godmode);
    if (next === null) return 'Usage: god [on|off] [player|all]';
    game.godmode = next; game.effectsFrom?.delete('god');
    return `godmode ${game.godmode ? 'enabled' : 'disabled'}`;
  }, () => ['on', 'off'], () => game.godmode);
  addAimed('Player', 'noclip', 'noclip [on|off] [player|all]  toggle walls and furniture collision', (args) => {
    const next = parseSwitch(args[0], game.noclip);
    if (next === null) return 'Usage: noclip [on|off] [player|all]';
    game.noclip = next; game.effectsFrom?.delete('noclip');
    return `noclip ${game.noclip ? 'enabled' : 'disabled'}`;
  }, () => ['on', 'off'], () => game.noclip);
  addAimed('Player', 'heal', 'heal [player|all] [amount]  restore vitality and stamina', inRun((args) => {
    const amount = args[0] === undefined ? 100 : Number(args[0]);
    if (!Number.isFinite(amount) || amount < 0) return 'Usage: heal [player|all] [amount]';
    game.hp = Math.min(100, game.hp + amount);
    game.stamina = 100;
    game.exhausted = false;
    game.updateHUD();
    return `Vitality: ${Math.ceil(game.hp)} / 100`;
  }));
  addAimed('Player', 'damage', 'damage <amount> [player|all]  test damage and death effects', inRun((args) => {
    const amount = Number(args[0]);
    if (args[0] === undefined || !Number.isFinite(amount) || amount < 0) return 'Usage: damage <amount> [player|all]';
    if (game.godmode) return 'godmode is on, so damage is ignored.';
    game.damagePlayer(amount, 'Admin', 'Administrative damage test.');
    return `Applied ${amount} damage.`;
  }));
  addAimed('Player', 'revive', 'revive [player|all]  bring a player back and clear the death screen', () => {
    if (game.isAlive) return 'Already alive. Use heal instead.';
    if (!game.currentRoomData) return 'Start a run first.';
    if (gone(game.currentRoomNum)) return 'This run is finished. Use restart for a new one.';
    // Admin revives are free: they do not spend the oil of the run's own Night Lamp.
    game.revivesLeft += 1;
    game.revivePlayer();
    document.getElementById('death-modal')?.classList.add('hidden');
    return 'Revived.';
  });

  // ---- Items ----
  addAimed('Items', 'give', `give <${Object.keys(ITEMS).join('|')}> [how many] [player|all]  add an item`, inRun((args) => {
    const id = String(args[0] ?? '').toLowerCase();
    if (!Object.hasOwn(ITEMS, id)) return `Usage: give <${Object.keys(ITEMS).join('|')}> [how many] [player|all]`;
    const [name, icon, usual, key = id] = ITEMS[id];
    const many = args[1] === undefined ? null : Number(args[1]);
    if (many !== null && !(isStacked(key) && Number.isInteger(many) && many >= 1 && many <= MOST_OF_A_KIND)) return isStacked(key) ? `Give 1 to ${MOST_OF_A_KIND} of them.` : `You can only carry one ${name}.`;
    const charges = many ?? usual;
    const door = game.currentRoomNum + 1; // a key fits one door: the next one
    const held = game.inventory.find((item) => item.id === key && (id !== 'key' || item.door === door));
    if (held && held.charges >= (isStacked(key) ? MOST_OF_A_KIND : held.maxCharges)) return `Already carrying a full ${name}.`;
    if (!held && game.inventory.length >= 6) return 'The inventory is full.';
    game.addItem(id === 'key' ? roomKey(door, game.sessionSeed) : { id: key, name, icon, charges, maxCharges: charges });
    return isStacked(key) ? `Added ${charges} × ${name}.` : `Added ${name}.`;
  }), (index) => (index === 0 ? Object.keys(ITEMS) : []));
  addAimed('Items', 'fuel', 'fuel [player|all]  recharge every lighter and torch', inRun(() => {
    const lights = game.inventory.filter((item) => ['lighter', 'flashlight'].includes(item.id));
    lights.forEach((item) => { item.charges = item.maxCharges; });
    return lights.length ? `Recharged ${lights.map((item) => item.name).join(' and ')}.` : 'No light source in the inventory.';
  }));
  addAimed('Items', 'gold', 'gold [amount] [player|all]  show or set this run\'s gold', (args) => {
    if (args[0] !== undefined) {
      const amount = Number(args[0]);
      if (!Number.isFinite(amount) || amount < 0) return 'Usage: gold [amount] [player|all]';
      if (!game.currentRoomData) return 'Start a run first.';
      game.changeGold(Math.floor(amount));
      game.updateHUD();
    }
    return `Gold: ${game.gold}`;
  });
  add('Items', 'inventory', 'inventory  list carried items', () => (game.inventory.length
    ? game.inventory.map((item, index) => `${index + 1}. ${item.name} (${Math.ceil(item.charges ?? 0)}/${item.maxCharges ?? 1})`).join('\n')
    : 'Inventory is empty.'));

  // ---- Guests ----
  const spawnable = Object.keys(GUESTS).filter((name) => name !== 'turnkey'); // the Run Chase builds him itself at Door 045
  add('Guests', 'spawn', `spawn <${spawnable.join('|')}> [room]`, inRun((args) => {
    const called = String(args[0] ?? '').toLowerCase();
    if (!spawnable.includes(called)) return `Usage: spawn <${spawnable.join('|')}> [room]`;
    const type = GUESTS[called];
    if (args[1]) {
      const room = targetRoom(args.slice(1));
      if (room < 0) return `No room matches "${args.slice(1).join(' ')}".`;
      if (type === 'gloam' && game.legacyRoomPlan(room).roomType === 'library') return 'gloam cannot appear in the library.';
      if (room !== game.currentRoomNum) { // everyone comes along: a monster needs an audience
        const companions = others();
        send(companions, room, { coming: true, quiet: true });
        warp(room, true, companions.includes(leader()));
      }
      if (['figure', 'stoker'].includes(type) && game.figureEntity) return done(`Called the ${called} to ${describe(room).replace(/ {2,}/g, ' ')}`);
    }
    const { slot, spawn } = ENTITIES[type];
    if (game[slot]) {
      const running = activeEntities(game).find(({ entity }) => entity === game[slot]).type;
      return `${running} is already active here. Use kill ${running} first.`;
    }
    game.assisted = true;
    spawn(game);
    return game[slot] ? done(`Here comes the ${called} (${game[slot].id}).`) : `The ${called} cannot come into this room.`;
  }), (index) => (index === 0 ? spawnable : roomArgs()));
  const kill = (args) => {
    game.assisted = true;
    const word = String(args[0] ?? '').toLowerCase();
    const key = Object.hasOwn(GUESTS, word) ? GUESTS[word] : word; // an administrator types the name, the game looks for the key
    return game.removeLegacyEntity(key).replace(key, word);
  };
  add('Guests', 'kill', 'kill <name|id|all>  send a guest away, for the whole party', (args) => {
    if (!args[0]) return 'Usage: kill <name|id|all>';
    // Entity ids are counted separately in each game, so the others are told the type instead.
    const wanted = args[0].toLowerCase();
    const match = activeEntities(game).find(({ type, entity }) => type === wanted || entity.id.toLowerCase() === wanted);
    const type = match?.type ?? wanted;
    const known = type === 'all' || Object.hasOwn(GUESTS, type);
    const result = kill(args);
    if (known) everywhere('kill', [type]);
    return result;
  }, () => ['all', ...activeEntities(game).map(({ type }) => type)], {
    remote: (args) => { const result = kill(args); return result.startsWith('Nobody') ? '' : result; },
  });
  add('Guests', 'guests', 'guests  list the residents who are about', () => {
    const active = activeEntities(game);
    return active.length ? active.map(({ type, entity }) => {
      const distance = entity.mesh?.position.distanceTo(game.playerPos);
      return `${type.padEnd(9)} ${entity.id}${Number.isFinite(distance) ? `  ${distance.toFixed(1)} m away` : ''}`;
    }).join('\n') : 'Nobody is about.';
  });

  // ---- Roles ----
  const setRole = (username, role) => {
    if (!game.accountMenu.ws?.authenticated) return 'Connect first: open Party on the title screen, so the server can save the role.';
    game.accountMenu.ws.promoteUser(username, role);
    return `Asking the server to make ${username} ${role}…`;
  };
  add('Roles', 'role', 'role <player> [Owner|Player]  make somebody an Owner, or an ordinary player again', (args) => {
    const word = (value) => String(value ?? '').replace(/^@/, '');
    if (!args[0] || args.length > 2) return 'Usage: role <player> [Owner|Player]';
    // "role Claude Owner" and "role Owner Claude" both work, and "role Claude" is enough.
    if (args.length === 1) return findRole(args[0]) ? 'Usage: role <player> [Owner|Player]' : setRole(word(args[0]), 'Owner');
    if (findRole(args[1])) return setRole(word(args[0]), findRole(args[1]));
    if (findRole(args[0])) return setRole(word(args[1]), findRole(args[0]));
    return 'There is only one role: Owner. "Player" takes it away again.';
  }, (index) => (index === 0 ? others() : ASSIGNABLE_ROLES));
  add('Roles', 'promote', 'promote <player>  make somebody an Owner', (args) => admin.commands.role.run(args), (index) => admin.commands.role.complete(index), { needs: 'role' });
  add('Roles', 'demote', 'demote <player>  make an Owner an ordinary player again', (args) => (args[0]
    ? setRole(args[0].replace(/^@/, ''), 'Player') : 'Usage: demote <player>'), others, { needs: 'role' });
  add('Roles', 'invite', 'invite <name>  let a friend from the Owner list sign up within the next hour', (args) => {
    if (!args[0]) return 'Usage: invite <name>';
    return game.accountMenu.ws?.inviteUser(args[0].replace(/^@/, '')) ? 'Asking the server…' : 'Open Party on the title screen first, so that you are connected.';
  }, null, { needs: 'role' });
  add('Roles', 'roles', 'roles  what an Owner can do', () => ASSIGNABLE_ROLES
    .map((role) => `${role.padEnd(19)} ${ROLE_COMMANDS[role]?.join(' ') ?? 'no commands'}`).join('\n'));

  // ---- System ----
  const newSharedRun = (seed, floor) => {
    const { party, mode } = game.multiplayer;
    if (mode !== 'host') return 'Only the party leader can restart a shared run.';
    if (seed !== undefined && seedForFloor(seed, game.accountMenu.party?.floor ?? floorOfRun(party.seed)) === party.seed) return 'The party is already on that seed.';
    if (!others().length && !game.multiplayer.botActive) return 'Nobody else is in your party. Leave it from Options to start a solo run.';
    if (!game.startParty({ seed, ...(floor ? { floor } : {}) })) return 'The party server did not answer.';
    previousRoom = null;
    return 'Restarting the run for everyone.';
  };
  add('System', 'seed', 'seed [number]  show the run seed, or restart on a chosen one', (args) => {
    if (args[0] === undefined) return game.currentRoomData ? `Seed ${seedForFloor(game.sessionSeed, 1)} on floor ${floorOfRun(game.sessionSeed)}` : 'Start a run first, or choose one: seed 4242';
    const seed = Number(args[0]);
    if (!Number.isInteger(seed) || seed < 1 || seed > 999999) return 'Seed must be a whole number from 1 to 999999.';
    if (game.multiplayer.party) return newSharedRun(seed);
    previousRoom = null;
    game.showGameScreen();
    game.startNewRun(seedForFloor(seed, floorOfRun(game.sessionSeed)));
    return `New run started on seed ${seed}.`;
  });
  add('System', 'floor', `floor [${Object.keys(FLOORS).join('|')}]  ${Object.entries(FLOORS).map(([number, { name }]) => `${number} ${name}`).join(', ')}: starts a new run there`, (args) => {
    const now = floorOfRun(game.sessionSeed);
    if (args[0] === undefined) return `You are on floor ${now}: ${FLOORS[now].name}, ${FLOORS[now].doors}.`;
    const asked = args.join(' ').toLowerCase();
    const next = Number(Object.entries(FLOORS).find(([number, { name, short }]) => [number, name.toLowerCase(), short.toLowerCase()].includes(asked))?.[0]) || { up: 1, cellar: 2, down: 2, stairs: 3, race: 3 }[asked];
    if (!next) return `Usage: floor ${Object.entries(FLOORS).map(([number, { name }]) => `${number} (${name})`).join(', ')}`;
    if (game.multiplayer.party) {
      if (game.multiplayer.mode !== 'host') return 'Only the party leader can restart a shared run.';
      game.accountMenu.ws?.setFloor(next);
      return newSharedRun(undefined, next);
    }
    previousRoom = null;
    saveHouseRules({ ...loadHouseRules(), floor: next });
    game.updateStartButton?.();
    game.showGameScreen();
    game.startNewRun();
    return `${FLOORS[next].name}, ${FLOORS[next].doors}.`;
  }, () => [...Object.keys(FLOORS), 'hotel', 'cellars', 'stairs'], { needs: 'seed' });
  add('World', 'coats', 'coats <0-5>  how many pairs of the Livery follow you on the Back Stairs', inRun((args) => {
    if (!game.race) return 'Only the Back Stairs have the Livery: floor 3';
    if (args[0] === undefined) return `${coatsText(game.race.pairs)} behind you.`;
    const pairs = Number(args[0]);
    if (!Number.isInteger(pairs) || pairs < 0 || pairs > RACE.most) return 'Usage: coats <0-5>';
    if (game.multiplayer.mode === 'client') return 'Only the party leader can change this.';
    game.assisted = true;
    game.race.pairs = pairs;
    game.tellRace();
    return `${coatsText(pairs)} behind you.`;
  }), () => ['0', '1', '3', '5'], { needs: 'speed' });
  add('System', 'restart', 'restart  start a new run from Reception', () => {
    if (game.multiplayer.party) return newSharedRun();
    previousRoom = null;
    game.showGameScreen();
    game.startNewRun();
    return 'Run restarted at Reception.';
  });
  const setSpeed = (args) => {
    const value = Number(args[0]);
    if (args[0] === undefined) return `speed ${game.timeScale}`;
    if (!Number.isFinite(value) || value < 0 || value > 4) return 'Speed must be between 0 and 4.';
    game.timeScale = value; game.assisted = true; game.effectsFrom?.delete('speed');
    return `speed ${value}`;
  };
  add('System', 'speed', 'speed <0 to 4>  slow down or speed up the game, for the whole party', (args) => {
    const result = setSpeed(args);
    if (args[0] !== undefined && !result.startsWith('Speed must')) everywhere('speed', [args[0]]);
    return result;
  }, undefined, { remote: setSpeed });
  add('System', 'stats', 'stats  toggle the FPS and draw-call overlay', () => {
    game.settings.showFps = !game.settings.showFps;
    game.applySettings();
    return `stats ${game.settings.showFps ? 'enabled' : 'disabled'}`;
  });
  add('System', 'help', 'help [command]  list your commands, or explain one', (args) => {
    const name = String(args[0] ?? '').toLowerCase().replace(/^\//, '');
    if (name) return admin.can(name) ? admin.commands[name].help : `Unknown command: ${name}.`;
    const groups = new Map();
    for (const command of admin.available().map((key) => admin.commands[key])) {
      if (!groups.has(command.group)) groups.set(command.group, []);
      groups.get(command.group).push(`  ${command.help}`);
    }
    return [...groups].map(([group, lines]) => `${group.toUpperCase()}\n${lines.join('\n')}`).join('\n');
  }, () => admin.available());
  add('System', 'clear', 'clear  empty this terminal', () => { admin.output.replaceChildren(); return ''; });
  const close = () => { queueMicrotask(() => admin.close()); return ''; };
  add('System', 'close', 'close  dismiss the terminal', close);
  add('System', 'terminal', 'terminal  dismiss the terminal', close);
}
