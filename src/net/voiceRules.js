// Voice calls: what the players of one party may tell each other to set a call up, and who calls whom.
// No browser and no Node in here: the server (server/index.js) and both clients go by this.

/** The switch. While false there is no voice control anywhere, voice messages are ignored and no microphone is asked for. */
export const VOICE_ON = true;

export const VOICE_LENGTH = 4096; // one message as text: what the party inbox allows
export const SDP_LENGTH = 3500;
export const HERE_MS = 5000; // how often somebody in the call says so
export const GONE_MS = 20_000; // not heard from this long and not connected: gone
export const RETRY_MS = 20_000; // not connected this long: the caller starts over, as often as it takes
export const DROPPED_MS = 5000; // a connection that dropped gets this long to heal
export const SLOW_MS = 15_000; // no connection this long after the first try: the player is told
export const CANDIDATES = 40; // network addresses taken for one connection
export const STUN = 'stun:stun.l.google.com:19302'; // tells a computer its internet address

const ID = /^[0-9a-f]{16}$/;
const LINES = /\r?\n/;
const CANDIDATE = /^candidate:[ -~]{1,250}$/;
const IPV4 = /^(?:(?:25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)\.){3}(?:25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)$/;
const IPV6 = /^(?=[^:]*:[^:]*:)[0-9a-f:.]{2,45}$/i; // two colons at least, which no host name has
const MDNS = /^[0-9a-z-]{1,63}\.local$/i; // what a browser gives out in place of an address on the home network
const isId = (value) => typeof value === 'string' && ID.test(value);

/** Where another computer can be: not this computer itself (127.x, 0.x, ::1) and not everybody at once (224 and up). */
function elsewhere(address) {
  if (MDNS.test(address)) return true;
  if (IPV4.test(address)) { const first = Number(address.split('.')[0]); return first !== 0 && first !== 127 && first < 224; }
  if (!IPV6.test(address)) return false;
  let plain;
  try { plain = new URL(`http://[${address}]/`).hostname.slice(1, -1); } catch { return false; } // not an address after all
  return !plain.startsWith('::') && !plain.startsWith('ff'); // "::" begins this computer and IPv4 in disguise
}

/**
 * A network address the browser may be asked to try: UDP, to another computer's address (or a home-network .local name,
 * never another host name), and not to a low port, where a computer's services listen. Otherwise a member could aim your packets.
 */
export function usableCandidate(candidate) {
  if (typeof candidate !== 'string' || !CANDIDATE.test(candidate)) return false;
  const [, , transport, , address, port, typ, type] = candidate.split(' ');
  return /^udp$/i.test(transport) && typ === 'typ' && /^(host|srflx|prflx|relay)$/.test(type)
    && elsewhere(address ?? '')
    && /^\d{4,5}$/.test(port) && Number(port) >= 1024 && Number(port) <= 65535;
}

/** One m= line, and it is sound: nothing else can be asked for. No addresses in it: those come one by one and are checked. */
function soundOnly(sdp) {
  if (typeof sdp !== 'string' || sdp.length > SDP_LENGTH || !sdp.startsWith('v=0')) return false;
  const lines = sdp.split(LINES);
  const media = lines.filter((line) => line.startsWith('m='));
  return media.length === 1 && media[0].startsWith('m=audio ') && !lines.some((line) => /^a=candidate:/i.test(line));
}

/** What another player sent, rebuilt from the fields that count. Anything else gives null. */
export function cleanVoice(data) {
  if (!data || typeof data !== 'object' || data.type !== 'voice' || !isId(data.sid)) return null;
  const { kind, sid, id } = data;
  const head = { type: 'voice', kind, sid };
  if (kind === 'here') return { ...head, muted: data.muted === true, mic: data.mic === true };
  if (kind === 'leave') return head;
  if (!isId(id)) return null;
  if (kind === 'offer' || kind === 'answer') return soundOnly(data.sdp) ? { ...head, id, sdp: data.sdp } : null;
  if (kind === 'ice') return usableCandidate(data.candidate) ? { ...head, id, candidate: data.candidate } : null;
  return null;
}

export function readVoice(text) {
  if (typeof text !== 'string' || text.length > VOICE_LENGTH) return null;
  try { return cleanVoice(JSON.parse(text)); } catch { return null; }
}

/** Candidates travel one by one, so the description stays small whatever network cards the computer has. */
export const withoutCandidates = (sdp) => sdp.split(LINES).filter((line) => !/^a=candidate:/i.test(line) && line !== 'a=end-of-candidates').join('\r\n');

/** Of two players exactly one calls, so two offers never cross. */
export const isCaller = (me, them) => me < them;

/** Only a party that is, and as far as this page knows always was, private. */
export const voiceOpen = (party, wasPublic) => Boolean(party) && party.visibility === 'private' && !wasPublic.has(party.code);

/** One bucket per sender: 100 messages at once (a call being set up), 10 a second after that. */
export function voiceAllowance(buckets, key, now = Date.now(), most = 100, perSecond = 10) {
  const bucket = buckets.get(key) ?? { left: most, at: now };
  bucket.left = Math.min(most, bucket.left + ((now - bucket.at) / 1000) * perSecond);
  bucket.at = now;
  buckets.set(key, bucket);
  if (bucket.left < 1) return false;
  bucket.left -= 1;
  return true;
}

export const newId = () => [...crypto.getRandomValues(new Uint8Array(8))].map((byte) => byte.toString(16).padStart(2, '0')).join('');

/** Why there is no microphone. Without an error: the page has none to ask (plain http from another computer). */
export function micTrouble(error) {
  const listen = 'You can listen, but the others cannot hear you.';
  if (!error) return `The microphone needs the https address or the downloaded game file. ${listen}`;
  if (error.name === 'NotAllowedError' || error.name === 'SecurityError') return `Your microphone is blocked. ${listen}`;
  if (error.name === 'NotFoundError') return `No microphone was found. ${listen}`;
  return `The microphone could not be started. ${listen}`;
}
