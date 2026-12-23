import assert from 'node:assert/strict';
import fs from 'node:fs';
import test from 'node:test';
import {
  BOARD, COMPLAINERS, HEARD_AT, ROOMS, ROUND, SAYS, SOCKETS, boardState, callerOf, callsOf, captionsOf, compareBooks, createBoard, isRinging, lift, mergeBoard, plug, putDown, readBoard, readBook, restBoard, stepBoard,
} from '../src/core/switchboard.js';
import { createSeededRng } from '../src/world/legacyRoomGeneration.js';
import { createWalkGrid, findPath } from '../src/entities/pathing.js';
import { PORTER, porterStep } from '../src/entities/guestRules.js';

const [WALK, REACTION] = [6.25, 0.6];
const DIFFICULTIES = [1.25, 1, 0.9, 0.8, 0.7, 0.7 * 0.67]; // Easy to Hell, and Hell with the house rule of short notice
const kinds = (events) => events.map(({ kind }) => kind);
/** Lets time pass and collects what happens. */
function wait(board, seconds, options, dt = 1 / 60) {
  const events = [];
  for (let time = 0; time < seconds - 1e-9; time += dt) events.push(...stepBoard(board, dt, options));
  return events;
}
const untilItRings = (board) => { for (let i = 0; i < 4000 && !isRinging(board) && !board.open; i++) stepBoard(board, 1 / 60); };

// The last room is the lobby turned round. The board stands on the reception desk; the clerk's side of it is the longer way.
const lobby = JSON.parse(fs.readFileSync(new URL('../src/assets/rooms/lobby-layout.json', import.meta.url), 'utf8'));
const turned = lobby.colliders.map(({ minX, maxX, minZ, maxZ }) => ({ minX: -maxX, maxX: -minX, minZ: -26 - maxZ, maxZ: -26 - minZ }));
const grid = createWalkGrid({ origin: { x: 0, z: 0 }, width: 24, length: 26, colliders: turned }, 0.4);
const ENTRANCE = { x: 0, z: -1.2 };
const [GUEST_SIDE, CLERK_SIDE] = [{ x: -5.5, z: -15.1 }, { x: -9.2, z: -15.1 }];
const wayTo = (from, to) => {
  const path = findPath(grid, from, to);
  assert.ok(Math.hypot(path.at(-1).x - to.x, path.at(-1).z - to.z) < 0.8, `no way to ${to.x}, ${to.z}`);
  return path.reduce((sum, point, i) => { const last = i ? path[i - 1] : from; return sum + Math.hypot(point.x - last.x, point.z - last.z); }, 0);
};

/**
 * Somebody plays the whole room. They walk to the board, react to the ring, listen until they know the room (`rounds` more rounds if
 * they are unsure), look for the name and plug it in. `names` says how they get from what they heard to a socket.
 */
function play({ seed = 1, warning = 1, side = CLERK_SIDE, rounds = 0, names = (board) => callerOf(board), search = 2, dt = 1 / 60, flees = 0 }) {
  const board = createBoard(seed, { warning });
  const slack = []; // seconds the guest would still have waited
  let time = 0; let ready = wayTo(ENTRANCE, side) / WALK; let step = 'wait'; let next = 0;
  const complaints = [];
  while (!board.open && time < 900) {
    time += dt;
    for (const event of stepBoard(board, dt)) {
      if (event.kind === 'rings') { step = 'reach'; next = Math.max(time + REACTION, ready); }
      if (event.kind === 'late') { complaints.push(event); step = 'wait'; ready = time + flees; }
    }
    if (step === 'reach' && time >= next) { lift(board); step = 'listen'; next = time + HEARD_AT[1] + 1.5 + rounds * ROUND; }
    if (step === 'listen' && time >= next) { step = 'search'; next = time + search + REACTION; }
    if (step === 'search' && time >= next) {
      const [event] = plug(board, names(board));
      if (event.kind === 'right') slack.push(board.lastLeft ?? 0); else complaints.push(event);
      step = 'wait';
      ready = time + (event.kind === 'right' ? 0 : flees);
    }
    board.lastLeft = board.left;
  }
  return { time, board, complaints, slack };
}

test('every seed lets four different rooms call, and all eight have their turn', () => {
  const seen = Object.fromEntries(SOCKETS.map((room) => [room, 0]));
  for (let seed = 1; seed <= 2000; seed++) {
    const calls = callsOf(seed);
    assert.equal(calls.length, 4);
    assert.equal(new Set(calls).size, 4, `seed ${seed}`);
    assert.deepEqual(callsOf(seed), calls);
    calls.forEach((room) => { seen[room] += 1; });
  }
  assert.equal(SOCKETS.length, 8);
  for (const [room, times] of Object.entries(seen)) assert.ok(times > 850 && times < 1150, `${room}: ${times} of 2000`);
  assert.notDeepEqual(callsOf(7), callsOf(2 ** 31 + 7));
});

test('no sound belongs to two rooms, and all of them exist in the game', () => {
  const sounds = SOCKETS.flatMap((room) => ROOMS[room].sounds.map(({ play: sound }) => sound));
  assert.equal(new Set(sounds).size, 16);
  const [rooms, hotel] = ['roomSounds', 'hotelSounds'].map((file) => fs.readFileSync(new URL(`../src/audio/${file}.js`, import.meta.url), 'utf8'));
  for (const sound of sounds) assert.ok(rooms.includes(`const ${sound} = (`) || hotel.includes(`play${sound[0].toUpperCase()}${sound.slice(1)}(`), sound);
});

test('each sound is one clear sentence that a child can read in time, and it never says the name', () => {
  const small = new Set(['somebody', 'where', 'under', 'behind', 'away', 'round']);
  const words = {};
  for (const room of SOCKETS) {
    const { name, sounds } = ROOMS[room];
    for (const { says } of sounds) {
      assert.match(says, /^[A-Z][^.!?]+\.$/, 'one sentence');
      assert.ok(says.split(' ').length <= 8, says);
      for (const part of name.toLowerCase().split(' ').filter((one) => one !== 'little')) assert.ok(!says.toLowerCase().includes(part), `${says} gives away ${name}`);
      for (const word of says.toLowerCase().match(/[a-z]{4,}/g)) if (!small.has(word)) { assert.ok(!words[word] || words[word] === room, `"${word}" is heard in two rooms`); words[word] = room; }
    }
  }
});

test('a quiet room, then it rings; the receiver tells what can be heard, sentence by sentence', () => {
  const board = createBoard(3);
  assert.deepEqual(kinds(lift(board)), ['hum']);
  assert.deepEqual(kinds(plug(board, callerOf(board))), ['nobody'], 'before it rings nothing counts');
  assert.deepEqual(kinds(wait(board, 4.9)), []);
  assert.deepEqual(kinds(wait(board, 0.2)), ['rings']);
  assert.deepEqual(captionsOf(board), []);
  assert.deepEqual(kinds(lift(board)), ['lifted']);
  const { sounds } = ROOMS[callerOf(board)];
  assert.deepEqual(wait(board, 1).filter(({ kind }) => kind === 'sound').map(({ play: sound }) => sound), [sounds[0].play]);
  assert.deepEqual(captionsOf(board), [sounds[0].says]);
  wait(board, 2.5);
  assert.deepEqual(captionsOf(board), sounds.map(({ says }) => says), 'both stay on the screen');
  assert.deepEqual(wait(board, ROUND).filter(({ kind }) => kind === 'sound').map(({ play: sound }) => sound), sounds.map(({ play: sound }) => sound), 'and then it begins again');
  putDown(board);
  assert.deepEqual(captionsOf(board), []);
  assert.equal(wait(board, 3).some(({ kind }) => kind === 'sound'), false);
});

test('whoever listens is done in about a minute without a single complaint, on every difficulty', () => {
  for (const warning of DIFFICULTIES) for (const side of [GUEST_SIDE, CLERK_SIDE]) for (let seed = 1; seed <= 40; seed++) {
    const run = play({ seed, warning, side });
    assert.ok(run.board.open && run.complaints.length === 0, `warning ${warning}, seed ${seed}`);
    assert.ok(run.time < 65, `${run.time.toFixed(0)} s`);
    assert.ok(Math.min(...run.slack) > 8, `only ${Math.min(...run.slack).toFixed(1)} s to spare`);
  }
});

test('a slow player who hears it twice and looks at every name for a while still makes it', () => {
  for (const warning of DIFFICULTIES) for (let seed = 1; seed <= 40; seed++) {
    const run = play({ seed, warning, rounds: 1, search: 4 });
    assert.ok(run.board.open && run.complaints.length === 0, `warning ${warning}, seed ${seed}: ${run.complaints.length} complaints`);
  }
  assert.equal(play({ rounds: 2, search: 5 }).complaints.length, 0, 'three times on Normal');
});

test('it can be won with the sound off: one word of the sentences is enough to know the room', () => {
  // Written down by hand from the sentences, not taken from the table.
  const CLUES = { dance: 'Ballroom', feet: 'Ballroom', kettle: 'Kitchen', plates: 'Kitchen', washing: 'Laundry', sheets: 'Laundry', drain: 'Swimming Bath', tiles: 'Swimming Bath', curtain: 'Little Theatre', stage: 'Little Theatre', book: 'Library', clock: 'Library', sky: 'Courtyard', rain: 'Courtyard', coal: 'Boiler House', valve: 'Boiler House' };
  const reads = (board) => {
    const [first, second] = captionsOf(board);
    const [one, two] = [first, second].map((says) => CLUES[says.toLowerCase().match(/[a-z]+/g).find((word) => Object.hasOwn(CLUES, word))]);
    assert.equal(one, two, 'both sentences mean the same room');
    return SOCKETS.find((room) => ROOMS[room].name === one);
  };
  // Two and a half words a second is slow reading, so they take three seconds longer.
  for (let seed = 1; seed <= 60; seed++) for (const warning of [1, 0.7]) assert.equal(play({ seed, warning, names: reads, search: 5 }).complaints.length, 0, `seed ${seed}`);
  for (const kind of ['begins', 'tip', 'rings', 'again', 'hurry', 'dropped', 'hum', 'nobody', 'wrong', 'late', 'open']) assert.ok(SAYS[kind].length > 10, kind);
});

test('doing nothing never opens the door, and neither does holding the receiver', () => {
  for (const holds of [false, true]) {
    const board = createBoard(11);
    let late = 0; let longest = 0; let since = 0;
    for (let time = 0; time < 1800; time += 0.05) {
      if (holds && isRinging(board)) lift(board); // again and again
      since += 0.05;
      const events = stepBoard(board, 0.05);
      if (kinds(events).includes('rings')) since = 0;
      if (kinds(events).includes('late')) { late += 1; longest = Math.max(longest, since); }
    }
    assert.equal(board.open, false);
    assert.equal(readBook(board.calls, board.book).answered, 0);
    assert.ok(late >= 50, `${late} complaints in half an hour`);
    assert.ok(longest <= BOARD.patience + BOARD.stays + 0.1, `${longest} s on one ring`);
  }
});

test('trying sockets blindly costs far more than listening', () => {
  let complaints = 0; let fewest = Infinity;
  const RUNS = 300;
  for (let seed = 1; seed <= RUNS; seed++) {
    const roll = createSeededRng(seed * 31);
    let call = -1; let untried = [];
    const guesses = (board) => {
      const { answered } = readBook(board.calls, board.book);
      if (answered !== call) { call = answered; untried = SOCKETS.filter((room) => !board.calls.slice(0, answered).includes(room)); } // clever: nobody calls twice
      return untried.splice(Math.floor(roll() * untried.length), 1)[0];
    };
    const run = play({ seed, names: guesses });
    assert.ok(run.board.open);
    complaints += run.complaints.length;
    fewest = Math.min(fewest, run.complaints.length);
  }
  assert.ok(complaints / RUNS > 8, `${(complaints / RUNS).toFixed(1)} complaints on average`);
});

test('a wrong plug costs one complaint, and the same guest calls again after eight seconds', () => {
  const board = createBoard(5);
  const [first] = board.calls;
  const wrong = SOCKETS.filter((room) => !board.calls.includes(room));
  for (let i = 0; i < 4; i++) {
    untilItRings(board);
    const events = plug(board, wrong[i % wrong.length]);
    assert.deepEqual(kinds(events), ['wrong']);
    assert.equal(events[0].visitor, [...COMPLAINERS, COMPLAINERS[0]][i]);
    assert.equal(events[0].complaints, i + 1);
    assert.deepEqual(kinds(plug(board, first)), ['nobody'], 'no second try before it rings again');
    assert.deepEqual(kinds(wait(board, 7.9)), []);
    const [ring] = wait(board, 0.2);
    assert.ok(ring.kind === 'rings' && ring.again);
    assert.equal(callerOf(board), first);
  }
  assert.deepEqual(kinds(plug(board, first)), ['right']);
  untilItRings(board);
  assert.equal(callerOf(board), board.calls[1]);
});

test('eight seconds are enough to hide from the Rosace and be back at the board', () => {
  // The wardrobes of the lobby, turned round; you stand 1.3 m before them.
  const closets = lobby.wardrobes.map(({ x, z, rotY }) => ({ x: -x - Math.sin(rotY) * 1.3, z: -26 - z - Math.cos(rotY) * 1.3 }));
  const away = Math.min(...closets.map((spot) => wayTo(CLERK_SIDE, spot)));
  for (const warning of DIFFICULTIES) {
    const passes = 3 * warning + 26 / 18; // cracks, then it tears through the room
    assert.ok(REACTION + away / WALK + 0.95 < 3 * warning + 13 / 18 || REACTION + away / 8.8 + 0.95 < 3 * warning + 13 / 18, `warning ${warning}: too late at the wardrobe`);
    const back = Math.max(passes, REACTION + away / WALK + 0.95) + 0.6 + REACTION + away / WALK;
    const needs = HEARD_AT[1] + 1.5 + 2 + REACTION;
    assert.ok(back + needs < BOARD.again + Math.max(BOARD.least, 25 * warning) - 4, `warning ${warning}: back after ${back.toFixed(1)} s`);
    const run = play({ seed: 9, warning, flees: back, names: ((tries) => (board) => (tries++ % 2 ? callerOf(board) : SOCKETS.find((room) => room !== callerOf(board))))(0) });
    assert.ok(run.board.open && run.complaints.every(({ kind }) => kind === 'wrong') && run.complaints.length === 4, 'one bad answer never leads to a second complaint by itself');
  }
});

test('with the Porter about you can walk to and fro with the receiver, and he takes no notice', () => {
  const board = createBoard(4);
  untilItRings(board);
  lift(board);
  const porter = {};
  let at = 0; let way = 1; let farthest = 0;
  for (let time = 0; time < 7; time += 1 / 60) {
    at += way * WALK / 60;
    if (Math.abs(at) > 1.8) way = -Math.sign(at);
    farthest = Math.max(farthest, Math.abs(at));
    assert.ok(!kinds(stepBoard(board, 1 / 60, { away: Math.abs(at) })).includes('dropped'));
    porterStep(porter, 1 / 60, { playerSpeed: WALK, hiding: false, distance: 6, here: true });
  }
  assert.equal(porter.mode, 'walk');
  assert.equal(captionsOf(board).length, 2);
  const still = {};
  for (let time = 0; time < PORTER.patience + 0.2; time += 1 / 60) porterStep(still, 1 / 60, { playerSpeed: 0, hiding: false, distance: 6, here: true });
  assert.equal(still.mode, 'notice', 'whoever stands there like a trunk is noticed');
  assert.deepEqual(kinds(stepBoard(board, 1 / 60, { away: 3 })), ['dropped']);
  assert.deepEqual(captionsOf(board), []);
});

test('a right answer without listening is a lucky guess, but not if you have heard this guest before', () => {
  const board = createBoard(6);
  untilItRings(board);
  assert.equal(plug(board, callerOf(board))[0].guessed, true);
  untilItRings(board);
  lift(board);
  assert.equal(plug(board, SOCKETS.find((room) => room !== callerOf(board)))[0].kind, 'wrong');
  untilItRings(board);
  assert.equal(plug(board, callerOf(board))[0].guessed, false, 'heard at the first ring, answered at the second');
});

test('the door opens after the fourth right answer, once, and never earlier', () => {
  for (let seed = 1; seed <= 100; seed++) {
    const board = createBoard(seed);
    let events = [];
    for (let call = 0; call < 4; call++) {
      assert.equal(board.open, false);
      untilItRings(board);
      events = plug(board, callerOf(board));
      assert.equal(events[0].left, 3 - call);
    }
    assert.deepEqual(kinds(events), ['right', 'open']);
    assert.ok(board.open && callerOf(board) === null);
    assert.deepEqual([...plug(board, 'kitchen'), ...wait(board, 40)], []);
  }
  const full = Object.assign(createBoard(2), { book: Array(250).fill(null), quiet: 0 });
  assert.deepEqual(plug(full, SOCKETS.find((room) => room !== callerOf(full))), []);
  assert.deepEqual(kinds(plug(full, callerOf(full))), ['right'], 'the room can still be won after hours of nonsense');
  assert.ok(readBoard(boardState(full)));
  assert.deepEqual([3, 2, 1].map(SAYS.right), ['“Thank you!” Three more guests are waiting.', '“Thank you!” Two more guests are waiting.', '“Thank you!” One more guest is waiting.']);
});

test('it plays the same on slow and fast screens, and a page that slept loses no call', () => {
  for (const fps of [15, 30, 144]) assert.deepEqual(play({ seed: 8, dt: 1 / fps }).board.book, play({ seed: 8 }).board.book);
  const board = createBoard(8);
  untilItRings(board);
  stepBoard(board, 90);
  assert.ok(isRinging(board) && board.left > 24);
});

test('after a fall what is answered stays answered, and it is quiet for a moment', () => {
  const board = createBoard(12);
  untilItRings(board);
  plug(board, callerOf(board));
  untilItRings(board);
  wait(board, 20);
  restBoard(board);
  assert.equal(readBook(board.calls, board.book).answered, 1);
  assert.deepEqual([board.quiet, board.left, isRinging(board)], [BOARD.first, board.patience, false]);
});

// ---------------------------------------------------------------- the party
test('two players at one call answer it once, and a right answer wins over a wrong one', () => {
  for (const [mine, yours] of [['right', 'right'], ['right', 'wrong'], ['wrong', 'right'], ['wrong', 'other']]) {
    const [a, b] = [createBoard(21), createBoard(21)];
    [a, b].forEach(untilItRings);
    const bad = SOCKETS.filter((room) => room !== callerOf(a));
    const pick = { right: callerOf(a), wrong: bad[0], other: bad[1] };
    plug(a, pick[mine]);
    plug(b, pick[yours]);
    const [fromA, fromB] = [boardState(a), boardState(b)];
    mergeBoard(b, fromA, { fromLeader: true });
    mergeBoard(a, fromB);
    assert.deepEqual(a.book, b.book, `${mine} and ${yours}`);
    assert.equal(a.book.length, 1);
    assert.equal(readBook(a.calls, a.book).answered, mine === 'right' || yours === 'right' ? 1 : 0);
  }
});

test('only the leader says that nobody answered, and an answer at the last moment still counts', () => {
  const [leader, guest] = [createBoard(22), createBoard(22)];
  [leader, guest].forEach(untilItRings);
  assert.deepEqual(kinds(wait(guest, 60, { leads: false })), ['hurry'], 'a guest of the party waits for word');
  assert.deepEqual(kinds(wait(leader, 25.1)), ['hurry', 'late']);
  assert.deepEqual(kinds(plug(guest, callerOf(guest))), ['right']);
  assert.deepEqual(kinds(mergeBoard(leader, boardState(guest))), ['right']);
  assert.deepEqual(mergeBoard(guest, { ...boardState(leader), book: [null] }, { fromLeader: true }), [], 'the older news changes nothing');
  assert.deepEqual(leader.book, guest.book);
});

test('when a teammate picks up, the guest waits longer for everybody, but only once', () => {
  const [leader, guest] = [createBoard(23), createBoard(23)];
  [leader, guest].forEach(untilItRings);
  wait(leader, 22); wait(guest, 22, { leads: false });
  lift(guest);
  mergeBoard(leader, boardState(guest));
  assert.ok(leader.left > 9.9 && leader.left <= BOARD.stays);
  assert.equal(leader.hearing, null, 'you hear only what is at your own ear');
  wait(leader, 5);
  mergeBoard(leader, boardState(guest));
  assert.ok(leader.left < 5.1);
  assert.equal(plug(leader, callerOf(leader))[0].guessed, false, 'the party has listened');
});

test('a whole party with slow lines always ends up with one and the same book', () => {
  for (let seed = 1; seed <= 150; seed++) {
    const roll = createSeededRng(seed * 977);
    const boards = Array.from({ length: 3 }, () => createBoard(seed));
    const delays = boards.map(() => 0.05 + roll() * 0.4); // from each player to the server and on to the others
    const mail = [];
    let leader = 0; let told = 0; let opens = [0, 0, 0];
    const count = (i, events) => { if (kinds(events).includes('open')) opens[i] += 1; };
    const send = (from, time) => boards.forEach((_, to) => { if (to !== from) mail.push({ at: time + delays[from], to, from, state: JSON.parse(JSON.stringify(boardState(boards[from]))) }); });
    for (let time = 0; time < 400; time += 0.05) {
      if (time > 60 && leader === 0) leader = 1; // the first one leaves the lead
      for (const letter of mail.filter(({ at }) => at <= time)) count(letter.to, mergeBoard(boards[letter.to], letter.state, { fromLeader: letter.from === leader }));
      mail.splice(0, mail.length, ...mail.filter(({ at }) => at > time));
      boards.forEach((board, i) => {
        if (kinds(stepBoard(board, 0.05, { leads: i === leader })).includes('late')) send(i, time);
        if (!isRinging(board) || roll() > 0.02) return;
        const act = roll();
        if (act < 0.3) lift(board); else count(i, plug(board, act < 0.7 ? callerOf(board) : SOCKETS[Math.floor(roll() * 8)]));
        send(i, time);
      });
      if (time - told > 5) { told = time; send(leader, time); }
    }
    for (const board of boards) {
      assert.deepEqual(board.book, boards[0].book, `seed ${seed}`);
      assert.equal(readBook(board.calls, board.book).answered, 4);
      assert.ok(board.open);
    }
    assert.deepEqual(opens, [1, 1, 1], 'the door opens once for everybody');
  }
});

test('everybody hears it ring, also when the word of the leader comes before their own clock, and whoever joins late', () => {
  for (let k = 0; k < 20; k++) {
    const [leader, guest] = [createBoard(40 + k), createBoard(40 + k)];
    wait(leader, 5.1);
    const before = wait(guest, 4.5 + k * 0.03, { leads: false });
    mergeBoard(guest, boardState(leader), { fromLeader: true });
    assert.deepEqual(kinds([...before, ...wait(guest, 3, { leads: false })]), ['rings'], 'once, not twice');
    plug(leader, callerOf(leader));
    mergeBoard(guest, boardState(leader), { fromLeader: true });
    assert.deepEqual(kinds(wait(guest, 5, { leads: false })), ['rings'], 'and the next guest as well');
  }
  const board = createBoard(3);
  untilItRings(board);
  restBoard(board);
  assert.deepEqual(kinds(wait(board, BOARD.first + 1)), ['rings'], 'after a fall it rings anew');
});

test('the fullest book still fits into one message: the server passes on 4096 letters', () => {
  const server = fs.readFileSync(new URL('../server/index.js', import.meta.url), 'utf8');
  assert.ok(server.includes('raw.length > 4096'), 'the server has another limit now');
  const board = createBoard(2);
  for (let i = 0; i < 1000; i++) { board.quiet = 0; plug(board, ['boilerhouse', 'courtyard'].find((room) => room !== callerOf(board))); }
  assert.ok(board.book.length >= 200);
  assert.ok(JSON.stringify({ type: 'coop', data: { type: 'puzzle', name: 'board', value: { board: boardState(board) } } }).length < 3900);
});

test('the order of two books is the same from both sides', () => {
  const calls = callsOf(1);
  const roll = createSeededRng(99);
  const some = () => Array.from({ length: Math.floor(roll() * 5) }, () => (roll() < 0.3 ? null : roll() < 0.5 ? calls[Math.floor(roll() * 4)] : SOCKETS[Math.floor(roll() * 8)]));
  const books = Array.from({ length: 60 }, some);
  for (const a of books) for (const b of books) {
    assert.equal(Math.sign(compareBooks(calls, a, b)) + Math.sign(compareBooks(calls, b, a)), 0);
    assert.equal(compareBooks(calls, a, b) === 0, JSON.stringify(a) === JSON.stringify(b));
    for (const c of books.slice(0, 20)) if (compareBooks(calls, a, b) > 0 && compareBooks(calls, b, c) > 0) assert.ok(compareBooks(calls, a, c) > 0);
  }
});

test('whoever comes later gets the state, and nonsense from the network changes nothing', () => {
  const board = createBoard(30);
  for (let i = 0; i < 3; i++) { untilItRings(board); plug(board, callerOf(board)); }
  untilItRings(board);
  lift(board);
  const late = createBoard(30);
  assert.deepEqual(mergeBoard(late, boardState(board)), [], 'three calls at once are not believed unasked');
  assert.deepEqual(kinds(mergeBoard(late, boardState(board), { trusted: true })), ['right']);
  assert.deepEqual([late.book, late.lifted, late.heard, isRinging(late)], [board.book, 3, 3, true]);

  const good = boardState(board);
  const before = JSON.stringify(late);
  for (const bad of [null, 5, 'x', [], {}, { ...good, book: 'kitchen' }, { ...good, book: ['__proto__'] }, { ...good, book: ['cellar'] }, { ...good, book: [undefined] }, { ...good, book: [['kitchen']] }, { ...good, book: Array(405).fill(null) }, { ...good, quiet: -1 }, { ...good, quiet: 1e9 }, { ...good, left: Number.NaN }, { ...good, left: '9' }]) {
    assert.equal(readBoard(bad), null, JSON.stringify(bad));
    assert.deepEqual(mergeBoard(late, bad, { fromLeader: true }), []);
  }
  assert.equal(JSON.stringify(late), before);
  assert.deepEqual([readBoard({ ...good, lifted: 99, heard: 2.5 }).lifted, readBoard({ ...good, heard: 2.5 }).heard], [-1, -1]);
  mergeBoard(late, { ...good, left: 60, lifted: 3 }, { fromLeader: true });
  assert.ok(late.left <= late.patience + BOARD.stays);
});
