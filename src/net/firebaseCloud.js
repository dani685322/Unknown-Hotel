// The online side of the one-file game: Firebase accounts (or a guest sign-in) and the Realtime Database, loaded only when
// somebody asks for them. A guest stays signed in for this tab only, so that two tabs can be two players; an account
// stays signed in on this computer until it signs out. Each page plays with its own copy of that login, kept in memory,
// so that signing out or changing account in another tab never changes who this page is in the middle of a party.
import { FIREBASE_CONFIG } from './firebaseConfig.js';
import { accountEmail, guestNameFor } from './accountRules.js';

let loading = null;
const loadSdk = () => (loading ??= Promise.all([import('firebase/app'), import('firebase/auth'), import('firebase/database')])
  .then(([app, auth, database]) => ({ app, auth, database }))
  .catch((error) => { loading = null; throw error; }));

export function createFirebaseCloud({ config = FIREBASE_CONFIG, sdk = loadSdk, wait = 8000 } = {}) {
  // 'account' (the login this computer keeps), 'party' (this page's copy of it) or 'guest' → a promise of { fb, auth, db }
  const rooms = new Map();

  function room(kind) {
    if (!rooms.has(kind)) {
      rooms.set(kind, sdk().then((fb) => {
        const app = fb.app.initializeApp(config, `unknown-halls-${kind}`);
        const persistence = {
          account: [fb.auth.indexedDBLocalPersistence, fb.auth.browserLocalPersistence],
          party: [fb.auth.inMemoryPersistence],
          guest: [fb.auth.browserSessionPersistence],
        }[kind];
        return { fb, auth: fb.auth.initializeAuth(app, { persistence }), db: fb.database.getDatabase(app), offset: 0, watching: false };
      }).catch((error) => { rooms.delete(kind); throw error; }));
    }
    return rooms.get(kind);
  }

  /** The database answers or it does not: a school's filter may let the sign-in through and hold this back for good. */
  const within = (promise) => new Promise((resolve, reject) => {
    const timer = setTimeout(() => reject(Object.assign(new Error('The online service did not answer. Check the internet.'), { code: 'db/timeout' })), wait);
    promise.then((value) => { clearTimeout(timer); resolve(value); }, (error) => { clearTimeout(timer); reject(error); });
  });

  const ref = (r, path) => r.fb.database.ref(r.db, path);
  const read = async (r, path) => (await r.fb.database.get(ref(r, path))).val();
  const isOwner = async (r) => within(read(r, `owners/${r.auth.currentUser.uid}`)).then((mark) => mark === true || mark === 'main', () => false);
  // Written whenever it can be, and waited for by nobody.
  const claimName = (r, name) => { r.fb.database.set(ref(r, `names/${name.toLowerCase()}`), r.auth.currentUser.uid).catch(() => {}); };

  /** This page's own copy of an account's login, which other tabs cannot change. */
  async function partyRoom(user) {
    const r = await room('party');
    if (user && r.auth.currentUser?.uid !== user.uid) await r.fb.auth.updateCurrentUser(r.auth, user);
    return r;
  }

  async function keptAccount() {
    const r = await room('account');
    await r.auth.authStateReady();
    return r;
  }

  /** The account or guest that is signed in here already, or null. */
  async function restore() {
    const guest = await room('guest');
    await guest.auth.authStateReady();
    const visitor = guest.auth.currentUser;
    if (visitor?.displayName) return { uid: visitor.uid, name: visitor.displayName, guest: true, owner: false };
    const user = (await keptAccount()).auth.currentUser;
    if (!user) return null;
    const r = await partyRoom(user);
    const name = user.displayName ?? user.email.split('@')[0];
    claimName(r, name); // in case it did not get through when the account was made
    return { uid: user.uid, name, guest: false, owner: await isOwner(r) };
  }

  async function signedIn(user, name) {
    const r = await partyRoom(user);
    claimName(r, name);
    return { uid: user.uid, name, guest: false, owner: await isOwner(r) };
  }

  async function signUp(name, password) {
    const account = await room('account');
    const wanted = name.trim();
    const { user } = await account.fb.auth.createUserWithEmailAndPassword(account.auth, accountEmail(wanted), password);
    await account.fb.auth.updateProfile(user, { displayName: wanted }).catch(() => {});
    return signedIn(user, wanted);
  }

  async function signIn(name, password) {
    const account = await room('account');
    const { user } = await account.fb.auth.signInWithEmailAndPassword(account.auth, accountEmail(name), password);
    return signedIn(user, user.displayName ?? name.trim());
  }

  async function signInGuest(wish) {
    const r = await room('guest');
    await r.auth.authStateReady();
    const user = r.auth.currentUser ?? (await r.fb.auth.signInAnonymously(r.auth)).user;
    const name = await guestNameFor(wish, async (other) => (await within(read(r, `names/${other.toLowerCase()}`))) !== null);
    await r.fb.auth.updateProfile(user, { displayName: name });
    return { uid: user.uid, name, guest: true, owner: false };
  }

  async function signOut(guest) {
    if (guest) {
      const r = await room('guest');
      await r.fb.auth.signOut(r.auth);
      return;
    }
    const party = await room('party');
    const mine = party.auth.currentUser?.uid;
    const account = await keptAccount();
    // Another tab may have signed in as somebody else since: that login is theirs.
    if (!mine || account.auth.currentUser?.uid === mine) await account.fb.auth.signOut(account.auth);
    if (mine) await party.fb.auth.signOut(party.auth);
  }

  /** The database as the signed-in player, in the shape CloudClient asks for. */
  async function store(guest) {
    let r = await room(guest ? 'guest' : 'party');
    await r.auth.authStateReady();
    if (!guest && !r.auth.currentUser) r = await partyRoom((await keptAccount()).auth.currentUser);
    if (!r.auth.currentUser) throw new Error('You are signed out. Sign in again.');
    const d = r.fb.database;
    if (!r.watching) {
      r.watching = true;
      d.onValue(ref(r, '.info/serverTimeOffset'), (snapshot) => { r.offset = snapshot.val() ?? 0; });
    }
    return {
      uid: r.auth.currentUser.uid,
      now: () => Date.now() + r.offset,
      stamp: () => d.serverTimestamp(),
      read: (path) => read(r, path),
      write: (path, value) => d.set(ref(r, path), value),
      key: (path) => d.push(ref(r, path)).key,
      listen: (path, onValue) => d.onValue(ref(r, path), (snapshot) => onValue(snapshot.val()), () => {}),
      listenLatest: (path, child, count, onValue) => d.onValue(d.query(ref(r, path), d.orderByChild(child), d.limitToLast(count)), (snapshot) => onValue(snapshot.val()), () => {}),
      // The newest few hundred at most, however much somebody has piled up there.
      listenNew: (path, since, onChild) => d.onChildAdded(d.query(ref(r, path), d.orderByKey(), ...(since ? [d.startAt(since)] : []), d.limitToLast(200)), (snapshot) => onChild(snapshot.key, snapshot.val()), () => {}),
      // A request on its way when the line drops is never answered: give up on it, so that the next one is not held back.
      removeOnDisconnect: (path) => within(d.onDisconnect(ref(r, path)).remove()),
      cancelOnDisconnect: (path) => within(d.onDisconnect(ref(r, path)).cancel()),
      onConnected: (onChange) => d.onValue(ref(r, '.info/connected'), (snapshot) => onChange(snapshot.val() === true)),
    };
  }

  return { restore, signUp, signIn, signInGuest, signOut, store };
}
