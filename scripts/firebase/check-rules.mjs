// Tries the published database rules with three throwaway guests: what a party needs must work, everything else must be
// refused. It makes one private test party and removes it again.  node scripts/firebase/check-rules.mjs
import { FIREBASE_CONFIG as config } from '../../src/net/firebaseConfig.js';

const db = config.databaseURL.replace(/\/$/, '');
const call = async (method, path, who, body, query = '') => {
  const url = `${db}/${path}.json?${who ? `auth=${who.token}&` : ''}${query}`;
  const response = await fetch(url, { method, body: body === undefined ? undefined : JSON.stringify(body) });
  return { ok: response.ok, status: response.status, value: await response.json().catch(() => null) };
};

async function guest() {
  const response = await fetch(`https://identitytoolkit.googleapis.com/v1/accounts:signUp?key=${config.apiKey}`, {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ returnSecureToken: true }),
  });
  const result = await response.json();
  if (!response.ok) throw new Error(`anonymous sign-in failed: ${result.error?.message ?? response.status}`);
  return { token: result.idToken, uid: result.localId };
}

let failed = 0;
const expect = async (allowed, what, request) => {
  const { ok, status, value } = await request;
  if (ok === allowed) console.log(`ok      ${allowed ? 'allows' : 'refuses'} ${what}`);
  else { failed += 1; console.log(`FAILED  should ${allowed ? 'allow' : 'refuse'} ${what}: ${status} ${JSON.stringify(value)}`); }
};

const [ann, bo, cy] = await Promise.all([guest(), guest(), guest()]);
const letters = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789';
const makeCode = (first) => `${first}${Array.from({ length: 5 }, () => letters[Math.floor(Math.random() * letters.length)]).join('')}`;
const code = makeCode('T');
const party = `parties/${code}`;
const other = `parties/${makeCode('U')}`;
const now = { '.sv': 'timestamp' };
const member = (name, more) => ({ name, joinedAt: now, build: 1, guest: true, seat: 's', ...more });
const info = (leader) => ({ name: 'Test party', visibility: 'private', leader, difficulty: 'Normal', rules: '[]', floor: 1, bots: 0, build: 1, createdAt: now });
const listing = (leader) => ({ code, name: 'Test party', leader, members: 2, difficulty: 'Hard', floor: 1, at: now });

await expect(false, 'reading without signing in', call('GET', `${party}/info`));
await expect(false, 'listing every party', call('GET', 'parties', ann));
await expect(false, 'a party led by somebody else', call('PUT', party, bo, { info: info(ann.uid), members: { [bo.uid]: member('Bo') } }));
await expect(false, 'a party with a junk part', call('PUT', party, ann, { info: info(ann.uid), members: { [ann.uid]: member('Ann') }, junk: 'x' }));
await expect(false, 'a party with somebody else already in it', call('PUT', other, ann, { info: info(ann.uid), members: { [ann.uid]: member('Ann'), [bo.uid]: member('Bo') } }));
await expect(false, 'a party with news planted under another account', call('PUT', other, ann, { info: info(ann.uid), members: { [ann.uid]: member('Ann') }, feed: { [bo.uid]: { '-planted': '{}' } } }));
await expect(true, 'opening a party', call('PUT', party, ann, { info: info(ann.uid), members: { [ann.uid]: member('Ann') } }));
await expect(false, 'opening the same code again', call('PUT', party, bo, { info: info(bo.uid), members: { [bo.uid]: member('Bo') } }));
await expect(true, 'a guest reading the party card', call('GET', `${party}/info`, bo));
await expect(false, 'an outsider reading the run', call('GET', `${party}/run`, bo));
await expect(false, 'an outsider reading where people are', call('GET', `${party}/live`, bo));
await expect(false, 'an outsider writing into the party', call('PUT', `${party}/feed/${bo.uid}/-x0`, bo, '{}'));
await expect(false, 'a name that is too long', call('PUT', `${party}/members/${bo.uid}`, bo, member('B'.repeat(30))));
await expect(false, 'a name with odd characters', call('PUT', `${party}/members/${bo.uid}`, bo, member('<b>Bo</b>')));
await expect(false, 'joining as somebody else', call('PUT', `${party}/members/${cy.uid}`, bo, member('Cy')));
await expect(false, 'a guest passing for an account', call('PUT', `${party}/members/${bo.uid}`, bo, member('Bo', { guest: false })));
await expect(false, 'a guest taking an Owner name', call('PUT', `${party}/members/${bo.uid}`, bo, member('HuNao')));
await expect(false, 'a joining time from the past', call('PUT', `${party}/members/${bo.uid}`, bo, member('Bo', { joinedAt: 1 })));
await expect(true, 'joining the party', call('PUT', `${party}/members/${bo.uid}`, bo, member('Bo')));
await expect(false, 'changing your name once seated', call('PUT', `${party}/members/${bo.uid}/name`, bo, 'Ann'));
await expect(false, 'moving your joining time back', call('PUT', `${party}/members/${bo.uid}/joinedAt`, bo, 1));
await expect(false, 'a guest reserving a username', call('PUT', `names/bo`, bo, bo.uid));
await expect(false, 'a guest making themselves Owner', call('PUT', `owners/${bo.uid}`, bo, true));
await expect(false, 'a guest making themselves main Owner', call('PUT', `owners/${bo.uid}`, bo, 'main'));
await expect(false, 'a party leader making somebody Owner', call('PUT', `owners/${bo.uid}`, ann, true));
await expect(true, 'a signed-in player reading who is Owner', call('GET', 'owners', bo));
await expect(true, 'the leader writing down a speed', call('PUT', `${party}/info/speed`, ann, { value: 1.5, from: 'Ann' }));
await expect(false, 'a speed out of range', call('PUT', `${party}/info/speed`, ann, { value: 40, from: 'Ann' }));
await expect(false, 'a member setting the speed', call('PUT', `${party}/info/speed`, bo, { value: 2, from: 'Bo' }));
await expect(false, 'a member changing the difficulty', call('PUT', `${party}/info/difficulty`, bo, 'Hell'));
await expect(false, 'a member taking the lead', call('PUT', `${party}/info/leader`, bo, bo.uid));
await expect(false, 'a member starting the run', call('PUT', `${party}/run`, bo, { n: 1, seed: 7, floor: 1 }));
await expect(true, 'the leader changing the difficulty', call('PUT', `${party}/info/difficulty`, ann, 'Hard'));
await expect(true, 'the leader starting the run', call('PUT', `${party}/run`, ann, { n: 1, seed: 7, floor: 1, room: 0, finished: false, difficulty: 'Hard', rules: '[]', startedAt: now }));
await expect(true, 'a member reading the run', call('GET', `${party}/run`, bo));
await expect(true, 'a member saying where they are', call('PUT', `${party}/live/${bo.uid}`, bo, '{"x":1}'));
await expect(false, 'writing over somebody else\'s place', call('PUT', `${party}/live/${ann.uid}`, bo, '{"x":1}'));
await expect(true, 'a member sending news', call('PUT', `${party}/feed/${bo.uid}/-x1`, bo, '{"type":"hello"}'));
await expect(false, 'news under a made-up key', call('PUT', `${party}/feed/${bo.uid}/zz1`, bo, '{}'));
await expect(false, 'news that is far too long', call('PUT', `${party}/feed/${bo.uid}/-x2`, bo, 'x'.repeat(5000)));
await expect(true, 'a member removing their own old news', call('DELETE', `${party}/feed/${bo.uid}/-x1`, bo));
await expect(true, 'a whisper to the leader', call('PUT', `${party}/inbox/${ann.uid}/w1`, bo, { from: bo.uid, d: '{}' }));
await expect(false, 'a whisper under a false name', call('PUT', `${party}/inbox/${ann.uid}/w2`, bo, { from: cy.uid, d: '{}' }));
await expect(false, 'reading somebody else\'s whispers', call('GET', `${party}/inbox/${ann.uid}`, bo));
await expect(true, 'reading your own whispers', call('GET', `${party}/inbox/${ann.uid}`, ann));
await expect(true, 'clearing your own whispers', call('DELETE', `${party}/inbox/${ann.uid}/w1`, ann));
await expect(false, 'a member sending the leader away', call('DELETE', `${party}/members/${ann.uid}`, bo));
await expect(false, 'a member closing the party', call('DELETE', party, bo));
await expect(false, 'an outsider listing the party', call('PUT', `public/${cy.uid}`, cy, listing('Cy')));
await expect(false, 'writing somebody else\'s entry of the list', call('PUT', `public/${ann.uid}`, bo, listing('Ann')));
await expect(false, 'a list entry dated ahead', call('PUT', `public/${ann.uid}`, ann, { ...listing('Ann'), at: Date.now() + 50_000 }));
await expect(true, 'the leader listing the party', call('PUT', `public/${ann.uid}`, ann, listing('Ann')));
await expect(true, 'reading the newest parties of the list', call('GET', 'public', bo, undefined, 'orderBy=%22at%22&limitToLast=5'));
await expect(true, 'the leader taking it off the list', call('DELETE', `public/${ann.uid}`, ann));
await expect(true, 'the leader sending somebody away', (async () => {
  await call('PUT', `${party}/kicked/${bo.uid}`, ann, now);
  return call('DELETE', `${party}/members/${bo.uid}`, ann);
})());
await expect(true, 'the one sent away reading why', call('GET', `${party}/kicked/${bo.uid}`, bo));
await expect(true, 'the leader banning somebody', call('PUT', `${party}/banned/${bo.uid}`, ann, 'Bo'));
await expect(false, 'a banned guest coming back', call('PUT', `${party}/members/${bo.uid}`, bo, member('Bo2')));
await expect(true, 'another guest joining', call('PUT', `${party}/members/${cy.uid}`, cy, member('Cy')));
await expect(true, 'the leader leaving', call('DELETE', `${party}/members/${ann.uid}`, ann));
await expect(false, 'an outsider taking the empty chair', call('PUT', `${party}/info/leader`, bo, bo.uid));
await expect(true, 'the member left behind taking the lead', call('PUT', `${party}/info/leader`, cy, cy.uid));
await expect(true, 'the new leader closing the party', call('DELETE', party, cy));

// The three throwaway guests go again.
for (const who of [ann, bo, cy]) {
  await fetch(`https://identitytoolkit.googleapis.com/v1/accounts:delete?key=${config.apiKey}`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ idToken: who.token }) });
}

console.log(failed ? `${failed} rule checks FAILED` : 'every rule check passed');
process.exitCode = failed ? 1 : 0;
