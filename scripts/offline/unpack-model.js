// The page's half of the model packing; the build's half is pack-model.mjs. A packed model is its GLB with the numbers
// rounded and laid out so that gzip finds more that is alike. This puts every number back where it stood.
// Both functions are written into the built pages as they are, so they use nothing from outside but each other.

/**
 * Which numbers of a GLB's binary part are stored how, worked out from its JSON part alone so that both halves agree:
 * 'p' positions (whole steps of a fine grid), 'n' normals (two numbers instead of three), 'c' colours (10 bits), and
 * 'd1', 'd2', 'd4' (by the size of one number) everything else, bit for bit. `skip`: accessors that are left as they are.
 */
export function packPlan(json, skip = []) {
  const roles = new Map();
  for (const mesh of json.meshes ?? []) for (const { attributes } of mesh.primitives) {
    roles.set(attributes.POSITION, 'p').set(attributes.NORMAL, 'n').set(attributes.COLOR_0, 'c');
  }
  const parts = [];
  (json.accessors ?? []).forEach((accessor, index) => {
    const view = json.bufferViews[accessor.bufferView];
    const width = { 5120: 1, 5121: 1, 5122: 2, 5123: 2, 5125: 4, 5126: 4 }[accessor.componentType];
    const items = { SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4, MAT4: 16 }[accessor.type];
    if (!view || accessor.sparse || !width || !items || skip.includes(index)) return;
    const role = roles.get(index);
    let how = `d${width}`;
    if ((role === 'p' || role === 'n') && accessor.componentType === 5126 && items === 3) how = role;
    if (role === 'c' && accessor.componentType === 5123 && accessor.normalized) how = role;
    const { count } = accessor;
    parts.push({ index, how, count, items, width, at: (view.byteOffset ?? 0) + (accessor.byteOffset ?? 0), stride: view.byteStride ?? items * width, values: count * (how === 'n' ? 2 : items) });
  });
  return parts;
}

/** The GLB as an ArrayBuffer, from the unzipped bytes of a packed model. */
export function unpackModel(packed) {
  const text = (bytes) => JSON.parse(new TextDecoder().decode(bytes));
  let at = 4 + new DataView(packed.buffer, packed.byteOffset).getUint32(0, true);
  const { head, size, units, skip, patch = [] } = text(packed.subarray(4, at));
  const out = new Uint8Array(size); // the GLB: its first `head` bytes are stored as they are, the rest is put together here
  out.set(packed.subarray(at, at += head));
  const parts = packPlan(text(out.subarray(20, 20 + new DataView(out.buffer).getUint32(12, true))), skip);
  // The numbers of one kind lie together, byte by byte: first all their lowest bytes, then all their next ones.
  const streams = {};
  for (const [how, width] of [['p', 4], ['n', 2], ['c', 2], ['d1', 1], ['d2', 2], ['d4', 4]]) {
    const total = parts.reduce((sum, part) => sum + (part.how === how ? part.values : 0), 0);
    streams[how] = { width, total, next: at };
    at += width * total;
  }
  const colours = Uint16Array.from({ length: 1024 }, (_, step) => Math.round((step / 1023) ** 2 * 65535));
  let grid = 0;
  // Each number was stored as the difference from the one before (0, -1, 1, -2, 2 as 0, 1, 2, 3, 4), all of the first
  // component, then all of the second. Every kind has a loop of its own: that is much faster on a slow machine.
  for (const { how, count, items, width, at: offset, stride, values } of parts) {
    const stream = streams[how], far = stream.total;
    let a = stream.next; // the lowest byte of the next number; its higher ones lie far, 2 far and 3 far further on
    stream.next += values;
    const Type = how === 'p' || how === 'n' ? Float32Array : how === 'c' ? Uint16Array : width === 1 ? Uint8Array : width === 2 ? Uint16Array : Uint32Array;
    const step = stride / Type.BYTES_PER_ELEMENT;
    const into = new Type(out.buffer, head + offset, (count - 1) * step + items);
    if (how === 'n') { // a normal was folded flat onto two numbers (an octahedron)
      for (let at = 0, first = 0, second = 0, end = a + count; a < end; a++, at += step) {
        let z = packed[a] | (packed[a + far] << 8);
        first = (first + ((z >>> 1) ^ -(z & 1))) | 0;
        z = packed[a + count] | (packed[a + count + far] << 8);
        second = (second + ((z >>> 1) ^ -(z & 1))) | 0;
        let x = first / 511, y = second / 511;
        const up = 1 - Math.abs(x) - Math.abs(y);
        if (up < 0) { const wasX = x; x = (1 - Math.abs(y)) * (x >= 0 ? 1 : -1); y = (1 - Math.abs(wasX)) * (y >= 0 ? 1 : -1); }
        const long = Math.sqrt(x * x + y * y + up * up);
        into[at] = x / long; into[at + 1] = y / long; into[at + 2] = up / long;
      }
      continue;
    }
    const unit = how === 'p' ? units[grid++] : 0;
    for (let c = 0; c < items; c++) {
      let sum = 0;
      const end = a + count;
      if (how === 'p') {
        for (let at = c; a < end; a++, at += step) {
          const z = packed[a] | (packed[a + far] << 8) | (packed[a + 2 * far] << 16) | (packed[a + 3 * far] << 24);
          sum = (sum + ((z >>> 1) ^ -(z & 1))) | 0;
          into[at] = sum / unit;
        }
      } else if (how === 'c') {
        for (let at = c; a < end; a++, at += step) {
          const z = packed[a] | (packed[a + far] << 8);
          sum = (sum + ((z >>> 1) ^ -(z & 1))) | 0;
          into[at] = colours[sum];
        }
      } else if (width === 1) {
        for (let at = c; a < end; a++, at += step) {
          const z = packed[a];
          sum = (sum + ((z >>> 1) ^ -(z & 1))) | 0;
          into[at] = sum;
        }
      } else if (width === 2) {
        for (let at = c; a < end; a++, at += step) {
          const z = packed[a] | (packed[a + far] << 8);
          sum = (sum + ((z >>> 1) ^ -(z & 1))) | 0;
          into[at] = sum;
        }
      } else {
        for (let at = c; a < end; a++, at += step) {
          const z = packed[a] | (packed[a + far] << 8) | (packed[a + 2 * far] << 16) | (packed[a + 3 * far] << 24);
          sum = (sum + ((z >>> 1) ^ -(z & 1))) | 0;
          into[at] = sum;
        }
      }
    }
  }
  // Last, the few bytes that are kept exactly as they were (pack-model.mjs says which and why).
  for (let i = 0; i < patch.length; i += 2) out.set(packed.subarray(at, at += patch[i + 1]), head + patch[i]);
  return out.buffer;
}
