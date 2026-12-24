// Getting at a file of the game. On the served pages a ref is a URL. In the one-file copy (chromebook/RModel.html) every model
// lies in the page as compressed text, 'pack:creatures/rosace.glb', and is unpacked only when it is asked for.
import { readGltfJson, summarise } from './glb.js';

const isPacked = (ref) => ref.startsWith('pack:');

function decode(text) {
  const binary = atob(text);
  const bytes = new Uint8Array(binary.length);
  for (let i = 0; i < binary.length; i++) bytes[i] = binary.charCodeAt(i);
  return bytes;
}

/** What the one-file build wrote down about its models, so that nothing has to be unpacked to fill the lists. */
let index = null;
const packIndex = () => (index ??= JSON.parse(document.querySelector('script#pack-index')?.textContent || '{}'));

/** The whole file as an ArrayBuffer. */
export async function bytesOf(ref) {
  if (!isPacked(ref)) {
    const answer = await fetch(ref);
    if (!answer.ok) throw new Error(`The file could not be fetched (${answer.status}).`);
    return answer.arrayBuffer();
  }
  const holder = document.getElementById(`pack-${ref.slice(5)}`);
  if (!holder) throw new Error(`${ref.slice(5)} is not in this copy of RModel.`);
  return new Response(new Blob([decode(holder.textContent)]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
}

/** What is in a GLB (glb.js, summarise) and its size in bytes, reading no more of it than its JSON part. */
export async function headOf(ref) {
  if (isPacked(ref)) {
    const known = packIndex()[ref];
    if (known) return known;
    const bytes = new Uint8Array(await bytesOf(ref));
    return { ...summarise(readGltfJson(bytes)), bytes: bytes.byteLength };
  }
  const answer = await fetch(ref);
  if (!answer.ok) throw new Error(`The file could not be fetched (${answer.status}).`);
  const size = Number(answer.headers.get('content-length')) || null;
  const reader = answer.body.getReader();
  let got = new Uint8Array(0);
  for (;;) {
    const { value, done } = await reader.read();
    if (value) {
      const grown = new Uint8Array(got.length + value.length);
      grown.set(got);
      grown.set(value, got.length);
      got = grown;
    }
    const json = readGltfJson(got);
    if (json) {
      reader.cancel().catch(() => {});
      return { ...summarise(json), bytes: size };
    }
    if (done) throw new Error('The file ended in the middle of its JSON part.');
  }
}

/** Saves `blob` (or what stands at a URL) under `name`. */
export function save(name, blob) {
  const link = document.createElement('a');
  link.href = typeof blob === 'string' ? blob : URL.createObjectURL(blob);
  link.download = name;
  document.body.append(link);
  link.click();
  link.remove();
  if (typeof blob !== 'string') setTimeout(() => URL.revokeObjectURL(link.href), 10_000);
}

export const kilobytes = (bytes) => (bytes ? `${(bytes / 1024).toLocaleString('en-US', { maximumFractionDigits: bytes < 10240 ? 1 : 0 })} KB` : 'unknown');
