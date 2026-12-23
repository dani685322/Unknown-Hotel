// Runs the game's own online party code (CloudClient and firebaseCloud) with two throwaway guests against the real
// database: open, join, start, the messages of a run, sending away, leaving. It cleans up after itself.
//   node scripts/firebase/check-party.mjs
import { createFirebaseCloud } from '../../src/net/firebaseCloud.js';
import { CloudClient } from '../../src/net/CloudClient.js';

const apps = [];
const realSdk = () => Promise.all([import('firebase/app'), import('firebase/auth'), import('firebase/database')])
  .then(([app, auth, database]) => ({ app, auth, database }));
let fbAuth = null;

// Each player gets a Firebase app of their own, as two computers would.
const cloudFor = (tag) => createFirebaseCloud({ sdk: async () => {
  const fb = await realSdk();
  fbAuth = fb.auth;
  return { ...fb, app: { ...fb.app, initializeApp: (config, name) => { const app = fb.app.initializeApp(config, `${name}-${tag}`); apps.push(app); return app; } } };
} });

let failed = 0;
const say = (ok, what) => { if (!ok) failed += 1; console.log(`${ok ? 'ok    ' : 'FAILED'}  ${what}`); };
const until = async (what, test, ms = 10_000) => {
  const end = Date.now() + ms;
  while (Date.now() < end) {
    const found = test();
    if (found) { say(true, what); return found; }
    await new Promise((done) => setTimeout(done, 50));
  }
  say(false, what);
  return null;
};

async function player(tag, wish) {
  const cloud = cloudFor(tag);
  const who = await cloud.signInGuest(wish);
  const seen = { parties: [], coop: [], errors: [], public: [], left: 0, moderated: [] };
  const client = new CloudClient({
    openStore: () => cloud.store(true), username: who.name, guest: true,
    onJoined: (joined) => { seen.joined = joined; },
    onParty: (party) => seen.parties.push(party),
    onPublicParties: (parties) => { seen.public = parties; },
    onCoop: (from, data) => seen.coop.push({ from, data }),
    onError: (message) => seen.errors.push(message),
    onModeration: (message) => seen.moderated.push(message),
    onPartyLeft: () => { seen.left += 1; },
  });
  return { who, client, seen, cloud, party: () => seen.parties.at(-1) };
}

try {
  const [ann, bo] = await Promise.all([player('a', 'CheckAnn'), player('b', 'CheckBo')]);
  ann.client.connect(); bo.client.connect();
  await until('both connect', () => ann.seen.joined && bo.seen.joined);

  await ann.client.createParty('Rule check party', 'public', 'Normal');
  const opened = await until('Ann opens a party', () => ann.party());
  const code = opened?.code;
  await until('it shows in the public list', () => bo.seen.public.some((party) => party.code === code));

  await bo.client.joinParty(code);
  await until('Bo joins', () => bo.party()?.members.length === 2);
  await until('Ann sees two guests', () => ann.party()?.members.length === 2 && ann.party().guests.length === 2);
  ann.client.setDifficulty('Hard');
  await until('the difficulty reaches Bo', () => bo.party()?.difficulty === 'Hard');
  say(bo.client.startParty() === false, 'a guest who does not lead cannot start');
  bo.seen.errors.length = 0;

  say(ann.client.startParty(), 'the leader starts');
  await until('both have the run', () => ann.party()?.started && bo.party()?.runSeed === ann.party().runSeed);

  bo.client.sendCoop({ type: 'hello' });
  await until('hello reaches the leader', () => ann.seen.coop.some((m) => m.data.type === 'hello' && m.from === 'CheckBo'));
  ann.client.sendCoop({ type: 'welcome', sessionSeed: ann.party().runSeed, currentRoomNum: 1 }, 'CheckBo');
  await until('the welcome reaches only Bo', () => bo.seen.coop.some((m) => m.data.type === 'welcome' && m.from === 'CheckAnn'));
  bo.client.sendCoop({ type: 'state', id: 'x', name: 'x', at: 1, x: 1.234567, y: 1.6, z: -2, yaw: 0.5, hp: 100, roomNum: 1, crouching: false, lightOn: true });
  await until('where Bo is reaches Ann', () => ann.seen.coop.some((m) => m.data.type === 'state' && m.data.id === 'CheckBo' && m.data.x === 1.23 && m.data.lightOn === true));
  bo.client.sendCoop({ type: 'chat', text: 'see http://example.com now' });
  await until('chat arrives with the link taken out', () => ann.seen.coop.some((m) => m.data.type === 'chat' && m.data.text === 'see [link removed] now' && m.data.role === ''));
  say(bo.client.sendCoop({ type: 'spawnEntity', entityType: 'rush' }) === false, 'a guest cannot send a monster');
  say(bo.client.sendCoop({ type: 'admin', command: 'god', args: ['on'] }) === false, 'a guest cannot send Admin commands');
  ann.client.sendCoop({ type: 'doorOpened', newRoomNum: 2 });
  await until('a door opens for Bo', () => bo.seen.coop.some((m) => m.data.type === 'doorOpened' && m.data.newRoomNum === 2));

  ann.client.makeLeader('CheckBo');
  await until('Ann hands over the lead', () => ann.party()?.leader === 'CheckBo' && bo.party()?.leader === 'CheckBo');
  bo.client.kickMember('CheckAnn');
  await until('Bo sends Ann away', () => ann.seen.moderated.length === 1 && ann.seen.left >= 1);
  await until('Bo is alone', () => bo.party()?.members.length === 1);
  ann.seen.errors.length = 0;
  await ann.client.joinParty(code);
  await until('Ann comes back', () => bo.party()?.members.length === 2);

  // Ann's seat is cleared away, as when a line drops. The database stops what only members may hear; she takes the seat
  // again and has to hear the run and the others as before.
  const boStore = await bo.cloud.store(true);
  await until('the run goes on', () => ann.party()?.started);
  const doors = () => ann.seen.coop.filter((m) => m.data.type === 'doorOpened').length;
  await boStore.write(`parties/${code}/members/${ann.who.uid}`, null);
  await until('the seat is cleared', () => bo.party()?.members.length === 1);
  await until('and taken again', () => bo.party()?.members.length === 2);
  let sentAt = 0;
  await until('after which Ann still hears the run', () => {
    if (Date.now() - sentAt > 500) { sentAt = Date.now(); bo.client.sendCoop({ type: 'doorOpened', newRoomNum: 3 }); }
    return doors() > 0;
  });

  await bo.client.leaveParty();
  await until('Ann leads when Bo leaves', () => ann.party()?.leader === 'CheckAnn' && ann.party().members.length === 1);
  await ann.client.disconnect();
  say(await boStore.read(`parties/${code}/info`) === null, 'the empty party is gone');
  say(await boStore.read(`public/${ann.who.uid}`) === null && await boStore.read(`public/${bo.who.uid}`) === null, 'and off the list');
  bo.client.disconnect();
  say(!ann.seen.errors.length && !bo.seen.errors.length, `no unexpected errors (${[...ann.seen.errors, ...bo.seen.errors].join(' | ')})`);
} catch (error) {
  say(false, `stopped: ${error?.stack ?? error}`);
} finally {
  for (const app of apps) await fbAuth.getAuth(app).currentUser?.delete().catch(() => {});
  console.log(failed ? `${failed} party checks FAILED` : 'every party check passed');
  process.exit(failed ? 1 : 0);
}
