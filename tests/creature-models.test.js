import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';
import { SEND_OFF } from '../src/entities/monsterModels.js';
import { AVATAR_ACTIONS } from '../src/entities/avatarMoves.js';

/** Reads the description part of a .glb file, which lists its nodes, meshes and animations. */
function describe(name) {
  const file = readFileSync(new URL(`../src/assets/creatures/${name}.glb`, import.meta.url));
  assert.equal(file.toString('ascii', 0, 4), 'glTF', name);
  return { bytes: file.length, ...JSON.parse(file.toString('utf8', 20, 20 + file.readUInt32LE(12))) };
}

const biped = ['root', 'pelvis', 'spine', 'body', 'head', 'leftArm', 'rightArm', 'leftLeg', 'rightLeg'];
const joints = ['leftForearm', 'rightForearm', 'leftShin', 'rightShin'];
const CREATURES = {
  rosace: { clips: ['fly', 'scream', 'banish'], nodes: ['root', 'head', 'jaw', 'shards'] },
  girandole: { clips: ['fly', 'scream', 'banish'], nodes: ['root', 'head', 'jaw', 'shards'] },
  latchling: { clips: ['whisper', 'bite', 'flee'], nodes: ['root', 'head', 'jaw', 'tendril_0', 'tendril_7'] },
  eyes: { clips: ['hang', 'descend', 'banish'], nodes: ['root', 'frame', 'eye_0', 'eye_8'] },
  figure: { clips: ['prowl', 'charge', 'listen', 'grab', 'banish'], nodes: [...biped, ...joints] },
  latchkey: { clips: ['run', 'reach', 'rise', 'grab', 'banish'], nodes: [...biped, ...joints] },
  porter: { clips: ['walk', 'notice', 'rush', 'grab', 'banish'], nodes: ['root', 'head'] },
  linen: { clips: ['crawl', 'listen', 'drop', 'grab', 'banish'], nodes: ['root', 'head'] },
  sitter: { clips: ['pose_1', 'pose_2', 'pose_3', 'pose_4', 'grab', 'banish'], nodes: ['root', 'head'] },
  clatter: { clips: ['fly', 'scream', 'banish'], nodes: ['root'] },
  stoker: { clips: ['prowl', 'charge', 'listen', 'grab', 'banish'], nodes: ['root'] },
  concierge: { clips: ['glide', 'ring', 'turn', 'bow', 'grab'], nodes: ['hover', 'spine'] },
  explorer: { clips: ['idle', 'walk', 'run', 'sneak', 'crouch', 'scared', 'use', 'wave', 'fall', 'beckon', 'point', 'shush', 'cheer', 'dance', 'help', 'downed', 'getup'], nodes: [...biped, 'lantern'] },
};

for (const [name, expected] of Object.entries(CREATURES)) {
  test(`${name} has every animation and moving part the game uses`, () => {
    const model = describe(name);
    assert.deepEqual(model.animations.map((clip) => clip.name).sort(), [...expected.clips].sort());
    const nodes = model.nodes.map((node) => node.name);
    for (const node of expected.nodes) assert.ok(nodes.includes(node), `${node} is missing`);
    assert.ok(model.bytes < 1_200_000, 'small enough to load quickly');
    if (name === 'explorer') assert.ok(model.materials.some((material) => material.name === 'accent'), 'coat colour per player');
  });
}

test('one-shot clips last as long as the game waits for them', () => {
  const seconds = (file, clip) => {
    const { animations, accessors } = describe(file);
    return Math.max(...animations.find(({ name }) => name === clip).samplers.map(({ input }) => accessors[input].max[0]));
  };
  const files = { rush: 'rosace', ambush: 'girandole', eyes: 'eyes', screech: 'latchling', seek: 'latchkey', figure: 'figure', porter: 'porter', linen: 'linen', sitter: 'sitter', concierge: 'concierge', clatter: 'clatter', stoker: 'stoker' };
  for (const [kind, send] of Object.entries(SEND_OFF)) assert.ok(Math.abs(seconds(files[kind], send.clip) - send.seconds) < 0.05, kind);
  for (const [clip, length] of Object.entries(AVATAR_ACTIONS)) assert.ok(Math.abs(seconds('explorer', clip) - length) < 0.05, clip);
});

test('heads and arms sit above the hips, not at the floor', () => {
  // Blender drops animated parts to zero outside their clips; the rest pose must survive the export.
  for (const name of ['figure', 'latchkey', 'explorer']) {
    const { nodes } = describe(name);
    const parentOf = new Map(nodes.flatMap((node, i) => (node.children ?? []).map((child) => [child, i])));
    const height = (part) => {
      let total = 0;
      for (let i = nodes.findIndex((node) => node.name === part); i !== undefined; i = parentOf.get(i)) total += nodes[i].translation?.[1] ?? 0;
      return total;
    };
    assert.ok(height('leftLeg') > 0.5, `${name} hips`);
    assert.ok(height('leftArm') > height('leftLeg') + 0.3, `${name} shoulders`);
    assert.ok(height('head') > height('leftLeg') + 0.4, `${name} neck`);
  }
});
