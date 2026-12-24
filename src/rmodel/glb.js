// Reads what is in a GLB from its JSON part, which stands at the front of the file: the pieces (root nodes), their triangles,
// the materials and the animation clips. No geometry is needed, so the lists of RModel can be filled without loading a model.

const MAGIC = 0x46546c67; // 'glTF'
const JSON_CHUNK = 0x4e4f534a; // 'JSON'

/** The JSON part of a GLB from its first bytes, or null when more of the file is needed. */
export function readGltfJson(bytes) {
  if (bytes.byteLength < 20) return null;
  const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
  if (view.getUint32(0, true) !== MAGIC) throw new Error('This is not a GLB file.');
  const length = view.getUint32(12, true);
  if (view.getUint32(16, true) !== JSON_CHUNK) throw new Error('This GLB does not begin with its JSON part.');
  if (bytes.byteLength < 20 + length) return null;
  return JSON.parse(new TextDecoder().decode(bytes.subarray(20, 20 + length)));
}

/** { roots: [{ index, name, meshes, triangles }], triangles, meshes, materials: [names], animations: [{ name, seconds }] } */
export function summarise(gltf) {
  const accessors = gltf.accessors ?? [];
  const nodes = gltf.nodes ?? [];
  const meshes = gltf.meshes ?? [];
  const trianglesOf = (primitive) => {
    const count = accessors[primitive.indices ?? primitive.attributes?.POSITION]?.count ?? 0;
    const mode = primitive.mode ?? 4;
    if (mode === 4) return count / 3;
    return mode === 5 || mode === 6 ? Math.max(0, count - 2) : 0; // strips and fans; points and lines have none
  };
  const count = (index, into) => {
    const node = nodes[index];
    for (const primitive of meshes[node.mesh]?.primitives ?? []) { into.meshes += 1; into.triangles += trianglesOf(primitive); }
    (node.children ?? []).forEach((child) => count(child, into));
    return into;
  };
  const scene = gltf.scenes?.[gltf.scene ?? 0];
  const roots = (scene?.nodes ?? []).map((index) => count(index, { index, name: nodes[index].name ?? `node ${index}`, meshes: 0, triangles: 0 }));
  const animations = (gltf.animations ?? []).map((clip, i) => ({
    name: clip.name ?? `clip ${i + 1}`,
    seconds: Math.max(0, ...(clip.samplers ?? []).map((sampler) => accessors[sampler.input]?.max?.[0] ?? 0)),
  }));
  return {
    roots,
    triangles: roots.reduce((sum, root) => sum + root.triangles, 0),
    meshes: roots.reduce((sum, root) => sum + root.meshes, 0),
    materials: (gltf.materials ?? []).map((material, i) => material.name ?? `material ${i + 1}`),
    animations,
  };
}
