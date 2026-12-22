import assert from 'node:assert/strict';
import test from 'node:test';
import { ASSIGNABLE_ROLES, ROLE_COMMANDS, commandsFor, findRole } from '../Secret Folder/UsernameAdmin.js';
import { splitPlayers } from '../src/core/adminTargets.js';

test('commands follow the signed-in account, and ordinary players get none', () => {
  assert.equal(commandsFor(undefined, 'owner').size, 0, 'signed out');
  assert.equal(commandsFor('Claude', 'user').size, 0);
  assert.equal(commandsFor('Claude', '').size, 0);
  assert.equal(commandsFor('Claude', 'constructor').size, 0);
  assert.ok(commandsFor('HuNao', '').has('role'));
  assert.ok(commandsFor('Claude', 'owner').has('role'), 'the role stored in the database');
  for (const old of ['Admin', 'Super Admin', 'Co-Owner', 'Princess', 'Server Booster', 'Player']) assert.equal(commandsFor('Claude', old).size, 0, `${old} is no role any more`);
});

test('there is one role, Owner, and it has every command', () => {
  assert.deepEqual(ASSIGNABLE_ROLES, ['Owner', 'Player']);
  assert.deepEqual(Object.keys(ROLE_COMMANDS), ['Owner']);
  for (const command of ['tp', 'god', 'heal', 'give', 'spawn', 'speed', 'seed', 'role']) assert.ok(commandsFor('Claude', 'Owner').has(command), command);
  assert.equal(findRole(' owner '), 'Owner');
  assert.equal(findRole('PLAYER'), 'Player');
  for (const none of ['super admin', 'boss', '', undefined]) assert.equal(findRole(none), null);
});

test('players can be named anywhere in a command', () => {
  const party = { me: 'HuNao', others: ['Claude', '12'] };
  const pick = (line) => splitPlayers(line.split(' ').filter(Boolean), party);
  assert.deepEqual(pick(''), { players: ['HuNao'], rest: [], named: '', unknown: '' });
  assert.deepEqual(pick('048 all'), { players: ['HuNao', 'Claude', '12'], rest: ['048'], named: 'all', unknown: '' });
  assert.deepEqual(pick('all 48').rest, ['48']);
  assert.deepEqual(pick('claude 50').players, ['Claude']);
  assert.deepEqual(pick('key @Claude'), { players: ['Claude'], rest: ['key'], named: '@Claude', unknown: '' });
  assert.deepEqual(pick('12').players, ['HuNao'], 'a bare number is a room or an amount');
  assert.deepEqual(pick('@12').players, ['12']);
  assert.equal(pick('heal @Ghost').unknown, 'Ghost');
});
