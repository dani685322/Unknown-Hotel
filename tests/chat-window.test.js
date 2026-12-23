// The pop-up chat: which tab shows what, who hears a message, and what fits into the bubble over a head.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';
import { EVERYTHING, PARTY, belongsTo, bubbleLines, chatTabs, heardBy } from '../src/core/chatRules.js';
import { ChatWindow } from '../src/ui/ChatWindow.js';

test('alone there is one tab, in a party one for everybody and one for each teammate', () => {
  assert.deepEqual(chatTabs([]).map(({ name }) => name), ['All']);
  assert.deepEqual(chatTabs(['HuNao', 'Suki']).map(({ name }) => name), ['All', 'Party', 'HuNao', 'Suki']);
});

test('a whisper shows up with the one it is shared with, and never in the tab of the party', () => {
  const notice = { whom: null }, said = { whom: '' }, whisper = { whom: 'Suki' };
  for (const message of [notice, said, whisper]) assert.ok(belongsTo(message, EVERYTHING));
  assert.deepEqual([notice, said, whisper].map((message) => belongsTo(message, PARTY)), [false, true, false]);
  assert.deepEqual([notice, said, whisper].map((message) => belongsTo(message, 'Suki')), [false, false, true]);
  assert.ok(!belongsTo(whisper, 'HuNao'));
  assert.deepEqual([EVERYTHING, PARTY, 'Suki'].map(heardBy), ['', '', 'Suki'], 'only the tab of a teammate whispers');
});

test('a bubble has at most three lines and cuts words that are too long', () => {
  assert.deepEqual(bubbleLines('  wait for me  '), ['wait for me']);
  assert.deepEqual(bubbleLines(''), []);
  assert.deepEqual(bubbleLines(undefined), []);
  for (const text of ['a'.repeat(80), 'hide now '.repeat(9), `${'x'.repeat(30)} and more words behind it that go on and on and on`]) {
    const lines = bubbleLines(text);
    assert.ok(lines.length >= 1 && lines.length <= 3, text);
    assert.ok(lines.every((line) => line.length > 0 && line.length <= 22), JSON.stringify(lines));
  }
  assert.ok(bubbleLines('one two three four five six seven eight nine ten eleven twelve thirteen').at(-1).endsWith('…'));
});

test('a whisper that is being typed when they leave is not sent to everybody instead', () => {
  const element = () => ({ dataset: {}, style: {}, classList: { toggle() {}, add() {}, remove() {} }, setAttribute() {}, addEventListener() {}, append() {}, replaceChildren() {}, blur() {} });
  globalThis.document = { createElement: element, activeElement: null };
  let mates = ['Suki', 'HuNao'];
  const sent = [];
  const chat = Object.assign(Object.create(ChatWindow.prototype), {
    mates: () => mates, send: (text, whom) => sent.push([text, whom]), lingers() {}, messages: [], tab: EVERYTHING, unread: new Map(), pinned: false, typing: false,
    root: element(), button: element(), tabs: element(), log: element(), input: { ...element(), value: '' }, count: element(),
  });
  chat.choose('Suki');
  chat.typing = true;
  chat.input.value = 'the key is mine';
  mates = ['HuNao'];
  chat.add({ sender: 'Hotel', text: 'Suki left the party.' });
  chat.submit();
  assert.deepEqual(sent, [['the key is mine', 'Suki']], 'still for Suki: whoever sends it is told that Suki is not there');
  chat.drawTabs();
  assert.equal(chat.tab, EVERYTHING, 'and then the tab of somebody who has gone goes too');
  delete globalThis.document;
});

test('nothing that players write is put into the page as HTML', () => {
  for (const file of ['../src/ui/ChatWindow.js', '../src/ui/chatBubble.js']) assert.doesNotMatch(readFileSync(new URL(file, import.meta.url), 'utf8'), /innerHTML|insertAdjacentHTML|outerHTML/);
});
