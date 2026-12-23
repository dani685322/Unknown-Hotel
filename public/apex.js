// APEX, the chat beside the game. Whatever anybody wrote goes into the page with textContent, never as HTML.
'use strict';
(() => {
  const TOKEN_KEY = 'apex.token';       // the only thing kept about the sign-in, and only for this tab
  const SETTINGS_KEY = 'apex.settings'; // display colour and compact view, for this browser
  const COLOURS = [['ember', 'Ember', '#ff9a62'], ['lagoon', 'Lagoon', '#55d6c8'], ['sun', 'Sunflower', '#f3c94f'], ['orchid', 'Orchid', '#dd9ff2'], ['leaf', 'Leaf', '#a6da6c']];
  const FOLLOW_MS = 5 * 60 * 1000; // lines of one person this close together share their name
  const TYPING_EVERY = 2000;
  const TYPING_SHOWN = 4000;

  const byId = (id) => document.getElementById(id);
  const el = (tag, className, text) => {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  };
  const button = (className, text, onClick) => {
    const node = el('button', className, text);
    node.type = 'button';
    node.addEventListener('click', onClick);
    return node;
  };
  const icon = (paths) => {
    const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
    svg.setAttribute('viewBox', '0 0 24 24');
    svg.setAttribute('aria-hidden', 'true');
    for (const d of paths) {
      const path = document.createElementNS('http://www.w3.org/2000/svg', 'path');
      path.setAttribute('d', d);
      svg.append(path);
    }
    return svg;
  };
  const keeper = (kind) => ({ // a browser may forbid keeping anything
    get: (key) => { try { return window[kind].getItem(key); } catch { return null; } },
    set: (key, value) => { try { window[kind].setItem(key, value); } catch { /* it lasts as long as the page */ } },
    drop: (key) => { try { window[kind].removeItem(key); } catch { /* nothing was kept */ } },
  });
  const tab = keeper('sessionStorage');
  const device = keeper('localStorage');

  const state = {
    token: null, data: null, view: null, place: null, turn: 0,
    messages: [], more: false, loading: false, loadingOlder: false, newAfter: null,
    members: [], membersOf: null,
    socket: null, tries: 0, retry: 0, wasDown: false, syncTimer: 0,
    editing: null, draft: '', menu: null,
    typedAt: 0, typers: new Map(), lastChannel: new Map(), drafts: new Map(), readSent: new Map(), putBack: null, sending: Promise.resolve(),
  };

  // ---- little questions about what we have ----

  const same = (first, second) => String(first).toLowerCase() === String(second).toLowerCase();
  const isMe = (name) => same(name, state.data.me.username);
  const keyOf = (place) => (place.channel ? `c${place.channel}` : `w${place.with.toLowerCase()}`);
  const queryOf = (place) => (place.channel ? `channel=${place.channel}` : `with=${encodeURIComponent(place.with)}`);
  const spaceById = (id) => state.data.spaces.find((space) => space.id === id);
  const channelById = (id) => {
    for (const space of state.data.spaces) {
      const channel = space.channels.find((one) => one.id === id);
      if (channel) return { space, channel };
    }
    return null;
  };
  const talkBy = (name) => state.data.talks.find((talk) => same(talk.with, name));
  const isBlocked = (name) => state.data.blocked.some((one) => same(one, name));
  const unreadOf = (place) => (place.channel ? channelById(place.channel)?.channel.unread : talkBy(place.with)?.unread) ?? 0;
  const isHere = (event) => Boolean(state.place) && (event.channel ? state.place.channel === event.channel : Boolean(state.place.with) && same(state.place.with, event.with));

  // ---- talking to the server ----

  async function api(path, body) {
    const token = state.token;
    const response = await fetch(path, {
      method: body ? 'POST' : 'GET',
      headers: { ...(body ? { 'Content-Type': 'application/json' } : {}), ...(token ? { Authorization: `Bearer ${token}` } : {}) },
      body: body ? JSON.stringify(body) : undefined,
      cache: 'no-store',
    }).catch(() => { throw new Error('The game server did not answer. Is it still running?'); });
    const data = await response.json().catch(() => ({}));
    if (response.ok) return data;
    if (response.status === 401 && token && token === state.token && path.startsWith('/api/apex/')) signedOut('Please sign in again.');
    throw Object.assign(new Error(data.error || 'That did not work. Is the game server running?'), { status: response.status });
  }

  const complain = (error) => note(error.message);
  function note(text, good = false) {
    const line = byId('problem');
    line.textContent = text;
    line.classList.toggle('good', good);
    clearTimeout(note.timer);
    if (text) note.timer = setTimeout(() => { line.textContent = ''; }, 6000);
  }

  function show(screen) {
    byId('asleep').hidden = screen !== 'asleep';
    byId('door').hidden = screen !== 'door';
    byId('app').hidden = screen !== 'app';
  }

  // ---- the settings corner ----

  function readSettings() {
    let saved = null;
    try { saved = JSON.parse(device.get(SETTINGS_KEY)); } catch { /* unreadable counts as none */ }
    return { colour: COLOURS.some(([key]) => key === saved?.colour) ? saved.colour : COLOURS[0][0], compact: saved?.compact === true };
  }
  const settings = readSettings();
  function applySettings() {
    document.documentElement.style.setProperty('--accent', COLOURS.find(([key]) => key === settings.colour)[2]);
    document.body.classList.toggle('compact', settings.compact);
    device.set(SETTINGS_KEY, JSON.stringify(settings));
  }
  function buildSettings() {
    for (const [key, name, hex] of COLOURS) {
      const label = el('label', 'swatch');
      label.style.setProperty('--c', hex);
      const radio = el('input');
      radio.type = 'radio';
      radio.name = 'colour';
      radio.value = key;
      radio.checked = key === settings.colour;
      radio.addEventListener('change', () => { settings.colour = key; applySettings(); });
      label.append(radio, el('i'), document.createTextNode(name));
      byId('colours').append(label);
    }
    byId('compact').checked = settings.compact;
    byId('compact').addEventListener('change', (event) => { settings.compact = event.target.checked; applySettings(); });
  }
  function openSettings(open) {
    byId('settings').hidden = !open;
    byId('settingsToggle').setAttribute('aria-expanded', String(open));
    if (open) renderBlocked();
  }
  function renderBlocked() {
    const list = byId('blocked');
    list.replaceChildren();
    if (!state.data.blocked.length) list.append(el('li', 'hint', 'Nobody.'));
    for (const name of state.data.blocked) {
      const item = el('li');
      item.append(el('span', '', name), button('quiet', 'Unblock', () => unblock(name).catch(complain)));
      list.append(item);
    }
    byId('signedAs').textContent = `Signed in as ${state.data.me.username}${state.data.me.owner ? ' (Owner)' : ''}`;
  }

  // ---- drawing ----

  const initials = (name) => (name.replace(/[^\p{L}\p{N}]/gu, '') || name).slice(0, 2).toUpperCase();
  const hueOf = (name) => [...name.toLowerCase()].reduce((sum, letter) => (sum * 31 + letter.codePointAt(0)) % 360, 7);
  function avatar(name) {
    const face = el('span', 'avatar', initials(name));
    face.style.setProperty('--hue', hueOf(name));
    face.setAttribute('aria-hidden', 'true');
    return face;
  }
  const countBadge = (n) => el('span', 'count', n > 99 ? '99+' : String(n));
  const clock = (time) => new Date(time).toLocaleTimeString('en-GB', { hour: '2-digit', minute: '2-digit' }); // 20:13, narrow enough for the margin
  const dayOf = (time) => new Date(time).toDateString();
  function dayLabel(time) {
    const date = new Date(time);
    const yesterday = new Date();
    yesterday.setDate(yesterday.getDate() - 1);
    if (date.toDateString() === new Date().toDateString()) return 'Today';
    if (date.toDateString() === yesterday.toDateString()) return 'Yesterday';
    return date.toLocaleDateString('en-US', { weekday: 'long', month: 'long', day: 'numeric', ...(date.getFullYear() === new Date().getFullYear() ? {} : { year: 'numeric' }) });
  }

  function tile(label, content, current, unread, onClick) {
    const node = button('tile', undefined, onClick);
    node.title = label;
    node.setAttribute('aria-label', unread ? `${label}, ${unread} unread` : label);
    if (current) node.setAttribute('aria-current', 'true');
    const face = el('span', 'face');
    face.append(content);
    node.append(face);
    if (unread) node.append(countBadge(unread));
    return node;
  }

  const sum = (list) => list.reduce((total, one) => total + one.unread, 0);

  function renderRail() {
    const rail = byId('rail');
    const scrolled = rail.scrollTop;
    const short = (name) => {
      const words = name.split(' ').filter(Boolean);
      return (words.length > 1 ? [...words[0]][0] + [...words[1]][0] : [...name].slice(0, 2).join('')).toUpperCase();
    };
    rail.replaceChildren(
      tile('Direct messages', icon(['M3 6h18v12H3z', 'M3 7l9 7 9-7']), state.view === 'direct', sum(state.data.talks), () => openDirect().catch(complain)),
      el('span', 'rule'),
      ...state.data.spaces.map((space) => tile(space.name, document.createTextNode(short(space.name)), state.view === space.id, sum(space.channels), () => openSpace(space.id).catch(complain))),
      tile('Make or join a space', icon(['M12 5v14', 'M5 12h14']), false, 0, addSpace),
    );
    rail.scrollTop = scrolled;
  }

  function entry(label, className, current, unread, onClick, lead) {
    const node = button(`entry${unread ? ' unread' : ''}`, undefined, onClick);
    if (current) node.setAttribute('aria-current', 'true');
    if (lead) node.append(lead);
    node.append(el('span', `label ${className}`, label));
    if (unread) node.append(countBadge(unread));
    return node;
  }

  function goTo(place) {
    closeDrawers();
    openPlace(place).then(() => { if (matchMedia('(pointer: fine)').matches) byId('say').focus(); }).catch(complain);
  }

  function renderSide() {
    const side = byId('side');
    const scrolled = side.scrollTop;
    side.replaceChildren();
    const list = el('ul', 'list');

    if (state.view === 'direct') {
      side.append(el('h2', '', 'Direct messages'), el('p', 'hint', 'Only the two of you can read these.'));
      const talks = [...state.data.talks];
      if (state.place?.with && !talkBy(state.place.with)) talks.unshift({ with: state.place.with, unread: 0, online: false });
      for (const talk of talks) {
        const item = el('li');
        const face = el('span', `face-small${talk.online ? '' : ' away'}`);
        face.append(avatar(talk.with));
        item.append(entry(talk.with, '', Boolean(state.place?.with) && same(state.place.with, talk.with), talk.unread, () => goTo({ with: talk.with }), face));
        list.append(item);
      }
      side.append(list);
      if (!talks.length) side.append(el('p', 'hint', 'No direct messages yet.'));
      side.append(button('quiet', 'Write to somebody', writeToSomebody));
      side.scrollTop = scrolled;
      return;
    }

    const space = spaceById(state.view);
    if (!space) return;
    side.append(el('h2', '', space.name));
    if (space.code) {
      const box = el('div', 'invite');
      const text = el('div', '', 'Invite code');
      text.append(el('code', '', space.code));
      const copy = button('quiet', 'Copy', () => {
        Promise.resolve(navigator.clipboard?.writeText(space.code) ?? Promise.reject(new Error('no clipboard')))
          .then(() => { copy.textContent = 'Copied'; }, () => { copy.textContent = 'Select it'; });
      });
      box.append(text, copy);
      side.append(box);
    }
    side.append(el('h3', '', 'Channels'));
    for (const channel of space.channels) {
      const item = el('li');
      item.append(entry(channel.name, 'peak', state.place?.channel === channel.id, channel.unread, () => goTo({ channel: channel.id })));
      if (space.runs && space.channels.length > 1) {
        const drop = button('drop', '×', () => removeChannel(channel));
        drop.setAttribute('aria-label', `Remove the channel ${channel.name}`);
        drop.title = 'Remove this channel';
        item.append(drop);
      }
      list.append(item);
    }
    side.append(list);
    const foot = el('div', 'foot');
    if (space.runs) foot.append(button('quiet', 'Add a channel', () => addChannel(space)));
    if (space.yours) foot.append(button('quiet', 'Remove this space', () => removeSpace(space)));
    else if (!space.builtIn) foot.append(button('quiet', 'Leave this space', () => leaveSpace(space)));
    side.append(foot);
    side.scrollTop = scrolled;
  }

  function renderTop() {
    const name = byId('placeName');
    const sub = byId('placeSub');
    name.className = '';
    if (state.place?.channel) {
      const found = channelById(state.place.channel);
      name.className = 'peak';
      name.textContent = found?.channel.name ?? '';
      sub.textContent = found?.space.name ?? '';
    } else {
      name.textContent = state.place?.with ?? 'Direct messages';
      sub.textContent = state.place ? 'Just the two of you' : '';
    }
    const waiting = sum(state.data.talks) + state.data.spaces.reduce((total, space) => total + sum(space.channels), 0);
    document.title = waiting ? `(${waiting}) APEX` : 'APEX';
    // On a phone the spaces and channels are put away, so their button says that something is waiting.
    const toggle = byId('navToggle');
    toggle.querySelector('.count')?.remove();
    if (waiting) toggle.append(countBadge(waiting));
    toggle.setAttribute('aria-label', waiting ? `Spaces and channels, ${waiting} unread` : 'Spaces and channels');
  }

  function renderComposer() {
    const box = byId('say');
    const other = state.place?.with;
    const blocked = Boolean(other) && isBlocked(other);
    byId('composer').hidden = !state.place;
    box.disabled = blocked;
    byId('composer').querySelector('button').disabled = blocked;
    box.placeholder = !state.place ? '' : blocked ? `You blocked ${other}. Unblock to write.` : other ? `Write to ${other}` : `Write in ${channelById(state.place.channel)?.channel.name ?? ''}`;
  }

  const renderBadges = () => { renderRail(); renderSide(); renderTop(); };
  const renderAll = () => { renderBadges(); renderComposer(); renderTyping(); if (!byId('settings').hidden) renderBlocked(); };

  function renderPeople() {
    const panel = byId('people');
    const scrolled = panel.scrollTop;
    panel.replaceChildren();
    const row = (member, clickable) => {
      const node = clickable ? button(`person${member.online ? '' : ' away'}`, undefined, () => personCard(member.username)) : el('div', `person${member.online ? '' : ' away'}`);
      node.append(avatar(member.username), el('span', 'label', member.username));
      if (member.runs) node.append(el('span', 'tag', member.tag));
      if (isBlocked(member.username)) node.append(el('span', 'tag', 'blocked'));
      const dot = el('span', 'dot');
      dot.title = member.online ? 'On APEX now' : 'Away';
      node.append(dot);
      return node;
    };

    if (state.view === 'direct') {
      const other = state.place?.with;
      if (!other) return;
      const online = talkBy(other)?.online ?? state.members.find((member) => same(member.username, other))?.online ?? false;
      panel.append(el('h3', '', 'In this talk'), row({ username: state.data.me.username, online: true }, false), row({ username: other, online }, true));
      return;
    }
    if (state.membersOf !== state.view) return;
    const space = spaceById(state.view);
    const tag = space?.builtIn ? 'Owner' : 'maker';
    for (const [title, group] of [['Here now', state.members.filter((member) => member.online)], ['Away', state.members.filter((member) => !member.online)]]) {
      if (!group.length) continue;
      panel.append(el('h3', '', `${title} · ${group.length}`), ...group.map((member) => row({ ...member, tag }, !isMe(member.username))));
    }
    panel.scrollTop = scrolled;
  }

  function renderTyping() {
    const names = [...state.typers.keys()];
    byId('typing').textContent = !names.length ? '' : names.length === 1 ? `${names[0]} is writing…` : names.length === 2 ? `${names[0]} and ${names[1]} are writing…` : 'Several people are writing…';
  }

  function renderStart() {
    const start = byId('start');
    start.replaceChildren();
    if (state.loading) start.append(el('span', '', 'Fetching the talk…'));
    else if (!state.place) start.append(el('span', '', 'Choose somebody on the left, or write to somebody new.'));
    else if (state.more) start.append(button('quiet', 'Show earlier messages', () => older().catch(complain)));
    else if (state.place.with) start.append(el('span', '', `This is between you and ${state.place.with}. Nobody else can read it here.`));
    else start.append(el('span', '', `${channelById(state.place.channel)?.channel.name ?? 'This channel'} starts here.${state.messages.length ? '' : ' Say the first thing.'}`));
  }

  function canDelete(message) {
    if (isMe(message.username)) return true;
    if (!state.place.channel) return false;
    return Boolean(channelById(state.place.channel)?.space.runs) || state.data.me.owner; // the server decides; this only shows the button
  }

  function editor(message) {
    const form = el('div', 'editor');
    const box = el('textarea', 'editbox');
    box.maxLength = 500;
    box.value = state.draft;
    box.setAttribute('aria-label', 'Edit your message');
    box.addEventListener('input', () => { state.draft = box.value; });
    box.addEventListener('keydown', (event) => {
      if (event.key === 'Escape') { event.stopPropagation(); stopEditing(); }
      if (event.key === 'Enter' && !event.shiftKey && !event.isComposing) { event.preventDefault(); saveEdit(message.id); }
    });
    const row = el('div');
    row.append(button('primary', 'Save', () => saveEdit(message.id)), button('quiet', 'Cancel', stopEditing));
    form.append(box, row);
    return form;
  }

  function messageItem(message, follow) {
    const mine = isMe(message.username);
    const item = el('li', `msg${follow ? ' follow' : ''}${mine ? ' mine' : ''}${state.menu === message.id ? ' open' : ''}`);
    item.dataset.id = message.id;
    const lead = el('div', 'lead-col');
    if (!follow) lead.append(avatar(message.username));
    const stamp = el('time', 'stamp', clock(message.sentAt));
    stamp.dateTime = new Date(message.sentAt).toISOString();
    lead.append(stamp);

    const body = el('div', 'body');
    if (!follow) {
      const head = el('div', 'head');
      const who = el('b', 'who', message.username);
      who.style.setProperty('--hue', hueOf(message.username));
      const when = el('time', 'when', clock(message.sentAt));
      when.dateTime = stamp.dateTime;
      head.append(who, when);
      body.append(head);
    }
    if (state.editing === message.id) body.append(editor(message));
    else {
      body.append(el('p', 'text', message.text));
      if (message.editedAt) body.append(el('span', 'edited', '(edited)'));
    }

    const actions = el('div', 'actions');
    if (mine) actions.append(button('', 'Edit', () => startEditing(message)));
    if (canDelete(message)) actions.append(button('', 'Delete', () => deleteMessage(message)));
    if (!mine) {
      actions.append(button('', 'Report', () => reportMessage(message)));
      if (!isBlocked(message.username)) actions.append(button('', `Block ${message.username}`, () => blockPerson(message.username)));
    }
    body.append(actions);

    const more = button('more', '⋯', () => {
      state.menu = state.menu === message.id ? null : message.id;
      for (const other of byId('messages').querySelectorAll('.msg')) other.classList.toggle('open', Number(other.dataset.id) === state.menu);
      more.setAttribute('aria-expanded', String(state.menu === message.id));
      if (state.menu === message.id) actions.scrollIntoView({ block: 'nearest' });
    });
    more.setAttribute('aria-label', `What to do with the message from ${message.username}`);
    more.setAttribute('aria-expanded', String(state.menu === message.id));
    item.append(lead, body, more);
    return item;
  }

  /** `where` the view ends up: 'bottom', 'new' (at the first unread), 'stick' (down if it was down) or as it was. */
  function renderLog(where = 'stick') {
    const log = byId('log');
    const list = byId('messages');
    const wasDown = log.scrollHeight - log.scrollTop - log.clientHeight < 80;
    const top = log.scrollTop;
    const active = document.activeElement;
    const caret = active?.classList.contains('editbox') ? [active.selectionStart, active.selectionEnd] : null;
    const divider = (text, kind) => el('li', `divider ${kind}`, text);

    const items = [];
    let previous = null;
    let marked = false;
    for (const message of state.messages) {
      const newDay = !previous || dayOf(previous.sentAt) !== dayOf(message.sentAt);
      if (newDay) items.push(divider(dayLabel(message.sentAt), 'day'));
      const fresh = !marked && state.newAfter !== null && message.id > state.newAfter && !isMe(message.username);
      if (fresh) { items.push(divider('New since you last looked', 'fresh')); marked = true; }
      const follow = !newDay && !fresh && previous.username === message.username && message.sentAt - previous.sentAt < FOLLOW_MS;
      items.push(messageItem(message, follow));
      previous = message;
    }
    list.replaceChildren(...items);
    renderStart();

    const box = list.querySelector('.editbox');
    if (box && (caret || where === 'edit')) {
      box.focus({ preventScroll: true });
      box.setSelectionRange(...(caret ?? [box.value.length, box.value.length]));
    }
    const mark = list.querySelector('.fresh');
    if (where === 'new' && mark) log.scrollTop = mark.offsetTop - log.clientHeight / 4;
    else if (where === 'bottom' || where === 'new' || (where === 'stick' && wasDown && !box)) log.scrollTop = log.scrollHeight;
    else log.scrollTop = top; // also while editing, so that the editor stays under your hands
    if (where === 'edit' && box) box.parentElement.scrollIntoView({ block: 'nearest' }); // with its Save and Cancel
  }

  // ---- moving around ----

  async function openPlace(place) {
    if (state.place) state.drafts.set(keyOf(state.place), byId('say').value);
    const turn = ++state.turn;
    const waiting = unreadOf(place);
    Object.assign(state, { place, messages: [], more: false, loading: true, newAfter: null, editing: null, menu: null, typedAt: 0 });
    for (const timer of state.typers.values()) clearTimeout(timer);
    state.typers.clear();
    byId('say').value = state.drafts.get(keyOf(place)) ?? '';
    grow();
    note('');
    if (place.channel) state.lastChannel.set(channelById(place.channel).space.id, place.channel);
    renderAll();
    renderPeople();
    renderLog('bottom');
    let data;
    try {
      data = await api(`/api/apex/messages?${queryOf(place)}`);
    } finally {
      if (turn === state.turn) state.loading = false;
    }
    if (turn !== state.turn) return;
    if (data.with) place.with = data.with; // written as the account is
    const known = new Set(data.messages.map((message) => message.id));
    state.messages = [...data.messages, ...state.messages.filter((message) => !known.has(message.id))].sort((a, b) => a.id - b.id);
    state.more = data.more;
    state.newAfter = waiting ? data.lastRead : null;
    renderAll();
    renderPeople();
    renderLog(waiting ? 'new' : 'bottom');
    markRead();
  }

  const channelFor = (space) => {
    const last = state.lastChannel.get(space.id);
    return space.channels.some((channel) => channel.id === last) ? last : space.channels[0].id;
  };

  async function openSpace(id) {
    const space = spaceById(id);
    if (!space) return;
    state.view = id;
    await Promise.all([openPlace({ channel: channelFor(space) }), loadPeople()]);
  }

  async function openDirect(name) {
    state.view = 'direct';
    const target = name ?? state.data.talks[0]?.with;
    if (target) return openPlace({ with: target });
    if (state.place) state.drafts.set(keyOf(state.place), byId('say').value); // nobody to write to yet: keep the half-written line
    byId('say').value = '';
    state.turn++;
    Object.assign(state, { place: null, messages: [], more: false, loading: false });
    renderAll();
    renderPeople();
    renderLog();
  }

  async function loadPeople() {
    const space = state.view;
    if (space === 'direct') return renderPeople();
    const { members } = await api(`/api/apex/members?space=${space}`);
    if (state.view !== space) return;
    Object.assign(state, { members, membersOf: space });
    renderPeople();
  }

  async function older() {
    const first = state.messages[0]?.id;
    if (!state.more || state.loadingOlder || state.loading || !first) return;
    state.loadingOlder = true;
    const turn = state.turn;
    try {
      const data = await api(`/api/apex/messages?${queryOf(state.place)}&before=${first}`);
      if (turn !== state.turn) return;
      const log = byId('log');
      const height = log.scrollHeight;
      const top = log.scrollTop;
      state.messages = [...data.messages, ...state.messages];
      state.more = data.more;
      renderLog('keep');
      log.scrollTop = top + (log.scrollHeight - height); // what you were reading stays where it was
    } finally {
      state.loadingOlder = false;
    }
  }

  function markRead() {
    const place = state.place;
    if (!place || !state.data || state.loading || document.hidden) return;
    const target = place.channel ? channelById(place.channel)?.channel : talkBy(place.with);
    if (target?.unread) { target.unread = 0; renderBadges(); }
    const last = state.messages.at(-1)?.id;
    if (!last || last <= (state.readSent.get(keyOf(place)) ?? 0)) return;
    state.readSent.set(keyOf(place), last);
    api('/api/apex/read', { ...place, lastId: last }).catch(() => state.readSent.delete(keyOf(place)));
  }

  /** Fetches the spaces again, after something about them changed, and keeps to where we are if it is still there. */
  async function sync() {
    const data = await api('/api/apex/state');
    if (!state.token) return;
    state.data = data;
    if (state.view !== 'direct') {
      const space = spaceById(state.view);
      if (!space) {
        const going = openSpace(state.data.spaces[0].id);
        note('That space is gone.'); // said after moving, because moving clears the line
        return going;
      }
      if (!space.channels.some((channel) => channel.id === state.place?.channel)) return Promise.all([openPlace({ channel: channelFor(space) }), loadPeople()]);
    }
    renderAll();
    renderLog('stick');
    markRead();
    await loadPeople();
  }
  function scheduleSync() {
    clearTimeout(state.syncTimer);
    state.syncTimer = setTimeout(() => { if (state.token) sync().catch(complain); }, 150);
  }

  // ---- what arrives by itself ----

  function add(message) {
    if (!state.messages.some((one) => one.id === message.id)) {
      state.messages.push(message);
      state.messages.sort((a, b) => a.id - b.id);
    }
    renderLog(isMe(message.username) ? 'bottom' : 'stick');
  }
  const replace = (message) => {
    state.messages = state.messages.map((one) => (one.id === message.id ? message : one));
    renderLog('stick');
  };
  const drop = (id) => {
    if (state.editing === id) state.editing = null;
    state.messages = state.messages.filter((one) => one.id !== id);
    renderLog('stick');
  };

  function onLive(event) {
    if (event.type === 'ready') {
      state.tries = 0;
      byId('lost').hidden = true;
      if (state.wasDown) { // what was written meanwhile is fetched again
        state.wasDown = false;
        state.readSent.clear();
        sync().then(() => state.place && openPlace(state.place)).catch(complain);
      }
      return;
    }
    if (!state.data) return;
    if (event.type === 'changed') return scheduleSync();
    if (event.type === 'presence') {
      for (const member of state.members) if (same(member.username, event.username)) member.online = event.online;
      const talk = talkBy(event.username);
      if (talk) talk.online = event.online;
      renderPeople();
      if (state.view === 'direct') renderSide();
      return;
    }
    const here = isHere(event);
    if (event.type === 'typing') {
      if (!here || isMe(event.username)) return;
      clearTimeout(state.typers.get(event.username));
      state.typers.set(event.username, setTimeout(() => { state.typers.delete(event.username); renderTyping(); }, TYPING_SHOWN));
      renderTyping();
      return;
    }
    if (event.type === 'message') {
      const { message } = event;
      clearTimeout(state.typers.get(message.username));
      if (here) { state.typers.delete(message.username); renderTyping(); add(message); }
      if (!isMe(message.username) && (!here || document.hidden)) {
        const target = event.channel ? channelById(event.channel)?.channel : talkBy(event.with);
        if (target) { target.unread++; renderBadges(); }
      } else if (here) markRead();
      if (event.with && !talkBy(event.with)) scheduleSync(); // a new direct message
      return;
    }
    if (event.type === 'edited' && here) replace(event.message);
    if (event.type === 'deleted') {
      if (here) drop(event.id);
      else scheduleSync(); // it may have been counted as unread
    }
  }

  function connect() {
    clearTimeout(state.retry);
    const socket = new WebSocket(`${location.protocol === 'https:' ? 'wss:' : 'ws:'}//${location.host}/ws/apex`);
    state.socket = socket;
    socket.addEventListener('open', () => socket.send(JSON.stringify({ type: 'auth', token: state.token })));
    socket.addEventListener('message', ({ data }) => { if (state.socket === socket) onLive(JSON.parse(data)); });
    socket.addEventListener('close', ({ code }) => {
      if (state.socket !== socket) return;
      state.socket = null;
      if (code === 4001 || code === 4003) return signedOut('Please sign in again.');
      const lost = byId('lost');
      lost.hidden = false;
      lost.textContent = code === 4008 ? 'Open in too many windows' : 'Reconnecting…';
      if (code === 4008) return;
      state.wasDown = true;
      state.retry = setTimeout(connect, Math.min(15_000, 1000 * 2 ** state.tries++));
    });
  }

  // ---- doing things ----

  function openDialog() {
    const dialog = byId('dialog');
    if (dialog.open) dialog.close();
    dialog.replaceChildren();
    return dialog;
  }

  /** A question in a window of our own; `run` does the work and may refuse with an error that is shown in the window. */
  function ask({ title, text, fields = [], ok, danger = false, run }) {
    const dialog = openDialog();
    const form = el('form');
    form.append(el('h2', '', title));
    if (text) form.append(el('p', 'explain', text));
    const inputs = fields.map((field) => {
      const label = el('label', '', field.label);
      const input = el('input');
      input.name = field.name;
      input.maxLength = field.max;
      input.autocomplete = 'off';
      label.append(input);
      form.append(label);
      return input;
    });
    const problem = el('p', 'problem');
    problem.setAttribute('role', 'alert');
    const go = el('button', danger ? 'danger' : 'primary', ok);
    go.type = 'submit';
    const row = el('div', 'row');
    const cancel = button('quiet', 'Cancel', () => dialog.close());
    row.append(cancel, go);
    form.append(problem, row);
    form.addEventListener('submit', async (event) => {
      event.preventDefault();
      go.disabled = true;
      try {
        await run(Object.fromEntries(inputs.map((input) => [input.name, input.value])));
        if (form.isConnected) dialog.close();
      } catch (error) {
        problem.textContent = error.message;
        go.disabled = false;
      }
    });
    dialog.append(form);
    dialog.showModal();
    (inputs[0] ?? (danger ? cancel : go)).focus(); // a stray Enter must not remove anything
  }

  function choices(title, text, ...buttons) {
    const dialog = openDialog();
    const stack = el('div', 'stack');
    stack.append(el('h2', '', title));
    if (text) stack.append(el('p', 'explain', text));
    stack.append(...buttons, button('quiet', 'Cancel', () => dialog.close()));
    dialog.append(stack);
    dialog.showModal();
  }
  const closeDialog = () => { const dialog = byId('dialog'); if (dialog.open) dialog.close(); };

  async function arrive(spaceId) {
    state.data = await api('/api/apex/state');
    closeDrawers();
    await openSpace(spaceId);
  }

  function addSpace() {
    closeDrawers();
    choices('Another space', 'A space is a place of your own with its own channels. Friends get in with its invite code.',
      button('primary', 'Make a new space', () => ask({
        title: 'Make a new space', fields: [{ name: 'name', label: 'What is it called?', max: 30 }], ok: 'Make it',
        run: async ({ name }) => { const { space } = await api('/api/apex/spaces', { name }); await arrive(space); },
      })),
      button('quiet', 'Join with an invite code', () => ask({
        title: 'Join a space', fields: [{ name: 'code', label: 'Invite code, 8 letters and numbers', max: 12 }], ok: 'Join',
        run: async ({ code }) => { const { space } = await api('/api/apex/spaces/join', { code }); await arrive(space); },
      })));
  }

  const addChannel = (space) => ask({
    title: 'Add a channel', fields: [{ name: 'name', label: 'Name of the channel', max: 24 }], ok: 'Add it',
    run: async ({ name }) => {
      const { channel } = await api('/api/apex/channels', { space: space.id, name });
      state.data = await api('/api/apex/state');
      goTo({ channel });
    },
  });

  const removeChannel = (channel) => ask({
    title: `Remove ${channel.name}?`, text: 'The channel and everything written in it goes, for everybody. This cannot be undone.', ok: 'Remove it', danger: true,
    run: async () => { await api('/api/apex/channels/delete', { channel: channel.id }); await sync(); },
  });

  async function goneFrom(path, space) {
    await api(path, { space: space.id });
    clearTimeout(state.syncTimer); // we know already; no need to be told that it is gone
    await arrive(state.data.spaces[0].id);
  }

  const removeSpace = (space) => ask({
    title: `Remove ${space.name}?`, text: 'The space, its channels and everything written in them goes, for everybody. This cannot be undone.', ok: 'Remove it', danger: true,
    run: () => goneFrom('/api/apex/spaces/delete', space),
  });

  const leaveSpace = (space) => ask({
    title: `Leave ${space.name}?`, text: 'You can come back with its invite code.', ok: 'Leave', danger: true,
    run: () => goneFrom('/api/apex/spaces/leave', space),
  });

  const writeToSomebody = () => {
    closeDrawers();
    ask({
      title: 'Write to somebody', fields: [{ name: 'name', label: 'Their account name', max: 24 }], ok: 'Open',
      run: async ({ name }) => {
        if (isMe(name.trim())) throw new Error('That is you. Choose somebody else.');
        const found = await api(`/api/apex/messages?with=${encodeURIComponent(name.trim())}`);
        await openDirect(found.with);
      },
    });
  };

  function personCard(name) {
    closeDrawers();
    choices(name, '',
      button('primary', 'Send a direct message', () => { closeDialog(); openDirect(name).catch(complain); }),
      isBlocked(name)
        ? button('quiet', 'Unblock', () => { closeDialog(); unblock(name).catch(complain); })
        : button('quiet', 'Block', () => blockPerson(name)));
  }

  function startEditing(message) {
    Object.assign(state, { editing: message.id, draft: message.text, menu: null });
    renderLog('edit');
  }
  function stopEditing() {
    state.editing = null;
    renderLog('stick');
  }
  async function saveEdit(id) {
    try {
      const { message } = await api('/api/apex/messages/edit', { id, text: state.draft });
      if (state.editing === id) state.editing = null;
      replace(message);
    } catch (error) { complain(error); }
  }

  function deleteMessage(message) {
    ask({
      title: 'Delete this message?', text: message.text.length > 140 ? `${message.text.slice(0, 140)}…` : message.text, ok: 'Delete', danger: true,
      run: async () => { await api('/api/apex/messages/delete', { id: message.id }); drop(message.id); },
    });
  }

  function reportMessage(message) {
    ask({
      title: `Report a message from ${message.username}`,
      text: state.place.with ? 'The Owner sees who wrote it and your reason. The words of a direct message are not passed on.' : 'The Owner sees the message and your reason.',
      fields: [{ name: 'reason', label: 'What is wrong with it?', max: 160 }], ok: 'Send report',
      run: async ({ reason }) => {
        await api('/api/apex/messages/report', { id: message.id, reason });
        note('Thank you. The Owner will look at it.', true);
      },
    });
  }

  function blockPerson(name) {
    ask({
      title: `Block ${name}?`, text: 'You will not see what they write, here or in the game, and neither of you can send the other direct messages. You can undo this in the settings.', ok: 'Block', danger: true,
      run: async () => { await api('/api/chat/block', { username: name }); await refreshPlace(); },
    });
  }
  async function unblock(name) {
    await api('/api/chat/unblock', { username: name });
    await refreshPlace();
  }
  async function refreshPlace() {
    state.data = await api('/api/apex/state');
    if (state.place) await openPlace(state.place);
    else renderAll();
    await loadPeople();
  }

  // ---- in and out ----

  async function enter() {
    state.data = await api('/api/apex/state');
    const first = state.data.spaces[0];
    state.view = first.id;
    show('app');
    connect();
    await Promise.all([openPlace({ channel: first.channels[0].id }), loadPeople()]);
  }

  function signedOut(message) {
    const socket = state.socket;
    state.socket = null;
    socket?.close();
    clearTimeout(state.retry);
    clearTimeout(state.syncTimer);
    for (const timer of state.typers.values()) clearTimeout(timer);
    for (const map of [state.typers, state.lastChannel, state.drafts, state.readSent]) map.clear();
    Object.assign(state, { token: null, data: null, view: null, place: null, turn: state.turn + 1, messages: [], members: [], membersOf: null, editing: null, menu: null, wasDown: false, tries: 0, draft: '', putBack: null });
    tab.drop(TOKEN_KEY);
    closeDialog();
    closeDrawers();
    openSettings(false);
    for (const id of ['rail', 'side', 'people', 'messages', 'start']) byId(id).replaceChildren(); // nothing stays behind for the next one
    byId('say').value = '';
    byId('lost').hidden = true;
    byId('signProblem').textContent = message;
    document.title = 'APEX';
    show('door');
  }

  async function signIn(event) {
    event.preventDefault();
    const mode = event.submitter?.value === 'register' ? 'register' : 'login';
    const buttons = event.target.querySelectorAll('button');
    const problem = byId('signProblem');
    problem.textContent = '';
    buttons.forEach((one) => { one.disabled = true; });
    try {
      const { token } = await api(`/api/auth/${mode}`, { username: byId('name').value.trim(), password: byId('password').value });
      byId('password').value = '';
      state.token = token;
      tab.set(TOKEN_KEY, token);
      await enter();
    } catch (error) {
      if (state.token) signedOut(error.message);
      else problem.textContent = error.message;
    } finally {
      buttons.forEach((one) => { one.disabled = false; });
    }
  }

  // ---- hands on the page ----

  function closeDrawers() { document.body.classList.remove('nav-open', 'people-open'); }
  function drawer(name) {
    const open = !document.body.classList.contains(name);
    closeDrawers();
    openSettings(false);
    document.body.classList.toggle(name, open);
  }

  function grow() {
    const box = byId('say');
    box.style.height = '';
    if (box.value) box.style.height = `${Math.min(140, box.scrollHeight + 2)}px`;
    byId('left').textContent = box.value.length > 400 ? String(500 - box.value.length) : '';
  }

  async function send(event) {
    event.preventDefault();
    const box = byId('say');
    const text = box.value;
    const place = state.place;
    if (!place || !text.trim()) return;
    const token = state.token;
    box.value = '';
    state.typedAt = 0;
    grow();
    note('');
    try {
      // One after the other, so that quick lines arrive in the order they were written.
      const posted = state.sending.then(() => {
        if (state.token !== token) throw new Error('signed out');
        return api('/api/apex/messages', { ...place, text });
      });
      state.sending = posted.catch(() => {});
      const { message } = await posted;
      if (state.place !== place) return;
      state.newAfter = null;
      add(message);
      markRead();
      if (place.with && !talkBy(place.with)) scheduleSync();
    } catch (error) {
      if (state.token !== token) return; // signed out meanwhile: it is nobody's to see now
      // Nothing typed is lost, also when somebody has moved elsewhere before the answer came.
      const key = keyOf(place);
      const stillThere = Boolean(state.place) && keyOf(state.place) === key;
      const kept = stillThere ? box.value : state.drafts.get(key);
      // Several refused in a row go back in the order they were written; before anything typed since.
      const back = !kept ? text : kept === state.putBack ? `${kept}\n${text}` : `${text}\n${kept}`;
      state.putBack = back;
      if (stillThere) {
        box.value = back;
        grow();
      } else state.drafts.set(key, back);
      note(stillThere ? error.message : `Not sent to ${place.with ?? channelById(place.channel)?.channel.name ?? 'the channel you left'}: ${error.message}`);
    }
  }

  function typed() {
    grow();
    const box = byId('say');
    if (!state.place || !box.value.trim() || Date.now() - state.typedAt < TYPING_EVERY || state.socket?.readyState !== WebSocket.OPEN) return;
    state.typedAt = Date.now();
    state.socket.send(JSON.stringify({ type: 'typing', ...state.place }));
  }

  function wire() {
    byId('sign').addEventListener('submit', signIn);
    byId('composer').addEventListener('submit', send);
    byId('say').addEventListener('input', typed);
    byId('say').addEventListener('keydown', (event) => { // on a touch keyboard, Enter is a new line and the button sends
      if (event.key !== 'Enter' || event.shiftKey || event.isComposing || matchMedia('(pointer: coarse)').matches) return;
      event.preventDefault();
      byId('composer').requestSubmit();
    });
    byId('log').addEventListener('scroll', () => { if (byId('log').scrollTop < 60) older().catch(complain); }, { passive: true });
    // When the list gets lower (a longer message being typed, a refusal below it, a phone's keyboard),
    // what was at its foot stays there.
    let height = 0;
    new ResizeObserver(() => {
      const log = byId('log');
      if (log.clientHeight && log.clientHeight < height) log.scrollTop += height - log.clientHeight;
      height = log.clientHeight;
    }).observe(byId('log'));
    byId('navToggle').addEventListener('click', () => drawer('nav-open'));
    byId('peopleToggle').addEventListener('click', () => drawer('people-open'));
    byId('shade').addEventListener('click', closeDrawers);
    byId('settingsToggle').addEventListener('click', () => { closeDrawers(); openSettings(byId('settings').hidden); });
    document.addEventListener('pointerdown', (event) => {
      if (!byId('settings').hidden && !event.target.closest('#settings, #settingsToggle')) openSettings(false);
    });
    document.addEventListener('keydown', (event) => { if (event.key === 'Escape') { closeDrawers(); openSettings(false); } });
    document.addEventListener('visibilitychange', markRead);
    byId('signOut').addEventListener('click', () => {
      const token = state.token;
      signedOut('');
      fetch('/api/auth/logout', { method: 'POST', headers: { Authorization: `Bearer ${token}` } }).catch(() => {});
    });
  }

  async function start() {
    buildSettings();
    applySettings();
    wire();
    try {
      const response = await fetch('/api/health', { cache: 'no-store' });
      if (!response.ok || (await response.json()).ok !== true) throw new Error('no server');
    } catch {
      return show('asleep');
    }
    state.token = tab.get(TOKEN_KEY);
    if (!state.token) return show('door');
    try {
      await enter();
    } catch (error) {
      signedOut(error.status === 401 ? '' : error.message);
    }
  }

  start();
})();
